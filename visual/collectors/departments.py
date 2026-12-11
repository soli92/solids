"""Departments — the agents grouped by department, with who is in progress and the readings of each.

Three sources, none duplicated:

- **Who belongs to which department**: the `reparto:` field of the frontmatter of
  `.claude/agents/*.md`. Not a document: the map lives in the agents. The list of the eight
  departments (slug -> full name) is `REPARTI` of `tools/lint/check-agent-reparto.py`, imported
  from there and not redefined.
- **Who is in progress**: the event store, through `FlowCollector` (same source and same
  computation as the Flow: launches minus terminations). The parser is not rewritten here.
- **Readings of the department**: those that this collector can declare with its own source
  (an agent in progress). Each reading carries source, age and severity.

PROVISIONAL rules, declared in the payload (`reparti.elenco`, `detail.rules`) and not decided
by the client:

1. dominant datum of a department = the most severe reading, the most recent on a tie;
2. the severity of a reading is assigned by the collector that declares it; for the readings
   that are not coordination ones the declared default is `info`.

No statement that the source does not make: a department without a reading says so with the
words of the rule, not with a zero; an unreadable frontmatter makes the agent "not observable"
with the reason and does not count it in any department.
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

from visual.collectors.base import Collector, MissingSource, Reading
from visual.collectors.flow import FlowCollector

# Severity ids are served values (the frontend compares them): not translated.
SEVERITIES = ("errore", "avviso", "info")
#: Weight for ordering: higher = more severe.
_WEIGHT = {"errore": 3, "avviso": 2, "info": 1}
NO_DEPARTMENT = "senza-reparto"
NO_READING = "Nessuna lettura per questo reparto nelle fonti lette"
#: Beyond this age of the last event, "in progress" is no longer a measure of now.
STALE_AFTER = 24 * 3600

DOMINANT_RULE = ("la lettura più grave, a parità la più recente — provvisoria, "
                 "da confermare dal committente")
SEVERITY_RULE = ("le letture che non sono di coordinamento hanno gravità «info» come default, "
                 "assegnata dal collettore che dichiara la lettura, mai dalla composizione — "
                 "provvisoria, da confermare dal committente")


_LINT = Path(__file__).resolve().parents[2] / "tools" / "lint"


def _load(file_name: str, module_name: str):
    """Loads a lint module from its file: the department-lint file name has a hyphen."""
    spec = importlib.util.spec_from_file_location(module_name, _LINT / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_departments() -> dict:
    """`REPARTI` from the lint file, the only slug -> full name map (never redefined here)."""
    return dict(_load("check-agent-reparto.py", "check_agent_reparto").REPARTI)


_LC: list = []


def _frontmatter(text: str):
    if not _LC:
        _LC.append(_load("lint_comune.py", "lint_comune_reparti"))
    return _LC[0].frontmatter_da_testo(text)


def _reading(text: str, agent: str, source: str, when: float | None,
             severity: str = "info") -> dict:
    """A department reading. The severity is chosen by whoever declares it, here."""
    return {"text": text, "agent": agent, "source": source, "severity": severity,
            "data_at": when,
            "age_seconds": None if when is None else round(max(0.0, time.time() - when), 1)}


def _dominant(readings: list[dict]) -> dict | None:
    """Provisional rule: the most severe, the most recent on a tie (no date = the least recent)."""
    if not readings:
        return None
    return max(readings, key=lambda x: (_WEIGHT[x["severity"]], x["data_at"] or 0.0))


class DepartmentsCollector(Collector):
    key = "reparti"
    source = ".claude/agents/*.md + analytics/events/*.jsonl"
    title = "Reparti"
    description = ("Gli agenti per reparto, dal campo `reparto:` dei loro frontmatter; "
                   "chi è in corso, dal registro degli eventi.")

    def __init__(self, root) -> None:
        super().__init__(root)
        self._flow = FlowCollector(root)   # keeps the incremental reading cache

    # -- agent -> department map ------------------------------------------------
    def _map(self, departments: dict) -> tuple[dict, dict, int]:
        """(agent -> slug|None, agent -> unobservable reason, files read)."""
        directory = self.root / ".claude" / "agents"
        if not directory.is_dir():
            raise MissingSource(".claude/agents non esiste sotto la radice della factory")
        assigned: dict[str, str | None] = {}
        unreadable: dict[str, str] = {}
        files_read = 0
        for f in sorted(directory.glob("*.md")):
            if f.name.upper() == "README.MD":
                continue
            files_read += 1
            name = f.stem
            try:
                fm = _frontmatter(f.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError) as problem:
                unreadable[name] = f"file non leggibile ({type(problem).__name__})"
                continue
            if fm is None:
                unreadable[name] = "frontmatter assente o non chiuso"
                continue
            name = str(fm.get("name") or name)
            value = fm.get("reparto")
            value = value.strip().strip("\"'") if isinstance(value, str) else ""
            # an empty value or one outside the eight is not a department: it goes to "no department",
            # declared, and is not attributed by resemblance
            assigned[name] = value if value in departments else None
        return assigned, unreadable, files_read

    # -- agents in progress, from the flow --------------------------------------
    def _in_progress(self) -> tuple[list[dict] | None, str | None, float | None, str | None]:
        """(agents in progress, unobservability reason, date of the last event, stale reason)."""
        readings = {r.key: r for r in self._flow.read()}
        nodes = readings.get("flusso.nodi")
        if nodes is None or not nodes.available:
            # if the flow cannot read, it returns a single unavailable reading with the reason
            reason = next((r.reason for r in readings.values() if not r.available and r.reason),
                          "registro degli eventi non leggibile")
            return None, reason, None, None
        in_progress = [{"agent": n.get("agent"), "task": n["id"], "ts": n.get("ts")}
                       for n in nodes.value if n.get("in_progress")]
        data_at = nodes.data_at
        stale = None
        if data_at is not None and time.time() - data_at > STALE_AFTER:
            days = int((time.time() - data_at) // 86400)
            stale = (f"l'ultimo evento registrato risale a {days} giorni fa: i lanci senza "
                     "terminazione possono essere conclusi senza che nessuno lo registri")
        if nodes.detail.get("partial"):
            stale = (stale + "; " if stale else "") + "lettura parziale: tempo di lettura esaurito"
        return in_progress, None, data_at, stale

    @staticmethod
    def _sentence(v: dict) -> str:
        running = ("in corso: non osservabile" if v["in_progress"] is None
                   else f"in corso: {v['in_progress']}")
        return f"{v['name']}: {v['agents_count']} agenti, {running}"

    def collect(self) -> list[Reading]:
        departments = _load_departments()
        assigned, unreadable, files_read = self._map(departments)
        in_progress, unobservable, event_date, stale = self._in_progress()
        events_source = FlowCollector.source
        now = time.time()

        per_department: dict[str, list[str]] = {s: [] for s in departments}
        without: list[str] = []
        for agent, slug in assigned.items():
            (per_department[slug] if slug else without).append(agent)

        running_per_agent: dict[str, list[dict]] = {}
        for c in in_progress or []:
            running_per_agent.setdefault(c["agent"], []).append(c)
        # a launch whose actor is not an agent with a valid department ends in "no department"
        unknown = sorted(a for a in running_per_agent
                         if a not in assigned and a not in unreadable)

        def entry(slug: str, name: str, agents: list[str], extra: list[str]) -> dict:
            readings = []
            if in_progress is not None:
                for a in agents + extra:
                    for c in running_per_agent.get(a, []):
                        readings.append(_reading(
                            f"{a} in corso sul task {c['task']} (lanciato, nessuna terminazione registrata)",
                            a, events_source, _ts(c["ts"])))
            counts = {g: sum(1 for x in readings if x["severity"] == g) for g in SEVERITIES}
            n_running = None if in_progress is None else sum(
                len(running_per_agent.get(a, [])) for a in agents + extra)
            result = {
                "slug": slug, "name": name, "agents": sorted(agents),
                "agents_count": len(agents),
                "in_progress": n_running,
                "in_progress_observable": in_progress is not None,
                "in_progress_reason": unobservable if in_progress is None else stale,
                "in_progress_stale": stale is not None,
                "in_progress_scope": "questa factory, registro degli eventi letto: nessun altro ambiente",
                "readings": sorted(readings, key=lambda x: (-_WEIGHT[x["severity"]], -(x["data_at"] or 0))),
                "severity_counts": counts,
                "dominant": _dominant(readings),
                "no_reading": None if readings else (
                    NO_READING if in_progress is not None else
                    f"{NO_READING}: le letture del registro degli eventi non sono osservabili ({unobservable})"),
            }
            return result

        listing = [entry(s, n, per_department[s], []) for s, n in departments.items()]
        without_entry = entry(NO_DEPARTMENT, "Senza reparto", without, unknown)
        without_entry["agents_not_listed"] = unknown
        listing.append(without_entry)

        rules = {"dominant_data": DOMINANT_RULE, "non_coordination_severity": SEVERITY_RULE,
                 "provisional": True, "default_severity": "info", "severity": list(SEVERITIES)}
        common = dict(data_at=event_date)
        out = [
            # `value` is a sentence per department, readable by the generic rendering of the panels;
            # the structured data for the compartment lives in `detail.departments`.
            Reading.ok("reparti.elenco", [self._sentence(v) for v in listing], self.source,
                       unit="reparti", label="Reparti", empty="nessun reparto",
                       departments=listing, rules=rules, agents_read=files_read,
                       agents_with_department=sum(len(v) for v in per_department.values()),
                       agents_without_department=len(without), unobservable=unreadable,
                       in_progress_source=events_source,
                       map_source=".claude/agents/*.md (campo reparto:)",
                       read_at=now, **common),
            # the provisional rules, in sentences: readable also by the generic rendering
            Reading.ok("reparti.regole", [f"Dato dominante: {DOMINANT_RULE}",
                                          f"Gravità: {SEVERITY_RULE}"], self.source,
                       label="Regole provvisorie dei reparti", rules=rules, **common),
        ]
        if unreadable:
            out.append(Reading.unavailable(
                "reparti.agenti_illeggibili", ".claude/agents/*.md",
                "; ".join(f"{a}: {r}" for a, r in sorted(unreadable.items())),
                label="Agenti non osservabili"))
        return out


def _ts(raw: object) -> float | None:
    from visual.collectors.flow import _ts as ts
    return ts(raw)
