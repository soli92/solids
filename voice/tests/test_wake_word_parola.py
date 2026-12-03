"""Rilevatore della parola chiave (TSK-1233): riconosce la parola, non il timbro.

Tre livelli, dal piu' portabile al piu' vero:

1. senza audio e senza openwakeword: DTW a sottosequenza (dove cade la parola non conta, l'ordine
   dei suoni conta, la velocita' puo' variare), ritaglio del silenzio iniziale (AC3), controllo dei
   campioni di `record_samples.py`, gate che giudica il segmento intero, numeri di AC2 su distanze
   date, rifiuto di una cartella di audio dentro il repo;
2. campioni locali del maintainer (`voice/wake_word_samples/prometeus/`, gitignorati, mai nel repo):
   un campione escluso a turno scatta alla soglia configurata, rovesciato no. Mutazione (AC4): il
   rilevatore di TSK-1207 (FFT dei primi 256 ms) fallisce la stessa verifica;
3. audio reale etichettato da una persona (AC2), da `SOLI_PAROLA_ETICHETTATE=<cartella>` scritta da
   `voice/tools/misura_parola.py registra`: il rilevatore discrimina (tasso di veri positivi sulle
   pronunce > tasso di falsi positivi sui segmenti senza parola), quello di TSK-1207 no.

I livelli 2 e 3 si saltano, con il motivo, se mancano l'audio o le dipendenze vocali
(openwakeword, faster_whisper): lo skip e' dichiarato, mai un passaggio.
"""
from __future__ import annotations

import os
import wave
from pathlib import Path

import numpy as np
import pytest

from voice.config import WakeWordConfig
from voice.review.gate_parola import GateParola
from voice.tools import misura_parola as mp
from voice.tools.record_samples import controlla_campione
from voice.vad import wake_word as ww

ROOT = Path(__file__).resolve().parents[2]
# In un worktree i campioni (gitignorati) non ci sono: SOLI_CAMPIONI_PAROLA punta alla cartella del checkout.
CAMPIONI = Path(os.environ.get("SOLI_CAMPIONI_PAROLA") or ROOT / "voice/wake_word_samples")
ETICHETTATE = os.environ.get("SOLI_PAROLA_ETICHETTATE")


# ---------------------------------------------------------------------------
# 1. senza audio
# ---------------------------------------------------------------------------

def _frame(rng, n):
    return rng.randn(n, 96).astype(np.float32)


def test_dtw_trova_la_parola_dovunque_cada():
    rng = np.random.RandomState(1)
    modello = _frame(rng, 10)
    for prima in (0, 7, 30):
        seq = np.vstack([_frame(rng, prima), modello, _frame(rng, 5)]) if prima else np.vstack([modello, _frame(rng, 5)])
        assert ww.dtw_sottosequenza(modello, seq) < 1e-6, prima


def test_dtw_sente_l_ordine_dei_suoni():
    rng = np.random.RandomState(2)
    modello = _frame(rng, 10)
    avanti = ww.dtw_sottosequenza(modello, np.vstack([_frame(rng, 6), modello, _frame(rng, 6)]))
    rovescio = ww.dtw_sottosequenza(modello, np.vstack([_frame(rng, 6), modello[::-1], _frame(rng, 6)]))
    # Lo spettro medio di TSK-1207 darebbe lo stesso valore: e' il difetto che il DTW toglie.
    assert rovescio > avanti + 0.3


def test_dtw_ammette_una_pronuncia_piu_lenta_o_piu_veloce():
    rng = np.random.RandomState(3)
    modello = _frame(rng, 12)
    lenta = np.repeat(modello, [2 if i % 2 else 1 for i in range(12)], axis=0)   # 1,5 volte piu' lunga
    veloce = modello[::2]
    assert ww.dtw_sottosequenza(modello, lenta) < 1e-6
    assert ww.dtw_sottosequenza(modello, np.vstack([_frame(rng, 4), veloce, _frame(rng, 4)])) < 0.5


