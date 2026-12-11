"""Tests of the private-corpus index of tools/wiki-search/fts_index.py (EP-131, TSK-1392)."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools" / "wiki-search"))

import fts_index  # noqa: E402
import searcher  # noqa: E402

pytestmark = pytest.mark.skipif(not fts_index.fts5_available(), reason="SQLite without FTS5")

SENTINEL = "zanzibar quokka lighthouse"


def _repo(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "wiki" / "concepts").mkdir(parents=True)
    (repo / "wiki" / "concepts" / "shared.md").write_text(
        "---\ntitle: Shared\n---\n## Intro\nordinary shared text about indexes\n", encoding="utf-8")
    priv = tmp_path / "priv"
    (priv / "notes").mkdir(parents=True)
    (priv / "notes" / "secret.md").write_text(
        f"---\ntitle: Secret\n---\n## Notes\nnotes from collega X: {SENTINEL}\n", encoding="utf-8")
    return repo, priv


def test_private_index_lives_under_explicit_db_and_corpus(tmp_path):
    repo, priv = _repo(tmp_path)
    db = priv / ".search" / "fts.sqlite"
    info = fts_index.build(priv, db=db, corpus=priv)
    assert db.is_file() and info["pages"] == 1 and info["chunks"] >= 1
    out = fts_index.search(priv, SENTINEL, db=db, corpus=priv)
    assert [r["path"] for r in out["results"]] == ["notes/secret.md"]  # relative to the corpus
    assert out["results"][0]["wiki_section"] == "notes"


def test_explicit_corpus_requires_explicit_db(tmp_path):
    repo, priv = _repo(tmp_path)
    with pytest.raises(ValueError):
        fts_index.build(repo, corpus=priv)
    with pytest.raises(ValueError):
        fts_index.search(repo, SENTINEL, corpus=priv)
    assert not (repo / ".wiki-search").exists()


def test_shared_index_never_holds_private_rows(tmp_path):
    """AC2: the sentinel is in the private index, never in `.wiki-search/`."""
    repo, priv = _repo(tmp_path)
    fts_index.build(priv, db=priv / ".search" / "fts.sqlite", corpus=priv)
    fts_index.build(repo, full=True)
    shared_db = repo / ".wiki-search" / "fts.sqlite"
    assert shared_db.is_file()
    conn = sqlite3.connect(str(shared_db))
    try:
        rows = conn.execute("SELECT count(*) FROM fts WHERE fts MATCH 'zanzibar'").fetchone()[0]
        paths = [r[0] for r in conn.execute("SELECT path FROM pages")]
    finally:
        conn.close()
    assert rows == 0 and paths == ["wiki/concepts/shared.md"]
    assert SENTINEL.encode() not in shared_db.read_bytes()
    # the opposite as well: the private db holds no shared page
    assert fts_index.search(priv, "ordinary shared", db=priv / ".search" / "fts.sqlite",
                            corpus=priv)["results"] == []


def test_default_behaviour_unchanged_without_corpus(tmp_path):
    repo, _ = _repo(tmp_path)
    out = fts_index.search(repo, "ordinary shared")
    assert [r["path"] for r in out["results"]] == ["wiki/concepts/shared.md"]


def test_linear_fallback_scans_only_the_given_root(tmp_path):
    """AC3: the scan sees the corpus only, not the repo that surrounds it."""
    repo, priv = _repo(tmp_path)
    inside = repo / "private-inside"
    inside.mkdir()
    (inside / "x.md").write_text("hello needle-one", encoding="utf-8")
    (repo / "wiki" / "outside.md").write_text("needle-one", encoding="utf-8")
    rows = searcher.linear_scan(inside, "needle-one")
    assert [r["path"] for r in rows] == ["x.md"]
    assert searcher.linear_scan(priv, "needle-one") == []
    assert [r["path"] for r in searcher.linear_scan(priv, "zanzibar")] == ["notes/secret.md"]
    assert searcher.linear_scan(tmp_path / "missing", "zanzibar") == []
