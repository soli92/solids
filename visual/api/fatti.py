"""`GET /api/fatti`: i fatti del Resoconto, verbatim dai collettori.

Sottile involucro: legge i pannelli come `/api/state` e delega a `visual.fatti`;
la risposta porta anche il `piano` del compositore deterministico.
"""
from __future__ import annotations

from visual.composizione import componi_dai_fatti
from visual.fatti import fatti_dei_pannelli
from visual.stato_dati import spente_da_config


def _fatti(h) -> None:
    pannelli = h.plancia.observe()["panels"]
    try:
        attive = h.plancia.capability_attive()
    except OSError:
        attive = None
    spente = spente_da_config(pannelli, attive) if attive is not None else {}
    payload = fatti_dei_pannelli(pannelli, spente)
    payload["piano"] = componi_dai_fatti(payload, pannelli)
    h._json(payload)


ROTTE_GET = {"/api/fatti": _fatti}
