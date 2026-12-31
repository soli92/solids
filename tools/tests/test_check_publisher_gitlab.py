"""
Check 4f (tools/lint/check-publisher.py) with the gitlab provider: accepted, agent and mapping skill
required, no unpublished-active-artifact warnings (gitlab identifies issues by a body marker and never
writes external_id), external_id format still validated. Synthetic factory in a temporary folder.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("check_publisher", _ROOT / "tools" / "lint" / "check-publisher.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)

CONFIG = """kanban_publish:
  provider: {provider}
  target: "grp/proj"
  auth_env: GITLAB_TOKEN
  mode: push-only
  batch_limit: 10
  mapping:
    epic_to: milestone
    story_to: issue-label
    task_to: issue-label
    sprint_to: milestone
"""


def factory(tmp_path: Path, provider: str, with_files: bool = True, external_id: str | None = None) -> Path:
    root = tmp_path / "f"
    (root / "management" / "kanban" / "EP-001" / "US-001").mkdir(parents=True)
    (root / "factory.config.yaml").write_text(CONFIG.format(provider=provider), encoding="utf-8")
    ext = f"external_id: {external_id}\n" if external_id else ""
    (root / "management" / "kanban" / "EP-001" / "EP-001.md").write_text(
        "---\ntype: epic\nid: EP-001\ntitle: \"E\"\nstatus: in_progress\n---\n# E\n", encoding="utf-8")
    (root / "management" / "kanban" / "EP-001" / "US-001" / "TSK-001.md").write_text(
        f"---\ntype: task\nid: TSK-001\nus: US-001\nepic: EP-001\ntitle: \"T\"\nstatus: done\n{ext}---\n# T\n",
        encoding="utf-8")
    if with_files:
        for rel in (f".claude/agents/{provider}-publisher.md", f".claude/skills/{provider}-mapping.md"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("x\n", encoding="utf-8")
    return root


def codes(root: Path) -> list[str]:
    findings, _ = cp.verifica(str(root))
    return sorted(f["codice"] for f in findings)


def test_gitlab_accepted_without_unpublished_warnings(tmp_path):
    assert codes(factory(tmp_path, "gitlab")) == []


def test_gitlab_requires_agent_and_skill(tmp_path):
    assert codes(factory(tmp_path, "gitlab", with_files=False)) == [
        "publisher-agent-missing", "publisher-mapping-missing"]


def test_github_still_warns_unpublished(tmp_path):
    assert "unpublished-active-artifact" in codes(factory(tmp_path, "github"))


def test_gitlab_external_id_format_still_checked(tmp_path):
    assert codes(factory(tmp_path, "gitlab", external_id="gitlab-issue:5")) == ["invalid-external-id-format"]
    assert codes(factory(tmp_path / "b", "gitlab", external_id="gitlab:5")) == []


def test_real_repo_has_gitlab_files():
    assert (_ROOT / ".claude" / "agents" / "gitlab-publisher.md").is_file()
    assert (_ROOT / ".claude" / "skills" / "gitlab-mapping.md").is_file()


def test_comment_after_block_key_is_not_a_value(tmp_path):
    root = factory(tmp_path, "gitlab")
    cfg = root / "factory.config.yaml"
    cfg.write_text(cfg.read_text().replace("  mapping:\n", "  mapping:          # skill gitlab-mapping\n"))
    assert cp.blocco_config(str(root), "kanban_publish")["mapping.epic_to"] == "milestone"
    findings, _ = cp.verifica(str(root))
    assert not [f for f in findings if "invalid-publish-mapping" in str(f)]


def test_publish_entry_in_protocol_template_format(tmp_path):
    root = factory(tmp_path, "gitlab")
    (root / "wiki").mkdir()
    (root / "wiki" / "log.md").write_text(
        "## [2026-12-14 15:50] publish | gitlab (created=5, updated=0)\n**Provider:** gitlab @ grp/proj\n")
    findings, _ = cp.verifica(str(root))
    assert not [f for f in findings if "publish-without-summary" in str(f)]
