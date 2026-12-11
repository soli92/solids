"""Dependencies of a node (stage 2 of the knowledge graph). Stdlib only, read only.

The graph has NO second parser: `tools/graph/build_graph.py` builds it, loaded as a library, and the
dashboard keeps it **in memory**. No file is written, anywhere.

The question it answers is the reverse-neighbourhood impact analysis ("who depends on this ADR or
concept?"): one table per node, not a global view.

Provenance and age as for every dashboard datum: the graph is a `Reading`. If the build fails
(library missing, not a git repo, ...) the answer is "not observable" with the reason, never an
empty table that reads as "no dependencies".

Cache: validity is decided by the **fingerprint** of the files read (mtime and size under `wiki/`,
`management/kanban/`, `raw/`, plus HEAD), never by time. The fingerprint is recomputed at most every
`CHECK_SECONDS`. If it changed, the **old graph is served** and a rebuild runs in a thread, one
rebuild at a time; when the build ends it is replaced. Only the very first read (no graph yet) and a
failed read (after `RETRY_SECONDS`) wait for the build. `force=True` always builds, synchronously,
and keeps the outcome; concurrent forcings merge into a single build. One instance per root:
`graph_for_root`.

Build time on the real corpus of this factory (2026-11-18, development machine, three measurements
with `Graph(root).read()`): 1.53-1.60 s for 2637 nodes. It grows with the corpus: every answer
reports `built_in_s`, the value to read in operation.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import threading
import time
import weakref
from pathlib import Path

from visual.collectors.base import Reading
from visual.graph_source import SOURCE

#: At most how often the fingerprint is recomputed (validity is still decided by the fingerprint).
CHECK_SECONDS = 1.0
REFRESH_SECONDS = CHECK_SECONDS   # historical name of the constructor parameter `refresh_seconds`
#: The trees that `tools/graph/build_graph.py` reads (`ALBERI_LETTI`).
FINGERPRINT_TREES = ("wiki", "management/kanban", "raw")
#: After a failure it does not retry on every request: a failing build costs as much as a
#: successful one (git log) and the panel polls repeatedly.
RETRY_SECONDS = 5.0
LIBRARY = Path(__file__).resolve().parents[1] / "tools" / "graph" / "build_graph.py"

#: Text of each resolution (shown to people: stays in Italian). Undeclared edges have no
#: resolution: "n/a".
RESOLUTION_TEXT = {
    "resolved": "fonte trovata",
    "unresolved-path": "percorso non risolto",
    "id-kanban": "id kanban non trovato",
    "placeholder": "segnaposto",
    None: "n/a",
}
SOURCE_FOUND_NOTE = "il file esiste; non verifica che la pagina dica cio' che la fonte dice"
TYPE_ORDER = {"wiki": 0, "kanban": 1, "raw": 2}


def load_library():
    """`build_graph` as a library, from the repo that contains this package."""
    spec = importlib.util.spec_from_file_location("dashboard_build_graph", str(LIBRARY))
    if spec is None or spec.loader is None or not LIBRARY.is_file():
        raise FileNotFoundError("tools/graph/build_graph.py non trovato")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _head(root: Path) -> str:
    """HEAD commit read from git's files (a `git rev-parse` subprocess costs ~0.4 s here).
    Works in a worktree too (`.git` is a file) and with packed refs."""
    try:
        git = root / ".git"
        common = git
        if git.is_file():
            common = git = (root / git.read_text().split(":", 1)[1].strip()).resolve()
            cd = git / "commondir"
            if cd.is_file():
                common = (git / cd.read_text().strip()).resolve()
        text = (git / "HEAD").read_text().strip()
        if not text.startswith("ref:"):
            return text
        ref = text.split(":", 1)[1].strip()
        for base in (git, common):
            f = base / ref
            if f.is_file():
                return f.read_text().strip()
        for line in (common / "packed-refs").read_text().splitlines():
            if line.endswith(" " + ref):
                return line.split()[0]
        return "?"
    except (OSError, IndexError, ValueError):
        return "?"


def fingerprint(root: Path) -> str:
    """Cheap fingerprint of the files the graph is built from: (path, mtime_ns, size) of every
    file under the trees read, plus HEAD. It does not read the file contents."""
    lines = []
    stack = [os.path.join(str(root), a) for a in FINGERPRINT_TREES]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    if e.name.startswith("."):
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    else:
                        st = e.stat()
                        lines.append(f"{e.path}\0{st.st_mtime_ns}\0{st.st_size}")
        except OSError:
            lines.append(f"{d}\0assente")
    lines.sort()
    head = _head(Path(root))
    h = hashlib.sha1("\n".join(lines).encode("utf-8", "replace"))
    h.update(head.encode())
    return h.hexdigest()


_REGISTRY: "weakref.WeakValueDictionary" = weakref.WeakValueDictionary()
_REGISTRY_LOCK = threading.Lock()


def register(root: Path, graph: "Graph") -> "Graph":
    """The dashboard's instance becomes the one of its root (the last registered wins)."""
    with _REGISTRY_LOCK:
        _REGISTRY[str(Path(root))] = graph
    return graph


