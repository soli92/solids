"""Cost per TSK, epic and department, from the month's event log.

No price is computed here: every amount is the output of `tools/analytics/compute-agentic-cost.py`.
Here the month's events are listed, the tool is called (for a TSK, for an agent, for the total) and
its numbers are summed per epic and per department. What has no TSK or no agent is not attributed
and is counted in events, not in cost: the tool's total is declared apart, because the sum of the
groups does not match it.

The result is recomputed only if the events file changes (modification time and size).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from visual.collectors.base import Reading

TIMEOUT = 10
MAX_ROWS = 10
# Cap on the tool calls for one reading: beyond it, the list is declared truncated.
MAX_CALLS = 60
RE_TSK = re.compile(r"^(?:[A-Z]+-)?TSK-\d+$")
# Served collector id (the frontend and the contract compare it): not renamed.
KEY = "cost_alert.attribuzione"
LABEL = "Costo per task, epica e reparto (mese corrente)"

_CACHE: dict = {}


def sort_rows(rows):
    """The rows of a group from the most expensive, at most `MAX_ROWS`."""
    return sorted(rows, key=lambda r: -r["cost"])[:MAX_ROWS]


def _unavailable(source, reason):
    return Reading.unavailable(KEY, source, reason, label=LABEL)


def _cost(root: Path, filter_: dict, task_id: str | None = None):
    command = [sys.executable, str(root / "tools/analytics/compute-agentic-cost.py"),
               "--filter", json.dumps(filter_)]
    if task_id:
        command += ["--task-id", task_id]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT, cwd=str(root),
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        data = json.loads((done.stdout or "").strip() or "{}")
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError):
        return None
    if done.returncode != 0 or not isinstance(data, dict) or not isinstance(data.get("cost"), (int, float)):
        return None
    return data


def _epics(root: Path, ids: list) -> dict:
    """TSK -> epic, from the `epic:` field of the TSK file in the kanban."""
    found = {}
    base = root / "management" / "kanban"
    # A single pass over the kanban for all the ids, instead of one `rglob` for each.
    wanted = set(ids)
    index: dict = {}
    for f in base.rglob("*.md"):
        if f.stem in wanted:
            index.setdefault(f.stem, []).append(f)
    for i in ids:
        for f in index.get(i, ()):
            try:
                head = f.read_text(encoding="utf-8").split("---", 2)[1]
            except (OSError, IndexError):
                continue
            m = re.search(r"^epic:\s*[\"']?([^\s\"']+)", head, re.M)
            if m:
                found[i] = m.group(1)
                break
    return found


def _agents_and_departments(root: Path):
    from visual.collectors.departments import DepartmentsCollector, _load_departments
    departments = _load_departments()
    try:
        assigned, _, _ = DepartmentsCollector(root)._map(departments)
    except Exception:  # noqa: BLE001 — without the agents map there is no department: it is declared
        return {}, departments
    return {a: s for a, s in assigned.items() if s}, departments


def read(root: Path, source_file: str = "analytics/events/{month}.jsonl") -> Reading:
    month = time.strftime("%Y-%m")
    rel = source_file.format(month=month)
    source = f"{rel} + tools/analytics/compute-agentic-cost.py"
    file = root / rel
    if not file.is_file():
        return _unavailable(source, f"il registro degli eventi di {month} non esiste: nessun evento registrato questo mese")
    st = file.stat()
    signature = (str(file), st.st_mtime, st.st_size)
    if _CACHE.get("signature") == signature:
        return _CACHE["reading"]
    if not (root / "tools/analytics/compute-agentic-cost.py").is_file():
        return _unavailable(source, "lo strumento dei costi non è presente")

    events = []
    try:
        for line in file.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(e, dict):
                events.append(e)
    except OSError:
        return _unavailable(source, f"il registro degli eventi di {month} non è leggibile")
    if not events:
        return _unavailable(source, f"il registro degli eventi di {month} non contiene eventi")

    year, m = (int(x) for x in month.split("-"))
    end = f"{year + (m == 12):04d}-{(m % 12) + 1:02d}-01T00:00:00Z"
    period = {"period": {"from": f"{month}-01T00:00:00Z", "to": end}}
    of_month = [e for e in events if f"{month}-01T" <= str(e.get("ts", "")) < end]
    if not of_month:
        return _unavailable(source, f"nessun evento di {month} nel registro")

    tsk_ids = sorted({e["task_id"] for e in of_month if RE_TSK.match(str(e.get("task_id", "")))})
    n_session = sum(1 for e in of_month if str(e.get("task_id", "")).startswith("session:"))
    n_without_tsk = sum(1 for e in of_month if not RE_TSK.match(str(e.get("task_id", ""))))
    agents, departments = _agents_and_departments(root)
    actors = sorted({e["actor_id"] for e in of_month if e.get("actor_id") in agents})
    n_without_agent = sum(1 for e in of_month if e.get("actor_id") not in agents)

    calls = 0
    truncated = False
    per_tsk, failed = [], []
    for i in tsk_ids:
        if calls >= MAX_CALLS:
            truncated = True
            break
        calls += 1
        d = _cost(root, period, i)
        (per_tsk if d else failed).append({"id": i, "cost": d["cost"]} if d else i)
    per_agent = []
    for a in actors:
        if calls >= MAX_CALLS:
            truncated = True
            break
        calls += 1
        d = _cost(root, {**period, "actor_id": a})
        if d:
            per_agent.append((a, d["cost"]))
    total = _cost(root, period)

    epics = _epics(root, [r["id"] for r in per_tsk])
    per_epic: dict = {}
    for r in per_tsk:
        ep = epics.get(r["id"])
        if ep:
            v = per_epic.setdefault(ep, {"epic": ep, "cost": 0.0, "tsk": 0})
            v["cost"] += r["cost"]
            v["tsk"] += 1
    per_department: dict = {}
    for a, c in per_agent:
        v = per_department.setdefault(agents[a], {"department": departments.get(agents[a], agents[a]), "cost": 0.0, "agents": 0})
        v["cost"] += c
        v["agents"] += 1

    reasons = {}
    if not per_tsk:
        reasons["tsk"] = (f"nessun evento del mese porta il codice di un’attività: {n_session} eventi di sessione"
                          + (f", {n_without_tsk - n_session} di altro tipo" if n_without_tsk > n_session else ""))
    if not per_epic:
        reasons["epic"] = reasons.get("tsk") or "nessuna attività con un’epica sulla lavagna dei compiti"
    if not per_department:
        reasons["department"] = (f"nessun evento del mese ha come autore un agente con un reparto: "
                                 f"{n_without_agent} eventi senza un agente noto")
    reading = Reading.ok(
        KEY, len(per_tsk), source, unit="attività", label=LABEL, data_at=st.st_mtime,
        period=month, events=len(of_month), by_tsk=sort_rows(per_tsk), by_epic=sort_rows(list(per_epic.values())),
        by_department=sort_rows(list(per_department.values())), reasons=reasons,
        unattributed_tsk=n_without_tsk, unattributed_department=n_without_agent,
        total=(total or {}).get("cost"), currency=(total or {}).get("currency"),
        without_cost=failed, truncated=truncated)
    _CACHE.update(signature=signature, reading=reading)
    return reading
