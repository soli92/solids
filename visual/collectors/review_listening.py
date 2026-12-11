"""State of the voice review listening, read from `<transcript>.stato.json`.

The listening session (`voice/review/sessione.py`, schema in its docstring) rewrites the file about
every 0.5 s. This module only reads: no writes, and nothing of the meeting content passes through.
The page gets the state (active, paused, stopped), the phase, the number of segments and the age of
the data. Never the text.

A dead listening leaves a file with an old `aggiornato`: that file does not say "active", it says
the latest news is old. So an active or paused state older than `STALE_S` becomes
`Reading.unavailable` with the reason, not a value. The "stopped" state is written once on exit:
it stays true even when it ages, and is read with its age.

The transcripts folder is outside the repo: `SOLI_REVIEW_DIR`, otherwise
`~/.local/share/soli-voice/review`.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from visual.collectors.base import Collector, Reading

#: Beyond this age the active/paused state is no longer news: the session rewrites it every ~0.5 s.
STALE_S = 10.0
# Values of the `stato` field written to disk by the listening session (on-disk record, not renamed).
STATES = ("attivo", "pausa", "fermo")
SUFFIX = ".stato.json"


def review_directory() -> Path:
    return Path(os.environ.get("SOLI_REVIEW_DIR") or "~/.local/share/soli-voice/review").expanduser()


def latest_state(directory: Path | None = None) -> Path | None:
    """The most recent state file (by mtime), or None if there is none."""
    directory = directory or review_directory()
    try:
        found = [p for p in directory.glob("*" + SUFFIX) if p.is_file()]
        return max(found, key=lambda p: p.stat().st_mtime, default=None)
    except OSError:
        return None


def _epoch(iso: str) -> float:
    d = datetime.fromisoformat(iso)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


class ReviewListeningCollector(Collector):
    key = "ascolto_review"
    title = "Ascolto della review"
    description = "Se la sessione di ascolto è attiva, in pausa o ferma, e da quanto lo dice."
    source = "<trascrizione>.stato.json (SOLI_REVIEW_DIR)"
    refresh_seconds = 0.5

    def collect(self) -> list[Reading]:
        path = latest_state()
        if path is None:
            return [Reading.unavailable(self.key, self.source,
                                        "nessun ascolto avviato: nessun file di stato nella cartella delle review")]
        source = path.name
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            state, when = d["stato"], _epoch(d["aggiornato"])
        except (OSError, ValueError, KeyError, TypeError):
            return [Reading.unavailable(self.key, source, "il file di stato dell'ascolto non è leggibile")]
        if state not in STATES:
            return [Reading.unavailable(self.key, source, "stato dell'ascolto sconosciuto nel file")]
        age = max(0.0, time.time() - when)
        if state != "fermo" and age > STALE_S:
            return [Reading.unavailable(
                self.key, source,
                f"ascolto non aggiornato da {round(age)} s (ultimo stato dichiarato: {state}): "
                f"si presume morto, non attivo")]
        # `in_pausa` is the pause asked by voice; `muto_durante_tts` the mic muted while the factory speaks.
        # `active_for_seconds` is the session duration (from `inizio`), distinct from the age of the data.
        active_for = None
        try:
            active_for = round(max(0.0, when - _epoch(d["inizio"])), 1)
        except (KeyError, ValueError, TypeError):
            pass
        return [Reading.ok(self.key, state, source, label="Ascolto", data_at=when,
                           phase=d.get("fase"), segments=d.get("segmenti"), age_seconds=round(age, 1),
                           paused=bool(d.get("in_pausa", False)),
                           muted_during_tts=bool(d.get("muto_durante_tts", False)),
                           active_for_seconds=active_for)]
