"""tools/lib/factory_cache.py: path, round-trip, invalidation, cap, switch, fail-open."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import factory_cache as fc  # noqa: E402

K = {"v": 1, "x": "a"}


@pytest.fixture(autouse=True)
def _cache_on(monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    monkeypatch.setattr(fc, "_warned", False)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    return r


def test_cache_dir_in_git_common_dir(repo):
    assert fc.cache_dir("n", root=repo) == (repo / ".git").resolve() / "factory-cache" / "n"


def test_worktree_cache_dir_is_the_clone_one(repo, tmp_path):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@e")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "c"], cwd=repo, env=env, check=True)
    wt = tmp_path / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt)], cwd=repo, check=True)
    assert fc.cache_dir("n", root=wt) == fc.cache_dir("n", root=repo)


def test_cache_dir_outside_git(tmp_path):
    assert fc.cache_dir("n", root=tmp_path) == tmp_path / ".factory-cache" / "n"


def test_round_trip(repo):
    assert fc.read("n", K, root=repo) is None
    assert fc.write("n", K, {"a": [1, 2], "b": "é"}, root=repo) is True
    assert fc.read("n", K, root=repo) == {"a": [1, 2], "b": "é"}
    assert not [p for p in fc.cache_dir("n", root=repo).iterdir() if p.name.startswith(".tmp-")]


def test_key_in_different_order_is_the_same(repo):
    fc.write("n", {"v": 1, "x": "a"}, 7, root=repo)
    assert fc.read("n", {"x": "a", "v": 1}, root=repo) == 7


def test_different_key_misses(repo):
    fc.write("n", K, 1, root=repo)
    assert fc.read("n", {"v": 2, "x": "a"}, root=repo) is None


def test_key_inside_the_file_is_rechecked(repo):
    fc.write("n", K, 1, root=repo)
    f = fc._entry_file("n", K, repo)
    f.write_text('{"chiave": {"v": 9}, "valore": 1}', encoding="utf-8")
    assert fc.read("n", K, root=repo) is None


def test_corrupted_entry_is_none_and_gets_overwritten(repo):
    fc.write("n", K, 1, root=repo)
    fc._entry_file("n", K, repo).write_text("{non json", encoding="utf-8")
    assert fc.read("n", K, root=repo) is None
    assert fc.write("n", K, 2, root=repo)
    assert fc.read("n", K, root=repo) == 2


def test_read_touches_mtime(repo):
    fc.write("n", K, 1, root=repo)
    f = fc._entry_file("n", K, repo)
    os.utime(f, (1000, 1000))
    fc.read("n", K, root=repo)
    assert f.stat().st_mtime > 10000


def test_cap_removes_the_oldest_below_80(repo, monkeypatch):
    monkeypatch.setattr(fc, "CAP_BYTES", 1000)
    for i in range(6):
        fc.write("n", {"v": 1, "i": i}, "x" * 200, root=repo)
        os.utime(fc._entry_file("n", {"v": 1, "i": i}, repo), (1000 + i, 1000 + i))
    # each entry weighs ~250 bytes: the cap kicks in during the writes
    fc.write("n", {"v": 1, "i": 6}, "x" * 200, root=repo)
    entries = fc._entries(fc.cache_dir("n", root=repo))
    assert sum(v[1] for v in entries) <= 1000
    assert fc.read("n", {"v": 1, "i": 6}, root=repo) == "x" * 200   # the most recent one stays
    assert fc.read("n", {"v": 1, "i": 0}, root=repo) is None        # the oldest one is gone


def test_off_neither_reads_nor_writes(repo, monkeypatch):
    fc.write("n", K, 1, root=repo)
    monkeypatch.setenv("FACTORY_CACHE", "off")
    assert fc.read("n", K, root=repo) is None
    assert fc.write("n", {"v": 5}, 1, root=repo) is False
    monkeypatch.delenv("FACTORY_CACHE")
    assert fc.read("n", {"v": 5}, root=repo) is None


def test_failed_write_does_not_raise_and_warns_once(repo, capsys):
    base = fc.cache_dir("n", root=repo)
    base.parent.mkdir(parents=True)
    base.parent.chmod(0o500)
    try:
        if os.access(base.parent, os.W_OK):
            pytest.skip("permissions not applicable (root or Windows)")
        assert fc.write("n", K, 1, root=repo) is False
        assert fc.write("n", {"v": 2}, 1, root=repo) is False
    finally:
        base.parent.chmod(0o700)
    assert capsys.readouterr().err.count("factory_cache:") == 1


def test_unserializable_value_does_not_raise(repo):
    assert fc.write("n", K, object(), root=repo) is False


def test_clear_and_status(repo):
    fc.write("a", K, 1, root=repo)
    fc.write("b", K, 1, root=repo)
    assert set(fc.status(root=repo)) == {"a", "b"}
    assert fc.clear("a", root=repo) == 1
    assert set(fc.status(root=repo)) == {"b"}
    assert fc.clear(root=repo) == 1
    assert fc.status(root=repo) == {}


def test_cli(repo, monkeypatch, capsys):
    monkeypatch.setattr(fc, "ROOT", repo)
    fc.write("a", K, 1)
    assert fc.main(["stato"]) == 0
    assert "a: 1 voci" in capsys.readouterr().out
    assert fc.main(["svuota", "a"]) == 0
    assert fc.main(["boh"]) == 2


def test_base_resolved_once_per_root(repo, monkeypatch):
    monkeypatch.setattr(fc, "_BASES", {})
    calls = []
    real = subprocess.run

    def count_calls(*a, **k):
        calls.append(a)
        return real(*a, **k)

    monkeypatch.setattr(fc.subprocess, "run", count_calls)
    for i in range(5):
        fc.write("n", {"v": 1, "i": i}, i, root=repo)
        assert fc.read("n", {"v": 1, "i": i}, root=repo) == i
    assert len(calls) == 1
