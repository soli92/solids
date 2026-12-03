"""Conservazione e cancellazione della trascrizione di una sessione di review.

La trascrizione sta solo sulla macchina dell'operatore. Si cancella quando i rilievi della
sessione sono confermati; una sessione mai confermata resta finche' l'operatore non la cancella
(`python3 -m voice.review.cancella <sessione>`) e `non_confermate` la segnala. Non esiste una
scadenza a tempo: la conservazione dipende dalla conferma, non dall'eta' del file.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

from voice.config import DEFAULT_REVIEW_TRANSCRIPT_DIR
from voice.review import estrattore

# file che accompagnano la trascrizione <sessione>.jsonl
SUFFISSI = ("", ".estrattore.json", ".stato.json", ".stop", ".log")


class PercorsoFuoriCartellaError(ValueError):
    """La sessione indicata non sta direttamente dentro transcript_dir."""


def _cartella(transcript_dir: str | os.PathLike) -> Path:
    return Path(os.path.expandvars(str(transcript_dir))).expanduser().resolve()


def trascrizione_di(sessione: str, transcript_dir: str | os.PathLike) -> Path:
    """Risolve la sessione (nome o percorso) in `<transcript_dir>/<nome>.jsonl`; rifiuta ogni altro posto."""
    cartella = _cartella(transcript_dir)
    s = Path(os.path.expandvars(sessione)).expanduser()
    p = s if len(s.parts) > 1 else cartella / s.name
    if p.suffix != ".jsonl":
        p = p.with_name(p.name + ".jsonl")
    p = Path(os.path.abspath(p))
    if p.parent.resolve() != cartella:
        raise PercorsoFuoriCartellaError(f"{sessione!r} non e' dentro {str(cartella)!r}")
    if p.is_symlink():
        raise PercorsoFuoriCartellaError(f"{str(p)!r} e' un link simbolico")
    return cartella / p.name


def file_della_sessione(trascrizione: Path) -> list[Path]:
    return [Path(str(trascrizione) + suf) for suf in SUFFISSI if os.path.lexists(str(trascrizione) + suf)]


def confermata(trascrizione: Path) -> bool:
    """True se nessun candidato resta da decidere e almeno uno e' confermato.

    Uno scartato da una persona e' una decisione chiusa e non trattiene la trascrizione; se tutti
    sono scartati nessun rilievo e' stato confermato e la sessione resta, segnalata da `non_confermate`."""
    stato_p = estrattore.percorso_stato(trascrizione)
    if not stato_p.exists():
        return False
    stati = [c["stato"] for c in estrattore.carica(stato_p)["candidati"]]
    return "confermato" in stati and all(s in ("confermato", "scartato") for s in stati)


def cancella(sessione: str, transcript_dir: str | os.PathLike) -> list[Path]:
    """Rimuove trascrizione, stato dei candidati e log della sessione. Ritorna i file rimossi."""
    t = trascrizione_di(sessione, transcript_dir)
    rimossi = file_della_sessione(t)
    for f in rimossi:
        f.unlink()
    return rimossi


def cancella_se_confermata(trascrizione: Path) -> bool:
    """Cancella la sessione solo se i rilievi sono confermati; altrimenti non tocca nulla."""
    if not confermata(trascrizione):
        return False
    cancella(trascrizione.name, trascrizione.parent)
    return True


def non_confermate(transcript_dir: str | os.PathLike) -> list[str]:
    """Sessioni ancora sul disco con rilievi non confermati: le segnala `/review-vocale stato`."""
    cartella = _cartella(transcript_dir)
    if not cartella.is_dir():
        return []
    return sorted(p.name for p in cartella.glob("*.jsonl") if not confermata(p))


def escludi_dai_backup(cartella: Path, run: Callable = subprocess.run) -> bool:
    """Esclude la cartella da Time Machine (`tmutil addexclusion`, per percorso). False se non riesce.

    Solo macOS. L'esclusione da iCloud non ha un comando verificabile: vedi `in_icloud`.
    """
    if sys.platform != "darwin":
        return False
    r = run(["tmutil", "addexclusion", str(cartella)], capture_output=True, text=True)
    return r.returncode == 0


def in_icloud(cartella: Path) -> bool:
    """Euristica, non una prova: True se il percorso sta nell'area sincronizzata di iCloud Drive."""
    return "Library/Mobile Documents" in cartella.resolve().as_posix()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m voice.review.cancella")
    ap.add_argument("sessione")
    ap.add_argument("--dir", default=DEFAULT_REVIEW_TRANSCRIPT_DIR)
    a = ap.parse_args(argv)
    try:
        rimossi = cancella(a.sessione, a.dir)
    except PercorsoFuoriCartellaError as e:
        print(f"rifiutato: {e}", file=sys.stderr)
        return 2
    for f in rimossi:
        print(f"rimosso {f}")
    if not rimossi:
        print("nessun file per questa sessione")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
