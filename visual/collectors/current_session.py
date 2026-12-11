"""The LIVE session, not the declared state (EP-067, correction of 2026-09-23).

**Why it exists.** The dashboard was called "factory activity" and showed four sources
that change **only when someone writes into them**: event store, kanban, claims,
ledger. Put to the test during a real working day — 15 commits, 30 TSKs created,
eight defects repaired — it showed **nothing**: the event store had been still for two days,
because nobody had called `record-event.sh`, and the new TSKs had `sprint: null`, so the
sprint panel did not count them.

The page was not lying. It answered a different question from the one the title promised:
it said **what the factory has recorded**, not **what it is doing**. They are two things, and
the second had no source.

This collector reads the Claude Code session transcript — the same source that
`harvest-session-tokens.py` uses for the tokens — and derives the activity in progress from it:
which tools, on which files, when. It is **read-only** like everything else, and it is not new
telemetry: it is a source already written by the runtime that nobody was looking at.
"""
from __future__ import annotations

import dataclasses
import json
import os
import time
from datetime import datetime, timezone
from collections import Counter
from pathlib import Path

from visual.collectors.base import Collector, Reading

#: How far back to look. Beyond it, it is no longer "now".
WINDOW_S = 3600
#: How many bytes to read from the end. A transcript of a long session reaches hundreds
#: of MB, and reading it whole would cost more than the question it answers.
TAIL_BYTES = 2_000_000


def _project_directory(root: Path) -> Path:
    """Claude Code replaces both `/` and `.` with `-` in the absolute path.

    The dot matters: on a home like `/Users/name.surname/...` the folder is
    `-Users-name-surname-...`. Replacing only the slashes produces a path that does not
    exist, and the collector would say "no transcript" on a machine that has 22.
    """
    mangled = str(root.resolve()).replace("/", "-").replace(".", "-")
    return Path.home() / ".claude/projects" / mangled


