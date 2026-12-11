"""Current sprint and TSK count — `management/kanban/`.

Counts the `status:` frontmatter of the TSKs of the sprint declared in `sprint.md`.
No interpretation: if `sprint_current:` is missing, it says so instead of guessing.
"""
from __future__ import annotations

import os
import re
import threading
from collections import Counter

from visual.collectors.base import Collector, Reading

_STATUS = re.compile(r"^status:\s*([a-z-]+)", re.M)

#: Same reason as `STATE_LABELS` in events.py: `done` and `todo` are values of the kanban
#: schema, not words for whoever looks. The values are UI text.
STATE_LABELS = {"done": "fatti", "todo": "da fare", "in-progress": "in corso",
            "blocked": "bloccati", "review": "in revisione", "senza-status": "senza stato"}
_SPRINT = re.compile(r"^sprint:\s*(\d+)", re.M)
_CLOSING = re.compile(r"^---[ \t]*$", re.M)


def _frontmatter(text: str) -> str:
    """The frontmatter up to the closing `---` line, with no length limit.

    A fixed-length cut loses the fields that fall beyond it. Without frontmatter
    (or without a closing line) the whole text is returned: no field is lost silently.
    """
    if not text.startswith("---"):
        return text
    closing = _CLOSING.search(text, 3)
    return text[:closing.start()] if closing else text


#: Process memory: path -> (fingerprint, (sprint, state)). The `(mtime_ns, size)` fingerprint is
#: the file's: a changed, deleted or new file is re-read, the others are not. Never by time.
_MEMO: dict[str, tuple[tuple[int, int], tuple[str | None, str]]] = {}
_MEMO_LOCK = threading.Lock()


def _fields(path, st) -> tuple[str | None, str]:
    """(sprint, state) of the TSK, re-read only if the file's fingerprint has changed."""
    fingerprint = (st.st_mtime_ns, st.st_size)
    key = str(path)
    with _MEMO_LOCK:
        known = _MEMO.get(key)
    if known and known[0] == fingerprint:
        return known[1]
    head = _frontmatter(path.read_text(encoding="utf-8", errors="replace"))
    sprint = _SPRINT.search(head)
    status = _STATUS.search(head)
    fields = (sprint.group(1) if sprint else None, status.group(1) if status else "senza-status")
    with _MEMO_LOCK:
        _MEMO[key] = (fingerprint, fields)
    return fields


class SprintCollector(Collector):
    key = "sprint"
    source = "management/kanban/sprint.md"
    #: The counts come from the task files; the sprint number from `sprint.md`.
    task_source = "management/kanban/**/TSK-*.md"
    title = "Sprint corrente"
    description = "Avanzamento dei task dello sprint dichiarato nel kanban."

    #: It opens SIX HUNDRED files on every reading: 0.3 s when idle, beyond the deadline on a
    #: loaded machine. Without this line the cost is paid on every cycle and the panel
    #: flickers between the datum and "lettura in corso" — indistinguishable from a
    #: failure for whoever looks. The board changes at the speed of a commit, not of a
    #: second, and the served reading carries `observed_at` with it: the view shows its
    #: true age and marks it stale by itself. It is not a cache that hides, it is a
    #: dated reading.
    refresh_seconds = 10.0

    def collect(self) -> list[Reading]:
        board = self._require("management/kanban")
        plan = board / "sprint.md"
        if not plan.is_file():
            return [Reading.unavailable(self.key, self.source, "sprint.md assente")]

        text = plan.read_text(encoding="utf-8", errors="replace")
        found = re.search(r"^sprint_current:\s*(\d+)", text, re.M)
        if not found:
            return [Reading.unavailable(self.key, self.source,
                                        "sprint.md non dichiara `sprint_current:`")]
        current = int(found.group(1))

        states: Counter[str] = Counter()
        without_sprint: Counter[str] = Counter()
        newest = 0.0
        seen: set[str] = set()
        for path in board.rglob("TSK-*.md"):
            st = path.stat()
            newest = max(newest, st.st_mtime)
            seen.add(str(path))
            sprint, state = _fields(path, st)
            if not sprint or sprint in ("null", "None"):
                # Work that belongs to no sprint: without this line it DOES NOT APPEAR
                # ANYWHERE. A board with invisible work is worse than an empty board,
                # because it looks up to date. Thirty TSKs created in one day stayed out
                # of every panel that way.
                if state not in ("done", "cancelled"):
                    without_sprint[state] += 1
                continue
            if int(sprint) != current:
                continue
            states[state] += 1

        board_prefix = str(board) + os.sep
        with _MEMO_LOCK:   # files gone from the board leave the memory
            for k in [k for k in _MEMO if k.startswith(board_prefix) and k not in seen]:
                del _MEMO[k]

        total = sum(states.values())
        done = states.get("done", 0)
        return [
            Reading.ok("sprint.current", current, self.source,
                       label="Numero sprint", data_at=plan.stat().st_mtime),
            Reading.ok("sprint.tsk_by_status",
                       {STATE_LABELS.get(k, k): v for k, v in states.most_common()}, self.task_source,
                       unit="task", label="Task per stato", data_at=newest or None),
            Reading.ok("sprint.total", total, self.task_source, unit="task", label="Task nello sprint"),
            Reading.ok("sprint.senza_sprint",
                       {STATE_LABELS.get(k, k): v for k, v in without_sprint.most_common()}, self.task_source,
                       unit="task", label="Aperti fuori da ogni sprint",
                       empty="nessuno: tutto il lavoro aperto è pianificato",
                       data_at=newest or None),
            Reading.ok("sprint.done_pct", round(100 * done / total, 1) if total else 0.0,
                       self.task_source, unit="%", label="Completamento", done=done, total=total),
        ]
