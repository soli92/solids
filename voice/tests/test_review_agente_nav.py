"""Agente di navigazione: payload minimo, costo registrato, azione giusta. Il modello e' sempre finto."""
from __future__ import annotations

import pytest

from voice.review import agente_nav
from voice.review.agente_nav import (ChiamataRealeDisattivata, Misura, estrai_json, modello_claude, prompt,
                                     scegli_con_claude, stima_token)
from voice.review.scegli_azione import Scelta

ELENCO = {
    "compartimento": "panoramica", "vista": {"larghezza": 1280, "altezza": 800},
    "azioni": [
        {"id": "az-1", "ruolo": "button", "nome": "Rispondi si"},
        {"id": "az-2", "ruolo": "button", "nome": "Attiva un flusso"},
        {"id": "az-3", "ruolo": "button", "nome": "Schermo intero"},
        {"id": "az-5", "ruolo": "link", "nome": "Grafo della wiki"},
    ],
}
LUNGA = ("allora mi sembra che il punto sul perimetro sia chiaro e possiamo andare avanti con il resto "
         "della discussione senza ripetere quanto detto prima, naviga sul grafo della wiki")


def fake_modello(registro):
    """Modello finto: sceglie l'azione il cui nome compare (in minuscolo) nella frase."""
    def m(p):
        registro.append(p)
        f = p["frase"].lower()
        for a in p["azioni"]:
            if a["nome"].lower() in f:
                return {"id": a["id"]}
        return {"id": None}
    return m


def test_payload_e_solo_frase_e_azioni():
    reg = []
    scegli_con_claude("schermo intero", ELENCO, fake_modello(reg))
    assert set(reg[0]) == {"frase", "azioni"}
    assert all(set(a) == {"id", "ruolo", "nome"} for a in reg[0]["azioni"])
    assert "compartimento" not in prompt(reg[0]) and "1280" not in prompt(reg[0])


def test_costo_in_token_registrato_per_frase():
    pr = prompt({"frase": "schermo intero", "azioni": ELENCO["azioni"]})
    assert stima_token(pr) > 0
    assert stima_token(prompt({"frase": LUNGA, "azioni": ELENCO["azioni"]})) > stima_token(pr)


@pytest.mark.parametrize("frase,atteso", [
    ("rispondi si", "az-1"), ("attiva un flusso", "az-2"), ("schermo intero", "az-3"), (LUNGA, "az-5"),
])
def test_azione_giusta(frase, atteso):
    assert scegli_con_claude(frase, ELENCO, fake_modello([])) == Scelta(atteso)


def test_azione_inventata_respinta():
    assert scegli_con_claude("vai", ELENCO, lambda p: {"id": "az-99"}).id is None


def test_chiamata_reale_disattivata_senza_variabile():
    with pytest.raises(ChiamataRealeDisattivata):
        modello_claude(env={})({"frase": "x", "azioni": []})


def test_claude_non_disponibile(monkeypatch):
    monkeypatch.setattr(agente_nav, "trova_claude", lambda: None)   # ne PATH ne estensione VS Code
    with pytest.raises(FileNotFoundError):
        modello_claude(env={agente_nav.VARIABILE_ATTIVAZIONE: "1"})({"frase": "x", "azioni": []})


def test_adattatore_con_eseguibile_finto(tmp_path):
    exe = tmp_path / "claude"
    exe.write_text('#!/bin/sh\necho \'Ecco: {"id": "az-3"}\'\n')
    exe.chmod(0o755)
    mis = Misura()
    m = modello_claude(str(exe), misura=mis, env={agente_nav.VARIABILE_ATTIVAZIONE: "1"})
    assert scegli_con_claude("schermo intero", ELENCO, m) == Scelta("az-3")
    assert mis.chiamate == 1 and mis.token_in > 0 and len(mis.latenze_s) == 1


BUSTA = ('{"type":"result","is_error":false,"total_cost_usd":0.25,'
         '"result":"{\\"id\\": \\"az-5\\"}"}')


def test_busta_json_di_claude_costo_e_scelta(tmp_path):
    """Forma reale di `claude -p --output-format json`: `result` e' una stringa, `total_cost_usd` il costo."""
    exe = tmp_path / "claude"
    exe.write_text(f"#!/bin/sh\nif [ \"$2\" != \"--output-format\" ]; then exit 3; fi\ncat <<'EOF'\n{BUSTA}\nEOF\n")
    exe.chmod(0o755)
    mis = Misura()
    m = modello_claude(str(exe), misura=mis, env={"REVIEW_MODELLO_REALE": "1"})
    assert scegli_con_claude("naviga sul grafo della wiki", ELENCO, m) == Scelta("az-5")
    assert mis.costo_usd == 0.25


def test_busta_in_errore_non_sceglie_nulla(tmp_path):
    exe = tmp_path / "claude"
    exe.write_text(f"#!/bin/sh\ncat <<'EOF'\n{BUSTA.replace('false', 'true')}\nEOF\n")
    exe.chmod(0o755)
    m = modello_claude(str(exe), env={agente_nav.VARIABILE_ATTIVAZIONE: "1"})
    assert scegli_con_claude("naviga sul grafo della wiki", ELENCO, m).id is None


def test_estrai_json():
    assert estrai_json('```json\n{"id": null}\n```') == {"id": None}
    assert estrai_json("niente") is None


# TSK-1234: la verifica dell'avvio usa le stesse condizioni della chiamata, senza chiamare il modello.
def test_perche_non_disponibile(tmp_path, monkeypatch):
    exe = tmp_path / "claude"
    exe.write_text("#!/bin/sh\nexit 0\n")
    assert "REVIEW_MODELLO_REALE" in agente_nav.perche_non_disponibile(str(exe), env={})
    on = {"REVIEW_MODELLO_REALE": "1"}
    assert "non eseguibile" in agente_nav.perche_non_disponibile(str(exe), env=on)   # senza permesso x
    exe.chmod(0o755)
    assert agente_nav.perche_non_disponibile(str(exe), env=on) is None
    assert agente_nav.perche_non_disponibile(str(exe), env={agente_nav.VARIABILE_ATTIVAZIONE: "1"}) is None
    monkeypatch.setattr(agente_nav, "trova_claude", lambda: None)
    assert agente_nav.perche_non_disponibile(None, env=on) == "claude non trovato"
