"""Costo per chiamata: `claude -p` parte a contesto minimo, provato con un eseguibile finto che registra
argomenti, cartella di lavoro e stdin. Nessuna chiamata al modello vero."""
import json
import os
from pathlib import Path

import pytest

from voice.review import agente_nav, modello_estrattore as m
from voice.review.scegli_azione import scegli

ROOT = Path(__file__).resolve().parents[2]

FINTO = """#!/usr/bin/env python3
import json, os, sys
stdin = sys.stdin.read()
with open(os.environ["REGISTRO_FINTO"], "a") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "stdin": stdin}) + "\\n")
print(json.dumps({"result": os.environ["RISPOSTA_FINTA"], "total_cost_usd": 0.01,
                  "usage": {"input_tokens": 3, "output_tokens": 4}}))
"""

ELENCO = {"azioni": [{"id": "az-1", "ruolo": "link", "nome": "Panoramica"},
                     {"id": "az-2", "ruolo": "link", "nome": "Grafo della wiki"}]}


@pytest.fixture
def finto(tmp_path, monkeypatch):
    exe = tmp_path / "claude"
    exe.write_text(FINTO)
    exe.chmod(0o755)
    registro = tmp_path / "registro.jsonl"
    monkeypatch.setenv("REGISTRO_FINTO", str(registro))
    monkeypatch.setenv(m.VARIABILE, "1")
    return exe, lambda: [json.loads(r) for r in registro.read_text().splitlines()]


def _opzione(argv, nome):
    return argv[argv.index(nome) + 1]


def _contesto_minimo(chiamata, modello, sistema_contiene):
    a = chiamata["argv"]
    assert a[0] == "-p" and _opzione(a, "--output-format") == "json"
    assert _opzione(a, "--tools") == ""                    # nessuno strumento
    assert "--strict-mcp-config" in a and "--mcp-config" not in a   # nessun MCP
    assert "--safe-mode" in a and "--no-session-persistence" in a and "--disable-slash-commands" in a
    assert sistema_contiene in _opzione(a, "--system-prompt")      # prompt di sistema = il compito
    assert _opzione(a, "--model") == modello
    cwd = Path(chiamata["cwd"]).resolve()
    assert ROOT not in cwd.parents and cwd != ROOT, "la cartella di lavoro e' dentro il repo"
    assert not any((p / "CLAUDE.md").exists() or (p / ".git").exists() for p in [cwd, *cwd.parents]), cwd
    assert not cwd.exists(), "la cartella temporanea va tolta a fine chiamata"


def test_estrattore_a_contesto_minimo(finto):
    exe, letto = finto
    os.environ["RISPOSTA_FINTA"] = '{"candidati": []}'
    me = m.ModelloEstrattore(eseguibile=str(exe), modello="sonnet")
    assert me([{"id": "S001", "testo": "il pulsante e' piccolo"}]) == []
    [c] = letto()
    _contesto_minimo(c, "sonnet", "estrattore di rilievi")
    assert "il pulsante e' piccolo" in c["stdin"]          # il blocco va da stdin
    assert "estrattore di rilievi" not in c["stdin"]       # il compito sta nel prompt di sistema, non due volte


def test_navigazione_a_contesto_minimo(finto):
    exe, letto = finto
    os.environ["RISPOSTA_FINTA"] = '{"id": "az-2"}'
    mod = agente_nav.modello_claude(str(exe), modello="sonnet")
    assert scegli("vai al grafo della wiki", ELENCO, mod).id == "az-2"
    [c] = letto()
    _contesto_minimo(c, "sonnet", "comandi vocali di navigazione")
    assert "vai al grafo della wiki" in c["stdin"] and "az-2" in c["stdin"]


def test_senza_modello_configurato_non_si_passa_model(finto):
    exe, letto = finto
    os.environ["RISPOSTA_FINTA"] = '{"candidati": []}'
    m.ModelloEstrattore(eseguibile=str(exe))([{"id": "S001", "testo": "x"}])
    assert "--model" not in letto()[0]["argv"]


def test_il_modello_arriva_dalla_configurazione():
    from voice.config import ReviewConfig
    assert ReviewConfig().modello == ""
    assert ReviewConfig.from_dict({"modello": "sonnet"}).modello == "sonnet"
    import yaml
    cfg = yaml.safe_load((ROOT / "factory.config.yaml").read_text(encoding="utf-8"))
    assert cfg["voice_channel"]["review"]["modello"]


def test_il_montaggio_passa_il_modello_all_estrattore(tmp_path):
    from voice.config import ReviewConfig
    from voice.review import ascolto_spike
    from types import SimpleNamespace
    cfg = SimpleNamespace(review=ReviewConfig(claude_bin="/x/claude", modello="sonnet"))
    s = ascolto_spike.monta(tmp_path / "x.jsonl", iter(()), lambda a: [], lambda b: [],
                            SimpleNamespace(parla=lambda f: None, in_corso=lambda: False),
                            lambda *a: None, cfg)
    assert s.modello.modello == "sonnet" and s.modello.eseguibile == "/x/claude"
