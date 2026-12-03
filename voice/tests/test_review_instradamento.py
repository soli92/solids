"""Instradamento all'agente di navigazione (TSK-1232).

In sessione, una frase dopo la parola chiave che non e' un comando di sessione va all'agente anche fuori
dalla grammatica fissa; all'agente va solo il testo dopo la parola chiave. Senza parola chiave o fuori
sessione, niente. «chiudi …» chiude la sessione solo se riguarda la sessione (AC5).
"""
from __future__ import annotations

import json
import os

import pytest

from voice.review import sessione as S
from voice.review.logica import comando, dopo_parola_chiave
from voice.review.sessione import decidi

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "demo_2026_11_24_comandi.json")
KW = "Prometeus, "


@pytest.fixture(scope="module")
def corpus():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)["segmenti"]


def instradate(dec, segmenti, prefisso=KW, in_review=True):
    return sorted(s["id"] for s in segmenti if s["tipo"] == "richiesta"
                  and dec(prefisso + s["frase"], in_review)["effetto"] == "navigazione")


# --- AC1: dopo la keyword, in sessione, ogni richiesta va all'agente ---------------------------------

def test_le_15_richieste_con_la_keyword_vanno_all_agente(corpus):
    assert len(instradate(decidi, corpus)) == 15        # prima di TSK-1232: 5 (S003, S016, S034, S038, S039)


def test_senza_keyword_nessuna_richiesta_va_all_agente(corpus):
    assert instradate(decidi, corpus, prefisso="") == []


def test_fuori_grammatica_non_dice_piu_comando_non_riconosciuto():
    e = decidi("Prometeus, seleziona il resoconto per reparto", True)
    assert e["comando"] == "naviga" and e["effetto"] == "navigazione" and e["parla"] is None
    assert e["navigazione"] is None                     # la grammatica non la conosce: decide l'agente
    assert e["frase_comando"] == "seleziona il resoconto per reparto"


@pytest.mark.parametrize("testo", ["Prometeus", "Prometeus, perfetto", "Prometeus, ok", "Prometeus, ok, perfetto."])
def test_solo_riempitivi_dopo_la_keyword_non_va_all_agente(testo):
    e = decidi(testo, True)
    assert e["effetto"] == "comando non riconosciuto" and e["frase_comando"] is None


def test_comandi_di_sessione_invariati(corpus):
    assert decidi("Prometheus, inizia la review", False)["effetto"] == "sessione aperta"
    assert decidi("Prometheus, chiudi la review", True)["effetto"] == "sessione chiusa"
    assert decidi("Prometheus, review", True)["effetto"] == "sessione chiusa"          # interruttore
    assert decidi("Prometheus, review", False)["effetto"] == "sessione aperta"
    assert decidi("Prometeus, rilievo: la barra e' alta", True)["effetto"] == "rilievo marcato"
    for s in corpus:                                     # le chiusure della demo, con la keyword, restano chiusure
        if s["tipo"] == "chiusura" and not s["asr"]:
            assert decidi(KW + s["frase"], True)["effetto"] == "sessione chiusa", s["id"]


# --- AC2: fuori sessione niente all'agente -----------------------------------------------------------

def test_fuori_sessione_la_frase_resta_ignorata(corpus):
    assert instradate(decidi, corpus, in_review=False) == []
    e = decidi("Prometeus, seleziona il resoconto per reparto", False)
    assert e["effetto"] != "navigazione" and e["frase_comando"] is None


# --- AC4: riservatezza, all'agente solo il testo dopo la keyword --------------------------------------

def test_il_parlato_prima_della_keyword_non_va_all_agente():
    e = decidi("abbiamo discusso il budget del cliente, Prometheus, apri il grafo della wiki", True)
    assert e["effetto"] == "navigazione"
    assert e["frase_comando"] == "apri il grafo della wiki"
    assert "budget" not in e["frase_comando"]


def test_dopo_parola_chiave_legge_la_stessa_keyword_di_comando():
    assert dopo_parola_chiave("nessuna parola chiave qui") is None
    assert dopo_parola_chiave("Prometeos. Vai al grafo") == "Vai al grafo"
    assert dopo_parola_chiave("Prometeus, l'agente: vai") == "l'agente: vai"


# --- AC5: collisioni con i comandi di sessione -------------------------------------------------------

@pytest.mark.parametrize("testo", ["Prometeus, chiudi lo schermo intero",
                                   "Prometeus, chiudi il pannello delle preferenze",
                                   "Prometeus chiudi grazie a tutti"])        # caso limite dichiarato
def test_chiudi_qualcosa_che_non_e_la_sessione_va_all_agente(testo):
    assert comando(testo)[0] == "sconosciuto"
    assert decidi(testo, True)["effetto"] == "navigazione"


@pytest.mark.parametrize("testo", ["Prometeus, stop", "Prometeus, fine", "Prometeus, chiudi. Grazie a tutti",
                                   "Prometheus. Chiudi la review.", "Prometeus, chiudi la modalità review",
                                   "Prometeus, termina la sessione", "Prometeos, fine review."])
def test_chiudere_la_sessione_resta_chiudere(testo):
    assert comando(testo)[0] == "fine"


def test_nota_resta_un_rilievo():
    assert comando("Prometeus, nota a margine nel grafo")[0] == "rilievo"   # scelta: «nota» e' il rilievo


# --- AC6: mutazioni -----------------------------------------------------------------------------------

def _vecchio(testo, in_review):
    """Instradamento di prima: «sconosciuto» resta «comando non riconosciuto»."""
    e = decidi(testo, in_review)
    if e["effetto"] == "navigazione" and comando(testo)[0] == "sconosciuto":
        e.update(comando="sconosciuto", effetto="comando non riconosciuto", frase_comando=None)
    return e


def _senza_gating(testo, in_review):
    """Instrada anche senza keyword e fuori sessione."""
    e = decidi(testo, in_review)
    if e["comando"] is None or not in_review:
        e.update(comando="naviga", effetto="navigazione", frase_comando=testo)
    return e


def test_mutazione_vecchio_instradamento_fa_rosso_ac1(corpus):
    assert instradate(_vecchio, corpus) == ["S003", "S016", "S034", "S038", "S039"]
    with pytest.raises(AssertionError):
        assert len(instradate(_vecchio, corpus)) == 15


def test_mutazione_senza_gating_fa_rosso_q009(corpus):
    with pytest.raises(AssertionError):
        assert instradate(_senza_gating, corpus, prefisso="") == []
    with pytest.raises(AssertionError):
        assert instradate(_senza_gating, corpus, in_review=False) == []


def test_la_riga_del_jsonl_porta_frase_comando(tmp_path, monkeypatch):
    """Il motore scrive `frase_comando` nella riga: e' quello che il navigatore manda all'agente."""
    from voice.tests.test_review_sessione import APRI, esegui, parte
    righe, _, _ = esegui(tmp_path, [APRI, [parte("parlato riservato, Prometheus, seleziona il resoconto per reparto")]])
    assert righe[1]["effetto"] == "navigazione"
    assert righe[1]["frase_comando"] == "seleziona il resoconto per reparto"
    assert "frase_comando" in S.decidi("x", True)
