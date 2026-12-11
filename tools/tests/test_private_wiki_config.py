"""Tests of tools/private_wiki/config.py (EP-131, TSK-1387)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.private_wiki import config as pwc  # noqa: E402


def _write_config(root: Path, block: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "factory.config.yaml").write_text("pattern_version: '2.50'\n" + block, encoding="utf-8")
    return root


def test_master_block_is_off_with_adr_defaults():
    cfg = pwc.load(REPO_ROOT)
    assert cfg.configured_enabled is False
    assert cfg.enabled is False
    assert cfg.profile == "chiuso"
    assert cfg.path_template == "~/.factory-private/<factory_id>/"
    assert cfg.egress_mode == "block"
    assert cfg.expose == {"mcp": False, "plancia": False, "tech_site": False, "graph": False}


def test_absent_block_is_off(tmp_path):
    cfg = pwc.load(_write_config(tmp_path / "f", ""))
    assert cfg.enabled is False and cfg.profile == "chiuso"


def test_disabled_never_reads_the_path(tmp_path, monkeypatch):
    """AC5: with enabled false no function touches home, git or the private folder."""
    def boom(*_a, **_k):
        raise AssertionError("path read while disabled")

    monkeypatch.setattr(pwc.Path, "home", classmethod(lambda cls: boom()))
    monkeypatch.setattr(pwc.subprocess, "run", boom)
    root = _write_config(tmp_path / "f", "private_wiki:\n  enabled: false\n  profile: custom\n")
    cfg = pwc.load(root)
    assert cfg.enabled is False
    with pytest.raises(pwc.PrivateWikiDisabled):
        cfg.resolve_path()
    with pytest.raises(pwc.PrivateWikiDisabled):
        cfg.resolve_factory_id()
    assert cfg.allow_private_query is False and cfg.allow_save_private is False


def test_unknown_profile_is_an_explicit_error(tmp_path):
    root = _write_config(tmp_path / "f", "private_wiki:\n  enabled: true\n  profile: segreto\n")
    with pytest.raises(pwc.ProfileError, match="profile unknown"):
        pwc.load(root)


@pytest.mark.parametrize("block,match", [
    ("private_wiki:\n  enabled: 'yes'\n", "enabled must be a boolean"),
    ("private_wiki:\n  egress_guard: {mode: off}\n", "mode unknown"),
    ("private_wiki:\n  expose: {wiki: true}\n", "expose unknown keys"),
])
def test_malformed_block_is_an_error(tmp_path, block, match):
    with pytest.raises(pwc.ProfileError, match=match):
        pwc.load(_write_config(tmp_path / "f", block))


def test_chiuso_forces_off_even_if_enabled(tmp_path):
    root = _write_config(tmp_path / "f", "private_wiki:\n  enabled: true\n  profile: chiuso\n")
    cfg = pwc.load(root)
    assert cfg.enabled is False
    assert any("chiuso forces enabled" in w for w in cfg.warnings)


def test_consultabile_forces_block_and_no_expose(tmp_path):
    root = _write_config(tmp_path / "f", (
        "private_wiki:\n  enabled: true\n  profile: consultabile\n"
        "  egress_guard: {mode: warn}\n  expose: {mcp: true, graph: true}\n"
    ))
    cfg = pwc.load(root)
    assert cfg.enabled is True
    assert cfg.egress_mode == "block"
    assert not any(cfg.expose.values())
    assert cfg.allow_private_query is True and cfg.allow_save_private is False
    assert len(cfg.warnings) == 2


def test_custom_lets_choose(tmp_path):
    root = _write_config(tmp_path / "f", (
        "private_wiki:\n  enabled: true\n  profile: custom\n"
        "  egress_guard: {mode: warn}\n  expose: {mcp: true}\n"
    ))
    cfg = pwc.load(root)
    assert cfg.egress_mode == "warn"
    assert cfg.expose["mcp"] is True
    assert cfg.allow_save_private is True
    assert any("warns and does not block" in w for w in cfg.warnings)
    assert any("no effect in the first increment" in w for w in cfg.warnings)


def test_path_expands_home_and_factory_id(tmp_path, monkeypatch):
    """AC4: `~` via Path.home(), `<factory_id>` substituted, no hard-wired separator."""
    monkeypatch.setattr(pwc.Path, "home", classmethod(lambda cls: tmp_path / "home"))
    root = _write_config(tmp_path / "f", (
        "private_wiki:\n  enabled: true\n  profile: consultabile\n  factory_id: fabbrica-x\n"
    ))
    assert pwc.load(root).resolve_path() == tmp_path / "home" / ".factory-private" / "fabbrica-x"


def test_backslash_template_is_split_too(tmp_path, monkeypatch):
    monkeypatch.setattr(pwc.Path, "home", classmethod(lambda cls: tmp_path / "home"))
    got = pwc.expand_path("~\\.factory-private\\<factory_id>\\", "f1", tmp_path)
    assert got == tmp_path / "home" / ".factory-private" / "f1"


def test_relative_path_lands_in_repo_root(tmp_path):
    """A relative path resolves inside the repo: the lint check (TSK-1388) reports it."""
    assert pwc.expand_path("wiki/private", "f1", tmp_path) == tmp_path / "wiki" / "private"


def test_factory_id_with_separator_is_rejected(tmp_path):
    with pytest.raises(pwc.ProfileError, match="factory_id"):
        pwc.expand_path("~/x/<factory_id>", "../evil", tmp_path)


def test_factory_id_is_the_main_checkout_name_in_a_worktree(tmp_path):
    main = tmp_path / "fabbrica-principale"
    main.mkdir()
    run = lambda *a, cwd=main: subprocess.run(  # noqa: E731
        ["git", *a], cwd=cwd, check=True, capture_output=True)
    run("init", "-q")
    run("-c", "user.email=x@example.invalid", "-c", "user.name=collega X",
        "commit", "-q", "--allow-empty", "-m", "init")
    wt = tmp_path / "altro-nome"
    run("worktree", "add", "-q", "--detach", str(wt))
    assert pwc._derive_factory_id(main) == "fabbrica-principale"
    assert pwc._derive_factory_id(wt) == "fabbrica-principale"


def test_cli_json(tmp_path):
    out = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools/private_wiki/config.py"), "--root", str(REPO_ROOT), "--json"],
        capture_output=True, text=True, check=True,
    )
    assert '"enabled": false' in out.stdout
