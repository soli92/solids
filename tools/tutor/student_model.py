"""
student_model.py — StudentModel (TSK-357, TSK-358, TSK-359, EP-045 US-162)

Manages the student model lifecycle:
  - loading and saving to JSON (cross-session persistence, AC1)
  - reading and updating the competence nodes
  - topological ordering of the prerequisite DAG with Kahn's algorithm (AC4)
  - spaced repetition SM-2 simplified: schedule_next_review() (TSK-358, AC6)
  - provenance and staleness: update_provenance(), check_staleness(),
    compute_content_hash() (TSK-359, AC3)

Dependencies: Python 3.10+ stdlib only (json, pathlib, datetime, collections, hashlib).
Atomic writing: write to temporary file (.tmp), then rename — avoid corruption.

JSON Schema: Complies with wiki/concepts/student-model-schema.md (TSK-356).


"""

from __future__ import annotations

import hashlib
import json
import os
from collections import deque
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"

# Spaced repetition — simplified SM-2 (TSK-358)
MAX_INTERVAL_DAYS = 30   # upper cap on the review interval (SR-2)
RESET_INTERVAL_DAYS = 1  # intervallo di reset su risposta errata (SR-3)

# Default node compliant with TSK-356 scheme

DEFAULT_NODE: dict[str, Any] = {
    "mastery": 0.0,
    "confidence": 0.0,
    "errors": [],
    "misconceptions": [],
    "next_review": None,  # schedulato da TSK-358
    "source_ref": {"path": "", "version_hash": ""},
    "is_stale": False,
    "prerequisite_ids": [],
}


