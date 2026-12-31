"""voice/tools/measure_word.py — measure the keyword detector on real audio (TSK-1233 AC2).

Three subcommands, all local; the audio lives OUTSIDE the repo and is deleted at the end of the measurement:

    PY=~/.local/share/soli-voice/venv/bin/python
    $PY voice/tools/measure_word.py record  [--dir D] [--utterances 20] [--phrases 10] [--minutes 3] [--annotator NAME]
    $PY voice/tools/measure_word.py measure [--dir D] [--threshold X] [--detector dtw|fft-256ms] [--samples DIR]
    $PY voice/tools/measure_word.py delete  [--dir D]

`record` guides the person through three phases and writes, next to the WAV files, `etichette.csv` with their answers:
  1. isolated: N times «prometeus» alone (3 s clips);
  2. phrase:   N phrases read on screen with «prometeus» at different points (7 s clips);
  3. speech:   at least M minutes of speech without the word, in 30 s pieces, reading the proposed texts
     (they contain close words: «prometeo», «promemoria», «premessa») or speaking freely.
  After each clip the person says whether the clip is good: the label is theirs, not the detector's.

`etichette.csv`, one row per file:
    file,fase,etichetta,durata_s,annotatore,data
    isolata_01.wav,isolata,prometeus,3.0,maintainer,2026-11-26
    frase_03.wav,frase,prometeus,7.0,maintainer,2026-11-26
    parlato_02.wav,parlato,senza_parola,30.0,maintainer,2026-11-26
  label: `prometeus` (the word is there, once), `senza_parola` (it is not), `scarto` (clip not to
  be used: noise, word badly said, word said inside a piece of speech). The file can be
  corrected by hand before the measurement. The column names and labels are data and stay as they are.

`measure` runs every clip through the same path as the review gate: silero VAD with 700 ms of
closing silence (`voice/review/sessione.py` SILENZIO_MS) and threshold 0.35 like `ascolto_spike`; each
segment goes to `detect_segment`. It reports:
  - true positives: `prometeus` clips in which at least one segment fires, out of N clips;
  - false positives: segments of the `senza_parola` clips that fire, in total and per minute;
  - the curve: for each candidate threshold (the observed distances) TP and FP; and the highest
    threshold with zero false positives, as a proposal. A person picks the threshold: the tool does not decide.
`--detector fft-256ms` measures the TSK-1207 detector (FFT of the first 256 ms, cosine 0.60): it is the
mutation of AC4.

The JSON report is written in D (outside the repo). No audio ever goes into the repo: a `--dir` inside
the repo is refused.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import wave
from datetime import date
from pathlib import Path
from typing import Callable, Dict, List, Optional

import numpy as np

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from voice.vad.wake_word import SR, WakeWordDetector, load_wav  # noqa: E402

DIR_DEFAULT = Path.home() / ".local/share/soli-voice/misure-parola" / date.today().isoformat()
SILENCE_MS = 700          # same as voice/review/sessione.py
VAD_THRESHOLD = 0.35          # same as voice/review/ascolto_spike.py
FIELDS = ["file", "fase", "etichetta", "durata_s", "annotatore", "data"]

PHRASES = [
    "prometeus, apri il kanban",
    "allora prometeus segna questo rilievo",
    "va bene, prometeus, passa al pannello successivo",
    "prometeus conferma il rilievo numero tre",
    "scusa, prometeus, torna indietro di una pagina",
    "il titolo e' troppo piccolo, prometeus annota",
    "prometeus metti in pausa l'ascolto",
    "adesso guardiamo il grafo, prometeus apri la wiki",
    "prometeus scarta l'ultimo rilievo",
    "questo colore non si legge, prometeus segna classe B",
]
TEXTS_WITHOUT_WORD = [
    "Il riquadro in alto a sinistra va rivisto: il testo e' troppo piccolo e la colonna dei promemoria non "
    "si legge bene. Poi passiamo al pannello delle metriche, dove i numeri sono allineati male.",
    "Nella mitologia Prometeo ruba il fuoco agli dei. Facciamo una premessa: la plancia mostra lo stato della "
    "factory, e ogni pannello dichiara da dove vengono i dati e quanto sono vecchi.",
    "Metti il menu a destra, promuovi la sezione dei rilievi in alto e togli il bordo grigio. Il premio per "
    "la pagina piu' leggibile lo diamo dopo la prova con il committente.",
    "Parla pure a braccio di quello che vedi sullo schermo, del tempo, del pranzo, di qualunque cosa: "
    "l'importante e' non dire la parola chiave.",
]


# ---------------------------------------------------------------------------
# TSK-1207 detector, reproduced for the AC4 mutation
# ---------------------------------------------------------------------------

class FFT256Detector:
    """The TSK-1207 detector: cosine between the FFT spectrum of 80 ms windows and that of the first
    4096 samples (256 ms) of each sample, threshold 0.60, windows under RMS 0.003 ignored."""

    def __init__(self, samples_dir: str, keyword: str = "prometeus", threshold: float = 0.60):
        self.directory, self.threshold = Path(samples_dir) / keyword, threshold
        self.fingerprints: List[np.ndarray] = []

    @staticmethod
    def _fft(x: np.ndarray, n: int = 4096) -> np.ndarray:
        f = np.zeros(n, np.float32)
        f[:min(len(x), n)] = x[:n]
        m = np.abs(np.fft.rfft(f))
        return m / (np.linalg.norm(m) or 1.0)

    def load(self) -> None:
        self.fingerprints = [self._fft(load_wav(p)) for p in sorted(self.directory.glob("*.wav"))]

    def similarity(self, audio: np.ndarray) -> float:
        best = 0.0
        for i in range(0, len(audio), 1280):
            piece = audio[i:i + 1280]
            if len(piece) == 0 or float(np.sqrt(np.mean(piece ** 2))) < 0.003:
                continue
            e = self._fft(piece)
            best = max(best, max(float(e @ r) for r in self.fingerprints))
        return best

    def segment_distance(self, audio: np.ndarray) -> float:
        return 1.0 - self.similarity(audio)          # same direction as the DTW: lower = more similar

    def detect_segment(self, audio: np.ndarray, sample_rate: int = SR) -> bool:
        return self.similarity(audio) >= self.threshold


# ---------------------------------------------------------------------------
# Labels and measurement (pure functions, tested without real audio)
# ---------------------------------------------------------------------------

def read_labels(directory: Path) -> List[Dict[str, str]]:
    with open(directory / "etichette.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r.get("etichetta") not in {"prometeus", "senza_parola", "scarto"}:
            raise ValueError(f"invalid label in {r.get('file')}: {r.get('etichetta')!r}")
    return rows


def segments(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]]) -> List[np.ndarray]:
    """Segments as the session closes them: from the end of the previous one to the end of the speech."""
    out, start = [], 0
    for t in vad(audio):
        end = int(t["end"])
        out.append(audio[start:end])
        start = end
    return out


def measure(clip: List[dict], threshold: float) -> dict:
    """clip: [{file, etichetta, durata_s, distanze: [float per segmento]}] -> numeri di AC2."""
    pos = [c for c in clip if c["etichetta"] == "prometeus"]
    neg = [c for c in clip if c["etichetta"] == "senza_parola"]
    d_pos = [min(c["distanze"], default=float("inf")) for c in pos]
    d_neg = [d for c in neg for d in c["distanze"]]
    negative_minutes = sum(float(c["durata_s"]) for c in neg) / 60

    def point(s: float) -> dict:
        vp, fp = sum(d <= s for d in d_pos), sum(d <= s for d in d_neg)
        return {"soglia": round(s, 4), "veri_positivi": vp, "pronunce": len(pos), "falsi_positivi": fp,
                "segmenti_senza_parola": len(d_neg), "falsi_positivi_al_minuto": round(fp / negative_minutes, 3) if negative_minutes else None}

    candidates = sorted({round(d, 4) for d in d_pos + d_neg if np.isfinite(d)})
    curve = [point(s) for s in candidates]
    without_fp = [p for p in curve if p["falsi_positivi"] == 0]
    return {
        "alla_soglia": point(threshold),
        "minuti_senza_parola": round(negative_minutes, 2),
        "curva": curve,
        "proposta_zero_fp": without_fp[-1] if without_fp else None,
        "distanze_positivi": sorted(round(d, 4) for d in d_pos),
        "distanze_negativi_min5": sorted(round(d, 4) for d in d_neg)[:5],
    }


def _outside_repo(directory: Path) -> Path:
    c = directory.expanduser().resolve()
    if c == _ROOT or _ROOT in c.parents:
        raise SystemExit(f"rifiutato: {c} e' dentro il repo; l'audio non entra mai nel repo")
    return c


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def _save(audio: np.ndarray, path: Path) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


def _ask(prompt: str, allowed: str) -> str:
    while True:
        r = input(f"{domanda} [{'/'.join(ammesse)}] ").strip().lower()
        if r in allowed:
            return r


def record(a) -> None:
    import sounddevice as sd  # noqa: PLC0415
    directory = _outside_repo(Path(a.dir))
    directory.mkdir(parents=True, exist_ok=True)
    rows: List[dict] = []
    today = date.today().isoformat()

    def clip(name: str, phase: str, duration: float, invitation: str, prompt: str, label_if_yes: str) -> None:
        while True:
            input(f"\n{invitation}\n  premi INVIO e parla...")
            audio = sd.rec(int(duration * SR), samplerate=SR, channels=1, dtype="float32")
            sd.wait()
            r = _ask(f"  {domanda} (s = si', n = no/scarta, r = ripeti)", "snr")
            if r == "r":
                continue
            _save(audio.ravel(), directory / name)
            rows.append({"file": name, "fase": phase, "etichetta": label_if_yes if r == "s" else "scarto",
                          "durata_s": duration, "annotatore": a.annotator, "data": today})
            return

    print(f"Registrazione in {directory} (fuori dal repo). Fase 1: «prometeus» da solo, {a.pronunce} volte.")
    for i in range(1, a.utterances + 1):
        clip(f"isolata_{i:02d}.wav", "isolata", 3.0, f"[{i}/{a.pronunce}] di' «prometeus», una volta",
             "hai detto «prometeus» una volta, in modo chiaro?", "prometeus")
    print(f"\nFase 2: {a.frasi} frasi con la parola dentro, lette a voce normale.")
    for i in range(1, a.phrases + 1):
        phrase = PHRASES[(i - 1) % len(PHRASES)]
        clip(f"frase_{i:02d}.wav", "frase", 7.0, f"[{i}/{a.frasi}] leggi: «{phrase}»",
             "hai letto la frase con «prometeus» una volta?", "prometeus")
    n = int(np.ceil(a.minutes * 2))
    print(f"\nFase 3: {n} pezzi da 30 s di parlato SENZA la parola (almeno {a.minuti} minuti).")
    for i in range(1, n + 1):
        text = TEXTS_WITHOUT_WORD[(i - 1) % len(TEXTS_WITHOUT_WORD)]
        clip(f"parlato_{i:02d}.wav", "parlato", 30.0, f"[{i}/{n}] parla per 30 s, per esempio leggendo:\n  {text}",
             "il pezzo e' parlato continuo SENZA mai dire «prometeus»?", "senza_parola")
    with open(directory / "etichette.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"\nEtichette in {directory / 'etichette.csv'}. Ora: misura --dir {directory}")


def _vad_gate(audio: np.ndarray) -> List[dict]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps  # noqa: PLC0415
    return get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=SILENCE_MS, threshold=VAD_THRESHOLD))


def run_measurement(directory: Path, detector, threshold: float, vad=_vad_gate) -> dict:
    clip = []
    for r in read_labels(directory):
        if r["etichetta"] == "scarto":
            continue
        audio = load_wav(directory / r["file"])
        segs = segments(audio, vad) or [audio]
        clip.append({**r, "distanze": [float(detector.segment_distance(s)) for s in segs]})
    return measure(clip, threshold)


def measure_command(a) -> None:
    directory = _outside_repo(Path(a.dir))
    if a.detector == "fft-256ms":
        det = FFT256Detector(a.samples)
        threshold = 1.0 - 0.60
    else:
        det = WakeWordDetector(a.samples, soglia_dtw=a.threshold)
        threshold = det.soglia_dtw
    det.load()
    report = {"rilevatore": a.detector, "campioni": str(Path(a.samples).resolve()), "soglia_usata": threshold,
             "data": date.today().isoformat(), **run_measurement(directory, det, threshold)}
    out_path = directory / f"report-{a.rilevatore}.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    s = report["alla_soglia"]
    print(f"{a.rilevatore} alla soglia {threshold}: VP {s['veri_positivi']}/{s['pronunce']}, "
          f"FP {s['falsi_positivi']} su {s['segmenti_senza_parola']} segmenti "
          f"({report['minuti_senza_parola']} min, {s['falsi_positivi_al_minuto']} al minuto)")
    print(f"proposta (soglia piu' alta con zero FP): {report['proposta_zero_fp']}")
    print(f"report: {out_path}")


def delete(a) -> None:
    directory = _outside_repo(Path(a.dir))
    if directory.exists():
        shutil.rmtree(directory)
    print(f"eliminata {directory}")


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Misura del rilevatore della parola chiave (TSK-1233 AC2).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--dir", default=str(DIR_DEFAULT))
    r.add_argument("--utterances", type=int, default=20)
    r.add_argument("--phrases", type=int, default=10)
    r.add_argument("--minutes", type=float, default=3.0)
    r.add_argument("--annotator", default="maintainer")
    m = sub.add_parser("measure")
    m.add_argument("--dir", default=str(DIR_DEFAULT))
    m.add_argument("--threshold", type=float, default=None, help="soglia DTW; default quella del rilevatore")
    m.add_argument("--detector", choices=["dtw", "fft-256ms"], default="dtw")
    m.add_argument("--samples", default=str(_ROOT / "voice/wake_word_samples"))
    e = sub.add_parser("delete")
    e.add_argument("--dir", default=str(DIR_DEFAULT))
    a = ap.parse_args(argv)
    {"record": record, "measure": measure_command, "delete": delete}[a.cmd](a)


if __name__ == "__main__":
    main()
