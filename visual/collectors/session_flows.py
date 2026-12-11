"""Flows per session — the sequence of sub-agents of each session, from the event store.

Source: `analytics/events/<YYYY-MM>.jsonl` (the same as `flow.py`, whose incremental parser is
reused). A flow = the `sub_agent_dispatched`, `started`, `finished`, `aborted` events with the
same `parent_id`, in `ts` order: sequence of agents, duration, outcome.

Limit declared in the payload: `parent_id` is the SESSION, not the intermediate agent. A
sub-agent launched by a sub-agent appears in the same flow as its parent, in sequence.

The collector assigns no colors (the view chooses them) and invents no edges towards the wiki:
a page appears only if the event names it in `extras.wiki_page` (string or list).
"""
from __future__ import annotations

import re
import time

from visual.collectors.base import Collector, Reading
from visual.collectors.flow import BUDGET_SECONDS, FlowCollector, _ts

LAUNCHES = {"sub_agent_dispatched", "started"}
FINALS = {"finished", "aborted"}
#: Data older than this = stale (declared, not hidden).
STALE_AFTER = 24 * 3600
LIMIT = ("parent_id è la sessione, non l'agente intermedio: un sub-agente lanciato da un "
         "altro sub-agente compare nello stesso flusso, senza gerarchia tra i due")
WIKI_NOTE = "il flusso non nomina pagine della wiki"
LABEL = "Flussi per sessione"


def _hook_disabled(root) -> bool:
    """True only if `analytics.subagent_hook.enabled: false` is explicitly written."""
    try:
        text = (root / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    in_analytics = in_block = False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z_]", line):
            in_analytics = bool(re.match(r"^analytics:\s*(#.*)?$", line))
            in_block = False
            continue
        if not in_analytics:
            continue
        if re.match(r"^  subagent_hook:\s*(#.*)?$", line):
            in_block = True
            continue
        if re.match(r"^  [A-Za-z_]", line):
            in_block = False
            continue
        if in_block:
            m = re.match(r"^\s+enabled:\s*[\"']?(\w+)", line)
            if m:
                return m.group(1).lower() == "false"
    return False


def _is_subagent(event: dict) -> bool:
    """A launch or termination of a SUB-AGENT, not any event with that state.

    `started`/`finished` are also written by other producers: in the real repo, on 2026-11-23,
    31 `session-aggregate`/`finished` rows (session aggregates, not launches). Counting them
    as "launches without parent_id" would give a false reason. A sub-agent event is recognized
    by its type (`task_type: sub-agent`, what the hook writes), by the state
    `sub_agent_dispatched` or by the parent session (`parent_id`).
    """
    if event.get("state") not in LAUNCHES | FINALS:
        return False
    return (event.get("task_type") == "sub-agent" or event.get("state") == "sub_agent_dispatched"
            or bool(event.get("parent_id")))


def _readings(event: dict) -> list[dict]:
    """`extras.letture` (TSK-1261, on-disk key): `[{pagina, ts}]` in order; only the entries with both string fields."""
    extras = event.get("extras")
    raw = extras.get("letture") if isinstance(extras, dict) else None
    if not isinstance(raw, list):
        return []
    return [{"page": x["pagina"], "ts": x["ts"]} for x in raw
            if isinstance(x, dict) and isinstance(x.get("pagina"), str) and isinstance(x.get("ts"), str)]


def _pages(event: dict) -> list[str]:
    extras = event.get("extras")
    raw = extras.get("wiki_page") if isinstance(extras, dict) else None
    if isinstance(raw, str):
        raw = [raw]
    return [p for p in raw if isinstance(p, str) and p.strip()] if isinstance(raw, list) else []


