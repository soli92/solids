"""The crawl survives the types that PyYAML really returns (BUG-TSK-505-001, TSK-532).

`tags: [2026-09-02]` is not a list of strings: PyYAML recognizes the ISO-8601 form and
builds a `datetime.date`, which `json.dumps` does not serialize. A single wiki page
with a date among the tags killed the crawl **of the whole index** — and the TSK-505 benchmark
had worked around it with a local copy of the function instead of fixing it.

The test covers all the non-string types, not only dates: `int`, `float` and `bool` have
the same kind of defect, and the day someone writes `tags: [2]` the crawl
would go back to dying for the same reason under another name.
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "tools/wiki-search"))

from indexer import _jsonable, crawl_wiki  # noqa: E402


def test_pyyaml_returns_a_date_not_a_string():
    """The premise of the defect. If it ever fell, the rest of the test would no
    longer be verifying what it believes."""
    yaml = pytest.importorskip("yaml")
    loaded = yaml.safe_load("tags: [2026-09-02, alfa]")
    assert isinstance(loaded["tags"][0], datetime.date)
    with pytest.raises(TypeError):
        json.dumps(loaded["tags"])


def test_jsonable_converts_every_non_string_type():
    converted = _jsonable([datetime.date(2026, 9, 2), "alfa", 3, True, 1.5])
    assert converted == ["2026-09-02", "alfa", "3", "True", "1.5"]
    assert json.dumps(converted)          # ora serializza


def test_strings_are_not_touched():
    """AC3 — no regression on the fields that already worked."""
    originale = ["runbook", "poc", "fase-3a"]
    assert _jsonable(originale) == originale


def test_a_date_among_the_tags_does_not_kill_the_crawl(tmp_path):
    """AC1 + AC2, su un wiki minimo costruito apposta."""
    wiki = tmp_path / "wiki"
    (wiki / "concepts").mkdir(parents=True)
    (wiki / "concepts" / "sana.md").write_text(
        "---\ntitle: Sana\ntype: concept\nstatus: approved\ntags: [alfa, beta]\n---\n\n# Sana\n\nCorpo.\n", encoding="utf-8")
    (wiki / "concepts" / "con-data.md").write_text(
        "---\ntitle: Con data\ntype: concept\nstatus: approved\n"
        "tags: [snapshot, 2026-05-28, 2, true]\n---\n\n# Con data\n\nCorpo.\n", encoding="utf-8")

    pages = {p["path"]: p for p in crawl_wiki(wiki)}
    assert len(pages) == 2, "a defective page must not take the others down with it"
    tags = json.loads(pages["concepts/con-data.md"]["tags_json"])
    assert tags == ["snapshot", "2026-05-28", "2", "True"]
    assert json.loads(pages["concepts/sana.md"]["tags_json"]) == ["alfa", "beta"]


def test_the_real_wiki_gets_indexed():
    """AC2 on the real corpus: that is where the defect showed up."""
    pages = crawl_wiki(REPO_ROOT / "wiki")
    assert len(pages) > 100
    for page in pages:
        json.loads(page["tags_json"])     # every row is valid JSON
