"""Costi dell'estrattore per sessione: un file accanto alla trascrizione, mai dentro il repo.

Formato: JSON Lines, una riga `{token_in, token_out, costo, durata}` per blocco, in sola aggiunta
(nome `<trascrizione>.costi.jsonl`, senza ':' cosi' il percorso vale anche su Windows). `--costi <file>`
di `modello_estrattore` legge questo file e ne mostra la somma.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

_RADICE_REPO = Path(__file__).resolve().parents[2]


def percorso_costi(trascrizione: str | os.PathLike) -> Path:
    """File dei costi accanto alla trascrizione; rifiuta un percorso dentro il repo."""
    p = Path(trascrizione).resolve()
    costi = p.with_name(p.name + ".costi.jsonl")
    if _RADICE_REPO in costi.parents:
        raise ValueError(f"i costi della sessione non possono stare nel repo: {costi}")
    return costi


def accoda(percorso: Path, record: dict) -> None:
    """Aggiunge una riga in coda: il file non si riscrive mai."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with open(percorso, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def leggi(percorso: str | os.PathLike) -> list[dict]:
    """Record del file: JSON Lines, oppure un elenco JSON (formato precedente)."""
    testo = Path(percorso).read_text(encoding="utf-8")
    if testo.lstrip().startswith("["):
        return json.loads(testo)
    return [json.loads(r) for r in testo.splitlines() if r.strip()]