class StudentModel:
    """Persistent model of the student's competences on a DAG.

    The model is serialized in ``memory/student-model.json`` (or in an
    alternative path) at the end of every session and reloaded at the start
    of the next one.  Each node represents a competence with the fields
    defined in ``DEFAULT_NODE``; the DAG edges live in
    ``node["prerequisite_ids"]``.
    """

    DEFAULT_PATH = "memory/student-model.json"

    # ------------------------------------------------------------------
    # Costruzione
    # ------------------------------------------------------------------

    def __init__(self, path: str | None = None, student_id: str = "default") -> None:
        """Load the model from the file; if absent create an empty model.

        Args:
            path: path to the JSON file (default ``DEFAULT_PATH``).
            student_id: identifier of the student (used only when
                        creating a new model).
        """
        self._path: str = path if path is not None else self.DEFAULT_PATH
        self._student_id: str = student_id
        self._data: dict[str, Any] = {}
        self.load(self._path)

    # ------------------------------------------------------------------
    # Persistence (AC1)

    # ------------------------------------------------------------------

    def load(self, path: str) -> None:
        """Load from a JSON file.  Create an empty structure if the file is absent.

        If ``schema_version`` in the file differs from ``SCHEMA_VERSION``
        log a warning on stderr and proceed without blocking.

        Args:
            path: path to the JSON file to read.
        """
        p = Path(path)
        if not p.exists():
            # Missing file: initialize empty structure

            self._data = {
                "schema_version": SCHEMA_VERSION,
                "student_id": self._student_id,
                "nodes": {},
            }
            return

        with p.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)

        # Validate schema_version
        found_version = raw.get("schema_version", "")
        if found_version != SCHEMA_VERSION:
            import sys
            print(
                f"[StudentModel] WARNING: schema_version '{found_version}' "
                f"!= expected '{SCHEMA_VERSION}' — proseguo senza migrazione.",
                file=sys.stderr,
            )

        self._data = raw

    def save(self, path: str | None = None) -> None:
        """Save the model to a JSON file.

        Create the directory if absent.  Uses an atomic write (write to a
        temporary file with suffix ``.tmp`` in the same directory, then
        ``os.replace``) to avoid corruption in case of interruption.

        Args:
            path: destination path (default ``self._path``).
        """
        target = Path(path if path is not None else self._path)

        # Create directory if absent

        target.parent.mkdir(parents=True, exist_ok=True)

        # Scrittura atomica: tmp → rename (os.replace e' atomico su POSIX e Win)
        tmp_path = target.with_suffix(target.suffix + ".tmp")
        try:
            with tmp_path.open("w", encoding="utf-8") as fh:
                json.dump(self._data, fh, indent=2, ensure_ascii=False)
                fh.write("\n")  # trailing newline for POSIX compatibility
            os.replace(tmp_path, target)
        except Exception:
            # Cleaning the temporary file in case of error

            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    # ------------------------------------------------------------------
    # Accesso ai nodi
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> dict | None:
        """Return the node or ``None`` if absent.

        Args:
            node_id: unique slug of the node (e.g. ``"retrieval-protocol"``).

        Returns:
            Dictionary of the node or ``None``.
        """
        return self._data["nodes"].get(node_id)

    def upsert_node(self, node_id: str, **fields: Any) -> None:
        """Create or update the node with the given fields.

        Existing fields are kept; missing fields are
        initialized from ``DEFAULT_NODE``.

        Args:
            node_id: unique slug of the node.
            **fields: fields to set/update.
        """
        nodes: dict = self._data["nodes"]
        if node_id not in nodes:
            # Create new node from DEFAULT_NODE (deep copy to avoid aliases)

            import copy
            node = copy.deepcopy(DEFAULT_NODE)
            node["id"] = node_id
            nodes[node_id] = node

        # Update only the fields provided

        nodes[node_id].update(fields)

    def update_mastery(self, node_id: str, delta: float) -> float:
        """Update the ``mastery`` of the node applying ``delta`` and clamp ``[0.0, 1.0]``.

        Create the node if absent.  Return the new value.

        Args:
            node_id: unique slug of the node.
            delta: increment/decrement (positive or negative).

        Returns:
            New value of ``mastery`` after clamping.
        """
        if node_id not in self._data["nodes"]:
            self.upsert_node(node_id)

        node = self._data["nodes"][node_id]
        new_mastery = float(node.get("mastery", 0.0)) + delta
        # Clamp [0.0, 1.0]
        new_mastery = max(0.0, min(1.0, new_mastery))
        node["mastery"] = new_mastery
        return new_mastery

    # ------------------------------------------------------------------
    # Prerequisite graph — Kahn's algorithm (AC4)
    # ------------------------------------------------------------------

    def get_prerequisites(self, node_id: str) -> list[str]:
        """Return the flat list of prerequisites in topological order.

        BFS implementation (Kahn's algorithm) on the sub-DAG reachable
        from the prerequisites of ``node_id``.  The node ``node_id`` itself
        is NOT included in the result.

        Args:
            node_id: slug of the destination node.

        Returns:
            Ordered list of prerequisite ``node_id`` (roots first).

        Raises:
            ValueError: if the graph contains cycles.
        """
        # Collects all nodes in the subDAG (transitive prerequisites)

        # excluding node_id from the final result.

        nodes = self._data["nodes"]

        # BFS to collect all the nodes of the subDAG

        visited: set[str] = set()
        queue: deque[str] = deque()

        start_prereqs = nodes.get(node_id, {}).get("prerequisite_ids", [])
        for pid in start_prereqs:
            if pid not in visited:
                visited.add(pid)
                queue.append(pid)

        subdag_nodes: set[str] = set(start_prereqs)
        while queue:
            current = queue.popleft()
            for pid in nodes.get(current, {}).get("prerequisite_ids", []):
                if pid not in subdag_nodes:
                    subdag_nodes.add(pid)
                    queue.append(pid)

        # Kahn's algorithm on the sub-DAG
        # Constructs: in-degree and adj-list only for nodes in the subDAG

        in_degree: dict[str, int] = {n: 0 for n in subdag_nodes}
        adj: dict[str, list[str]] = {n: [] for n in subdag_nodes}

        for n in subdag_nodes:
            for prereq in nodes.get(n, {}).get("prerequisite_ids", []):
                if prereq in subdag_nodes:
                    # prereq → n (prereq must come before n)

                    adj[prereq].append(n)
                    in_degree[n] += 1

        # Initialize the queue with nodes at in-degree 0 (roots)

        kahn_queue: deque[str] = deque(
            sorted(n for n, deg in in_degree.items() if deg == 0)
        )
        topo_order: list[str] = []

        while kahn_queue:
            node = kahn_queue.popleft()
            topo_order.append(node)
            for successor in sorted(adj.get(node, [])):
                in_degree[successor] -= 1
                if in_degree[successor] == 0:
                    kahn_queue.append(successor)

        if len(topo_order) != len(subdag_nodes):
            raise ValueError("ciclo rilevato nel grafo prerequisiti")

        return topo_order

    def topological_order(self, start_node_id: str) -> list[str]:
        """Return the learning path: prerequisites + final node.

        Call ``get_prerequisites()`` and append ``start_node_id`` at the end.

        Args:
            start_node_id: slug of the goal node.

        Returns:
            List ``[prereq_1, ..., prereq_N, start_node_id]``.

        Raises:
            ValueError: if the graph contains cycles.
        """
        prereqs = self.get_prerequisites(start_node_id)
        return prereqs + [start_node_id]

    # ------------------------------------------------------------------
    # Spaced Repetition — simplified SM-2 (TSK-358, AC6)
    # ------------------------------------------------------------------

    def schedule_next_review(
        self,
        node_id: str,
        correct: bool,
        today: date | None = None,
    ) -> str:
        """Compute and set ``next_review`` for the node using a simplified SM-2.

        ALGORITHM:
        - If ``correct=True``:
              interval = max(1, prev_interval * 2)
              interval = min(interval, MAX_INTERVAL_DAYS)   # cap 30 days (SR-2)
              next_review = today + timedelta(days=interval)
        - If ``correct=False``:
              interval = RESET_INTERVAL_DAYS (1)            # reset (SR-3)
              next_review = today + timedelta(days=interval)
              adds an entry to node["errors"]

        INVARIANT SR-1: schedule_next_review(node, correct=True) produces
        a next_review strictly greater than schedule_next_review(node,
        correct=False) on the same date (interval >= 2 vs interval = 1).

        The ``_internal_interval_days`` field (underscore prefix = internal,
        outside the public schema TSK-356) persists the current interval for
        the iterative doubling.  At the first scheduling on a node the starting
        value is 1.

        Args:
            node_id: unique slug of the node.
            correct: ``True`` if the answer is correct, ``False`` otherwise.
            today: reference date (default ``date.today()``); injectable
                   for deterministic tests.

        Returns:
            ``next_review`` as an ISO-8601 string (e.g. ``"2026-07-20"``).
        """
        if today is None:
            today = date.today()

        if node_id not in self._data["nodes"]:
            self.upsert_node(node_id)

        node = self._data["nodes"][node_id]

        if correct:
            prev_interval = int(node.get("_internal_interval_days", 1))
            interval = max(1, prev_interval * 2)
            interval = min(interval, MAX_INTERVAL_DAYS)
        else:
            interval = RESET_INTERVAL_DAYS
            node.setdefault("errors", []).append({
                "timestamp": datetime.now(tz=timezone.utc).isoformat().replace("+00:00", "Z"),
                "description": "risposta errata — ripasso schedulato",
            })

        next_review = today + timedelta(days=interval)
        node["next_review"] = next_review.isoformat()
        node["_internal_interval_days"] = interval

        return next_review.isoformat()

    # ------------------------------------------------------------------
    # Provenance e Staleness (TSK-359, AC3)
    # ------------------------------------------------------------------

    def update_provenance(
        self,
        node_id: str,
        source_path: str,
        content_hash: str,
    ) -> None:
        """Record/update the provenance of the node.

        Sets:
            ``node["source_ref"]["path"]`` = ``source_path``
            ``node["source_ref"]["version_hash"]`` = ``content_hash``
            ``node["is_stale"]`` = ``False``  (just updated, not stale)

        Create the node if it does not exist (via ``upsert_node``).

        Args:
            node_id: unique slug of the node.
            source_path: path to the source (wiki page or codebase file).
            content_hash: MD5 hash of the content at the time of the estimate.
        """
        if node_id not in self._data["nodes"]:
            self.upsert_node(node_id)

        node = self._data["nodes"][node_id]
        node.setdefault("source_ref", {})
        node["source_ref"]["path"] = source_path
        node["source_ref"]["version_hash"] = content_hash
        node["is_stale"] = False

    def check_staleness(
        self,
        source_path: str,
        current_hash: str,
    ) -> list[str]:
        """Compare ``current_hash`` with ``version_hash`` for all the nodes
        that reference ``source_path``.

        For each node with ``source_ref.path == source_path``:
            if ``source_ref.version_hash != current_hash`` → ``is_stale = True``

        Does not call ``save()`` automatically — the caller decides when to save.

        Args:
            source_path: path of the source to check.
            current_hash: current hash (MD5 hex) of the source.

        Returns:
            List of ``node_id`` marked ``is_stale=True`` in this call.
        """
        stale_ids: list[str] = []
        for node_id, node in self._data["nodes"].items():
            source_ref = node.get("source_ref", {})
            if source_ref.get("path") == source_path:
                if source_ref.get("version_hash") != current_hash:
                    node["is_stale"] = True
                    stale_ids.append(node_id)
        return stale_ids

    def compute_content_hash(self, file_path: str) -> str:
        """Compute the MD5 of the file content (freshness comparison, not cryptographic).

        Args:
            file_path: path to the file to hash.

        Returns:
            MD5 hex digest of the file, or ``""`` if the file is absent
            (absent hash = implicitly stale).
        """
        p = Path(file_path)
        if not p.exists():
            return ""
        return hashlib.md5(p.read_bytes()).hexdigest()

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @property
    def student_id(self) -> str:
        """Identificatore dello studente."""
        return self._data.get("student_id", self._student_id)

    @property
    def nodes(self) -> dict[str, Any]:
        """Dizionario ``{node_id: nodo}`` (read-only per reference)."""
        return self._data["nodes"]

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"StudentModel(student_id={self.student_id!r}, "
            f"nodes={len(self.nodes)}, path={self._path!r})"
        )


