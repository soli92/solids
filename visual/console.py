"""The agent console: one time-ordered stream from data the plancia already reads (EP-134, TSK-1404).

ADR-EP134-001 §2: the console is read-only. It composes, from the state returned by
`Dashboard.observe()`, four sources that exist already:

- the events of the turn, from the visual channel timeline (`turn.timeline`);
- the tool calls of the child session running the turn (`write.current_turn.activity`);
- the sub-agents running or finished in the last minutes (panel `subagenti_in_corso`);
- the recent events of the event store (panel `events`, reading `events.recent`).

Every line carries `kind`, `level`, `text`, `source` and `age_seconds`. Every source has a status row:
`ok`, `empty`, `off` (switched off by configuration: never counted as broken) or `broken` (with
its reason). This module reads a dict and returns a dict: it opens no file, an AST test checks it.

Known limit, declared: `events.recent` dates its rows to the minute (`dd/mm HH:MM`, UTC), so an
event store line is placed at the start of its minute.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

#: Lines returned at most, the most recent ones.
MAX_LINES = 200
#: Characters of an artifact shown in its line; the full text is in the conversation (US-506).
ARTIFACT_PREVIEW = 400

# Labels and texts below are shown to people: they stay in Italian.
SOURCES = {
    "turn": "Canale del turno",
    "activity": "Sessione che esegue il turno",
    "subagents": "Sub-agenti",
    "events": "Registro degli eventi",
}

_CHANNEL_LEVEL = {
    "acknowledgment": "info", "progress": "info", "spokensummary": "success", "artifact": "debug",
    "question": "warning", "error": "error", "done": "success",
}
_SUBAGENT_LEVEL = {"in_corso": "info", "senza_notizie": "warning", "finito": "success"}
_EVENT_LEVEL = {"interrotto": "error", "bloccato": "warning", "concluso": "success", "wave conclusa": "success"}


def _panel(state: dict, key: str) -> dict | None:
    return next((p for p in state.get("panels") or [] if p.get("key") == key), None)


def _reading(panel: dict, key: str) -> dict | None:
    return next((r for r in panel.get("readings") or [] if r.get("key") == key), None)


def _iso(raw: Any) -> float | None:
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def _short(raw: Any, now: float) -> float | None:
    """`dd/mm HH:MM` (UTC, no year) of `events.recent` -> epoch, in the year that is not in the future."""
    try:
        moment = datetime.strptime(str(raw), "%d/%m %H:%M")
    except (TypeError, ValueError):
        return None
    year = datetime.fromtimestamp(now, timezone.utc).year
    at = moment.replace(year=year, tzinfo=timezone.utc).timestamp()
    return at if at <= now + 86400 else moment.replace(year=year - 1, tzinfo=timezone.utc).timestamp()


def _line(kind: str, level: str, text: str, source: str, at: float | None, now: float) -> dict:
    return {"kind": kind, "level": level, "text": text, "source": source, "at": at,
            "age_seconds": None if at is None else round(max(0.0, now - at), 1)}


def _status(key: str, state: str, reason: str | None = None, age: float | None = None) -> dict:
    return {"key": key, "label": SOURCES[key], "state": state, "reason": reason, "age_seconds": age}


def _turn_lines(state: dict, now: float) -> tuple[list[dict], dict]:
    turn = state.get("turn")
    if not isinstance(turn, dict):
        return [], _status("turn", "broken", "lo stato del canale del turno non è leggibile")
    lines = []
    for item in turn.get("timeline") or []:
        kind = item.get("kind", "?")
        if kind == "artifact":
            content = str(item.get("content") or "")
            text = content[:ARTIFACT_PREVIEW] + ("…" if len(content) > ARTIFACT_PREVIEW else "")
        elif kind == "done":
            text = "turno concluso"
        else:
            text = str(item.get("text") or "")
        lines.append(_line(f"turn.{kind}", _CHANNEL_LEVEL.get(kind, "debug"), text, SOURCES["turn"],
                           item.get("at"), now))
    return lines, _status("turn", "ok" if lines else "empty",
                          None if lines else "nessun turno avviato dalla plancia in questo processo")


def _activity_lines(state: dict, now: float) -> tuple[list[dict], dict]:
    current = (state.get("write") or {}).get("current_turn")
    if not current:
        return [], _status("activity", "empty", "nessun turno in corso")
    lines = [_line("activity.tool", "debug", f"{a.get('tool', '?')} {a.get('target', '')}".strip(),
                   SOURCES["activity"], a.get("at") or None, now)
             for a in current.get("activity") or []]
    return lines, _status("activity", "ok" if lines else "empty",
                          None if lines else "la sessione del turno non ha ancora chiamato strumenti")


def _unavailable(key: str, panel: dict) -> dict:
    readings = panel.get("readings") or [{}]
    reading = next((r for r in readings if not r.get("available")), readings[0])
    reason = reading.get("reason") or "fonte non leggibile"
    # Off by choice is not a failure: the collector says «spenta», or the plancia marks the panel disabled.
    off = bool(panel.get("disabled")) or str(reason).lower().startswith("spenta")
    return _status(key, "off" if off else "broken", reason, reading.get("age_seconds"))


def _subagent_lines(state: dict, now: float) -> tuple[list[dict], dict]:
    panel = _panel(state, "subagenti_in_corso")
    if panel is None:
        return [], _status("subagents", "broken", "pannello dei sub-agenti assente nello stato")
    reading = _reading(panel, "subagenti_in_corso")
    if not reading or not reading.get("available"):
        return [], _unavailable("subagents", panel)
    lines = []
    for agent in reading.get("value") or []:
        name, status = agent.get("agent", "?"), agent.get("status")
        lines.append(_line("subagent.start", "info", f"sub-agente {name} avviato", SOURCES["subagents"],
                           _iso(agent.get("start_ts")), now))
        if status == "finito":
            lines.append(_line("subagent.end", "success", f"sub-agente {name} finito", SOURCES["subagents"],
                               _iso(agent.get("end_ts")), now))
        elif status == "senza_notizie":
            lines.append(_line("subagent.silent", _SUBAGENT_LEVEL[status],
                               f"sub-agente {name} senza notizie da {round(agent.get('silence_seconds') or 0)} s",
                               SOURCES["subagents"], now - (agent.get("silence_seconds") or 0), now))
    return lines, _status("subagents", "ok" if lines else "empty",
                          None if lines else reading.get("empty_label"), reading.get("age_seconds"))


def _event_lines(state: dict, now: float) -> tuple[list[dict], dict]:
    panel = _panel(state, "events")
    if panel is None:
        return [], _status("events", "broken", "pannello degli eventi assente nello stato")
    reading = _reading(panel, "events.recent")
    if not reading or not reading.get("available"):
        return [], _unavailable("events", panel)
    lines = []
    for e in reading.get("value") or []:
        status = str(e.get("status") or "")
        text = " · ".join(str(x) for x in (e.get("agent"), e.get("task"), status) if x)
        lines.append(_line("event", _EVENT_LEVEL.get(status.lower(), "info"), text, SOURCES["events"],
                           _short(e.get("at"), now), now))
    return lines, _status("events", "ok" if lines else "empty",
                          None if lines else "nessun evento recente", reading.get("age_seconds"))


def compose(state: dict, now: float | None = None) -> dict:
    """The console payload from a `Dashboard.observe()` state. Pure: no I/O."""
    now = time.time() if now is None else now
    lines: list[dict] = []
    sources: list[dict] = []
    for part in (_turn_lines, _activity_lines, _subagent_lines, _event_lines):
        part_lines, status = part(state, now)
        lines += part_lines
        sources.append(status)
    lines.sort(key=lambda line: (line["at"] is None, line["at"] or 0.0))
    dropped = max(0, len(lines) - MAX_LINES)
    return {
        "lines": lines[dropped:],
        "dropped": dropped,
        "max_lines": MAX_LINES,
        "sources": sources,
        "broken": sum(1 for s in sources if s["state"] == "broken"),
        "off": sum(1 for s in sources if s["state"] == "off"),
        "observed_at": now,
    }
