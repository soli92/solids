"""
tools/tutor/retrieval_tool.py

EP-045 retrieval tool — Phases 2 and 3 of retrieval-protocol.md.

Public API
----------
search_wiki(query, repo_root)           → list[wiki_citation]
search_codebase(query, repo_root)       → list[code_citation]
emit_gap_record(concept, original_query) → gap_record dict
_ep042_enabled(repo_root)               → bool  (semi-public for callers)

Schemas
-------
wiki_citation  = {source: str, section: str, excerpt?: str}
code_citation  = {file: str, function?: str, class?: str}
gap_record     = {concept: str, original_query: str, timestamp: str (ISO-8601 UTC)}

Design
------
- Python 3.10+ stdlib only (subprocess, pathlib, json, re, datetime).
  No external dependencies required.
- ripgrep (`rg`) is used when available in PATH; falls back to `grep -r`.
- All public functions read from filesystem at invocation time.
  No in-process cache between calls (freshness guarantee — retrieval-protocol §Vincoli 1).
- EP-042 branch: when wiki_search.enabled=true in factory.config.yaml, search_wiki
  attempts the wiki-search-protocol CLI first; degrades to grep on any failure (AC6).

[^src: management/kanban/EP-045-capability-formativa/US-160-retrieval-vivo-citato/TSK-348-retrieval-tool-python.md §Technical Specs]
[^src: .claude/skills/retrieval-protocol.md §Fase 2 §Fase 3 §Schemi di citazione]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_RG_CHECKED: bool | None = None  # module-level cache for rg availability


_FTS_INDEX = Path(__file__).resolve().parents[2] / "tools" / "wiki-search" / "fts_index.py"


def _rg_available() -> bool:
    """Return True if ripgrep (rg) is found in PATH. Result is memoised per-process."""
    global _RG_CHECKED
    if _RG_CHECKED is None:
        try:
            r = subprocess.run(
                ["rg", "--version"],
                capture_output=True,
                timeout=5,
            )
            _RG_CHECKED = r.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            _RG_CHECKED = False
    return _RG_CHECKED


def _run_search(
    pattern: str,
    target: str | Path,
    *,
    case_insensitive: bool = True,
    extra_rg_args: list[str] | None = None,
    extra_grep_args: list[str] | None = None,
) -> list[tuple[str, int, str]]:
    """
    Run rg (preferred) or grep on *target* directory/file.

    Returns a list of (filepath, 1-based line_num, matched_text) tuples.
    Returns [] on any error (timeout, command not found, non-zero exit).

    Note: paths in output tuples are as returned by the tool (may be absolute
    or relative depending on how *target* was specified).
    """
    extra_rg_args = extra_rg_args or []
    extra_grep_args = extra_grep_args or []

    if _rg_available():
        cmd = [
            "rg",
            "--line-number",
            "--no-heading",
            "--with-filename",
            "--no-color",
        ]
        if case_insensitive:
            cmd.append("--ignore-case")
        cmd.extend(extra_rg_args)
        cmd.extend([pattern, str(target)])
    else:
        cmd = ["grep", "-rn", "--with-filename"]
        if case_insensitive:
            cmd.append("-i")
        cmd.extend(extra_grep_args)
        cmd.extend([pattern, str(target)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    hits: list[tuple[str, int, str]] = []
    for line in result.stdout.splitlines():
        # Expected format: filepath:line_num:matched_text
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        try:
            hits.append((parts[0], int(parts[1]), parts[2].strip()))
        except ValueError:
            continue
    return hits


def _read_lines(path: str | Path) -> list[str]:
    """Read file and return its lines. Returns [] on any I/O error."""
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _nearest_heading(lines: list[str], line_num: int) -> str:
    """
    Scan backward from line_num (1-based) to find the nearest H2 or H3 heading.
    Falls back to H1 if no H2/H3 is found. Returns "" if no heading exists at all.
    """
    upper = min(line_num - 1, len(lines) - 1)
    for i in range(upper, -1, -1):
        m = re.match(r"^#{2,3}\s+(.+)", lines[i])
        if m:
            return m.group(1).strip()
    # H1 fallback
    for i in range(upper, -1, -1):
        m = re.match(r"^#\s+(.+)", lines[i])
        if m:
            return m.group(1).strip()
    return ""


def _excerpt(lines: list[str], line_num: int, max_chars: int = 200) -> str:
    """
    Build a short excerpt around line_num (1-based), capped at max_chars.
    Collapses consecutive whitespace for readability.
    """
    start = max(0, line_num - 2)  # one line of context before the match
    end = min(len(lines), line_num + 2)  # one line of context after
    raw = " ".join(lines[start:end]).strip()
    text = re.sub(r"\s+", " ", raw)
    return text[:max_chars]


def _nearest_scope(
    lines: list[str],
    line_num: int,
    lookahead: int = 60,
) -> tuple[str | None, str | None]:
    """
    Scan backward up to *lookahead* lines from line_num (1-based) to find the
    innermost enclosing Python `def` / `async def` and `class` declarations.

    Returns (function_name, class_name) — each None if not found.
    Only meaningful for Python source files; for other file types both are None.
    """
    fn_name: str | None = None
    cls_name: str | None = None
    limit = max(0, line_num - lookahead)
    upper = min(line_num - 1, len(lines) - 1)

    for i in range(upper, limit - 1, -1):
        raw = lines[i]
        if fn_name is None:
            m = re.match(r"\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)", raw)
            if m:
                fn_name = m.group(1)
        if cls_name is None:
            m = re.match(r"\s*class\s+([A-Za-z_][A-Za-z0-9_]*)", raw)
            if m:
                cls_name = m.group(1)
        if fn_name and cls_name:
            break

    return fn_name, cls_name


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _flag(content: str, block: str, key: str) -> bool | None:
    """Read `block:` → `  key: true|false` without pyyaml. `None` if absent.

    `None` and `False` are different things: "not declared" and "declared off" lead
    to different messages towards the user, and collapsing them produces the same ambiguity as
    a zero in place of "I do not know".
    """
    idx = content.find(f"{block}:")
    if idx == -1:
        return None
    for line in content[idx + len(block) + 1:].splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if re.match(r"^[A-Za-z_]", line):      # nuova chiave top-level: blocco finito
            break
        m = re.match(rf"\s+{key}\s*:\s*(true|false)", line)
        if m:
            return m.group(1).lower() == "true"
    return None


def retrieval_gate(repo_root: str = ".") -> tuple[bool, str | None]:
    """(semantic retrieval is active, reason if not) — US-175, TSK-675.

    **Double gate.** Semantic retrieval in the tutor sits at the crossing of two
    independent capabilities, and BOTH must be on:

      - `capability_formativa.enabled` — without the tutor there is nobody to query;
      - `wiki_search.enabled` — without an index there is nothing to query;

    plus the integration switch, `capability_formativa.wiki_search_integration`,
    which exists because having the two capabilities on does not imply wanting them connected.

    With the gate closed the tutor behaves **exactly as before this story**: it uses the
    curriculum node content and grep, and does not look for the index. The reason is
    returned and not discarded: a retrieval that does not start without saying why is
    indistinguishable from a retrieval that finds nothing.
    """
    try:
        content = (Path(repo_root) / "factory.config.yaml").read_text(encoding="utf-8")
    except OSError:
        return False, "factory.config.yaml non leggibile"

    integration = _flag(content, "capability_formativa", "wiki_search_integration")
    if integration is not True:
        return False, ("capability_formativa.wiki_search_integration non e' attivo"
                       if integration is False else
                       "capability_formativa.wiki_search_integration non e' dichiarato")

    for block, key, why in (
        ("capability_formativa", "enabled", "la capability formativa e' spenta"),
        ("wiki_search", "enabled", "wiki_search e' spento: nessun indice da interrogare"),
    ):
        if _flag(content, block, key) is not True:
            return False, why
    return True, None


def _ep042_enabled(repo_root: str = ".") -> bool:
    """Compatibility: historical callers read this. Now the double gate answers.

    Before, `wiki_search.enabled` was enough, and the tutor queried the index even with
    the integration declared `false` in the configuration — that is, the flag
    `capability_formativa.wiki_search_integration` governed nothing.
    """
    active, _ = retrieval_gate(repo_root)
    return active


#: Latest degradations of semantic retrieval, in memory. It serves to answer the
#: question "why is the answer poorer than expected", which without this registry
#: has no answer: grep works, so nothing fails and nothing is said.
_DEGRADATIONS: list[dict] = []


def _degradation(reason: str, *, gate: bool = False) -> None:
    _DEGRADATIONS.append({
        "ragione": reason,
        "tipo": "gate-chiuso" if gate else "indice-non-utilizzabile",
        "quando": datetime.now(timezone.utc).isoformat(),
    })
    del _DEGRADATIONS[:-20]


def last_degradation() -> dict | None:
    """The last reason why semantic retrieval was not used. `None` if
    it was used, or if it was never tried."""
    return _DEGRADATIONS[-1] if _DEGRADATIONS else None


def verify_citations(citations_list: list[dict], repo_root: str = ".") -> list[dict]:
    """Discard the citations whose `source` does not exist on disk (US-175, TSK-677).

    A richer but unverifiable answer is worse than a poorer one: the tutor has
    epistemic tags L1/L2/L3 precisely so as not to pass off as knowledge what is inference,
    and a citation that does not resolve is an inference disguised as a source.

    The risk is concrete on the semantic branch: the index may be older than the wiki
    and return **renamed or deleted** pages — and in that case the tutor would cite
    with confidence a file that no longer exists. Grep does not have this problem because it
    reads the disk; the index does, and it is the reason this filter exists.

    The discard is recorded as a degradation: a citation lost in silence makes
    the retrieval look poor instead of the index stale.
    """
    repo_path = Path(repo_root)
    valid, discarded = [], []
    for c in citations_list:
        origin = c.get("source", "")
        if origin and (repo_path / origin).is_file():
            valid.append(c)
        else:
            discarded.append(origin or "<senza source>")
    if discarded:
        _degradation(f"{len(discarded)} citazioni scartate perche' il file non esiste "
                      f"(indice piu' vecchio del wiki?): {', '.join(discarded[:3])}")
    return valid


def search_wiki(query: str, repo_root: str = ".") -> list[dict]:
    """
    Search the wiki/ directory for *query* and return wiki citations.

    Returns a list of wiki_citation dicts (may be empty):
        [{"source": str, "section": str, "excerpt": str}, ...]

    Retrieval strategy (AC6):
    - EP-042 ON  (wiki_search.enabled=true): try wiki-search-protocol CLI via
      subprocess; degrade to grep/rg on any failure.
    - EP-042 OFF (default):                  use rg/grep directly on wiki/.

    Results are deduplicated by (source, section) pair and capped at 10 items.
    Freshness: no cache — filesystem is read at every invocation.
    """
    wiki_dir = Path(repo_root) / "wiki"
    if not wiki_dir.exists():
        return []

    citations: list[dict] = []
    seen: set[tuple[str, str]] = set()  # (source, section) dedup

    def _grep_fallback() -> list[dict]:
        """grep/rg search on wiki/. Used when EP-042 is off or unavailable."""
        nonlocal citations
        hits = _run_search(
            query,
            wiki_dir,
            extra_rg_args=["--glob", "*.md"],
            extra_grep_args=["--include=*.md"],
        )
        results: list[dict] = []
        for filepath, line_num, _ in hits:
            try:
                rel = str(Path(filepath).relative_to(Path(repo_root).resolve()))
            except ValueError:
                rel = filepath

            lines = _read_lines(filepath)
            section = _nearest_heading(lines, line_num)
            key = (rel, section)
            if key in seen:
                continue
            seen.add(key)

            citation: dict = {"source": rel, "section": section}
            ex = _excerpt(lines, line_num)
            if ex:
                citation["excerpt"] = ex
            results.append(citation)
            if len(results) >= 10:
                break
        return results

    active, reason = retrieval_gate(repo_root)
    if active:
        # Gate open — the semantic index is tried, and if it does not answer we degrade to grep
        # DECLARING it. `wiki_search.enabled: true` does not guarantee that the index exists:
        # it must be built with `/wiki-search reindex`, and a tutor that hides the difference makes
        # the corpus look poor when in fact the index is missing (TSK-676).
        try:
            # Same engine as `/query`: fts_index.py (fts5 backend, zero dependencies).
            # The `wiki_search` module invoked before does not exist in the repo: the gate used to open
            # and the tutor always degraded to grep. Index absent → declared, not
            # built: `search` would create it, and a query does not write (R.WS3).
            fts_db = Path(repo_root) / ".wiki-search" / "fts.sqlite"
            if not fts_db.exists():
                raise FileNotFoundError(fts_db)
            result = subprocess.run(
                [
                    sys.executable, str(_FTS_INDEX),
                    "--root", str(Path(repo_root).resolve()),
                    "search", query,
                    "--json",
                    "--top", "5",
                    "--read-only",
                ],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=repo_root, encoding="utf-8", errors="replace"
            )
            if result.returncode == 0 and result.stdout.strip():
                raw = json.loads(result.stdout)
                hits = raw if isinstance(raw, list) else raw.get("results", [])
                for hit in hits:
                    source = hit.get("source") or hit.get("path", "")
                    section = hit.get("section") or hit.get("heading", "")
                    excerpt = (hit.get("excerpt") or hit.get("text", ""))[:200]
                    if not source:
                        continue
                    key = (source, section)
                    if key in seen:
                        continue
                    seen.add(key)
                    citation: dict = {"source": source, "section": section}
                    if excerpt:
                        citation["excerpt"] = excerpt
                    citations.append(citation)
                verified = verify_citations(citations, repo_root)
                if verified:
                    return verified
                if citations:
                    # The index answered, but all the pages it names are gone.
                    # It is not "no result": it is a stale index, and it must be said.
                    _degradation("l'indice ha risposto ma nessuna pagina citata esiste "
                                  "piu': ricostruiscilo con `/wiki-search reindex`")
            _degradation(
                "l'indice semantico non ha restituito risultati utilizzabili")
        except FileNotFoundError:
            _degradation("l'indice non e' stato costruito: `/wiki-search reindex`")
        except subprocess.TimeoutExpired:
            _degradation("l'indice non ha risposto entro 30s")
        except Exception as problem:      # noqa: BLE001 — a failure is a datum
            _degradation(f"{type(problem).__name__}: {problem}")
    elif reason:
        _degradation(reason, gate=True)

    # Gate closed, or open but index unusable: back to grep, which is
    # exactly the behavior before this story (R.WS1, guaranteed fallback).
    return _grep_fallback()


def search_codebase(query: str, repo_root: str = ".") -> list[dict]:
    """
    Search the entire codebase (rooted at repo_root) for *query*.

    Excludes: .git/, node_modules/, __pycache__/, *.pyc.

    Returns a list of code_citation dicts (may be empty):
        [{"file": str, "function": str (opt), "class": str (opt)}, ...]

    For each match the function scans backward up to 60 lines to identify the
    nearest enclosing Python def/class.  For non-Python files both fields are
    absent.  Results are deduplicated by (file, function, class) triple and
    capped at 20 items.

    Freshness: no cache — filesystem is read at every invocation.
    """
    root = Path(repo_root)
    if not root.exists():
        return []

    rg_exclude = [
        "--glob", "!.git",
        "--glob", "!node_modules",
        "--glob", "!__pycache__",
        "--glob", "!*.pyc",
    ]
    grep_exclude = [
        "--exclude-dir=.git",
        "--exclude-dir=node_modules",
        "--exclude-dir=__pycache__",
        "--exclude=*.pyc",
    ]

    hits = _run_search(
        query,
        root,
        extra_rg_args=rg_exclude,
        extra_grep_args=grep_exclude,
    )

    results: list[dict] = []
    seen: set[tuple[str, str | None, str | None]] = set()

    for filepath, line_num, _ in hits:
        try:
            rel = str(Path(filepath).relative_to(root.resolve()))
        except ValueError:
            rel = filepath

        lines = _read_lines(filepath)
        fn_name, cls_name = _nearest_scope(lines, line_num)

        key = (rel, fn_name, cls_name)
        if key in seen:
            continue
        seen.add(key)

        citation: dict = {"file": rel}
        if fn_name:
            citation["function"] = fn_name
        if cls_name:
            citation["class"] = cls_name
        results.append(citation)

        if len(results) >= 20:
            break

    return results


def emit_gap_record(concept: str, original_query: str) -> dict:
    """
    Build a structured gap-record compatible with wiki/gaps.md (append-only format).

    Returns:
        {
            "concept":        str  — concept slug, max 80 chars,
            "original_query": str  — verbatim query text,
            "timestamp":      str  — ISO-8601 UTC, e.g. "2026-07-10T14:00:00Z",
        }

    Does NOT write to wiki/gaps.md.  The caller (tutor agent) is responsible
    for deciding whether and when to append this record to the gaps file.
    """
    ts = datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "concept": concept[:80],
        "original_query": original_query,
        "timestamp": ts,
    }


# ---------------------------------------------------------------------------
# Mini-CLI — for manual testing
# Usage:
#   python3 tools/tutor/retrieval_tool.py wiki "modello epistemico"
#   python3 tools/tutor/retrieval_tool.py code "search_wiki"
#   python3 tools/tutor/retrieval_tool.py gap "modello epistemico"
#   python3 tools/tutor/retrieval_tool.py ep042
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        prog="retrieval_tool.py",
        description=(
            "EP-045 retrieval tool — manual test CLI.\n"
            "Modes: wiki | code | gap | ep042"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "mode",
        choices=["wiki", "code", "gap", "ep042"],
        help=(
            "wiki   — search_wiki(query)\n"
            "code   — search_codebase(query)\n"
            "gap    — emit_gap_record(query, query)\n"
            "ep042  — print _ep042_enabled() result"
        ),
    )
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Search query or concept name (required for wiki/code/gap modes).",
    )
    parser.add_argument(
        "--repo",
        default=".",
        metavar="PATH",
        help="Repository root (default: current directory).",
    )
    args = parser.parse_args()

    if args.mode == "ep042":
        enabled = _ep042_enabled(args.repo)
        print(f"EP-042 (wiki_search.enabled): {enabled}")
        sys.exit(0)

    if not args.query:
        parser.error(f"'query' argument is required for mode '{args.mode}'")

    if args.mode == "wiki":
        output = search_wiki(args.query, args.repo)
    elif args.mode == "code":
        output = search_codebase(args.query, args.repo)
    else:  # gap
        output = emit_gap_record(args.query, args.query)

    print(json.dumps(output, indent=2, ensure_ascii=False))
