"""sync-cursor-runtime.py — COPY / SKIP / CONFLICT / overwrite."""
from __future__ import annotations

import filecmp
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SYNC = ROOT / "tools/adapters/sync-cursor-runtime.py"


def _run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SYNC), *args],
        capture_output=True,
        text=True,
        cwd=cwd or ROOT, encoding="utf-8", errors="replace"
    )


@pytest.fixture
def mini_factory(tmp_path: Path) -> Path:
    f = tmp_path / "wise"
    f.mkdir()
    (f / "factory.config.yaml").write_text(
        'pattern_version: "2.32"\nadapters:\n  - name: claude\n    folder: .claude\n    maturity: full\n',
        encoding="utf-8",
    )
    return f


def test_copies_missing_cursor_files(mini_factory: Path):
    r = _run(str(mini_factory), "--meta-source", str(ROOT), "--ensure-adapter")
    assert r.returncode == 0, r.stderr + r.stdout
    assert (mini_factory / ".cursor/commands/run.md").is_file()
    cfg = (mini_factory / "factory.config.yaml").read_text(encoding="utf-8")
    assert "name: cursor" in cfg


def test_conflict_on_customized_file(mini_factory: Path):
    _run(str(mini_factory), "--meta-source", str(ROOT))
    custom = mini_factory / ".cursor/commands/run.md"
    custom.write_text("# customized\n", encoding="utf-8")
    r = _run(str(mini_factory), "--meta-source", str(ROOT))
    assert r.returncode == 2
    assert "CONFLICT" in r.stdout
    assert custom.read_text(encoding="utf-8").startswith("# customized")


def test_overwrite_changed_refreshes(mini_factory: Path):
    _run(str(mini_factory), "--meta-source", str(ROOT))
    custom = mini_factory / ".cursor/commands/run.md"
    custom.write_text("# customized\n", encoding="utf-8")
    canon = ROOT / "adapters/cursor/templates/commands/run.md"
    r = _run(str(mini_factory), "--meta-source", str(ROOT), "--overwrite-changed")
    assert r.returncode == 0, r.stderr
    assert filecmp.cmp(custom, canon, shallow=False)


def test_dev_agents_outside_routing_not_created(mini_factory: Path):
    """EP-119 TSK-1177: an absent `<layer>-dev.mdc` is created only with routing agent (Check 4c)."""
    cfg = mini_factory / "factory.config.yaml"
    cfg.write_text(cfg.read_text(encoding="utf-8")
                   + "routing:\n  be: agent\n  fe: human\n  db: human\n  qa: human\n", encoding="utf-8")
    r = _run(str(mini_factory), "--meta-source", str(ROOT))
    assert r.returncode == 0, r.stderr + r.stdout
    rules = mini_factory / ".cursor/rules"
    assert (rules / "be-dev.mdc").is_file()
    for l in ("fe", "db", "qa"):
        assert not (rules / f"{l}-dev.mdc").exists(), l
    assert "SKIP (routing non agent" in r.stdout


def test_existing_dev_agent_stays(mini_factory: Path):
    """A dev-agent that the derived factory already has is not touched: the filter applies only to new files."""
    cfg = mini_factory / "factory.config.yaml"
    cfg.write_text(cfg.read_text(encoding="utf-8") + "routing:\n  fe: human\n", encoding="utf-8")
    rules = mini_factory / ".cursor/rules"
    rules.mkdir(parents=True)
    src = ROOT / "adapters/cursor/templates/rules/fe-dev.mdc"
    (rules / "fe-dev.mdc").write_bytes(src.read_bytes())
    r = _run(str(mini_factory), "--meta-source", str(ROOT))
    assert r.returncode == 0, r.stderr + r.stdout
    assert filecmp.cmp(src, rules / "fe-dev.mdc", shallow=False)
