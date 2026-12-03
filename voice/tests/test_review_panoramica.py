"""TSK-1256 AC3: il settore di apertura si chiama Panoramica; «plancia», «home» e «inizio» restano sinonimi vocali.

Dizionario della plancia (`wiki/concepts/dizionario-plancia.md`): la plancia e' l'intera console, ma chi parla
dice ancora «vai alla plancia» per tornare all'apertura, e la frase deve continuare a funzionare.
"""
from __future__ import annotations

import pytest

from voice.review.logica import navigazione
from voice.review.sessione import decidi


@pytest.mark.parametrize("frase", ["vai alla panoramica", "apri la panoramica", "vai alla plancia",
                                   "vai alla home", "portami all'inizio"])
def test_grammatica_porta_alla_panoramica(frase):
    assert navigazione(frase) == {"vai": "panoramica"}


def test_torna_resta_indietro():
    # «torna» e' «indietro» (comportamento dichiarato nello spike): la rinomina non lo cambia
    assert navigazione("torna alla panoramica") == {"indietro": True}


@pytest.mark.parametrize("frase", ["Prometeus, vai alla panoramica", "Prometeus, vai alla plancia",
                                   "Prometeus, vai alla home"])
def test_in_sessione_la_frase_e_un_comando_di_navigazione_verso_la_panoramica(frase):
    e = decidi(frase, True)
    assert e["comando"] == "naviga" and e["navigazione"] == {"vai": "panoramica"}, e