# ---------------------------------------------------------------------------
# Mini-demo (AC1 roundtrip + AC4 topological_order)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import tempfile

    print("=== StudentModel mini-demo ===\n")

    with tempfile.TemporaryDirectory() as tmp_dir:
        json_path = str(Path(tmp_dir) / "student-model.json")

        # ---- Session 1: create nodes and update mastery ----

        sm1 = StudentModel(path=json_path, student_id="demo-student")

        # Root node (no prerequisites)

        sm1.upsert_node(
            "wiki-structure",
            source_ref={"path": "wiki/concepts/wiki-structure.md", "version_hash": "abc123"},
        )
        # Intermediate node requiring wiki-structure

        sm1.upsert_node(
            "dev-protocol-flow",
            prerequisite_ids=["wiki-structure"],
            source_ref={"path": "wiki/concepts/dev-protocol.md", "version_hash": "def456"},
        )
        # Leaf node requiring dev-protocol-flow

        sm1.upsert_node(
            "dev-handoff-pattern",
            prerequisite_ids=["dev-protocol-flow"],
            source_ref={"path": "wiki/concepts/dev-handoff.md", "version_hash": "ghi789"},
        )

        # Update mastery

        new_m = sm1.update_mastery("wiki-structure", 0.8)
        print(f"[sessione 1] wiki-structure mastery dopo update: {new_m}")

        # Save

        sm1.save()
        print(f"[sessione 1] modello salvato in {json_path}")

        # ---- Session 2: recharge and test persistence (AC1 + AC5) ----
        sm2 = StudentModel(path=json_path)
        node = sm2.get_node("wiki-structure")
        assert node is not None, "nodo wiki-structure non trovato dopo reload"
        assert node["mastery"] == 0.8, f"mastery attesa 0.8, trovata {node['mastery']}"
        print(f"[sessione 2] wiki-structure mastery dopo reload: {node['mastery']} — OK")

        # ---- Ordinamento topologico su DAG a 3 nodi (AC4) ----
        order = sm2.topological_order("dev-handoff-pattern")
        print(f"[AC4] topological_order('dev-handoff-pattern'): {order}")
        assert order == ["wiki-structure", "dev-protocol-flow", "dev-handoff-pattern"], (
            f"ordine topologico errato: {order}"
        )
        print("[AC4] ordine corretto — OK")

        # ---- Rilevazione ciclo ----
        sm2.upsert_node("A", prerequisite_ids=["B"])
        sm2.upsert_node("B", prerequisite_ids=["C"])
        sm2.upsert_node("C", prerequisite_ids=["A"])
        try:
            sm2.topological_order("A")
            raise AssertionError("attesa ValueError per ciclo non sollevata")
        except ValueError as exc:
            print(f"[ciclo] ValueError correttamente sollevata: {exc} — OK")

        # ---- Clamp mastery ----
        v_high = sm2.update_mastery("wiki-structure", 999.0)
        assert v_high == 1.0, f"clamp superiore fallito: {v_high}"
        v_low = sm2.update_mastery("wiki-structure", -999.0)
        assert v_low == 0.0, f"clamp inferiore fallito: {v_low}"
        print(f"[clamp] mastery clamp [0.0, 1.0] — OK (high={v_high}, low={v_low})")

    print("\n=== Tutti i controlli superati ===")
