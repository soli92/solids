"""Agent flow — nodes and edges built from the event store.

Source: `analytics/events/<YYYY-MM>.jsonl`, the same as `events.py`. A node is a
`task_id`; an edge goes from `parent_id` to the `task_id` that was launched by it. Edges
are born ONLY from a populated `parent_id`: where the field is missing no kinship is
deduced from time or name, because an invented edge looks like a fact.

Launch = `sub_agent_dispatched` or `started`; termination = `finished`, `aborted`,
`blocked`. "In progress" = a node with a launch and no later termination. A node with
a termination only (e.g. the session summaries) exists but is never "in progress".

Incremental reading: for each file the offset of the last complete line already read is
remembered and only the new bytes are re-read; if the file shrinks it starts over from zero.
"""
from __future__ import annotations

import json
import time
from datetime import datetime

from visual.collectors.base import Collector, Reading

LAUNCHES = {"sub_agent_dispatched", "started"}
TERMINATIONS = {"finished", "aborted", "blocked"}
#: Time cap for the file reading alone, below `deadline_seconds`: beyond it, what has been
#: read is returned, declaring that it is partial.
BUDGET_SECONDS = 1.5


def _ts(raw: object) -> float | None:
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None


class FlowCollector(Collector):
    key = "flusso"
    source = "analytics/events/*.jsonl"
    title = "Flusso degli agenti"
    description = ("Chi ha lanciato chi, ricostruito dal registro degli eventi: compaiono solo i "
                   "lanci registrati con il loro padre, nessuna parentela è dedotta.")

    def __init__(self, root) -> None:
        super().__init__(root)
        # file name -> (offset, valid events, malformed lines)
        self._cache: dict[str, tuple[int, list[dict], int]] = {}

    def _read_file(self, path, deadline: float) -> tuple[list[dict], int, bool]:
        offset, events, bad = self._cache.get(path.name, (0, [], 0))
        if path.stat().st_size < offset:
            offset, events, bad = 0, [], 0
        events = list(events)
        partial = False
        with open(path, "rb") as handle:
            handle.seek(offset)
            while True:
                if time.monotonic() > deadline:
                    partial = True
                    break
                line = handle.readline()
                if not line:
                    break
                if not line.endswith(b"\n"):
                    break  # line being written: it is re-read on the next round
                offset += len(line)
                text = line.decode("utf-8", errors="replace").strip()
                if not text:
                    continue
                try:
                    event = json.loads(text)
                    if not isinstance(event, dict):
                        raise ValueError("not an object")
                    events.append(event)
                except ValueError:
                    bad += 1
        self._cache[path.name] = (offset, events, bad)
        return events, bad, partial

    def collect(self) -> list[Reading]:
        folder = self.root / "analytics" / "events"
        if not folder.is_dir():
            return [Reading.unavailable(self.key, self.source,
                                        "analytics/events non esiste: la registrazione non è mai stata scritta in questo ambiente",
                                        label="Flusso degli agenti")]
        files = sorted(folder.glob("*.jsonl"))
        if not files:
            return [Reading.unavailable(self.key, self.source,
                                        "nessun file di eventi: la registrazione non è mai stata scritta",
                                        label="Flusso degli agenti")]
        deadline = time.monotonic() + BUDGET_SECONDS
        events: list[dict] = []
        malformed = 0
        partial = False
        for path in files[-2:]:
            read, bad, p = self._read_file(path, deadline)
            events += read
            malformed += bad
            partial = partial or p
        if not events:
            return [Reading.unavailable(self.key, self.source,
                                        f"{malformed} righe malformate e nessun evento valido",
                                        label="Flusso degli agenti")]

        events.sort(key=lambda e: str(e.get("ts", "")))
        nodes: dict[str, dict] = {}
        for e in events:
            task = e.get("task_id")
            if not task:
                continue
            node = nodes.setdefault(task, {"id": task, "agent": e.get("actor_id"),
                                           "parent": None, "launched": False, "terminated": False,
                                           "status": None, "ts": None, "_ts": None})
            state = e.get("state")
            if e.get("parent_id"):
                node["parent"] = e["parent_id"]
            if state in LAUNCHES:
                node["launched"], node["terminated"] = True, False  # a relaunch reopens
            elif state in TERMINATIONS:
                node["terminated"] = True
            node["status"], node["ts"] = state, e.get("ts")
            node["_ts"] = _ts(e.get("ts"))

        node_list = []
        for n in nodes.values():
            n["in_progress"] = n["launched"] and not n["terminated"]
            node_list.append({k: v for k, v in n.items() if k not in ("_ts", "launched", "terminated")})
        edges = [{"from": n["parent"], "to": n["id"], "parent_in_log": n["parent"] in nodes,
                  "ts": n["ts"]} for n in nodes.values() if n["parent"]]
        launches = sum(1 for n in nodes.values() if n["launched"])
        in_progress = sum(1 for n in node_list if n["in_progress"])
        latest = max((n["_ts"] for n in nodes.values() if n["_ts"]), default=None)
        common = dict(data_at=latest, malformed=malformed, partial=partial)

        readings = [
            Reading.ok("flusso.nodi", node_list, self.source, unit="agenti", label="Agenti nel flusso",
                       empty="nessun agente", launches=launches, **common),
            Reading.ok("flusso.archi", edges, self.source, unit="lanci", label="Chi ha lanciato chi",
                       empty="nessun lancio con padre registrato", **common),
            Reading.ok("flusso.in_corso", in_progress, self.source, unit="agenti",
                       label="Agenti in corso", empty="nessun agente in corso",
                       launches=launches, finished=launches - in_progress, **common),
        ]
        if malformed:
            readings.append(Reading.ok("flusso.malformate", malformed, self.source, unit="righe",
                                       label="Righe malformate"))
        return readings
