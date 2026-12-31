"""Keyword detector (TSK-1233): it recognises the word, not the timbre.

Three levels, from the most portable to the most real:

1. without audio and without openwakeword: subsequence DTW (where the word falls does not matter, the order
   of the sounds does, the speed may vary), trimming of the leading silence (AC3), check of the
   samples of `record_samples.py`, gate that judges the whole segment, AC2 numbers on given
   distances, refusal of an audio folder inside the repo;
2. local samples of the maintainer (`voice/wake_word_samples/prometeus/`, gitignored, never in the repo):
   a leave-one-out sample fires at the configured threshold, reversed it does not. Mutation (AC4): the
   TSK-1207 detector (FFT of the first 256 ms) fails the same check;
3. real audio labelled by a person (AC2), from `SOLI_PAROLA_ETICHETTATE=<folder>` written by
   `voice/tools/measure_word.py record`: the detector discriminates (true-positive rate on the
   utterances > false-positive rate on the segments without the word), the TSK-1207 one does not.

Levels 2 and 3 are skipped, with the reason, if the audio or the voice dependencies are missing
(openwakeword, faster_whisper): the skip is declared, never a pass.
"""
from __future__ import annotations

import os
import wave
from pathlib import Path

import numpy as np
import pytest

from voice.config import WakeWordConfig
from voice.review.word_gate import WordGate
from voice.tools import measure_word as mp
from voice.tools.record_samples import check_sample
from voice.vad import wake_word as ww

ROOT = Path(__file__).resolve().parents[2]
# In a worktree the (gitignored) samples are not there: SOLI_CAMPIONI_PAROLA points to the checkout folder.
SAMPLES_DIR = Path(os.environ.get("SOLI_CAMPIONI_PAROLA") or ROOT / "voice/wake_word_samples")
LABELLED = os.environ.get("SOLI_PAROLA_ETICHETTATE")


# ---------------------------------------------------------------------------
# 1. without audio
# ---------------------------------------------------------------------------

def _frame(rng, n):
    return rng.randn(n, 96).astype(np.float32)


def test_dtw_finds_the_word_wherever_it_falls():
    rng = np.random.RandomState(1)
    model = _frame(rng, 10)
    for lead_in in (0, 7, 30):
        seq = np.vstack([_frame(rng, lead_in), model, _frame(rng, 5)]) if lead_in else np.vstack([model, _frame(rng, 5)])
        assert ww.dtw_subsequence(model, seq) < 1e-6, lead_in


def test_dtw_hears_the_order_of_the_sounds():
    rng = np.random.RandomState(2)
    model = _frame(rng, 10)
    forward = ww.dtw_subsequence(model, np.vstack([_frame(rng, 6), model, _frame(rng, 6)]))
    reversed = ww.dtw_subsequence(model, np.vstack([_frame(rng, 6), model[::-1], _frame(rng, 6)]))
    # The mean spectrum of TSK-1207 would give the same value: it is the defect the DTW removes.
    assert reversed > forward + 0.3


def test_dtw_allows_a_slower_or_faster_pronunciation():
    rng = np.random.RandomState(3)
    model = _frame(rng, 12)
    slow = np.repeat(model, [2 if i % 2 else 1 for i in range(12)], axis=0)   # 1.5 times longer
    fast = model[::2]
    assert ww.dtw_subsequence(model, slow) < 1e-6
    assert ww.dtw_subsequence(model, np.vstack([_frame(rng, 4), fast, _frame(rng, 4)])) < 0.5


def test_dtw_on_empty_sequences_is_infinite():
    assert ww.dtw_subsequence(np.zeros((0, 96)), np.ones((4, 96))) == float("inf")


def _reference_dtw(model, sequence):
    """Same recursion written with per-scalar numpy indexing (slow version)."""
    C = 1.0 - ww._normalize(model) @ ww._normalize(sequence).T
    n, m = C.shape
    D, L = np.full((n, m), np.inf), np.zeros((n, m))
    D[0], L[0] = C[0], 1.0
    for i in range(1, n):
        for j in range(1, m):
            best, run_len = np.inf, 0.0
            for di, dj in ww.STEPS:
                a, b = i - di, j - dj
                if a >= 0 and b >= 0 and L[a, b] and D[a, b] / L[a, b] < (best / run_len if run_len else np.inf):
                    best, run_len = D[a, b], L[a, b]
            if run_len:
                D[i, j], L[i, j] = best + C[i, j], run_len + 1
    return float(np.where(L[-1] > 0, D[-1] / np.where(L[-1] > 0, L[-1], 1.0), np.inf).min())


def test_dtw_matches_the_per_scalar_version():
    rng = np.random.default_rng(7)
    for n, m in [(1, 1), (1, 9), (9, 1), (3, 2), (12, 38), (6, 20), (8, 8)]:
        model, seq = rng.normal(size=(n, 96)), rng.normal(size=(m, 96))
        expected, obtained = _reference_dtw(model, seq), ww.dtw_subsequence(model, seq)
        assert expected == obtained == float("inf") or abs(expected - obtained) < 1e-9, (n, m)


