"""TSK-1235: secondo passo dopo un cambio di compartimento, e «nessuna azione» quando nessun controllo serve.

Caso dalla prova reale del 2026-11-26 (verbale 22, T2, S009): da #flusso-agenti, alla richiesta dei costi,
l'agente ha scelto «Plancia», oggi «Panoramica» (passo giusto), ma «Costo della sessione» e' rimasto in un <details> chiuso in
fondo al compartimento. Il secondo passo rilegge le azioni della pagina nuova e chiede di nuovo, con
`gia_eseguita`. A parte, la guardia: se nessun controllo ne' sezione porta alla cosa chiesta, «manca».
Il modello e' sempre finto: qui si prova il contratto, non che il modello reale lo rispetti (AC3).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from voice.review import agente_nav
from voice.review.agente_nav import (ISTRUZIONE, ISTRUZIONE_SECONDO_PASSO, istruzione, modello_claude,
                                     scegli_con_claude)
from voice.review.scegli_azione import NESSUN_CONTROLLO, NESSUNA_RICHIESTA, STESSA_AZIONE, Scelta, payload, scegli

ROOT = Path(__file__).resolve().parents[2]
S009 = "fammi vedere quanto stiamo spendendo per fare questa review"

# Elenco di un compartimento senza azioni sui costi (come il grafo della wiki: 8 controlli).
ELENCO = {
    "compartimento": "grafo-wiki", "vista": {"larghezza": 1280, "altezza": 800},
    "azioni": [
        {"id": "az-4", "ruolo": "link", "nome": "Panoramica"},
        {"id": "az-5", "ruolo": "link", "nome": "Grafo della wiki"},
        {"id": "az-6", "ruolo": "link", "nome": "Flusso degli agenti"},
        {"id": "az-3", "ruolo": "button", "nome": "Preferenze"},
    ],
}


def risponde(r):
    return lambda p: r


def test_richiesta_senza_controllo_nessuna_azione_col_motivo_distinto():
    s = scegli(S009, ELENCO, risponde({"id": None, "manca": True}))
    assert s == Scelta(None, NESSUN_CONTROLLO)
    assert NESSUN_CONTROLLO != NESSUNA_RICHIESTA


def test_id_null_senza_manca_resta_nessuna_richiesta():
    assert scegli("il grafo e' un po' confuso", ELENCO, risponde({"id": None})) == Scelta(None, NESSUNA_RICHIESTA)


def test_manca_non_booleano_non_vale_come_manca():
    # S009 e' una richiesta senza controllo: il motivo lo da' ora la guardia del codice, non il «manca» del modello
    m = scegli(S009, ELENCO, risponde({"id": None, "manca": "si"})).motivo
    assert m != NESSUN_CONTROLLO and m.startswith("nessun controllo ")
    # una frase che non e' una richiesta resta «nessuna richiesta» anche con manca non booleano
    assert scegli("il grafo e' un po' confuso", ELENCO, risponde({"id": None, "manca": "si"})).motivo == NESSUNA_RICHIESTA


def test_un_id_valido_si_esegue_anche_con_manca():
    # «manca» conta solo senza id: un id dell'elenco resta un'azione, validata come sempre
    assert scegli(S009, ELENCO, risponde({"id": "az-4", "manca": True})) == Scelta("az-4")


def test_primo_passo_invariato_secondo_passo_con_istruzione_separata():
    # il primo passo non chiede `manca` (ogni variante misurata spostava le scelte: vedi agente_nav)
    assert "manca" not in ISTRUZIONE and "gia_eseguita" not in ISTRUZIONE
    assert istruzione({"frase": S009, "azioni": []}) is ISTRUZIONE
    assert istruzione({"frase": S009, "azioni": [], "gia_eseguita": "Panoramica"}) is ISTRUZIONE_SECONDO_PASSO
    assert "mai di nuovo gia_eseguita" in ISTRUZIONE_SECONDO_PASSO
    assert "chiedeva proprio questa sezione, rispondi con id null" in ISTRUZIONE_SECONDO_PASSO


def _claude_finto(tmp_path: Path, risultato: str) -> Path:
    busta = json.dumps({"type": "result", "is_error": False, "total_cost_usd": 0.01, "result": risultato})
    exe = tmp_path / "claude"
    exe.write_text(f"#!/bin/sh\ncat <<'EOF'\n{busta}\nEOF\n")
    exe.chmod(0o755)
    return exe


def test_busta_di_claude_con_manca(tmp_path):
    exe = _claude_finto(tmp_path, '{"id": null, "manca": true}')
    m = modello_claude(str(exe), env={agente_nav.VARIABILE_ATTIVAZIONE: "1"})
    assert scegli_con_claude(S009, ELENCO, m) == Scelta(None, NESSUN_CONTROLLO)


def test_il_ponte_del_navigatore_esce_con_nessuna_azione_e_il_motivo(tmp_path):
    """Quello che legge `naviga_prototipo.cjs`: uscita 0 (non «agente non disponibile») e il motivo, che il
    navigatore mostra nel sottotitolo «Agente: nessuna azione (<motivo>)»."""
    exe = _claude_finto(tmp_path, '{"id": null, "manca": true}')
    env = {k: v for k, v in os.environ.items() if k != agente_nav.VARIABILE_ATTIVAZIONE}
    env["REVIEW_MODELLO_REALE"] = "1"
    r = subprocess.run([sys.executable, "-m", "voice.review.scegli_agente", "--claude", str(exe)],
                       input=json.dumps({"frase": S009, "elenco": ELENCO}), capture_output=True, text=True,
                       cwd=ROOT, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == {"id": None, "motivo": NESSUN_CONTROLLO}


# --- secondo passo: S009 da #flusso-agenti ----------------------------------------------------------
# Nomi dagli elenchi reali di `azioni_pagina.cjs` sulla plancia (AC1, 2026-11-26), ridotti.
FLUSSO = {"compartimento": "flusso-agenti", "azioni": [
    {"id": "az-1", "ruolo": "link", "nome": "Salta al contenuto"},
    {"id": "az-4", "ruolo": "link", "nome": "Panoramica"},
    {"id": "az-5", "ruolo": "link", "nome": "Grafo della wiki"},
    {"id": "az-6", "ruolo": "link", "nome": "Flusso degli agenti"},
    {"id": "az-7", "ruolo": "link", "nome": "Stato dei dati"},
    {"id": "az-8", "ruolo": "link", "nome": "Reparti"},
]}
PLANCIA = {"compartimento": "panoramica", "azioni": FLUSSO["azioni"] + [
    {"id": "az-56", "ruolo": "link", "nome": "Resoconto"},
    {"id": "az-67", "ruolo": "button", "nome": "▶ Chi sta lavorando osservabile letto 0 s fa"},
    {"id": "az-68", "ruolo": "button", "nome": "▶ Costo della sessione osservabile letto 2 s fa"},
    {"id": "az-69", "ruolo": "button", "nome": "▶ Soglie di costo non osservabile"},
]}


def finto_due_passi(chiamate):
    """Primo passo: il collegamento «Panoramica»; secondo passo (con gia_eseguita): il pannello del costo."""
    def m(p):
        chiamate.append(p)
        if "gia_eseguita" not in p:
            return {"id": next(a["id"] for a in p["azioni"] if a["nome"] == "Panoramica")}
        cost = [a["id"] for a in p["azioni"] if "Costo della sessione" in a["nome"]]
        return {"id": cost[0]} if cost else {"id": None}
    return m


def test_s009_da_flusso_due_passi_arriva_al_costo_della_sessione():
    ch = []
    primo = scegli(S009, FLUSSO, finto_due_passi(ch))
    assert primo == Scelta("az-4")
    nome = next(a["nome"] for a in FLUSSO["azioni"] if a["id"] == primo.id)
    secondo = scegli(S009, PLANCIA, finto_due_passi(ch), gia_eseguita=nome)
    assert secondo == Scelta("az-68")
    assert "gia_eseguita" not in ch[0] and ch[1]["gia_eseguita"] == "Panoramica"


def test_secondo_passo_che_ripete_la_prima_azione_non_si_esegue():
    assert scegli(S009, PLANCIA, risponde({"id": "az-4"}), gia_eseguita="Panoramica") == Scelta(None, STESSA_AZIONE)


def test_al_secondo_passo_al_modello_va_in_piu_solo_il_nome_gia_eseguito():
    p = payload(S009, PLANCIA, "Panoramica")
    assert set(p) == {"frase", "azioni", "gia_eseguita"} and p["gia_eseguita"] == "Panoramica"
    assert set(payload(S009, PLANCIA)) == {"frase", "azioni"}     # primo passo: invariato (US-458 AC9)


def test_il_ponte_passa_gia_eseguita_al_modello(tmp_path):
    exe = _claude_finto(tmp_path, '{"id": "az-68"}')
    env = {k: v for k, v in os.environ.items() if k != agente_nav.VARIABILE_ATTIVAZIONE}
    env["REVIEW_MODELLO_REALE"] = "1"
    r = subprocess.run([sys.executable, "-m", "voice.review.scegli_agente", "--claude", str(exe)],
                       input=json.dumps({"frase": S009, "elenco": PLANCIA, "gia_eseguita": "Panoramica"}),
                       capture_output=True, text=True, cwd=ROOT, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == {"id": "az-68", "motivo": None}
    # con la stessa azione del passo precedente il ponte risponde «nessuna azione», non la riesegue
    exe2 = _claude_finto(tmp_path, '{"id": "az-4"}')
    r2 = subprocess.run([sys.executable, "-m", "voice.review.scegli_agente", "--claude", str(exe2)],
                        input=json.dumps({"frase": S009, "elenco": PLANCIA, "gia_eseguita": "Panoramica"}),
                        capture_output=True, text=True, cwd=ROOT, env=env, timeout=60)
    assert json.loads(r2.stdout) == {"id": None, "motivo": STESSA_AZIONE}