def test_dtw_su_sequenze_vuote_e_infinito():
    assert ww.dtw_sottosequenza(np.zeros((0, 96)), np.ones((4, 96))) == float("inf")


def _dtw_di_riferimento(modello, sequenza):
    """Stessa ricorsione scritta con indicizzazione numpy per scalare (versione lenta)."""
    C = 1.0 - ww._normalizza(modello) @ ww._normalizza(sequenza).T
    n, m = C.shape
    D, L = np.full((n, m), np.inf), np.zeros((n, m))
    D[0], L[0] = C[0], 1.0
    for i in range(1, n):
        for j in range(1, m):
            migliore, lung = np.inf, 0.0
            for di, dj in ww.PASSI:
                a, b = i - di, j - dj
                if a >= 0 and b >= 0 and L[a, b] and D[a, b] / L[a, b] < (migliore / lung if lung else np.inf):
                    migliore, lung = D[a, b], L[a, b]
            if lung:
                D[i, j], L[i, j] = migliore + C[i, j], lung + 1
    return float(np.where(L[-1] > 0, D[-1] / np.where(L[-1] > 0, L[-1], 1.0), np.inf).min())


def test_dtw_coincide_con_la_versione_per_scalare():
    rng = np.random.default_rng(7)
    for n, m in [(1, 1), (1, 9), (9, 1), (3, 2), (12, 38), (6, 20), (8, 8)]:
        modello, seq = rng.normal(size=(n, 96)), rng.normal(size=(m, 96))
        atteso, ottenuto = _dtw_di_riferimento(modello, seq), ww.dtw_sottosequenza(modello, seq)
        assert atteso == ottenuto == float("inf") or abs(atteso - ottenuto) < 1e-9, (n, m)


def _vad_energia(audio):
    """VAD finto: tratti con energia sopra 0,01 per finestra da 10 ms."""
    w = 160
    attivo = [float(np.sqrt(np.mean(audio[i:i + w] ** 2))) > 0.01 for i in range(0, len(audio), w)]
    if not any(attivo):
        return []
    idx = [i for i, a in enumerate(attivo) if a]
    return [{"start": idx[0] * w, "end": min(len(audio), (idx[-1] + 1) * w)}]


def _estrattore_finto(pcm):
    """Embedding finto ma deterministico: 96 bande FFT per finestra da 1280 campioni."""
    x = pcm.astype(np.float32) / 32768
    n = len(x) // 1280
    return np.stack([np.abs(np.fft.rfft(x[i * 1280:(i + 1) * 1280]))[:96] for i in range(n)]) if n else np.zeros((0, 96))


def _parola(durata_s=0.6):
    t = np.arange(int(durata_s * ww.SR)) / ww.SR
    return (0.2 * np.sin(2 * np.pi * (300 + 400 * t) * t)).astype(np.float32)


def _scrivi_wav(percorso: Path, audio: np.ndarray):
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(percorso), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(ww.SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())


def test_ac3_il_modello_non_dipende_da_dove_cade_la_parola_nel_file():
    det = ww.WakeWordDetector("x", vad=_vad_energia, estrattore=_estrattore_finto)
    presto = np.concatenate([np.zeros(int(0.2 * ww.SR), np.float32), _parola(), np.zeros(int(0.5 * ww.SR), np.float32)])
    tardi = np.concatenate([np.zeros(int(1.5 * ww.SR), np.float32), _parola(), np.zeros(int(0.5 * ww.SR), np.float32)])
    a, b = det.modello_da_audio(presto), det.modello_da_audio(tardi)
    assert a.shape == b.shape and np.allclose(a, b)


def test_campione_senza_parlato_e_un_errore_non_un_impronta_di_silenzio(tmp_path):
    _scrivi_wav(tmp_path / "prometeus/sample_01.wav", np.zeros(2 * ww.SR, np.float32))
    det = ww.WakeWordDetector(str(tmp_path), vad=_vad_energia, estrattore=_estrattore_finto)
    with pytest.raises(ValueError, match="nessun parlato"):
        det.load()


