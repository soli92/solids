"""Difetti minori: percentile condiviso, timestamp illeggibili, walk() senza ricorsione."""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

_TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_TOOLS / "analytics"))


def _load(name, path, stubs=None):
    saved = {k: sys.modules.get(k) for k in (stubs or {})}
    sys.modules.update(stubs or {})
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return mod


# --- (a) percentile ---------------------------------------------------------

def test_p85_stessa_definizione_nei_due_moduli():
    fm = _load("fleet_metrics", _TOOLS / "session-analysis" / "fleet-metrics.py")
    tv = _load("team_velocity_a11", _TOOLS / "analytics" / "team-velocity.py")
    valori = list(range(1, 21))  # n=20
    assert tv.percentile(valori, 85) == 17          # nearest-rank: ceil(20*0.85)=17
    assert fm._p85(valori) == tv.percentile(valori, 85)
    for n in (1, 2, 7, 20, 100):
        v = [i * 3 for i in range(n)]
        assert fm._p85(v) == tv.percentile(v, 85)
    assert fm._p85([]) is None


# --- (b) timestamp illeggibile ---------------------------------------------

def test_timestamp_illeggibile_scartato_con_avviso(capsys):
    at = _load("analyze_timeline_a11", _TOOLS / "analytics" / "analyze-timeline.py")
    ev = [
        {"task_id": "T1", "ts": "2026-01-01T10:00:00Z", "state": "started", "actor_type": "agent"},
        {"task_id": "T1", "ts": "non-una-data", "state": "review", "actor_type": "agent"},
        {"task_id": "T1", "ts": "2026-01-01T12:00:00Z", "state": "finished", "actor_type": "agent"},
    ]
    m = at._compute_metrics(ev, "")
    assert abs(m["lead"]["p50"] - 2 / 24) < 0.01
    for b in m["bottlenecks"]:
        assert abs(b["p50_wait"]) < 1e3
    assert m["operational"]["throughput_per_week"] > 0.5  # niente span di 55 anni
    assert "ts" in capsys.readouterr().err.lower()


# --- (c) walk() con stack esplicito ----------------------------------------

class _Nodo:
    def __init__(self, tipo, figli=()):
        self.type = tipo
        self.children = list(figli)


def _stub_tree_sitter():
    ts = types.ModuleType("tree_sitter")
    ts.Language = object
    ts.Parser = object
    return {"tree_sitter": ts}


def _chunk_module():
    return _load("chunk_code_a11", _TOOLS / "code-intelligence" / "chunk-code.py",
                 stubs=_stub_tree_sitter())


def test_walk_albero_profondo_senza_recursion_error():
    cc = _chunk_module()
    profondita = sys.getrecursionlimit() * 3
    radice = foglia = _Nodo("module")
    for _ in range(profondita):
        nuovo = _Nodo("function_definition")
        foglia.children.append(nuovo)
        foglia = nuovo
    visti = []
    cc.walk_nodes(radice, lambda n: visti.append(n.type))
    assert len(visti) == profondita + 1
    assert visti[0] == "module"


def test_walk_ordine_preorder():
    cc = _chunk_module()
    albero = _Nodo("a", [_Nodo("b", [_Nodo("d")]), _Nodo("c")])
    visti = []
    cc.walk_nodes(albero, lambda n: visti.append(n.type))
    assert visti == ["a", "b", "d", "c"]


def test_stato_non_scritto_se_il_parsing_fallisce(tmp_path, monkeypatch):
    cc = _chunk_module()
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "a.py").write_text("x = 1\n")

    class _Parser:
        def __init__(self, g):
            pass

        def parse(self, b):
            raise RecursionError("troppo profondo")

    monkeypatch.setattr(cc, "Parser", _Parser)
    monkeypatch.setattr(cc, "load_grammar", lambda m: object())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["chunk-code.py", str(repo), "s", "--incremental",
                                      "--output", str(tmp_path / "o.jsonl")])
    cc.main()
    import json
    stato = json.loads((tmp_path / ".code-search" / "chunk-state" / "s.json").read_text())
    assert "a.py" not in stato["files"]
