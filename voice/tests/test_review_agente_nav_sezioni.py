"""Frasi che chiedono una sezione con un verbo d'azione («attiva un flusso ... sul grafo»).

Sulla plancia vera la sezione c'e' (link «Flusso degli agenti» del menu Settori) ma non esiste un controllo
«attiva flusso»: un modello letterale, vedendo un verbo d'azione e nessun controllo con quel nome, risponde
«nessuna azione». Il modello qui e' finto e letterale: sceglie una sezione solo se l'istruzione di sistema
gli dice che il nome di una sezione e' una destinazione valida anche con un verbo come attiva o mostra, e
che una parola in comune con un'altra sezione («grafo») non basta a sceglierla.
"""
from __future__ import annotations

import json
import subprocess

import pytest

from voice.review import agente_nav
from voice.review.agente_nav import modello_claude, scegli_con_claude
from voice.review.scegli_azione import Scelta

FRASE = "attiva un flusso di un agente per verificare la visualizzazione sul grafo"

# Elenco della pagina di apertura: le sezioni stanno nel menu Settori (chiuso), il resto sono controlli.
ELENCO = {
    "compartimento": "panoramica", "vista": {"larghezza": 1280, "altezza": 800},
    "azioni": [
        {"id": "az-1", "ruolo": "button", "nome": "Settori"},
        {"id": "az-2", "ruolo": "link", "nome": "Panoramica", "dove": "nel menu Settori"},
        {"id": "az-3", "ruolo": "link", "nome": "Grafo della wiki", "dove": "nel menu Settori"},
        {"id": "az-4", "ruolo": "link", "nome": "Flusso degli agenti", "dove": "nel menu Settori"},
        {"id": "az-5", "ruolo": "link", "nome": "Stato dei dati", "dove": "nel menu Settori"},
        {"id": "az-6", "ruolo": "button", "nome": "Impostazioni"},
    ],
}


def _claude_letterale(chiamate):
    """chiama_claude finto: risponde come un modello letterale che segue solo cio' che l'istruzione dice."""
    def chiama(exe, utente, sistema, modello=None, timeout=60.0, cartella=None):
        chiamate.append(sistema)
        p = json.loads(utente)
        s = sistema.lower()
        ammette_sezioni = "sezione" in s and "attiva" in s
        scelto = None
        if ammette_sezioni:   # la sezione e' la destinazione: il nome che la frase nomina per intero («flusso»)
            for a in p["azioni"]:
                if a["ruolo"] == "link" and "flusso" in p["frase"] and "flusso" in a["nome"].lower():
                    scelto = a["id"]
        risposta = json.dumps({"result": json.dumps({"id": scelto}), "total_cost_usd": 0.0})
        return subprocess.CompletedProcess([exe], 0, risposta, "")
    return chiama


def _modello(monkeypatch, chiamate):
    monkeypatch.setattr(agente_nav, "chiama_claude", _claude_letterale(chiamate))
    monkeypatch.setattr(agente_nav, "perche_non_disponibile", lambda *a, **k: None)
    return modello_claude("claude", env={agente_nav.VARIABILE_ATTIVAZIONE: "1"})


@pytest.mark.xfail(strict=True, reason="prompt di TSK-1323 ripristinato il 2026-12-02: col modello reale portava tema e colore su Impostazioni (navigazione-2026-11-26.md §«Dopo TSK-1323»); S005 resta aperta")
def test_attiva_un_flusso_sceglie_la_sezione(monkeypatch):
    assert scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, [])) == Scelta("az-4")


def test_la_frase_senza_sezione_corrispondente_resta_senza_azione(monkeypatch):
    # «tema scuro»: nessuna sezione ne' controllo si chiama cosi'; il modello letterale non sceglie nulla
    assert scegli_con_claude("fai lo switch a tema scuro", ELENCO, _modello(monkeypatch, [])).id is None


def test_il_secondo_passo_non_cambia(monkeypatch):
    chiamate = []
    scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, chiamate), gia_eseguita="Panoramica")
    assert chiamate == [agente_nav.ISTRUZIONE_SECONDO_PASSO.strip()]