def test_rileva_la_parola_dei_campioni_e_non_il_silenzio(tmp_path):
    _scrivi_wav(tmp_path / "prometeus/sample_01.wav", np.concatenate([np.zeros(ww.SR, np.float32), _parola()]))
    det = ww.WakeWordDetector(str(tmp_path), vad=_vad_energia, estrattore=_estrattore_finto, soglia_dtw=0.05)
    det.load()
    assert det.rileva_segmento(np.concatenate([np.zeros(int(2.3 * ww.SR), np.float32), _parola()]))
    assert not det.rileva_segmento(np.zeros(2 * ww.SR, np.float32) + 0.001)


def test_soglia_dalla_config_e_provvisoria_dichiarata():
    assert WakeWordConfig.from_dict({}).soglia_dtw is None
    assert WakeWordConfig.from_dict({"soglia_dtw": 0.4}).soglia_dtw == 0.4
    assert ww.WakeWordDetector("x").soglia_dtw == ww.SOGLIA_DTW_PROVVISORIA
    assert "NON misurata" in ww.PROVENIENZA_SOGLIA and "AC2" in ww.PROVENIENZA_SOGLIA


def test_record_samples_scarta_i_campioni_inusabili():
    audio = np.zeros(3 * ww.SR, np.float32)
    assert controlla_campione(audio, vad=lambda a: []) == "nessun parlato trovato"
    assert "troncata" in controlla_campione(audio, vad=lambda a: [{"start": 16000, "end": len(a)}])
    assert "breve" in controlla_campione(audio, vad=lambda a: [{"start": 16000, "end": 17000}])
    assert controlla_campione(audio, vad=lambda a: [{"start": 16000, "end": 30000}]) is None


class _RilevatoreSegmento:
    def __init__(self, esito):
        self.esito, self.segmenti, self.pezzi = esito, 0, 0

    def rileva_segmento(self, audio, sample_rate=16000):
        self.segmenti += 1
        return self.esito

    def process_chunk(self, chunk, sample_rate=16000):
        self.pezzi += 1
        return self.esito


def test_il_gate_giudica_il_segmento_intero_se_il_rilevatore_lo_sa_fare():
    ril = _RilevatoreSegmento(False)
    spia = []
    gate = GateParola(lambda a: spia.append(1) or ["parte"], ril, lambda: False)
    assert list(gate(np.ones(3 * ww.SR, np.float32) * 0.1)) == []
    assert ril.segmenti == 1 and ril.pezzi == 0 and spia == []
    ril.esito = True
    assert list(gate(np.ones(ww.SR, np.float32) * 0.1)) == ["parte"]


def test_misura_conta_vp_e_fp_e_propone_la_soglia_senza_fp():
    clip = [
        {"file": "i1", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.9, 0.30]},
        {"file": "i2", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.42]},
        {"file": "i3", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.70]},
        {"file": "p1", "etichetta": "senza_parola", "durata_s": 30, "distanze": [0.55, 0.80]},
        {"file": "p2", "etichetta": "senza_parola", "durata_s": 30, "distanze": [0.65]},
    ]
    r = mp.misura(clip, 0.45)
    assert r["alla_soglia"] == {"soglia": 0.45, "veri_positivi": 2, "pronunce": 3, "falsi_positivi": 0,
                                "segmenti_senza_parola": 3, "falsi_positivi_al_minuto": 0.0}
    assert r["minuti_senza_parola"] == 1.0
    assert r["proposta_zero_fp"]["soglia"] == 0.42
    assert mp.misura(clip, 0.7)["alla_soglia"]["falsi_positivi"] == 2


def test_etichetta_sconosciuta_e_un_errore(tmp_path):
    (tmp_path / "etichette.csv").write_text("file,fase,etichetta,durata_s,annotatore,data\na.wav,isolata,forse,3,m,d\n")
    with pytest.raises(ValueError, match="etichetta non valida"):
        mp.leggi_etichette(tmp_path)


