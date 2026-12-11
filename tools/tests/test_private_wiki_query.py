"""Tests of the private query entry point tools/private_wiki/query.py (EP-131, TSK-1394; O4, O7).

They exercise deterministic code: no model, no real home. The private path is an absolute tmp dir.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.private_wiki import query as pq  # noqa: E402

SENTINEL = "zanzibar quokka lighthouse"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True).stdout


def _setup(tmp_path: Path, profile: str = "custom", enabled: bool = True, make_priv: bool = True):
    repo = tmp_path / "repo"
    (repo / "wiki" / "concepts").mkdir(parents=True)
    (repo / "wiki" / "query").mkdir()
    (repo / "wiki" / "concepts" / "shared.md").write_text(
        "---\ntitle: Shared\n---\n## Intro\nordinary shared text\n", encoding="utf-8")
    (repo / "wiki" / "log.md").write_text("# log\n", encoding="utf-8")
    priv = tmp_path / "priv"
    if make_priv:
        (priv / "notes").mkdir(parents=True)
        (priv / "notes" / "secret.md").write_text(
            f"---\ntitle: Secret\n---\n## Notes\nfrom collega X: {SENTINEL}\n", encoding="utf-8")
    (repo / "factory.config.yaml").write_text(
        "pattern_version: '2.50'\nprivate_wiki:\n"
        f"  enabled: {str(enabled).lower()}\n  profile: {profile}\n  path: {priv.as_posix()}\n",
        encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    return repo, priv


def test_o4_standard_query_never_sees_private(tmp_path):
    repo, priv = _setup(tmp_path)
    out = pq.run(SENTINEL, repo)
    assert out["shared"] == [] and "private" not in out
    assert not (priv / ".search").exists()


def test_o4_private_finds_and_cites_private_path_two_lists(tmp_path):
    repo, priv = _setup(tmp_path)
    out = pq.run(SENTINEL, repo, private=True)
    assert out["shared"] == []
    rows = out["private"]
    assert [r["origine"] for r in rows] == ["private"]
    assert rows[0]["citazione"] == str(priv / "notes" / "secret.md")
    assert (priv / ".search" / "fts.sqlite").stat().st_size > 0  # index not empty
    # mixed hit: each list keeps its own ranking and origin
    (priv / "notes" / "also.md").write_text("ordinary shared text again", encoding="utf-8")
    both = pq.run("ordinary shared text", repo, private=True)
    assert {r["origine"] for r in both["shared"]} == {"shared"}
    assert {r["origine"] for r in both["private"]} == {"private"}
    assert not (repo / ".wiki-search").exists()


def test_o4_negative_private_with_missing_path_is_an_error(tmp_path):
    repo, _ = _setup(tmp_path, make_priv=False)
    with pytest.raises(pq.PrivateQueryError, match="not found"):
        pq.run(SENTINEL, repo, private=True)
    assert pq.main([SENTINEL, "--private", "--root", str(repo)]) == 2


def test_profile_gates_private_and_save(tmp_path, capsys):
    repo, _ = _setup(tmp_path, profile="chiuso", enabled=False)
    with pytest.raises(pq.PrivateQueryError, match="--private refused"):
        pq.run(SENTINEL, repo, private=True)
    repo2, _ = _setup(tmp_path / "b", profile="consultabile")
    assert pq.run(SENTINEL, repo2, private=True)["private"]
    with pytest.raises(pq.PrivateQueryError, match="--save-private refused"):
        pq.run(SENTINEL, repo2, private=True, save_private=True)
    with pytest.raises(pq.PrivateQueryError, match="requires --private"):
        pq.run(SENTINEL, repo2, save_private=True)


def test_o7_save_private_writes_only_under_private_path(tmp_path):
    repo, priv = _setup(tmp_path)
    log_before = (repo / "wiki" / "log.md").read_bytes()
    status_before = _git(repo, "status", "--short")
    out = pq.run(SENTINEL, repo, private=True, save_private=True)
    saved = Path(out["saved"])
    assert saved.parent == priv / "query" and saved.is_file()
    text = saved.read_text(encoding="utf-8")
    assert 'derivata_da:\n  - "notes/secret"' in text
    assert _git(repo, "status", "--short") == status_before == ""
    assert (repo / "wiki" / "log.md").read_bytes() == log_before
    assert list((repo / "wiki" / "query").iterdir()) == []
    assert not (repo / ".wiki-search").exists()


def test_o7_without_save_flag_nothing_is_created(tmp_path):
    repo, priv = _setup(tmp_path)
    pq.run(SENTINEL, repo, private=True)
    assert not (priv / "query").exists()
    assert list((repo / "wiki" / "query").iterdir()) == []
    assert _git(repo, "status", "--short") == ""
    pq.run(SENTINEL, repo)
    assert _git(repo, "status", "--short") == ""