class SessionFlowsCollector(Collector):
    key = "flussi_sessioni"
    source = "analytics/events/*.jsonl"
    title = LABEL
    description = ("Sequenza di sub-agenti per sessione, dagli eventi dell'hook: durata ed esito "
                   "sono quelli registrati, nessun collegamento è dedotto.")

    def __init__(self, root) -> None:
        super().__init__(root)
        self._parser = FlowCollector(root)

    def _unobservable(self, reason: str, status: str = "non_osservabile") -> Reading:
        return Reading(self.key, None, self.source, time.time(), False, reason,
                       detail={"status": status, "limit": LIMIT}, label=LABEL)

    def collect(self) -> list[Reading]:
        if _hook_disabled(self.root):
            return [self._unobservable("spenta: analytics.subagent_hook.enabled è false in "
                                       "factory.config.yaml, nessun evento di sub-agente viene scritto",
                                       "spenta")]
        folder = self.root / "analytics" / "events"
        files = sorted(folder.glob("*.jsonl")) if folder.is_dir() else []
        if not files:
            return [self._unobservable("registro degli eventi assente: analytics/events non contiene file "
                                       "*.jsonl, la registrazione non è mai stata scritta")]
        deadline = time.monotonic() + BUDGET_SECONDS
        events: list[dict] = []
        malformed = 0
        partial = False
        for path in files[-2:]:
            try:
                read, bad, p = self._parser._read_file(path, deadline)
            except OSError as problem:
                return [self._unobservable(f"registro degli eventi illeggibile ({path.name}): {problem}")]
            events += read
            malformed += bad
            partial = partial or p
        if not events:
            return [self._unobservable(f"registro degli eventi illeggibile: {malformed} righe malformate "
                                       "e nessun evento valido")]

        sub = [e for e in events if _is_subagent(e)]
        common = dict(malformed_count=malformed, partial=partial, limit=LIMIT)
        if not sub:
            reason = ("registro degli eventi presente ma senza eventi di sub-agente; possibile causa: "
                      "hook non eseguito dal client")
            return [Reading.ok(self.key, [], self.source, unit="flussi", label=LABEL,
                               empty=f"nessun flusso registrato: {reason}",
                               status="vuoto", reason=reason, **common)]

        without_session = sum(1 for e in sub if not e.get("parent_id"))
        sub = [e for e in sub if e.get("parent_id")]
        if not sub:
            reason = (f"{without_session} eventi di lancio/terminazione senza parent_id: "
                      "senza la sessione non si raggruppano in un flusso")
            return [Reading.ok(self.key, [], self.source, unit="flussi", label=LABEL,
                               empty=f"nessun flusso registrato: {reason}", status="vuoto",
                               reason=reason, without_session=without_session, **common)]
        sub.sort(key=lambda e: str(e.get("ts", "")))
        sessions: dict[str, dict[str, dict]] = {}
        for e in sub:
            agents = sessions.setdefault(e["parent_id"], {})
            a = agents.setdefault(str(e.get("task_id")), {
                "task_id": str(e.get("task_id")), "agent": e.get("actor_id"),
                "launched_ts": None, "finished_ts": None, "outcome": "in_corso",
                "_l": None, "_t": None, "_pages": [], "_readings": []})
            ts, state = e.get("ts"), e.get("state")
            if state in LAUNCHES:
                if a["launched_ts"] is None:
                    a["launched_ts"], a["_l"] = ts, _ts(ts)
                a["finished_ts"], a["_t"], a["outcome"] = None, None, "in_corso"  # relaunch
            else:
                a["finished_ts"], a["_t"], a["outcome"] = ts, _ts(ts), state
            for p in _pages(e):
                if p not in a["_pages"]:
                    a["_pages"].append(p)
            a["_readings"] += _readings(e)

        flows = []
        for sid, agents in sessions.items():
            ordered = sorted(agents.values(), key=lambda a: (a["_l"] is None, a["_l"] or 0.0))
            for a in ordered:
                a["duration_seconds"] = (round(a["_t"] - a["_l"], 3)
                                         if a["_t"] is not None and a["_l"] is not None else None)
                # TSK-1261: pages and readings per agent (the gap declared in TSK-1120), only paths and times
                a["wiki_pages"] = list(a["_pages"])
                a["readings"] = list(a["_readings"])
            starts = [a["_l"] for a in ordered if a["_l"] is not None]
            ends = [a["_t"] for a in ordered if a["_t"] is not None]
            outcomes = {a["outcome"] for a in ordered}
            outcome = ("aborted" if "aborted" in outcomes else "in_corso" if "in_corso" in outcomes
                       else "finished")
            pages = []
            for a in ordered:
                pages += [p for p in a["_pages"] if p not in pages]
            flows.append({
                "session": sid,
                "sequence": [a["agent"] for a in ordered],
                "agents": [{k: v for k, v in a.items() if not k.startswith("_")} for a in ordered],
                "start_ts": min((a["launched_ts"] for a in ordered if a["launched_ts"]), default=None),
                "end_ts": max((a["finished_ts"] for a in ordered if a["finished_ts"]), default=None),
                "duration_seconds": (round(max(ends) - min(starts), 3)
                                     if starts and ends and outcome != "in_corso" else None),
                "outcome": outcome,
                "wiki_pages": pages,
                "wiki_note": None if pages else WIKI_NOTE,
                "_end": max(ends + starts, default=0.0),
            })
        flows.sort(key=lambda f: f["start_ts"] or "")
        latest = max((f.pop("_end") for f in flows), default=0.0) or None
        stale = latest is not None and time.time() - latest > STALE_AFTER
        return [Reading.ok(self.key, flows, self.source, unit="flussi", label=LABEL,
                           empty="nessun flusso registrato", data_at=latest,
                           status="stantia" if stale else "leggibile",
                           reason=(f"ultimo evento oltre {STALE_AFTER // 3600} ore fa"
                                   if stale else None),
                           without_session=without_session, **common)]
