"""Il riferimento far-end consegnato all'AEC avanza con la riproduzione.

Nessun hardware audio: clip sintetica (rampa) e callback di cattura simulati
da 30 ms a 16 kHz, chiamati direttamente.
"""
from __future__ import annotations

import numpy as np

from voice.audio.capture import AudioCapture
from voice.audio.playback import PlaybackFarEndSink

FRAME = 480  # 30 ms @ 16 kHz


class _Registra:
    """AEC finto: registra (mic, ref) e restituisce il mic."""

    def __init__(self) -> None:
        self.chiamate: list = []

    def process(self, mic, ref=None):
        self.chiamate.append((mic.copy(), None if ref is None else np.array(ref)))
        return mic


def _cattura(sink, aec, n_callback, lunghezza=FRAME):
    cap = AudioCapture(config=None, aec_processor=aec, far_end_sink=sink)
    for _ in range(n_callback):
        cap._audio_callback(np.zeros((lunghezza, 1), dtype="float32"), lunghezza, None, None)


def test_il_riferimento_avanza_di_un_frame_per_callback():
    clip = np.arange(FRAME * 5, dtype="float32")  # rampa: 5 frame
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Registra()
    _cattura(sink, aec, 5)
    for k, (mic, ref) in enumerate(aec.chiamate):
        assert ref is not None and len(ref) == len(mic) == FRAME
        np.testing.assert_array_equal(ref, clip[k * FRAME:(k + 1) * FRAME])


def test_finita_la_clip_il_riferimento_e_silenzio():
    clip = np.ones(FRAME + FRAME // 2, dtype="float32")
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Registra()
    _cattura(sink, aec, 3)
    r1, r2 = aec.chiamate[1][1], aec.chiamate[2][1]
    np.testing.assert_array_equal(r1[: FRAME // 2], 1.0)
    np.testing.assert_array_equal(r1[FRAME // 2:], 0.0)
    np.testing.assert_array_equal(r2, np.zeros(FRAME, dtype="float32"))


def test_mic_piu_corto_del_frame_riceve_riferimento_della_stessa_lunghezza():
    clip = np.arange(1000, dtype="float32")
    sink = PlaybackFarEndSink()
    sink.push(clip)
    aec = _Registra()
    _cattura(sink, aec, 3, lunghezza=100)
    for k, (mic, ref) in enumerate(aec.chiamate):
        assert len(ref) == len(mic) == 100
        np.testing.assert_array_equal(ref, clip[k * 100:(k + 1) * 100])


def test_clip_accodate_si_leggono_in_sequenza():
    sink = PlaybackFarEndSink()
    sink.push(np.full(FRAME, 1.0, dtype="float32"))
    sink.push(np.full(FRAME, 2.0, dtype="float32"))
    np.testing.assert_array_equal(sink.read(FRAME), 1.0)
    np.testing.assert_array_equal(sink.read(FRAME), 2.0)


def test_senza_sink_il_riferimento_resta_none():
    aec = _Registra()
    _cattura(None, aec, 2)
    assert all(ref is None for _, ref in aec.chiamate)


# --- TSK-1281: clip TTS a 22.050 Hz ricampionata alla frequenza di cattura ----------------------

TTS_RATE = 22050
CAPTURE_RATE = 16000


def _seno(freq, durata_s, rate):
    t = np.arange(int(round(durata_s * rate))) / rate
    return np.sin(2 * np.pi * freq * t).astype("float32")


def test_clip_a_22050_si_accoda_a_16k_e_il_frame_copre_30_ms_della_clip():
    clip = _seno(440.0, 1.0, TTS_RATE)  # 1 s di TTS sintetico
    sink = PlaybackFarEndSink()
    assert sink.samplerate == CAPTURE_RATE
    sink.push(clip, samplerate=TTS_RATE)
    aec = _Registra()
    n = CAPTURE_RATE // FRAME  # 33 frame pieni da 30 ms in 1 s
    _cattura(sink, aec, n + 1)
    atteso = _seno(440.0, 1.0, CAPTURE_RATE)  # stesso segnale campionato a 16 kHz
    for k in range(n):
        ref = aec.chiamate[k][1]
        # il frame k e' la clip fra k*30 ms e (k+1)*30 ms, non 480 campioni a 22.050 Hz (21,8 ms)
        np.testing.assert_allclose(ref, atteso[k * FRAME:(k + 1) * FRAME], atol=0.02)
    # 1 s di clip = 16.000 campioni: l'ultimo frame ne ha 16000 - 33*480 = 160, poi silenzio
    coda = aec.chiamate[n][1]
    assert np.count_nonzero(coda[160:]) == 0 and np.count_nonzero(coda[:160]) > 0


def test_senza_ricampionamento_il_riferimento_corre_avanti():
    # Prova negativa: la clip a 22.050 Hz accodata cosi' com'e' finisce in 22050/480 = 46 frame
    # invece di 33, e al frame 20 e' gia' a 0,6 s invece di 0,6 s * 16/22,05.
    clip = _seno(440.0, 1.0, TTS_RATE)
    sink = PlaybackFarEndSink()
    sink.push(clip)  # senza samplerate: si assume gia' alla frequenza di cattura
    aec = _Registra()
    _cattura(sink, aec, 20)
    atteso = _seno(440.0, 1.0, CAPTURE_RATE)
    k = 19
    assert np.max(np.abs(aec.chiamate[k][1] - atteso[k * FRAME:(k + 1) * FRAME])) > 0.5


def test_stessa_frequenza_nessun_ricampionamento():
    from voice.audio.playback import resample_linear
    clip = np.arange(FRAME * 2, dtype="float32")
    np.testing.assert_array_equal(resample_linear(clip, CAPTURE_RATE, CAPTURE_RATE), clip)
    sink = PlaybackFarEndSink()
    sink.push(clip, samplerate=CAPTURE_RATE)
    np.testing.assert_array_equal(sink.read(FRAME * 2), clip)


def test_play_passa_la_frequenza_della_clip_al_sink(monkeypatch):
    import sys
    import types
    from voice.audio.playback import AudioPlayback

    finto = types.SimpleNamespace(
        play=lambda *a, **k: None,
        get_stream=lambda: types.SimpleNamespace(active=False),
        stop=lambda: None,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", finto)
    cfg = types.SimpleNamespace(audio=types.SimpleNamespace(output_device=None),
                                aec=types.SimpleNamespace(enabled=True))
    pb = AudioPlayback(cfg)
    # 0,5 s a 16 kHz = 8.000 campioni accodati, non 11.025
    sink2 = PlaybackFarEndSink()
    pb.set_far_end_sink(sink2)
    pb.play(_seno(440.0, 0.5, TTS_RATE), samplerate=TTS_RATE)
    letti = sink2.read(12000)
    assert np.count_nonzero(letti[8000:]) == 0 and np.count_nonzero(letti[7900:8000]) > 0
