"""Schema della config: `ai_attribution_policy` e `ai_policy_check` dichiarate (EP-119 TSK-1159).

Prima la chiave documentata in PATTERN-governance §23.9 (`ai_attribution_policy`) mancava dallo
schema: una derivata che la attivava aveva `check-config-schema-coverage.py` exit 1 (UNDECLARED)
e doveva aggiungerla a `schema_local_keys`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "factory.config.schema.json"
SCRIPT = ROOT / "tools" / "lint" / "check-config-schema-coverage.py"

CONFIG = """pattern_version: "2.48"
topology: custom
ai_attribution_policy:
  suppress_ai_traces: true
  commit_tool: tools/vcs/sm-commit.sh
ai_policy_check:
  enabled: false
  scope: []
"""


def _schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def test_proprieta_dichiarate():
    props = _schema()["properties"]
    pol = props["ai_attribution_policy"]
    assert pol["type"] == "object"
    assert pol["properties"]["suppress_ai_traces"]["type"] == "boolean"
    assert pol["properties"]["suppress_ai_traces"]["default"] is False
    assert pol["properties"]["commit_tool"]["type"] == "string"
    assert props["ai_policy_check"]["properties"]["scope"]["type"] == "array"


def test_coverage_exit_0_senza_schema_local_keys(tmp_path):
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / SCHEMA.name).write_text(SCHEMA.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "factory.config.yaml").write_text(CONFIG, encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(tmp_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr


def test_validazione_jsonschema():
    jsonschema = pytest.importorskip("jsonschema")
    ok = {"ai_attribution_policy": {"suppress_ai_traces": True, "commit_tool": "tools/vcs/sm-commit.sh"},
          "ai_policy_check": {"enabled": False, "scope": [{"path": "repos/cliente"}]}}
    sub = {k: _schema()["properties"][k] for k in ok}
    vv = jsonschema.Draft202012Validator({"type": "object", "properties": sub})
    assert not list(vv.iter_errors(ok))
    assert list(vv.iter_errors({"ai_attribution_policy": {"suppress_ai_traces": "si"}}))
