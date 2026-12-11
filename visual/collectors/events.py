"""Event store — `analytics/events/<YYYY-MM>.jsonl` (EP-009, ADR-021).

Read-only: the only writer stays `tools/analytics/record-event.sh` (ADR-039 §B).
Malformed lines are counted and declared, not silenced: a parser that ignores
them silently makes broken telemetry look healthy.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from visual.collectors.base import Collector, Reading

RECENT = 12


#: The event store states are an English enumeration of the EP-009 contract. It has to be
#: translated where the datum is born: an Italian page that shows `finished` forces the
#: reader to know the schema to understand the number next to it. The values are UI text.
STATE_LABELS = {"finished": "concluso", "started": "avviato", "blocked": "bloccato",
            "aborted": "interrotto", "wave_started": "wave avviata",
            "wave_completed": "wave conclusa", "sub_agent_dispatched": "sub-agente avviato"}

#: The same in the plural, for the aggregated counts. Two tables and not one because
#: "conclusi 43" and the "concluso" column of a single row want different numbers.
STATE_LABELS_PLURAL = {"finished": "conclusi", "started": "avviati", "blocked": "bloccati",
                    "aborted": "interrotti", "wave_started": "wave avviate",
                    "wave_completed": "wave concluse",
                    "sub_agent_dispatched": "sub-agenti avviati"}


def _short(raw: str | None) -> str:
    """`2026-09-21T15:38:45Z` -> `21/09 15:38`. An ISO timestamp in a cell is
    readable by a machine, not by a person."""
    moment = _parse_ts(str(raw or ""))
    return moment.strftime("%d/%m %H:%M") if moment else str(raw or "—")


def _parse_ts(raw: str) -> datetime | None:
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


class EventStoreCollector(Collector):
    key = "events"
    source = "analytics/events/*.jsonl"
    title = "Attività registrata"
    description = ("Esecuzione formale dei task: ci finisce ciò che passa dal protocollo di "
                   "sviluppo, non tutto il lavoro. Un dato vecchio qui con una sessione "
                   "attiva non è un guasto.")

    def collect(self) -> list[Reading]:
        folder = self._require("analytics/events")
        files = sorted(folder.glob("*.jsonl"))
        if not files:
            return [Reading.unavailable(self.key, self.source,
                                        "nessun file di eventi: la registrazione non è mai stata scritta",
                                        label="Eventi registrati")]

        events: list[dict] = []
        malformed = 0
        for path in files[-2:]:  # current month + previous one
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.strip():
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    malformed += 1

        if not events:
            return [Reading.unavailable(self.key, self.source,
                                        f"{malformed} righe malformate e nessun evento valido")]

        events.sort(key=lambda e: str(e.get("ts", "")))
        latest = events[-1]
        actors = Counter(e.get("actor_id", "?") for e in events)
        states = Counter(e.get("state", "?") for e in events)

        newest = _parse_ts(str(latest.get("ts", "")))
        # `.days` truncates: 47 hours became "ieri". For a label read by a
        # person, rounding is truer than truncating.
        age_days = (round((datetime.now(timezone.utc) - newest).total_seconds() / 86400)
                    if newest else None)
        when = _short(latest.get("ts"))
        if age_days is not None:
            # "1 giorni fa" is the kind of detail that makes a page written to be read
            # by a person look automatic.
            when += (" (oggi)" if age_days == 0
                       else " (ieri)" if age_days == 1
                       else f" ({age_days} giorni fa)")

        latest_at = newest.timestamp() if newest else None
        readings = [
            Reading.ok("events.total", len(events), self.source, unit="eventi",
                       label="Eventi registrati", data_at=latest_at,
                       files=[p.name for p in files], malformed=malformed),
            Reading.ok("events.last_ts", when, self.source, label="Ultimo evento",
                       data_at=latest_at,
                       age_days=age_days, task=latest.get("task_id")),
            Reading.ok("events.by_state",
                       {STATE_LABELS_PLURAL.get(k, k): v for k, v in states.most_common()}, self.source,
                       label="Eventi per stato"),
            Reading.ok("events.top_actors", dict(actors.most_common(6)), self.source,
                       label="Agenti più attivi"),
            # Readable keys: they become the table headings, and a column called `ts`
            # is a variable name shown to a person.
            Reading.ok("events.recent", [
                {"at": _short(e.get("ts")), "task": e.get("task_id"),
                 "agent": e.get("actor_id"),
                 "status": STATE_LABELS.get(e.get("state"), e.get("state")),
                 "type": e.get("task_type")}
                for e in events[-RECENT:][::-1]
            ], self.source, unit="eventi", label="Ultimi eventi"),
        ]
        if malformed:
            readings.append(Reading.ok("events.malformed", malformed, self.source, unit="righe",
                                    label="Righe malformate"))
        return readings