def _energy_vad(audio):
    """Fake VAD: stretches with energy above 0.01 per 10 ms window."""
    w = 160
    active = [float(np.sqrt(np.mean(audio[i:i + w] ** 2))) > 0.01 for i in range(0, len(audio), w)]
    if not any(active):
        return []
    idx = [i for i, a in enumerate(active) if a]
    return [{"start": idx[0] * w, "end": min(len(audio), (idx[-1] + 1) * w)}]


def _fake_extractor(pcm):
    """Fake but deterministic embedding: 96 FFT bands per 1280-sample window."""
    x = pcm.astype(np.float32) / 32768
    n = len(x) // 1280
    return np.stack([np.abs(np.fft.rfft(x[i * 1280:(i + 1) * 1280]))[:96] for i in range(n)]) if n else np.zeros((0, 96))


def _word(duration_s=0.6):
    t = np.arange(int(duration_s * ww.SR)) / ww.SR
    return (0.2 * np.sin(2 * np.pi * (300 + 400 * t) * t)).astype(np.float32)


def _write_wav(path: Path, audio: np.ndarray):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(ww.SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())


def test_ac3_the_model_does_not_depend_on_where_the_word_falls_in_the_file():
    det = ww.WakeWordDetector("x", vad=_energy_vad, extractor=_fake_extractor)
    early = np.concatenate([np.zeros(int(0.2 * ww.SR), np.float32), _word(), np.zeros(int(0.5 * ww.SR), np.float32)])
    late = np.concatenate([np.zeros(int(1.5 * ww.SR), np.float32), _word(), np.zeros(int(0.5 * ww.SR), np.float32)])
    a, b = det.model_from_audio(early), det.model_from_audio(late)
    assert a.shape == b.shape and np.allclose(a, b)


def test_sample_without_speech_is_an_error_not_a_silence_print(tmp_path):
    _write_wav(tmp_path / "prometeus/sample_01.wav", np.zeros(2 * ww.SR, np.float32))
    det = ww.WakeWordDetector(str(tmp_path), vad=_energy_vad, extractor=_fake_extractor)
    with pytest.raises(ValueError, match="no speech found"):
        det.load()


def test_detects_the_sample_word_and_not_silence(tmp_path):
    _write_wav(tmp_path / "prometeus/sample_01.wav", np.concatenate([np.zeros(ww.SR, np.float32), _word()]))
    det = ww.WakeWordDetector(str(tmp_path), vad=_energy_vad, extractor=_fake_extractor, soglia_dtw=0.05)
    det.load()
    assert det.detect_segment(np.concatenate([np.zeros(int(2.3 * ww.SR), np.float32), _word()]))
    assert not det.detect_segment(np.zeros(2 * ww.SR, np.float32) + 0.001)


def test_threshold_from_config_and_provisional_is_declared():
    assert WakeWordConfig.from_dict({}).soglia_dtw is None
    assert WakeWordConfig.from_dict({"soglia_dtw": 0.4}).soglia_dtw == 0.4
    assert ww.WakeWordDetector("x").soglia_dtw == ww.PROVISIONAL_DTW_THRESHOLD
    assert "NON misurata" in ww.THRESHOLD_PROVENANCE and "AC2" in ww.THRESHOLD_PROVENANCE


def test_record_samples_discards_unusable_samples():
    audio = np.zeros(3 * ww.SR, np.float32)
    assert check_sample(audio, vad=lambda a: []) == "nessun parlato trovato"
    assert "troncata" in check_sample(audio, vad=lambda a: [{"start": 16000, "end": len(a)}])
    assert "breve" in check_sample(audio, vad=lambda a: [{"start": 16000, "end": 17000}])
    assert check_sample(audio, vad=lambda a: [{"start": 16000, "end": 30000}]) is None


class _SegmentDetector:
    def __init__(self, outcome):
        self.outcome, self.segments, self.pieces = outcome, 0, 0

    def detect_segment(self, audio, sample_rate=16000):
        self.segments += 1
        return self.outcome

    def process_chunk(self, chunk, sample_rate=16000):
        self.pieces += 1
        return self.outcome


def test_the_gate_judges_the_whole_segment_if_the_detector_can():
    det = _SegmentDetector(False)
    spy = []
    gate = WordGate(lambda a: spy.append(1) or ["parte"], det, lambda: False)
    assert list(gate(np.ones(3 * ww.SR, np.float32) * 0.1)) == []
    assert det.segments == 1 and det.pieces == 0 and spy == []
    det.outcome = True
    assert list(gate(np.ones(ww.SR, np.float32) * 0.1)) == ["parte"]


