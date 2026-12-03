"""Chiusura senza parola chiave: rilevata e dichiarata, mai eseguita.

Le frasi vengono dalla demo del 24/11 (segmenti citati nei commenti), ripulite.
"""
from voice.review.comandi import Sessione, SUGGERIMENTO, rileva_chiusura_senza_keyword, riscontro_chiusura


def test_chiusure_senza_keyword_rilevate():
    assert rileva_chiusura_senza_keyword("Ok, guarda, chiudi la review")            # S020
    assert rileva_chiusura_senza_keyword("Chiudi la review.")                       # S023
    assert rileva_chiusura_senza_keyword("Chiudi la modalità review!")              # S027
    assert rileva_chiusura_senza_keyword("chiudi la modalità review")               # S031


def test_parlato_normale_non_rilevato():
    assert not rileva_chiusura_senza_keyword("il caricamento è lento")              # S004
    assert not rileva_chiusura_senza_keyword(
        "non te prendi il comando vocale per la navigazione va bene faremo la navigazione a manella")  # S006
    assert not rileva_chiusura_senza_keyword(
        "No no ci mette quattro secondi è normale. Forse è lenta l'interfaccia.")   # S018
    assert not rileva_chiusura_senza_keyword("questa è la review a parole")         # controllo S020


def test_limiti_dichiarati():
    # S045: si parla DELLA chiusura. Falso positivo ammesso.
    assert rileva_chiusura_senza_keyword("inizio il review e chiuso la review, questo è da tracciare, Prometheus, chiudi il review.")
    # S025/S026: la trascrizione storpia il verbo. Non rilevati, dichiarato.
    assert not rileva_chiusura_senza_keyword("Spenni i review.")
    assert not rileva_chiusura_senza_keyword("Spinni il video")


def test_esito_e_sessione_ancora_aperta():
    s = Sessione(aperta=True)
    assert riscontro_chiusura("Chiudi la review.", s) == {"suggerimento": "per chiudere di' «prometeus, chiudi la review»"}
    assert riscontro_chiusura("Chiudi la review.", s)["suggerimento"] == SUGGERIMENTO
    assert s.aperta is True   # sessione ancora aperta


def test_parlato_normale_nessun_riscontro():
    s = Sessione(aperta=True)
    assert riscontro_chiusura("il caricamento è lento", s) is None
    assert s.aperta is True