def test_audio_dentro_il_repo_rifiutato():
    with pytest.raises(SystemExit, match="dentro il repo"):
        mp._fuori_dal_repo(ROOT / "voice/wake_word_samples")
    assert mp._fuori_dal_repo(Path.home() / ".local/share/soli-voice/misure-parola/x")


# ---------------------------------------------------------------------------
# 2. campioni locali del maintainer (mai nel repo)
# ---------------------------------------------------------------------------

def _dipendenze_vocali():
    try:
        import faster_whisper.vad  # noqa: F401
        import openwakeword.utils  # noqa: F401
        return True
    except ImportError:
        return False


campioni_locali = pytest.mark.skipif(
    not (CAMPIONI / "prometeus").is_dir() or not list((CAMPIONI / "prometeus").glob("*.wav")) or not _dipendenze_vocali(),
    reason="[audio-locale-assente] campioni del maintainer o openwakeword/faster_whisper assenti: livello 2 NON verificato",
)


def _violazioni_esclusione_a_turno(fabbrica):
    """Per ogni campione: rilevatore costruito sugli ALTRI campioni; il campione deve scattare, rovesciato no."""
    import shutil
    import tempfile
    percorsi = sorted((CAMPIONI / "prometeus").glob("*.wav"))
    out = []
    for escluso in percorsi:
        with tempfile.TemporaryDirectory() as d:          # copia locale temporanea, fuori dal repo
            (Path(d) / "prometeus").mkdir()
            for p in percorsi:
                if p != escluso:
                    shutil.copy(p, Path(d) / "prometeus" / p.name)
            ril = fabbrica(d)
            ril.load()
            x = ww.carica_wav(escluso)
            if not ril.rileva_segmento(x):
                out.append(f"{escluso.name}: non scatta sulla parola")
            if ril.rileva_segmento(x[::-1].copy()):
                out.append(f"{escluso.name}: scatta sulla parola rovesciata (stesso timbro, suoni in ordine inverso)")
    return out


@campioni_locali
def test_campioni_locali_scatta_sulla_parola_e_non_sul_rovescio():
    assert _violazioni_esclusione_a_turno(lambda d: ww.WakeWordDetector(d)) == []


@campioni_locali
def test_mutazione_rilevatore_fft_256ms_fallisce_sui_campioni():
    # AC4: il rilevatore di TSK-1207 sulla stessa verifica deve dare violazioni.
    violazioni = _violazioni_esclusione_a_turno(lambda d: mp.RilevatoreFFT256(d))
    assert violazioni, "il rilevatore FFT dei primi 256 ms passa la verifica: la verifica non vede il difetto"


# ---------------------------------------------------------------------------
# 3. audio reale etichettato da una persona (AC2)
# ---------------------------------------------------------------------------

etichettate = pytest.mark.skipif(
    not ETICHETTATE or not Path(ETICHETTATE, "etichette.csv").is_file() or not _dipendenze_vocali(),
    reason="[audio-etichettato-assente] SOLI_PAROLA_ETICHETTATE non impostata (misura_parola.py registra): AC2 NON verificato",
)


def _discrimina(ril, soglia) -> bool:
    r = mp.esegui_misura(Path(ETICHETTATE), ril, soglia)["alla_soglia"]
    tasso_vp = r["veri_positivi"] / max(1, r["pronunce"])
    tasso_fp = r["falsi_positivi"] / max(1, r["segmenti_senza_parola"])
    return r["pronunce"] > 0 and r["segmenti_senza_parola"] > 0 and tasso_vp > tasso_fp


@etichettate
def test_audio_etichettato_il_rilevatore_discrimina():
    ril = ww.WakeWordDetector(str(CAMPIONI))
    ril.load()
    assert _discrimina(ril, ril.soglia_dtw)


@etichettate
def test_mutazione_audio_etichettato_fft_256ms_non_discrimina():
    ril = mp.RilevatoreFFT256(str(CAMPIONI))
    ril.load()
    assert not _discrimina(ril, 1.0 - ril.soglia)
