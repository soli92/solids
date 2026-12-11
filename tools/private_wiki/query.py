#!/usr/bin/env python3
"""Deterministic entry point of `/query --private` (EP-131).

The command runs this module in the main session (the `wiki-query` agent has no shell) and hands
the lists to the agent, or answers from them. Nothing here involves a model, so the read-side
oracles can exercise it directly.

Behaviour:
  * without `--private`: the shared list only, exactly what the shared search gives today;
  * with `--private`: TWO separate lists, every row tagged `origine: shared|private`, never one
    merged ranking. The answer is ephemeral: nothing is written, except the derived index of the
    private corpus under `<path>/.search/` (fts5 only; never `.wiki-search/`);
  * with `--save-private` (profile custom only): the only write is `<path>/query/<slug>.md`, with
    `derivata_da: [private slugs]`. Never `wiki/query/`, never `wiki/log.md`;
  * the private path missing (or the private wiki off) is an explicit error, never zero results.

Profile rules come only from `tools/private_wiki/config.py`.

The shared list reads the shared fts index if it already exists (read-only) and otherwise scans
`<root>/wiki/` linearly; it never builds or touches `.wiki-search/`.

What it does NOT guarantee: that an agent or a person pastes the private rows only where they
belong. The separation is on disk and in the lists; what happens to the answer afterwards is text.

CLI:
    python3 tools/private_wiki/query.py "<question>" [--private] [--save-private]
                                        [--top N] [--root R] [--json]
Exit codes: 0 ok, 2 refused or error (message on stderr).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

_TOOLS = Path(__file__).resolve().parents[1]
for _p in (str(_TOOLS), str(_TOOLS / "wiki-search")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fts_index  # noqa: E402
import searcher  # noqa: E402
from private_wiki import config as pw_config  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = ".search"
INDEX_DB = "fts.sqlite"
SAVE_DIR = "query"
DEFAULT_TOP = 5


class PrivateQueryError(RuntimeError):
    """The request is refused or cannot be served; the message says why."""


def slugify(text: str, limit: int = 60) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:limit].strip("-")
    return slug or "query"


def _shared_list(root: Path, question: str, top: int) -> List[dict]:
    db = fts_index.db_path_for(root)
    rows: List[dict] = []
    if db.is_file() and fts_index.fts5_available():
        try:
            rows = fts_index.search(root, question, top=top, db=db, read_only=True)["results"]
        except Exception:
            rows = []
    if not rows:
        wiki = root / "wiki"
        rows = searcher.linear_scan(wiki, question, top)
        rows = [dict(r, path="wiki/" + r["path"]) for r in rows]
    return [dict(r, origine="shared") for r in rows]


def _private_corpus(cfg: "pw_config.PrivateWikiConfig") -> Path:
    try:
        path = cfg.resolve_path()
    except pw_config.PrivateWikiDisabled as exc:
        raise PrivateQueryError(f"--private refused: {exc}") from exc
    if not path.is_dir():
        raise PrivateQueryError(
            f"private wiki path not found: {path} (nothing was searched; this is an error, "
            "not an empty result)"
        )
    return path


def _private_list(corpus: Path, question: str, top: int) -> List[dict]:
    rows: Optional[List[dict]] = None
    if fts_index.fts5_available():
        db = corpus / INDEX_DIR / INDEX_DB
        # the root argument is never used to resolve a default db: corpus and db are explicit
        rows = fts_index.search(corpus, question, top=top, db=db, corpus=corpus)["results"]
    if rows is None:
        rows = searcher.linear_scan(corpus, question, top)
    return [dict(r, origine="private", citazione=str(corpus / r["path"])) for r in rows]


def run(question: str, root: Path = REPO_ROOT, private: bool = False,
        save_private: bool = False, top: int = DEFAULT_TOP) -> Dict[str, object]:
    root = Path(root)
    if save_private and not private:
        raise PrivateQueryError("--save-private requires --private")
    out: Dict[str, object] = {"domanda": question, "shared": _shared_list(root, question, top)}
    if not private:
        return out
    try:
        cfg = pw_config.load(root)
    except pw_config.ProfileError as exc:
        raise PrivateQueryError(f"private_wiki config error: {exc}") from exc
    if not cfg.allow_private_query:
        raise PrivateQueryError(
            f"--private refused: profile {cfg.profile!r} (enabled: {cfg.enabled}) does not allow "
            "private queries (needs profile consultabile or custom, with the block enabled)"
        )
    if save_private and not cfg.allow_save_private:
        raise PrivateQueryError(
            f"--save-private refused: profile {cfg.profile!r} does not allow saving "
            "(custom profile only)"
        )
    corpus = _private_corpus(cfg)
    out["private"] = _private_list(corpus, question, top)
    if save_private:
        out["saved"] = str(_save(corpus, question, out))
    return out


def _slug_of(path: str) -> str:
    return re.sub(r"\.md$", "", path)


def _save(corpus: Path, question: str, result: Dict[str, object]) -> Path:
    target_dir = corpus / SAVE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    base = slugify(question)
    target = target_dir / f"{base}.md"
    n = 2
    while target.exists():
        target = target_dir / f"{base}-{n}.md"
        n += 1
    derived = [_slug_of(r["path"]) for r in result["private"]]  # type: ignore[index]
    lines = ["---", "type: query", "derivata_da:"]
    lines += [f"  - {json.dumps(s, ensure_ascii=False)}" for s in derived] or ["  []"]
    lines += ["---", "", f"# {question}", ""]
    for label, key in (("Shared pages", "shared"), ("Private pages", "private")):
        lines.append(f"## {label}")
        rows = result[key]  # type: ignore[index]
        if not rows:
            lines.append("- none")
        for r in rows:  # type: ignore[union-attr]
            lines.append(f"- `{r['path']}` — {r['snippet']}")
        lines.append("")
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def format_text(result: Dict[str, object]) -> str:
    lines: List[str] = []
    for key, title in (("shared", "Shared wiki"), ("private", "Private wiki")):
        if key not in result:
            continue
        lines.append(f"## {title} (origine: {key})")
        rows = result[key]  # type: ignore[index]
        if not rows:
            lines.append("(no results)")
        for i, r in enumerate(rows, 1):  # type: ignore[arg-type]
            lines.append(f"{i}. [{r['origine']}] {r.get('citazione') or r['path']} §{r['section']}")
            lines.append(f"   {r['snippet']}")
        lines.append("")
    if "saved" in result:
        lines.append(f"saved: {result['saved']}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("question")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--save-private", action="store_true")
    ap.add_argument("--top", type=int, default=DEFAULT_TOP)
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    try:
        result = run(args.question, Path(args.root), args.private, args.save_private, args.top)
    except PrivateQueryError as exc:
        print(f"[private_wiki] error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else format_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