def actions_since(path: Path, root: Path, since: float = 0.0) -> list[dict]:
    """The tool calls in a transcript, from the oldest. `since` filters them by time.

    Extracted as a function because it serves TWO callers: the collector of the observed
    session, and the turn in progress — which needs to read the transcript of the **child**
    session, the one that `claude --print` opens to run the directive.
    """
    out: list[dict] = []
    try:
        with path.open("rb") as fh:
            fh.seek(max(0, path.stat().st_size - TAIL_BYTES), os.SEEK_SET)
            lines = fh.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return out
    if path.stat().st_size > TAIL_BYTES:
        lines = lines[1:]                      # the first one is cut in the middle

    for line in lines:
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        when = str(entry.get("timestamp", ""))
        try:
            instant = datetime.strptime(
                when[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
        except (ValueError, TypeError):
            instant = 0.0
        if since and instant and instant < since:
            continue
        content = (entry.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            tool_input = block.get("input") or {}
            # `description` is the action ("Check PR ..."), not a path: it is not a target.
            target = (tool_input.get("file_path")
                      or tool_input.get("pattern") or tool_input.get("command")
                      or tool_input.get("path") or tool_input.get("prompt") or "")
            if isinstance(target, str) and target.startswith(str(root)):
                target = target[len(str(root)) + 1:]
            out.append({
                "tool": block.get("name", "?"),
                "target": shorten(" ".join(str(target).split()), 70),
                "at": instant,
            })
    return out


def first_line_at(path: Path) -> float:
    """When a transcript starts. It serves to tell a NEW session from one in progress."""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            entry = json.loads(fh.readline() or "{}")
        return datetime.strptime(str(entry.get("timestamp", ""))[:19],
                                 "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0.0


def turn_transcripts(root: Path, started_at: float) -> list[Path]:
    """The transcripts opened AFTER the start of the turn: the child session and its subagents.

    The adapter invokes `claude --print`, which opens a session of its own and writes a new
    transcript for it. That session is the only source of detail while the turn runs —
    the contract did not emit `Progress` (TSK-689 made `ClaudeCodeAdapter` emit it,
    but the other five adapters remain non-streaming) — and before this
    function nobody read it: the page said "sto consultando la factory..."
    for three minutes and nothing else.
    """
    directory = _project_directory(root)
    if not directory.is_dir():
        return []
    candidates = list(directory.glob("*.jsonl")) + list(directory.glob("subagents/*.jsonl"))
    # `margin`: a transcript opened an instant before the turn is still its own.
    margin = started_at - 5
    return sorted((f for f in candidates
                   if f.stat().st_mtime >= margin and first_line_at(f) >= margin),
                  key=lambda f: f.stat().st_mtime)


def shorten(text: str, limit: int) -> str:
    """Shortens a path or a text without cutting a word in the middle.

    A long path loses the leading levels (`…/folder/file.md`): the end is the
    part that says which file it is. Any other text stops at the last space.
    """
    if len(text) <= limit:
        return text
    if "/" in text:
        pieces = text.split("/")
        rest = pieces[-1]
        for piece in reversed(pieces[:-1]):
            if len(rest) + len(piece) + 2 > limit:
                break
            rest = f"{piece}/{rest}"
        return f"…/{rest}" if len(rest) < len(text) else text
    cut = text[: limit - 1].rsplit(" ", 1)[0] or text[: limit - 1]
    return f"{cut}…"


class CurrentSessionCollector(Collector):
    key = "sessione"
    source = "~/.claude/projects/<progetto>/*.jsonl"
    title = "Sessione in corso"
    description = "Cosa sta facendo l'agente adesso, dal registro di lavoro della sessione."
    deadline_seconds = 2.0
    refresh_seconds = 4.0     # the transcript grows continuously: re-reading it costs

    def collect(self) -> list[Reading]:
        directory = _project_directory(self.root)
        if not directory.is_dir():
            return [Reading.unavailable(
                self.key, self.source,
                "nessun registro di lavoro per questo progetto: la sessione non lo scrive qui, "
                "oppure la plancia osserva una cartella diversa da quella della sessione",
                label="Sessione in corso")]

        transcripts = sorted(directory.glob("*.jsonl"), key=lambda p: p.stat().st_mtime,
                             reverse=True)
        if not transcripts:
            return [Reading.unavailable(self.key, self.source,
                                        "cartella presente ma nessun registro di lavoro dentro",
                                        label="Sessione in corso")]

        live = transcripts[0]
        now = time.time()
        # No channel says which session launched the dashboard: the most recent one is
        # shown and this is declared, together with how many others write within the window.
        others = sum(1 for p in transcripts[1:] if now - p.stat().st_mtime < WINDOW_S)
        # A transcript still for an hour is not "the session in progress": it is the last one
        # there was, and saying so is different from showing it as if it were live.
        file_age = now - live.stat().st_mtime

        with live.open("rb") as fh:
            fh.seek(max(0, live.stat().st_size - TAIL_BYTES), os.SEEK_SET)
            lines = fh.read().decode("utf-8", errors="replace").splitlines()[1:]

        tools: Counter[str] = Counter()
        touched_files: Counter[str] = Counter()
        recent: list[dict] = []
        last_ts = 0.0

        for line in lines:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            # The transcript timestamps are UTC. `time.mktime` would interpret them as
            # LOCAL time, and on CEST the result is a datum "from 2 hours ago" next to a
            # state "attiva": two statements that contradict each other on the same row.
            when = entry.get("timestamp", "")
            try:
                instant = datetime.strptime(
                    when[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
            except (ValueError, TypeError):
                instant = 0.0
            last_ts = max(last_ts, instant)

            content = (entry.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name = block.get("name", "?")
                tools[name] += 1
                tool_input = block.get("input") or {}
                target = (tool_input.get("file_path") or tool_input.get("path")
                          or tool_input.get("pattern") or "")
                if isinstance(target, str) and target.startswith(str(self.root)):
                    target = target[len(str(self.root)) + 1:]
                if target:
                    touched_files[shorten(str(target), 70)] += 1
                recent.append({"tool": name, "target": shorten(str(target), 54)})

        # `data_at` is the moment of the LAST activity, not of the reading: it is the
        # distinction that was missing and because of which an event store still for two days
        # appeared as "read 0 s ago".
        dated = last_ts or live.stat().st_mtime
        state = ("attiva" if file_age < 120 else
                 "in pausa" if file_age < WINDOW_S else "conclusa")

        # "Attiva" for the state means written in the last 120 s; here the sessions written
        # in the window are counted, and this is said with different words.
        chosen = f"{live.stem[:8]} (la più recente)"
        chosen += (f" · altre {others} scritte nell'ultima ora" if others
                   else " · nessun'altra nell'ultima ora")
        chosen += " · non è l'elenco di «Chi sta lavorando», che legge le prenotazioni"
        # `source` is a parameter of `Reading.ok`, so this detail is built explicitly.
        chosen_reading = dataclasses.replace(
            Reading.ok("sessione.scelta", chosen, self.source, label="Sessione mostrata",
                       data_at=dated),
            detail={"session": live.stem[:8], "other_active": others, "criterion": "la più recente",
                    "source": "registro di lavoro della sessione, non le prenotazioni "
                              "di «Chi sta lavorando»: sono due fonti diverse"})
        return [
            chosen_reading,
            Reading.ok("sessione.stato", state, self.source, label="Stato",
                       data_at=dated, file=live.name[:8]),
            Reading.ok("sessione.strumenti", dict(tools.most_common(6)), self.source,
                       label="Strumenti usati", data_at=dated,
                       empty="nessuno strumento nella finestra"),
            Reading.ok("sessione.chiamate", sum(tools.values()), self.source,
                       unit="chiamate", label="Chiamate a strumenti", data_at=dated),
            Reading.ok("sessione.file", dict(touched_files.most_common(8)), self.source,
                       label="File toccati più spesso", data_at=dated,
                       empty="nessun file nella finestra"),
            Reading.ok("sessione.recenti", recent[-10:][::-1], self.source,
                       unit="azioni", label="Ultime azioni", data_at=dated,
                       empty="nessuna azione nella finestra"),
        ]
