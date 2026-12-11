"""Tests of tools/lint/check-private-wiki.py (EP-131: path, links in both directions, submodule node)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "tools" / "lint" / "check-private-wiki.py"
sys.path.insert(0, str(REPO_ROOT))

_spec = importlib.util.spec_from_file_location("check_private_wiki", SCRIPT)
cpw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpw)

GIT_ENV = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "protocol.file.allow=always"]


def git(cwd: Path, *args: str) -> str:
    out = subprocess.run(["git"] + GIT_ENV + ["-C", str(cwd)] + list(args),
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return out.stdout


def make_repo(path: Path, remote: str = "") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    # the fixture config carries the absolute private path: keep it out of the tracked files
    (path / ".git" / "info" / "exclude").write_text("factory.config.yaml\n", encoding="utf-8")
    if remote:
        git(path, "remote", "add", "origin", remote)
    return path


def write_config(root: Path, private: Path, extra: str = "", enabled: bool = True) -> None:
    (root / "factory.config.yaml").write_text(
        "pattern_version: '2.50'\nprivate_wiki:\n"
        f"  enabled: {str(enabled).lower()}\n  profile: custom\n  path: {private.as_posix()}\n" + extra,
        encoding="utf-8")


def commit_all(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "x")


def run_check(root: Path, *flags: str):
    out = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--json"] + list(flags),
                         capture_output=True, text=True)
    return out, json.loads(out.stdout)


def kinds(res) -> list:
    return sorted(f["kind"] for f in res["findings"])


@pytest.fixture
def world(tmp_path):
    """A factory repo and an outside private folder, config written and untracked."""
    root = make_repo(tmp_path / "factory", "https://example.invalid/team/factory.git")
    (root / "wiki").mkdir()
    (root / "wiki" / "shared-page.md").write_text("# shared\n", encoding="utf-8")
    private = tmp_path / "outside" / "corpus"
    private.mkdir(parents=True)
    (private / "secret-topic.md").write_text("# private\n", encoding="utf-8")
    write_config(root, private)
    return root, private


# ----------------------------------------------------------------------- TSK-1388: path

def test_path_inside_repo_is_error(tmp_path):
    root = make_repo(tmp_path / "factory")
    write_config(root, root / "notes" / "corpus")
    out, res = run_check(root, "--strict")
    assert kinds(res) == ["path-inside-repo"]
    assert out.returncode == 1


def test_path_inside_repo_through_symlink_is_error(tmp_path):
    root = make_repo(tmp_path / "factory")
    (root / "hidden").mkdir()
    link = tmp_path / "elsewhere"
    link.symlink_to(root / "hidden", target_is_directory=True)
    write_config(root, link)
    _, res = run_check(root)
    assert "path-inside-repo" in kinds(res)


def test_outside_path_is_clean(world):
    root, _ = world
    out, res = run_check(root, "--strict")
    assert res["findings"] == [] and out.returncode == 0


def test_same_remote_is_warning(world, tmp_path):
    root, private = world
    make_repo(private, "git@example.invalid:team/factory")
    out, res = run_check(root, "--strict")
    assert kinds(res) == ["path-same-remote"]
    assert out.returncode == 0  # a warning does not block


def test_different_remote_is_clean(world):
    root, private = world
    make_repo(private, "https://example.invalid/me/private.git")
    _, res = run_check(root)
    assert res["findings"] == []


def test_egress_warn_is_permanent_warning(world):
    root, private = world
    write_config(root, private, "  egress_guard:\n    mode: warn\n")
    _, res = run_check(root)
    assert kinds(res) == ["egress-guard-warn"]


def test_flag_off_exits_zero_and_says_so(world):
    root, private = world
    write_config(root, root / "inside", enabled=False)
    out = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--strict"],
                         capture_output=True, text=True)
    assert out.returncode == 0 and "spenta" in out.stdout


def test_negative_control_path_check_catches_inside_path(tmp_path, monkeypatch):
    """Without the path check the inside-repo fixture would pass: the oracle depends on it."""
    root = make_repo(tmp_path / "factory")
    write_config(root, root / "corpus")
    assert [f["kind"] for f in cpw.run(root)["findings"]] == ["path-inside-repo"]
    monkeypatch.setattr(cpw, "check_path", lambda *a, **k: [])
    assert cpw.run(root)["findings"] == []


# ----------------------------------------------------------------------- TSK-1395: links (O5)

def test_template_literal_is_not_a_private_path(world):
    root, _ = world
    (root / "doc.md").write_text("Keep it in ~/.factory-private/<factory_id>/ outside.\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert res["findings"] == []


def test_o5_markdown_link_to_private_fails_and_goes_green_without_it(world):
    root, private = world
    doc = root / "wiki" / "page.md"
    doc.write_text(f"see [x]({(private / 'secret-topic.md').as_posix()})\nok\n", encoding="utf-8")
    commit_all(root)
    out, res = run_check(root, "--strict")
    assert [(f["kind"], f["file"], f["line"]) for f in res["findings"]] == [
        ("private-path", "wiki/page.md", 1)]
    assert out.returncode == 1
    doc.write_text("ok\n", encoding="utf-8")
    commit_all(root)
    out, res = run_check(root, "--strict")
    assert res["findings"] == [] and out.returncode == 0


def test_relative_markdown_link_into_private_is_error(world):
    root, private = world
    # private folder sits next to the factory: ../outside/corpus/...
    (root / "doc.md").write_text("[x](../outside/corpus/secret-topic.md#a)\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert kinds(res) == ["link-to-private"]


def test_tilde_form_of_the_private_path_is_error(tmp_path):
    root = make_repo(tmp_path / "factory")
    home = Path.home()
    private = home / ".factory-private-lint-test-unused" / "corpus"
    write_config(root, private)
    (root / "doc.md").write_text("at ~/.factory-private-lint-test-unused/corpus/x.md\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert kinds(res) == ["private-path"]


def test_tilde_prefix_of_a_longer_name_does_not_match(tmp_path):
    root = make_repo(tmp_path / "factory")
    private = Path.home() / ".factory-private-lint-test-unused" / "corpus"
    write_config(root, private)
    (root / "doc.md").write_text("at ~/.factory-private-lint-test-unused/corpus2/x.md\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert res["findings"] == []


def test_wikilink_to_private_only_slug_is_error_shared_slug_is_not(world):
    root, _ = world
    (root / "wiki" / "a.md").write_text("[[secret-topic]] and [[shared-page|alias]]\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert [(f["kind"], f["line"]) for f in res["findings"]] == [("wikilink-to-private", 1)]
    # a slug that exists on both sides is a shared page
    (root / "wiki" / "secret-topic.md").write_text("# shared now\n", encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert res["findings"] == []


def test_output_never_names_the_private_slug_or_path(world):
    root, private = world
    (root / "a.md").write_text(f"[[secret-topic]] {private.as_posix()}\n", encoding="utf-8")
    commit_all(root)
    out, _ = run_check(root)
    assert "secret-topic" not in out.stdout and private.as_posix() not in out.stdout


def test_untracked_file_is_not_scanned(world):
    root, private = world
    commit_all(root)
    (root / "draft.md").write_text(f"{private.as_posix()}\n", encoding="utf-8")
    _, res = run_check(root)
    assert res["findings"] == []


def test_private_to_shared_broken_link_is_warning_only_in_local_report(world):
    root, private = world
    (private / "secret-topic.md").write_text("[gone](wiki/missing.md) [ok](wiki/shared-page.md)\n",
                                             encoding="utf-8")
    _, res = run_check(root)
    assert res["findings"] == []
    out, res = run_check(root, "--local-report", "--strict")
    assert [(f["kind"], f["severity"]) for f in res["findings"]] == [("private-to-shared-broken", "WARNING")]
    assert out.returncode == 0


def test_negative_control_link_check(world, monkeypatch):
    root, private = world
    (root / "a.md").write_text(f"{private.as_posix()}\n", encoding="utf-8")
    commit_all(root)
    assert [f["kind"] for f in cpw.run(root)["findings"]] == ["private-path"]
    monkeypatch.setattr(cpw, "check_links", lambda *a, **k: [])
    assert cpw.run(root)["findings"] == []


# ----------------------------------------------------------------------- TSK-1396: submodule (O6)

def test_o6_real_submodule_add_of_private_repo_fails(world):
    root, private = world
    make_repo(private, "https://example.invalid/me/private.git")
    (private / "n.md").write_text("n\n", encoding="utf-8")
    commit_all(private)
    git(root, "submodule", "add", "-q", str(private), "vendor/notes")
    commit_all(root)
    out, res = run_check(root, "--strict")
    # the local path url is also a private path in a tracked file
    assert kinds(res) == ["gitlink-private", "gitmodules-url-private", "private-path"]
    assert out.returncode == 1


def test_o6_url_only_in_gitmodules_without_gitlink_fails(world):
    root, private = world
    make_repo(private, "https://example.invalid/me/private.git")
    (root / ".gitmodules").write_text(
        '[submodule "notes"]\n\tpath = notes\n\turl = git@example.invalid:me/private\n', encoding="utf-8")
    commit_all(root)
    assert "160000" not in git(root, "ls-files", "-s")
    out, res = run_check(root, "--strict")
    assert [(f["kind"], f["file"], f["line"]) for f in res["findings"]] == [
        ("gitmodules-url-private", ".gitmodules", 3)]
    assert out.returncode == 1


def test_unrelated_submodule_is_clean(world, tmp_path):
    root, private = world
    other = make_repo(tmp_path / "other", "https://example.invalid/team/other.git")
    (other / "f").write_text("f\n", encoding="utf-8")
    commit_all(other)
    git(root, "submodule", "add", "-q", str(other), "vendor/other")
    commit_all(root)
    _, res = run_check(root)
    assert res["findings"] == []


def test_private_without_git_is_matched_by_path(world):
    root, private = world
    (root / ".gitmodules").write_text(
        f'[submodule "n"]\n\tpath = n\n\turl = {private.as_posix()}\n', encoding="utf-8")
    commit_all(root)
    _, res = run_check(root)
    assert kinds(res) == ["gitmodules-url-private", "private-path"]


def test_negative_control_submodule_check(world, monkeypatch):
    root, private = world
    (root / ".gitmodules").write_text(
        f'[submodule "n"]\n\tpath = n\n\turl = {private.as_posix()}\n', encoding="utf-8")
    commit_all(root)
    assert "gitmodules-url-private" in [f["kind"] for f in cpw.run(root)["findings"]]
    monkeypatch.setattr(cpw, "check_submodule", lambda *a, **k: [])
    assert "gitmodules-url-private" not in [f["kind"] for f in cpw.run(root)["findings"]]


def test_master_repo_is_clean_with_flag_off():
    out = subprocess.run([sys.executable, str(SCRIPT), "--strict"], capture_output=True, text=True)
    assert out.returncode == 0
