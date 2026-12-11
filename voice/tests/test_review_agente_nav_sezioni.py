"""Frasi che chiedono una sezione con un verbo d'azione («attiva un flusso ... sul grafo»).

Sulla plancia vera la sezione c'e' (link «Flusso degli agenti» del menu Settori) ma non esiste un controllo
«attiva flusso»: un modello letterale, vedendo un verbo d'azione e nessun controllo con quel nome, risponde
«nessuna azione». Il modello qui e' finto e letterale: con il prompt del primo passo (quello di TSK-1235) non
sceglie nulla, come il modello reale in 4 prove su 5.

TSK-1323: la correzione non tocca il prompt (la frase sulle sezioni spostava tema e colore su Impostazioni col
modello reale). Quando il modello non sceglie nulla, il codice apre la sezione del menu Settori che la testa
del complemento oggetto nomina (`scegli_azione._sezione_nominata`): «flusso», non «grafo».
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


def test_attiva_un_flusso_sceglie_la_sezione(monkeypatch):
    assert scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, [])) == Scelta("az-4")


def test_il_prompt_del_primo_passo_non_cambia(monkeypatch):
    # la correzione sta nel codice: il modello letterale non ammette sezioni e il prompt resta quello di TSK-1235
    chiamate = []
    scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, chiamate))
    assert chiamate == [agente_nav.ISTRUZIONE.strip()]
    assert not ("sezione" in chiamate[0].lower() and "attiva" in chiamate[0].lower())


@pytest.mark.parametrize("frase", [
    "Ok. Imposta tema scuro.",                       # S039
    "Imposta demoscuro",                             # S041
    "questo colore non mi convince",                 # X005
    "il grafo e' un po' confuso",                    # X004: nomina una sezione, ma non chiede nulla
    "Naviga sulla sezione preferenze.",              # S014: le Preferenze non sono una voce del menu
])
def test_le_regressioni_di_tsk_1323_restano_senza_sezione(monkeypatch, frase):
    assert scegli_con_claude(frase, ELENCO, _modello(monkeypatch, [])).id is None


@pytest.mark.parametrize("frase, attesa", [
    ("Naviga sul grafo della wiki.", "az-3"),                                              # S034
    ("Dobbiamo ridurre l'alatezza dei comandi, naviga su stato dei dati.", "az-5"),        # S043
])
def test_altre_richieste_di_sezione(monkeypatch, frase, attesa):
    assert scegli_con_claude(frase, ELENCO, _modello(monkeypatch, [])) == Scelta(attesa)


def test_conta_la_testa_del_complemento_non_un_altra_parola(monkeypatch):
    # «grafo» sta nella frase ma non e' il complemento: «mostra il grafo dopo il flusso» va sul grafo
    assert scegli_con_claude("mostra il grafo dopo il flusso", ELENCO, _modello(monkeypatch, [])) == Scelta("az-3")


def test_al_secondo_passo_il_ripiego_non_scatta(monkeypatch):
    # il secondo passo risponde null quando la sezione era la cosa chiesta: riaprirla sarebbe ripetere il primo
    assert scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, []), gia_eseguita="Panoramica").id is None


def test_voci_senza_dove_non_entrano(monkeypatch):
    # menu gia' aperto: le voci non portano `dove`; la regola manca il caso invece di allargarsi a ogni link
    elenco = {**ELENCO, "azioni": [{k: v for k, v in a.items() if k != "dove"} for a in ELENCO["azioni"]]}
    assert scegli_con_claude(FRASE, elenco, _modello(monkeypatch, [])).id is None


def test_due_sezioni_per_la_stessa_testa_nessuna_azione(monkeypatch):
    elenco = {**ELENCO, "azioni": ELENCO["azioni"] + [
        {"id": "az-7", "ruolo": "link", "nome": "Flussi archiviati", "dove": "nel menu Settori"}]}
    assert scegli_con_claude(FRASE, elenco, _modello(monkeypatch, [])).id is None


def test_la_frase_senza_sezione_corrispondente_resta_senza_azione(monkeypatch):
    # «tema scuro»: nessuna sezione ne' controllo si chiama cosi'; il modello letterale non sceglie nulla
    assert scegli_con_claude("fai lo switch a tema scuro", ELENCO, _modello(monkeypatch, [])).id is None


def test_il_secondo_passo_non_cambia(monkeypatch):
    chiamate = []
    scegli_con_claude(FRASE, ELENCO, _modello(monkeypatch, chiamate), gia_eseguita="Panoramica")
    assert chiamate == [agente_nav.ISTRUZIONE_SECONDO_PASSO.strip()]
