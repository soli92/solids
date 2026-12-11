"""Knowledge department, "documents" shape: pages per status, latest touched pages, relations.

No second wiki parser: the computation of the pages and edges is that of the knowledge graph
(`visual.graph.Graph`, which in turn loads `tools/graph/build_graph.py`).
The latest touched pages are read from `wiki/log.md`: the most recent entries, and the pages
that each one cites (`[[slug]]` or `wiki/...md`) and that exist in the graph.

What it does NOT say:
- the edges have no date of their own: their age is that of the graph construction
  (`data.relations.age_seconds`), not that of the last modification of a relation;
- a page cited in a log entry is "touched" according to the log, not according to git.

Cost: the whole graph is built in ~1.5 s on the real repo (measure in `visual/graph.py`).
The graph is the dashboard's, registered per root (`visual.graph.graph_for_root`): a
single instance per process, with its cache per fingerprint.
"""
from __future__ import annotations

import pathlib
import re
import time

from visual.graph_source import SOURCE as GRAPH_SOURCE

DEPARTMENT = "conoscenza"
SHAPE = "documenti"
SOURCE = f"{GRAPH_SOURCE} + wiki/log.md"
CAPABILITY = "grafo_conoscenza"

#: Beyond this age of the last log entry the datum is "stale".
STALE_AFTER_S = 14 * 24 * 3600
#: How many recent log entries are considered and how many recent pages are reported.
LOG_ENTRIES = 8
RECENT_PAGES = 10
STATES = ("draft", "review", "approved")

SEVERITY_RULE = ("tutte le letture di questo reparto hanno gravità «info» (default dichiarato, "
                 "provvisorio): pagine e relazioni descrivono lo stato della wiki, non un guasto")

_HEADING = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] .*$", re.M)
_WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
_PATH = re.compile(r"wiki/[A-Za-z0-9_./-]+\.md")


def _answer(status, reason=None, data_at=None, readings=None, data=None) -> dict:
    return {"department": DEPARTMENT, "shape": SHAPE, "source": SOURCE, "status": status, "reason": reason,
            "data_at": data_at,
            "age_seconds": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "readings": readings or [], "data": data or {}, "severity_rule": SEVERITY_RULE}


def _capability_enabled(root: pathlib.Path) -> "tuple[bool | None, str | None]":
    """(enabled, reason). `None` = unreadable config. Absent block = off."""
    try:
        text = (root / "factory.config.yaml").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return None, f"factory.config.yaml non leggibile ({type(e).__name__}: {e})"
    block = None
    for line in text.splitlines():
        if line[:1].isalpha():
            block = line.split(":")[0]
        elif block == CAPABILITY and re.match(r"\s+enabled:\s*true\b", line):
            return True, None
    return False, None


def _graph(root: pathlib.Path) -> "Graph":
    # Late import: `visual.graph` imports `visual.collectors`, which imports this module.
    from visual.graph import graph_for_root

    return graph_for_root(root)


def _log_entries(text: str) -> list:
    """Entries in file order, with date: [(date_epoch, heading, body)]."""
    matches = list(_HEADING.finditer(text))
    entries = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        try:
            epoch = time.mktime(time.strptime(m.group(1), "%Y-%m-%d"))
        except ValueError:
            continue
        entries.append((epoch, m.group(0), text[m.end():end]))
    return entries


def _resolve(body: str, nodes: dict, by_name: dict) -> list:
    """Ids of the graph's wiki pages cited in the body; an ambiguous name is not guessed."""
    found = []
    for p in _PATH.findall(body):
        if p in nodes:
            found.append(p)
    for s in _WIKILINK.findall(body):
        ids = by_name.get(s.strip().lower().removesuffix(".md"), [])
        if len(ids) == 1:
            found.append(ids[0])
    return list(dict.fromkeys(p for p in found if p != "wiki/log.md"))


def read(root: pathlib.Path, graph: "Graph | None" = None) -> dict:
    """`graph`: the instance already held by the dashboard (`Dashboard.graph`), to avoid building the
    graph twice (14 s cold on the real repo on 2026-11-23). Without it, the one registered per root."""
    try:
        return _read(pathlib.Path(root), graph)
    except Exception as e:   # noqa: BLE001 — a failure is a datum, not an exception
        return _answer("non_osservabile", f"{type(e).__name__}: {e}")


def _read(root: pathlib.Path, graph: "Graph | None" = None) -> dict:
    enabled, reason = _capability_enabled(root)
    if enabled is None:
        return _answer("non_osservabile", reason)
    if not enabled:
        return _answer("spenta", f"`{CAPABILITY}.enabled` non è true in factory.config.yaml: "
                                 "il grafo della conoscenza è spento, non guasto")
    reading = (graph or _graph(root)).read()
    if not reading.available:
        return _answer("non_osservabile", f"grafo della conoscenza non costruibile: {reading.reason}")
    index = reading.value
    nodes = index["nodes"]
    wiki = {i: n for i, n in nodes.items() if n.get("tipo") == "wiki"}

    per_status = {s: sum(1 for n in wiki.values() if n.get("status") == s) for s in STATES}
    per_status["non_dichiarato"] = len(wiki) - sum(per_status.values())
    edges = [a for items in index["outgoing"].values() for a in items]
    relations = {
        "total": len(edges),
        "by_origin": {o: sum(1 for a in edges if a.get("origin") == o)
                      for o in sorted({a.get("origin") for a in edges})},
        "unresolved": sum(1 for a in edges if a.get("resolution") in ("unresolved-path", "id-kanban")),
        "age_seconds": round(reading.age_seconds(), 1),
        "built_in_s": reading.detail.get("built_in_s"),
        "age_note": "età della costruzione del grafo: i collegamenti non hanno una data propria",
    }

    try:
        log_text = (root / "wiki" / "log.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return _answer("non_osservabile", f"wiki/log.md non leggibile ({type(e).__name__}: {e}); "
                                          "le pagine per stato e le relazioni non si mostrano senza di esso")
    entries = _log_entries(log_text)
    if not entries:
        return _answer("non_osservabile", "wiki/log.md senza voci datate (`## [AAAA-MM-GG] ...`)")

    by_name: dict = {}
    for i in wiki:
        by_name.setdefault(i.rsplit("/", 1)[-1][:-3].lower(), []).append(i)
    recent = sorted(entries, key=lambda v: v[0])[-LOG_ENTRIES:][::-1]   # most recent first
    readings, seen = [], set()
    for epoch, heading, body in recent:
        for page in _resolve(body, wiki, by_name):
            if page in seen or len(readings) >= RECENT_PAGES:
                continue
            seen.add(page)
            readings.append({"text": heading, "agent": None, "source": "wiki/log.md",
                             "severity": "info", "data_at": epoch,
                             "age_seconds": round(max(0.0, time.time() - epoch), 1),
                             "page": page, "title": wiki[page].get("titolo"),
                             "page_status": wiki[page].get("status")})
    latest = max(v[0] for v in entries)
    data = {"pages_total": len(wiki), "pages_by_status": per_status, "relations": relations,
            "log_entries_read": len(recent), "last_log_entry": time.strftime("%Y-%m-%d", time.localtime(latest))}
    age = time.time() - latest
    if age > STALE_AFTER_S:
        return _answer("stantia", f"l'ultima voce di wiki/log.md ha più di {STALE_AFTER_S // 86400} giorni",
                       latest, readings, data)
    return _answer("leggibile", None, latest, readings, data)
