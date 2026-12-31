"""Cost per call: `claude -p` starts with minimal context, shown with a fake executable that records
arguments, working directory and stdin. No call to the real model."""
import json
import os
from pathlib import Path

import pytest

from voice.review import agente_nav, extractor_model as m
from voice.review.choose_action import choose

ROOT = Path(__file__).resolve().parents[2]

FAKE = """#!/usr/bin/env python3
import json, os, sys
stdin = sys.stdin.read()
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "stdin": stdin}) + "\\n")
print(json.dumps({"result": os.environ["FAKE_RESPONSE"], "total_cost_usd": 0.01,
                  "usage": {"input_tokens": 3, "output_tokens": 4}}))
"""

LISTING = {"azioni": [{"id": "az-1", "ruolo": "link", "nome": "Panoramica"},
                     {"id": "az-2", "ruolo": "link", "nome": "Grafo della wiki"}]}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    exe = tmp_path / "claude"
    exe.write_text(FAKE)
    exe.chmod(0o755)
    log = tmp_path / "registry.jsonl"
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv(m.ENV_VAR, "1")
    return exe, lambda: [json.loads(r) for r in log.read_text().splitlines()]


def _option(argv, name):
    return argv[argv.index(name) + 1]


def _minimal_context(call, model, system_contains):
    a = call["argv"]
    assert a[0] == "-p" and _option(a, "--output-format") == "json"
    assert _option(a, "--tools") == ""                    # no tools
    assert "--strict-mcp-config" in a and "--mcp-config" not in a   # no MCP
    assert "--safe-mode" in a and "--no-session-persistence" in a and "--disable-slash-commands" in a
    assert system_contains in _option(a, "--system-prompt")      # system prompt = the task
    assert _option(a, "--model") == model
    cwd = Path(call["cwd"]).resolve()
    assert ROOT not in cwd.parents and cwd != ROOT, "the working directory is inside the repo"
    assert not any((p / "CLAUDE.md").exists() or (p / ".git").exists() for p in [cwd, *cwd.parents]), cwd
    assert not cwd.exists(), "the temporary directory must be removed at the end of the call"


def test_extractor_with_minimal_context(fake):
    exe, read = fake
    os.environ["FAKE_RESPONSE"] = '{"candidati": []}'
    me = m.ExtractorModel(executable=str(exe), model="sonnet")
    assert me([{"id": "S001", "testo": "il pulsante e' piccolo"}]) == []
    [c] = read()
    _minimal_context(c, "sonnet", "estrattore di rilievi")
    assert "il pulsante e' piccolo" in c["stdin"]          # the block goes through stdin
    assert "estrattore di rilievi" not in c["stdin"]       # the task is in the system prompt, not twice


def test_navigation_with_minimal_context(fake):
    exe, read = fake
    os.environ["FAKE_RESPONSE"] = '{"id": "az-2"}'
    mod = agente_nav.modello_claude(str(exe), modello="sonnet")
    assert choose("vai al grafo della wiki", LISTING, mod).id == "az-2"
    [c] = read()
    _minimal_context(c, "sonnet", "comandi vocali di navigazione")
    assert "vai al grafo della wiki" in c["stdin"] and "az-2" in c["stdin"]


def test_without_a_configured_model_model_is_not_passed(fake):
    exe, read = fake
    os.environ["FAKE_RESPONSE"] = '{"candidati": []}'
    m.ExtractorModel(executable=str(exe))([{"id": "S001", "testo": "x"}])
    assert "--model" not in read()[0]["argv"]


def test_the_model_comes_from_the_configuration():
    from voice.config import ReviewConfig
    assert ReviewConfig().modello == ""
    assert ReviewConfig.from_dict({"modello": "sonnet"}).modello == "sonnet"
    import yaml
    cfg = yaml.safe_load((ROOT / "factory.config.yaml").read_text(encoding="utf-8"))
    assert cfg["voice_channel"]["review"]["modello"]


def test_the_assembly_passes_the_model_to_the_extractor(tmp_path):
    from voice.config import ReviewConfig
    from voice.review import ascolto_spike
    from types import SimpleNamespace
    cfg = SimpleNamespace(review=ReviewConfig(claude_bin="/x/claude", modello="sonnet"))
    s = ascolto_spike.monta(tmp_path / "x.jsonl", iter(()), lambda a: [], lambda b: [],
                            SimpleNamespace(parla=lambda f: None, in_corso=lambda: False),
                            lambda *a: None, cfg)
    assert s.modello.model == "sonnet" and s.modello.executable == "/x/claude"
