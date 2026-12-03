"""voice/tools/misura_parola.py — misura del rilevatore della parola chiave su audio reale (TSK-1233 AC2).

Tre sottocomandi, tutti in locale; l'audio sta FUORI dal repo e si cancella a fine misura:

    PY=~/.local/share/soli-voice/venv/bin/python
    $PY voice/tools/misura_parola.py registra [--dir D] [--pronunce 20] [--frasi 10] [--minuti 3] [--annotatore NOME]
    $PY voice/tools/misura_parola.py misura   [--dir D] [--soglia X] [--rilevatore dtw|fft-256ms] [--campioni DIR]
    $PY voice/tools/misura_parola.py elimina  [--dir D]

`registra` guida la persona in tre fasi e scrive, accanto ai WAV, `etichette.csv` con le sue risposte:
  1. isolata: N volte «prometeus» da solo (clip da 3 s);
  2. frase:   N frasi lette a schermo con «prometeus» in punti diversi (clip da 7 s);
  3. parlato: almeno M minuti di parlato senza la parola, a pezzi da 30 s, leggendo i testi proposti
     (contengono parole vicine: «prometeo», «promemoria», «premessa») o parlando a braccio.
  Dopo ogni clip la persona dice se la clip e' buona: l'etichetta e' sua, non del rilevatore.

`etichette.csv`, una riga per file:
    file,fase,etichetta,durata_s,annotatore,data
    isolata_01.wav,isolata,prometeus,3.0,maintainer,2026-11-26
    frase_03.wav,frase,prometeus,7.0,maintainer,2026-11-26
    parlato_02.wav,parlato,senza_parola,30.0,maintainer,2026-11-26
  etichetta: `prometeus` (la parola c'e', una volta), `senza_parola` (non c'e'), `scarto` (clip da
  non usare: rumore, parola detta male, parola detta dentro un pezzo di parlato). Il file si puo'
  correggere a mano prima della misura.

`misura` fa passare ogni clip dallo stesso percorso del gate della review: VAD silero con 700 ms di
silenzio di chiusura (`voice/review/sessione.py` SILENZIO_MS) e soglia 0,35 come `ascolto_spike`; ogni
segmento va a `rileva_segmento`. Riporta:
  - veri positivi: clip `prometeus` in cui almeno un segmento scatta, su N clip;
  - falsi positivi: segmenti delle clip `senza_parola` che scattano, sul totale e al minuto;
  - la curva: per ogni soglia candidata (le distanze osservate) VP e FP; e la soglia piu' alta
    con zero falsi positivi, come proposta. La soglia la sceglie una persona: lo strumento non decide.
`--rilevatore fft-256ms` misura il rilevatore di TSK-1207 (FFT dei primi 256 ms, coseno 0,60): e' la
mutazione di AC4.

Il report JSON si scrive in D (fuori dal repo). Nessun audio va mai nel repo: `--dir` dentro il
repo e' rifiutata.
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

_RADICE = Path(__file__).resolve().parents[2]
if str(_RADICE) not in sys.path:
    sys.path.insert(0, str(_RADICE))

from voice.vad.wake_word import SR, WakeWordDetector, carica_wav  # noqa: E402

DIR_DEFAULT = Path.home() / ".local/share/soli-voice/misure-parola" / date.today().isoformat()
SILENZIO_MS = 700          # come voice/review/sessione.py
SOGLIA_VAD = 0.35          # come voice/review/ascolto_spike.py
CAMPI = ["file", "fase", "etichetta", "durata_s", "annotatore", "data"]

FRASI = [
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
TESTI_SENZA_PAROLA = [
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
# Rilevatore di TSK-1207, riprodotto per la mutazione di AC4
# ---------------------------------------------------------------------------

class RilevatoreFFT256:
    """Il rilevatore di TSK-1207: coseno fra lo spettro FFT di finestre da 80 ms e quello dei primi
    4096 campioni (256 ms) di ogni campione, soglia 0,60, finestre sotto RMS 0,003 ignorate."""

    def __init__(self, samples_dir: str, keyword: str = "prometeus", soglia: float = 0.60):
        self.cartella, self.soglia = Path(samples_dir) / keyword, soglia
        self.impronte: List[np.ndarray] = []

    @staticmethod
    def _fft(x: np.ndarray, n: int = 4096) -> np.ndarray:
        f = np.zeros(n, np.float32)
        f[:min(len(x), n)] = x[:n]
        m = np.abs(np.fft.rfft(f))
        return m / (np.linalg.norm(m) or 1.0)

    def load(self) -> None:
        self.impronte = [self._fft(carica_wav(p)) for p in sorted(self.cartella.glob("*.wav"))]

    def somiglianza(self, audio: np.ndarray) -> float:
        migliore = 0.0
        for i in range(0, len(audio), 1280):
            pezzo = audio[i:i + 1280]
            if len(pezzo) == 0 or float(np.sqrt(np.mean(pezzo ** 2))) < 0.003:
                continue
            e = self._fft(pezzo)
            migliore = max(migliore, max(float(e @ r) for r in self.impronte))
        return migliore

    def distanza_segmento(self, audio: np.ndarray) -> float:
        return 1.0 - self.somiglianza(audio)          # stessa direzione del DTW: piu' basso = piu' simile

    def rileva_segmento(self, audio: np.ndarray, sample_rate: int = SR) -> bool:
        return self.somiglianza(audio) >= self.soglia


# ---------------------------------------------------------------------------
# Etichette e misura (funzioni pure, testate senza audio vero)
# ---------------------------------------------------------------------------

def leggi_etichette(cartella: Path) -> List[Dict[str, str]]:
    with open(cartella / "etichette.csv", newline="", encoding="utf-8") as f:
        righe = list(csv.DictReader(f))
    for r in righe:
        if r.get("etichetta") not in {"prometeus", "senza_parola", "scarto"}:
            raise ValueError(f"etichetta non valida in {r.get('file')}: {r.get('etichetta')!r}")
    return righe


def segmenti(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]]) -> List[np.ndarray]:
    """Segmenti come li chiude la sessione: dalla fine del precedente alla fine del parlato."""
    out, inizio = [], 0
    for t in vad(audio):
        fine = int(t["end"])
        out.append(audio[inizio:fine])
        inizio = fine
    return out


def misura(clip: List[dict], soglia: float) -> dict:
    """clip: [{file, etichetta, durata_s, distanze: [float per segmento]}] -> numeri di AC2."""
    pos = [c for c in clip if c["etichetta"] == "prometeus"]
    neg = [c for c in clip if c["etichetta"] == "senza_parola"]
    d_pos = [min(c["distanze"], default=float("inf")) for c in pos]
    d_neg = [d for c in neg for d in c["distanze"]]
    minuti_neg = sum(float(c["durata_s"]) for c in neg) / 60

    def punto(s: float) -> dict:
        vp, fp = sum(d <= s for d in d_pos), sum(d <= s for d in d_neg)
        return {"soglia": round(s, 4), "veri_positivi": vp, "pronunce": len(pos), "falsi_positivi": fp,
                "segmenti_senza_parola": len(d_neg), "falsi_positivi_al_minuto": round(fp / minuti_neg, 3) if minuti_neg else None}

    candidate = sorted({round(d, 4) for d in d_pos + d_neg if np.isfinite(d)})
    curva = [punto(s) for s in candidate]
    senza_fp = [p for p in curva if p["falsi_positivi"] == 0]
    return {
        "alla_soglia": punto(soglia),
        "minuti_senza_parola": round(minuti_neg, 2),
        "curva": curva,
        "proposta_zero_fp": senza_fp[-1] if senza_fp else None,
        "distanze_positivi": sorted(round(d, 4) for d in d_pos),
        "distanze_negativi_min5": sorted(round(d, 4) for d in d_neg)[:5],
    }


def _fuori_dal_repo(cartella: Path) -> Path:
    c = cartella.expanduser().resolve()
    if c == _RADICE or _RADICE in c.parents:
        raise SystemExit(f"rifiutato: {c} e' dentro il repo; l'audio non entra mai nel repo")
    return c


# ---------------------------------------------------------------------------
# Sottocomandi
# ---------------------------------------------------------------------------

def _salva(audio: np.ndarray, percorso: Path) -> None:
    with wave.open(str(percorso), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


def _chiedi(domanda: str, ammesse: str) -> str:
    while True:
        r = input(f"{domanda} [{'/'.join(ammesse)}] ").strip().lower()
        if r in ammesse:
            return r


def registra(a) -> None:
    import sounddevice as sd  # noqa: PLC0415
    cartella = _fuori_dal_repo(Path(a.dir))
    cartella.mkdir(parents=True, exist_ok=True)
    righe: List[dict] = []
    oggi = date.today().isoformat()

    def clip(nome: str, fase: str, durata: float, invito: str, domanda: str, se_si: str) -> None:
        while True:
            input(f"\n{invito}\n  premi INVIO e parla...")
            audio = sd.rec(int(durata * SR), samplerate=SR, channels=1, dtype="float32")
            sd.wait()
            r = _chiedi(f"  {domanda} (s = si', n = no/scarta, r = ripeti)", "snr")
            if r == "r":
                continue
            _salva(audio.ravel(), cartella / nome)
            righe.append({"file": nome, "fase": fase, "etichetta": se_si if r == "s" else "scarto",
                          "durata_s": durata, "annotatore": a.annotatore, "data": oggi})
            return

    print(f"Registrazione in {cartella} (fuori dal repo). Fase 1: «prometeus» da solo, {a.pronunce} volte.")
    for i in range(1, a.pronunce + 1):
        clip(f"isolata_{i:02d}.wav", "isolata", 3.0, f"[{i}/{a.pronunce}] di' «prometeus», una volta",
             "hai detto «prometeus» una volta, in modo chiaro?", "prometeus")
    print(f"\nFase 2: {a.frasi} frasi con la parola dentro, lette a voce normale.")
    for i in range(1, a.frasi + 1):
        frase = FRASI[(i - 1) % len(FRASI)]
        clip(f"frase_{i:02d}.wav", "frase", 7.0, f"[{i}/{a.frasi}] leggi: «{frase}»",
             "hai letto la frase con «prometeus» una volta?", "prometeus")
    n = int(np.ceil(a.minuti * 2))
    print(f"\nFase 3: {n} pezzi da 30 s di parlato SENZA la parola (almeno {a.minuti} minuti).")
    for i in range(1, n + 1):
        testo = TESTI_SENZA_PAROLA[(i - 1) % len(TESTI_SENZA_PAROLA)]
        clip(f"parlato_{i:02d}.wav", "parlato", 30.0, f"[{i}/{n}] parla per 30 s, per esempio leggendo:\n  {testo}",
             "il pezzo e' parlato continuo SENZA mai dire «prometeus»?", "senza_parola")
    with open(cartella / "etichette.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPI)
        w.writeheader()
        w.writerows(righe)
    print(f"\nEtichette in {cartella / 'etichette.csv'}. Ora: misura --dir {cartella}")


def _vad_gate(audio: np.ndarray) -> List[dict]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps  # noqa: PLC0415
    return get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=SILENZIO_MS, threshold=SOGLIA_VAD))


def esegui_misura(cartella: Path, rilevatore, soglia: float, vad=_vad_gate) -> dict:
    clip = []
    for r in leggi_etichette(cartella):
        if r["etichetta"] == "scarto":
            continue
        audio = carica_wav(cartella / r["file"])
        segs = segmenti(audio, vad) or [audio]
        clip.append({**r, "distanze": [float(rilevatore.distanza_segmento(s)) for s in segs]})
    return misura(clip, soglia)


def comando_misura(a) -> None:
    cartella = _fuori_dal_repo(Path(a.dir))
    if a.rilevatore == "fft-256ms":
        ril = RilevatoreFFT256(a.campioni)
        soglia = 1.0 - 0.60
    else:
        ril = WakeWordDetector(a.campioni, soglia_dtw=a.soglia)
        soglia = ril.soglia_dtw
    ril.load()
    esito = {"rilevatore": a.rilevatore, "campioni": str(Path(a.campioni).resolve()), "soglia_usata": soglia,
             "data": date.today().isoformat(), **esegui_misura(cartella, ril, soglia)}
    uscita = cartella / f"report-{a.rilevatore}.json"
    uscita.write_text(json.dumps(esito, indent=2, ensure_ascii=False), encoding="utf-8")
    s = esito["alla_soglia"]
    print(f"{a.rilevatore} alla soglia {soglia}: VP {s['veri_positivi']}/{s['pronunce']}, "
          f"FP {s['falsi_positivi']} su {s['segmenti_senza_parola']} segmenti "
          f"({esito['minuti_senza_parola']} min, {s['falsi_positivi_al_minuto']} al minuto)")
    print(f"proposta (soglia piu' alta con zero FP): {esito['proposta_zero_fp']}")
    print(f"report: {uscita}")


def elimina(a) -> None:
    cartella = _fuori_dal_repo(Path(a.dir))
    if cartella.exists():
        shutil.rmtree(cartella)
    print(f"eliminata {cartella}")


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Misura del rilevatore della parola chiave (TSK-1233 AC2).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("registra")
    r.add_argument("--dir", default=str(DIR_DEFAULT))
    r.add_argument("--pronunce", type=int, default=20)
    r.add_argument("--frasi", type=int, default=10)
    r.add_argument("--minuti", type=float, default=3.0)
    r.add_argument("--annotatore", default="maintainer")
    m = sub.add_parser("misura")
    m.add_argument("--dir", default=str(DIR_DEFAULT))
    m.add_argument("--soglia", type=float, default=None, help="soglia DTW; default quella del rilevatore")
    m.add_argument("--rilevatore", choices=["dtw", "fft-256ms"], default="dtw")
    m.add_argument("--campioni", default=str(_RADICE / "voice/wake_word_samples"))
    e = sub.add_parser("elimina")
    e.add_argument("--dir", default=str(DIR_DEFAULT))
    a = ap.parse_args(argv)
    {"registra": registra, "misura": comando_misura, "elimina": elimina}[a.cmd](a)


if __name__ == "__main__":
    main()
