"""Chunk id uniqueness, fence handling in chunk_h2 and SQL filter quoting."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from indexer import chunk_h2, _chunk_md_fence_aware, _sql_quote  # noqa: E402


def _page(body: str, path: str = "concepts/x.md") -> dict:
    return {"path": path, "title": "T", "type": "concept", "status": "active",
            "tags_json": "[]", "raw_body": body}


def _load_update_index():
    spec = importlib.util.spec_from_file_location(
        "update_index_mod", _TOOLS_DIR / "update-index.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_repeated_h2_gets_unique_ids():
    body = "## Esempio\nuno\n\n## Esempio\ndue\n\n## Esempio\ntre\n"
    for fn in (chunk_h2, _chunk_md_fence_aware):
        ids = [c["id"] for c in fn(_page(body))]
        assert ids == ["concepts/x.md#esempio", "concepts/x.md#esempio-2",
                       "concepts/x.md#esempio-3"], fn.__name__


def test_suffix_does_not_collide_with_real_slug():
    body = "## A\nuno\n\n## A\ndue\n\n## A 2\ntre\n"
    ids = [c["id"] for c in chunk_h2(_page(body))]
    assert len(ids) == len(set(ids)) == 3


def test_chunk_h2_respects_fence():
    body = "## Reale\ntesto\n```\n## dentro\nx\n```\nfine\n"
    chunks = chunk_h2(_page(body))
    assert [c["section"] for c in chunks] == ["Reale"]
    assert "## dentro" in chunks[0]["content"]


def test_filters_escape_apostrophe():
    assert _sql_quote("wiki/l'anno.md") == "'wiki/l''anno.md'"
    mod = _load_update_index()
    assert mod._path_filter(["a/l'x.md"]) == "path = 'a/l''x.md'"
    assert mod._path_filter(["a.md", "b'.md"]) == "path IN ('a.md', 'b''.md')"
