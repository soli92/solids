"""Elenco dei moduli dei pannelli della vista.

`GET /api/vista/pannelli` risponde con i file `visual/static/vista/pannelli/*.js`, ricavati
da glob a ogni richiesta: un pannello nuovo e' un file nuovo, senza toccare la shell ne' un
indice. I file il cui nome comincia con `_` non sono pannelli (helper condivisi).
"""
from __future__ import annotations

from pathlib import Path

PANNELLI = Path(__file__).resolve().parent.parent / "static" / "vista" / "pannelli"


def _pannelli(h) -> None:
    moduli = sorted(
        f"/vista/pannelli/{p.name}" for p in PANNELLI.glob("*.js")
        if p.is_file() and not p.name.startswith("_")
    )
    h._json({"moduli": moduli})


ROTTE_GET = {"/api/vista/pannelli": _pannelli}