def test_measure_counts_tp_and_fp_and_proposes_the_threshold_without_fp():
    clip = [
        {"file": "i1", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.9, 0.30]},
        {"file": "i2", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.42]},
        {"file": "i3", "etichetta": "prometeus", "durata_s": 3, "distanze": [0.70]},
        {"file": "p1", "etichetta": "senza_parola", "durata_s": 30, "distanze": [0.55, 0.80]},
        {"file": "p2", "etichetta": "senza_parola", "durata_s": 30, "distanze": [0.65]},
    ]
    r = mp.measure(clip, 0.45)
    assert r["alla_soglia"] == {"soglia": 0.45, "veri_positivi": 2, "pronunce": 3, "falsi_positivi": 0,
                                "segmenti_senza_parola": 3, "falsi_positivi_al_minuto": 0.0}
    assert r["minuti_senza_parola"] == 1.0
    assert r["proposta_zero_fp"]["soglia"] == 0.42
    assert mp.measure(clip, 0.7)["alla_soglia"]["falsi_positivi"] == 2


def test_unknown_label_is_an_error(tmp_path):
    (tmp_path / "etichette.csv").write_text("file,fase,etichetta,durata_s,annotatore,data\na.wav,isolata,forse,3,m,d\n")
    with pytest.raises(ValueError, match="invalid label"):
        mp.read_labels(tmp_path)


def test_audio_inside_the_repo_is_refused():
    with pytest.raises(SystemExit, match="dentro il repo"):
        mp._outside_repo(ROOT / "voice/wake_word_samples")
    assert mp._outside_repo(Path.home() / ".local/share/soli-voice/misure-parola/x")


# ---------------------------------------------------------------------------
# 2. local samples of the maintainer (never in the repo)
# ---------------------------------------------------------------------------

def _voice_dependencies():
    try:
        import faster_whisper.vad  # noqa: F401
        import openwakeword.utils  # noqa: F401
        return True
    except ImportError:
        return False


local_samples = pytest.mark.skipif(
    not (SAMPLES_DIR / "prometeus").is_dir() or not list((SAMPLES_DIR / "prometeus").glob("*.wav")) or not _voice_dependencies(),
    reason="[local-audio-missing] maintainer samples or openwakeword/faster_whisper missing: level 2 NOT verified",
)


def _leave_one_out_violations(factory):
    """For each sample: detector built on the OTHER samples; the sample must fire, reversed it must not."""
    import shutil
    import tempfile
    paths = sorted((SAMPLES_DIR / "prometeus").glob("*.wav"))
    out = []
    for excluded in paths:
        with tempfile.TemporaryDirectory() as d:          # temporary local copy, outside the repo
            (Path(d) / "prometeus").mkdir()
            for p in paths:
                if p != excluded:
                    shutil.copy(p, Path(d) / "prometeus" / p.name)
            det = factory(d)
            det.load()
            x = ww.load_wav(excluded)
            if not det.detect_segment(x):
                out.append(f"{excluded.name}: does not fire on the word")
            if det.detect_segment(x[::-1].copy()):
                out.append(f"{excluded.name}: fires on the reversed word (same timbre, sounds in reverse order)")
    return out


@local_samples
def test_local_samples_fire_on_the_word_and_not_reversed():
    assert _leave_one_out_violations(lambda d: ww.WakeWordDetector(d)) == []


@local_samples
def test_mutation_fft_256ms_detector_fails_on_the_samples():
    # AC4: the TSK-1207 detector on the same check must give violations.
    violations = _leave_one_out_violations(lambda d: mp.FFT256Detector(d))
    assert violations, "the FFT detector of the first 256 ms passes the check: the check does not see the defect"


# ---------------------------------------------------------------------------
# 3. real audio labelled by a person (AC2)
# ---------------------------------------------------------------------------

labelled = pytest.mark.skipif(
    not LABELLED or not Path(LABELLED, "etichette.csv").is_file() or not _voice_dependencies(),
    reason="[labelled-audio-missing] SOLI_PAROLA_ETICHETTATE not set (measure_word.py record): AC2 NOT verified",
)


def _discriminates(det, threshold) -> bool:
    r = mp.run_measurement(Path(LABELLED), det, threshold)["alla_soglia"]
    tp_rate = r["veri_positivi"] / max(1, r["pronunce"])
    fp_rate = r["falsi_positivi"] / max(1, r["segmenti_senza_parola"])
    return r["pronunce"] > 0 and r["segmenti_senza_parola"] > 0 and tp_rate > fp_rate


@labelled
def test_labelled_audio_the_detector_discriminates():
    det = ww.WakeWordDetector(str(SAMPLES_DIR))
    det.load()
    assert _discriminates(det, det.soglia_dtw)


@labelled
def test_mutation_labelled_audio_fft_256ms_does_not_discriminate():
    det = mp.FFT256Detector(str(SAMPLES_DIR))
    det.load()
    assert not _discriminates(det, 1.0 - det.threshold)
