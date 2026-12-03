"""Riscontro alla persona per la chiusura detta senza parola chiave.

La regola della review non cambia: i comandi valgono solo dopo la parola chiave, che apre
e chiude la sessione. Qui si riconosce soltanto la frase «chiudi la review» detta senza
parola chiave, per dire alla persona come chiudere. Il riconoscimento non esegue nulla.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from voice.review.logica import _normalizza

SUGGERIMENTO = "per chiudere di' «prometeus, chiudi la review»"

# Un verbo di chiusura seguito, entro tre parole, da «review» nella stessa frase.
# Falso positivo noto: si parla DELLA chiusura («inizio il review e chiuso la review...»).
# Non rilevati: le chiusure che la trascrizione storpia («Spenni i review», «Spinni il video»).
_CHIUSURA = re.compile(r"\bchiud\w*\b(?:\s+\w+){0,3}?\s+review\b")


@dataclass
class Sessione:
    aperta: bool = False


def rileva_chiusura_senza_keyword(testo: str) -> bool:
    for frase in re.split(r"[.!?;,]+", testo):
        if _CHIUSURA.search(_normalizza(frase)):
            return True
    return False


def riscontro_chiusura(testo: str, sessione: Sessione) -> dict | None:
    """Suggerimento per la persona, oppure None. Non modifica mai la sessione."""
    if rileva_chiusura_senza_keyword(testo):
        return {"suggerimento": SUGGERIMENTO}
    return None