def graph_for_root(root: Path) -> "Graph":
    """The `Graph` instance of the root: the one registered by the dashboard, or a new registered one."""
    key = str(Path(root))
    with _REGISTRY_LOCK:
        g = _REGISTRY.get(key)
        if g is None:
            g = _REGISTRY[key] = Graph(Path(root))
        return g


class Graph:
    """In-memory graph with age and provenance. Thread-safe: one build at a time;
    a read never waits for a rebuild if a previous graph exists."""

    def __init__(self, root: Path, refresh_seconds: float = CHECK_SECONDS) -> None:
        self.root = Path(root)
        self.refresh_seconds = refresh_seconds   # minimum interval between two fingerprint computations
        self._lock = threading.Lock()          # state: never held during a build
        self._build_lock = threading.Lock()    # serialises the builds
        self._fingerprint = None   # type: str | None  # fingerprint seen when the build started
        self._checked_at = 0.0
        self._in_background = False
        self._thread = None
        self._reading = None   # type: Reading | None
        self._started_at = None  # type: float | None  # start of the last build (monotonic)
        self._map = None      # type: tuple | None  # (reading, projection) of the map

    # -- build ------------------------------------------------------------------------
    def _build(self) -> Reading:
        start = time.monotonic()
        try:
            library = load_library()
            graph, report = library.costruisci(str(self.root))
        except BaseException as problem:   # noqa: BLE001 — SystemExit included: it is a datum
            if isinstance(problem, KeyboardInterrupt):
                raise
            return Reading.unavailable("grafo", SOURCE, f"{type(problem).__name__}: {problem}")
        duration = time.monotonic() - start
        return Reading.ok("grafo", _index(graph, report), SOURCE, unit="pagine",
                          label="Grafo della conoscenza", built_in_s=round(duration, 3))

    def _build_and_store(self, requested: float, force: bool) -> Reading:
        with self._build_lock:
            with self._lock:
                latest = self._reading
            if latest is not None and self._started_at is not None and self._started_at >= requested:
                return latest          # a build started after the request: reuse it
            if latest is not None and not force:
                return latest
            now = time.monotonic()
            signature = fingerprint(self.root)
            self._started_at = now
            reading = self._build()
            with self._lock:
                self._reading, self._fingerprint, self._checked_at = reading, signature, now
            return reading

    def _background(self) -> None:
        """Fingerprint check and, if it changed, rebuild: outside the request."""
        try:
            with self._build_lock:
                with self._lock:
                    seen = self._fingerprint
                now = time.monotonic()
                signature = fingerprint(self.root)
                if signature == seen:
                    return
                self._started_at = now
                reading = self._build()
                with self._lock:
                    self._reading, self._fingerprint = reading, signature
        finally:
            with self._lock:
                self._in_background = False

    def wait_background(self, timeout: "float | None" = None) -> bool:
        """Wait for the running check/rebuild to end (for tests and for whoever wants the updated
        graph). True if nothing is left running."""
        t = self._thread
        if t is not None:
            t.join(timeout)
        return not self._in_background

    def read(self, force: bool = False) -> Reading:
        """`force=True`: always builds, synchronously, and keeps the outcome. A forcing reuses the
        running build only if it **started after** the request (it saw the files as they were when
        forced): whoever forces has probably just changed a file.
        Without force: the kept graph is served; if the fingerprint changed a single rebuild is
        started in a thread and the old one keeps being served until the build ends."""
        requested = time.monotonic()
        if force:
            return self._build_and_store(requested, True)
        with self._lock:
            latest = self._reading
        if latest is None:
            return self._build_and_store(requested, False)
        if not latest.available:
            if latest.age_seconds() >= RETRY_SECONDS:
                return self._build_and_store(requested, True)
            return latest
        with self._lock:
            if self._in_background or requested - self._checked_at < self.refresh_seconds:
                return self._reading
            self._checked_at = requested
            self._in_background = True
            self._thread = threading.Thread(target=self._background, name="graph-check", daemon=True)
            self._thread.start()
            return self._reading

    # -- answers ----------------------------------------------------------------------
    def _base(self, reading: Reading) -> dict:
        base = {"source": reading.source, "read_age_s": round(reading.age_seconds(), 1)}
        if reading.available:
            base.update(observable=True, built_in_s=reading.detail.get("built_in_s"))
        else:
            base.update(observable=False, reason=reading.reason)
        return base

    def search(self, q: str, force: bool = False, offset: int = 0, limit: "int | None" = None) -> dict:
        """Search by id, title or kanban id. **No ceiling**: without `limit` it returns all the
        results. With `limit` (and `offset`) the page is declared: `total` is always the number found,
        `returned` those of this page, `truncated` says whether some are left out."""
        reading = self.read(force)
        answer = self._base(reading)
        answer["q"] = q
        if not reading.available:
            return answer
        needle = q.strip().lower()
        found = []
        if needle:
            for node in reading.value["nodes"].values():
                keys = (node["id"].lower(), (node.get("titolo") or "").lower(),
                        (node.get("kanban_id") or "").lower())
                if any(needle in k for k in keys):
                    exact = needle in (keys[2], keys[1], keys[0])
                    found.append((0 if exact else 1, node["id"], node))
        found.sort(key=lambda t: (t[0], t[1]))
        _, end = _window(len(found), offset, limit)
        answer["results"] = [_brief_node(n) for _, _, n in found[offset:end]]
        answer.update(total=len(found), offset=offset, limit=limit, returned=len(answer["results"]),
                      truncated=end < len(found))
        return answer

    def map(self, force: bool = False) -> dict:
        """Map of the whole wiki corpus: every page, every link between pages.
        The projection is recomputed only when the graph reading changes (same invalidation:
        fingerprint or `force`)."""
        reading = self.read(force)
        answer = self._base(reading)
        if not reading.available:
            return answer
        with self._lock:
            if self._map is None or self._map[0] is not reading:
                self._map = (reading, _project_map(reading.value))
            projection = self._map[1]
        answer.update(projection)
        answer["read_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(reading.observed_at))
        return answer

    def citations(self, node_id: str, force: bool = False, offset: int = 0, limit: "int | None" = None) -> dict:
        """"What it cites" (`cites`, outgoing edges) and "Who cites it" (`cited_by`, incoming edges)
        of a node, one hop, **complete**; each list has its own `total`/`truncated`."""
        reading = self.read(force)
        answer = self._base(reading)
        answer.update(id=node_id, offset=offset, limit=limit)
        if not reading.available:
            return answer
        index = reading.value
        node = index["nodes"].get(node_id)
        if node is None:
            answer["node_found"] = False
            return answer
        answer["node_found"], answer["node"] = True, _brief_node(node)
        for key, incoming in (("cites", False), ("cited_by", True)):
            rows = _neighbours(index, node_id, 1, incoming=incoming)
            _, end = _window(len(rows), offset, limit)
            answer[key] = {"rows": rows[offset:end], "total": len(rows),
                           "returned": len(rows[offset:end]), "truncated": end < len(rows)}
        return answer

    def node(self, node_id: str, hop: int, force: bool = False) -> dict:
        """Incoming and outgoing neighbours at `hop` steps. `node_found: false` if the id does not exist."""
        reading = self.read(force)
        answer = self._base(reading)
        answer["id"], answer["hop"] = node_id, hop
        if not reading.available:
            return answer
        index = reading.value
        node = index["nodes"].get(node_id)
        if node is None:
            answer["node_found"] = False
            return answer
        answer["node_found"] = True
        answer["node"] = _brief_node(node)
        incoming = _neighbours(index, node_id, hop, incoming=True)
        outgoing = _neighbours(index, node_id, hop, incoming=False)
        answer["incoming"], answer["outgoing"] = incoming, outgoing
        answer["counts"] = {"incoming": _count(incoming), "outgoing": _count(outgoing)}
        answer["warning"] = ("fonte trovata: " + SOURCE_FOUND_NOTE)
        return answer


# -- index and traversal (pure functions) ------------------------------------------------

def _index(graph: dict, report: dict) -> dict:
    # `graph` and `report` come from `tools/graph/build_graph.py`: their keys are that tool's.
    nodes = {n["id"]: n for n in graph["nodi"]}
    incoming, outgoing = {}, {}
    for a in graph["archi"]:
        incoming.setdefault(a["target"], []).append(a)
        outgoing.setdefault(a["source"], []).append(a)
    # who must repair an unresolved edge: the same groups as the stage-1 report
    groups = {g["file_citante"]: g for g in report.get("non_risolti", [])}
    return {"nodes": nodes, "incoming": incoming, "outgoing": outgoing, "groups": groups}


def _brief_node(node: dict) -> dict:
    return {"id": node["id"], "title": node.get("titolo") or node["id"], "type": node["tipo"],
            "subtype": node.get("tipo_kanban") or node.get("sezione") or "",
            "status": node.get("status") or ""}


def _row(index: dict, edge: dict, other: str, step: int, via_node) -> dict:
    """A table row: `other` is the node at the other end of the edge."""
    node = index["nodes"].get(other)
    base = _brief_node(node) if node else {"id": other, "title": other, "type": "fuori dal grafo",
                                           "subtype": "", "status": ""}
    resolution = edge["resolution"]
    row = dict(base, step=step, origin=edge["origin"], resolution=resolution,
               resolution_text=RESOLUTION_TEXT.get(resolution, str(resolution)),
               citations=edge["count"], via_node=via_node)
    if resolution == "resolved":
        row["note"] = SOURCE_FOUND_NOTE
    elif edge["origin"] == "declared":
        g = index["groups"].get(edge["source"])
        if g:
            row.update(area=g["area"], citing_status=g["status"], responsible=g["a_chi_spetta"],
                       citing_file=g["file_citante"])
    return row


def _neighbours(index: dict, node_id: str, hop: int, incoming: bool) -> list:
    """Breadth-first visit: every node appears once, at the shortest step. `via_node` is the
    one-step neighbour through which a two-step node is reached (None at one step)."""
    seen = {node_id}
    frontier = [(node_id, None)]  # (node, the node it was reached from)
    rows = []
    adjacency = index["incoming"] if incoming else index["outgoing"]
    for step in range(1, hop + 1):
        following = []
        for current, _ in frontier:
            for edge in adjacency.get(current, ()):
                other = edge["source"] if incoming else edge["target"]
                if other in seen:
                    continue
                seen.add(other)
                rows.append(_row(index, edge, other, step, current if step > 1 else None))
                following.append((other, current))
        frontier = following
    rows.sort(key=lambda r: (r["step"], TYPE_ORDER.get(r["type"], 9), r["subtype"], r["id"]))
    return rows


def _count(rows: list) -> dict:
    by_origin, by_resolution = {}, {}
    for r in rows:
        by_origin[r["origin"]] = by_origin.get(r["origin"], 0) + 1
        if r["resolution"]:
            by_resolution[r["resolution"]] = by_resolution.get(r["resolution"], 0) + 1
    return {"total": len(rows), "by_origin": by_origin, "by_resolution": by_resolution}


def _window(total: int, offset: int, limit: "int | None") -> tuple:
    """(offset, end) of a declared page. Without `limit` the window reaches the end."""
    offset = max(0, offset)
    return offset, total if limit is None else min(total, offset + max(0, limit))


def _project_map(index: dict) -> dict:
    """Only the `wiki/` pages and the edges between pages. Edges towards nodes outside the wiki
    (kanban, raw, commit) or unresolved ones are not drawn: they are counted in `not_drawn`, never
    silently. `edges` is `[source index, target index, citations]` over the `nodes` list."""
    pages = sorted((n for n in index["nodes"].values() if n["tipo"] == "wiki"), key=lambda n: n["id"])
    position = {n["id"]: i for i, n in enumerate(pages)}
    edges, outside, unresolved, total = [], 0, 0, 0
    for n in pages:
        for a in index["outgoing"].get(n["id"], ()):
            total += 1
            if a["target"] in position:
                edges.append([position[n["id"]], position[a["target"]], a["count"]])
            elif a["resolution"] in ("unresolved-path", "placeholder", "id-kanban"):
                unresolved += 1
            else:
                outside += 1
    nodes = [{"id": n["id"], "title": n.get("titolo") or n["id"], "type": n.get("sezione") or "",
              "status": n.get("status") or ""} for n in pages]
    types = {}
    for n in nodes:
        types[n["type"]] = types.get(n["type"], 0) + 1
    return {
        "nodes": nodes, "edges": edges,
        "counts": {"pages": len(nodes), "links": len(edges), "types": types,
                   "not_drawn": {"outside_wiki": outside, "unresolved": unresolved,
                                 "total_outgoing_from_pages": total}},
        "shape": {"nodes": "{id, title, type (sezione di wiki/), status}",
                  "edges": "[indice sorgente, indice bersaglio, citazioni] sull'elenco delle pagine"},
        "flow": "non fornito: i flussi vengono dalle sessioni, non dalla wiki (nessun attributo della pagina)",
    }
