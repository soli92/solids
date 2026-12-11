"""Active sessions and waves — session registry local to the clone (cooperative locking).

The registry lives on the git common dir (`.git/active-sessions.yaml`, shared among the worktrees
of the same clone); outside git, `memory/active-sessions.yaml` (EP-112, TSK-1066). It never sees
the sessions of other machines.

It is the only place where the factory declares who is working on what. The dashboard
only reads it: it **does not arbitrate** (US-291 — no lock, no lease), and it declares
the age of what it saw, because an entry with an expired TTL is a historical datum,
not a live session.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from tools.session.active_sessions import REL_PATH, registry_path
from tools.session.claims import load_text, split_live
from visual.collectors.base import Collector, Reading


def _age_minutes(raw: str) -> float | None:
    try:
        when = datetime.fromisoformat(raw.strip().strip("'\"").replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - when).total_seconds() / 60, 1)


def _note(expired: list) -> str:
    # Expired entries are not live sessions: they are counted, not shown as active.
    return f"{len(expired)} prenotazioni scadute escluse (dato storico)" if expired else ""


class SessionCollector(Collector):
    key = "sessions"
    source = "registro sessioni locale al clone (git common dir)"
    title = "Chi sta lavorando"
    description = "Sessioni che hanno dichiarato di lavorare su una parte del repo (una «prenotazione»). Osservato, non arbitrato."

    #: Last registry found. `registry_path` silently falls back to memory/ when git does not
    #: answer within 5 s: without this memory a slow git under load made a source that is there
    #: say "registro assente", and the source oscillated (TSK-1147, measured by injection).
    _registry: Path | None = None

    def collect(self) -> list[Reading]:
        path = registry_path(self.root)
        if path == Path(self.root) / REL_PATH and (Path(self.root) / ".git").exists():
            # We are in a git clone but the common dir did not resolve: it is a git failure,
            # not an absent registry. The last known registry is used, otherwise it is declared.
            if self._registry is None:
                return [Reading.unavailable(self.key, self.source,
                                            "git non ha risposto: registro sessioni non localizzato")]
            path = self._registry
        elif path.is_file():
            self._registry = path
        if not path.is_file():
            return [Reading.unavailable(self.key, self.source,
                                        "registro sessioni assente in questo clone: nessuna prenotazione registrata (le altre macchine non sono mai visibili)")]

        # Parsing and expiry from the single schema (US-316): `tools/session/claims.py` is
        # pure, it does not write. It reads both the EP-053 per-agent schema and the session
        # entries {id, operator, opened_at, last_seen, ttl_minutes, claims[]}.
        _, entries = load_text(path.read_text(encoding="utf-8", errors="replace"))
        live, expired = split_live(entries)
        for entry in live:
            entry["age_minutes"] = _age_minutes(entry.get("started_at") or "")
        entries = live
        if not entries:
            # LEGITIMATE zero: the file is there and readable, and says nobody is working.
            # Different from `unavailable`, and exactly the distinction US-281 imposes.
            return [Reading.ok("sessions.active", [], self.source, unit="sessioni", label="Sessioni attive",
                               empty="nessuna sessione attiva",
                               notes=_note(expired) or "file leggibile, nessuna prenotazione attiva")]
        return [
            Reading.ok("sessions.active", entries, self.source, unit="sessioni",
                       label="Sessioni attive", empty="nessuna sessione attiva",
                       **({"notes": _note(expired)} if expired else {})),
            Reading.ok("sessions.count", len(entries), self.source, unit="sessioni", label="Quante"),
        ]
