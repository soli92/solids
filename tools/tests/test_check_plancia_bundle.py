"""Check that visual/static/dist/ matches the source in visual/web/: comparison and not-observable paths.

The real rebuild (npm ci + build) runs in CI; these tests cover the comparison and the cases in which the
check must not report green, without network or Node.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "lint" / "check-plancia-bundle.py"
_spec = importlib.util.spec_from_file_location("cpb", _SCRIPT)
cpb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpb)


def test_identical_snapshots_have_no_findings():
    files = {"index.html": b"<html>", "assets/app.js": b"x"}
    assert cpb.diff(files, dict(files)) == []


def test_diff_names_every_diverging_file():
    committed = {"index.html": b"a", "assets/app.js": b"old", "assets/gone.js": b"g"}
    rebuilt = {"index.html": b"a", "assets/app.js": b"new", "assets/extra.css": b"e"}
    lines = cpb.diff(committed, rebuilt)
    assert any("differs" in line and line.endswith("assets/app.js") for line in lines)
    assert any("missing from the rebuild" in line and line.endswith("assets/gone.js") for line in lines)
    assert any("not committed" in line and line.endswith("assets/extra.css") for line in lines)
    assert not any(line.endswith("index.html") for line in lines)


def test_missing_web_directory_is_not_observable(tmp_path):
    (tmp_path / "visual" / "static" / "dist").mkdir(parents=True)
    code, lines = cpb.run_check(tmp_path, twice=False)
    assert code == cpb.NOT_OBSERVABLE
    assert "visual" in lines[0]


def test_missing_node_is_not_observable(tmp_path, monkeypatch):
    web = tmp_path / "visual" / "web"
    web.mkdir(parents=True)
    (web / "package.json").write_text("{}", encoding="utf-8")
    (web / "package-lock.json").write_text("{}", encoding="utf-8")
    (tmp_path / "visual" / "static" / "dist").mkdir(parents=True)
    monkeypatch.setattr(cpb.shutil, "which", lambda name: None)
    code, lines = cpb.run_check(tmp_path, twice=False)
    assert code == cpb.NOT_OBSERVABLE
    assert "Node" in lines[0]


def test_wrong_node_major_is_not_observable(monkeypatch):
    monkeypatch.setattr(cpb.shutil, "which", lambda name: "/bin/" + name)

    class _Out:
        stdout = "v18.0.0\n"

    monkeypatch.setattr(cpb.subprocess, "run", lambda *a, **k: _Out())
    try:
        cpb.check_tools()
    except cpb.NotObservable as exc:
        assert "v18.0.0" in str(exc)
    else:
        raise AssertionError("an unsupported Node major must not be observable")


def test_missing_committed_bundle_is_divergent_not_green(tmp_path):
    web = tmp_path / "visual" / "web"
    web.mkdir(parents=True)
    (web / "package.json").write_text("{}", encoding="utf-8")
    (web / "package-lock.json").write_text("{}", encoding="utf-8")
    code, _ = cpb.run_check(tmp_path, twice=False)
    assert code == cpb.DIVERGENT
