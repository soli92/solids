"""Invalidation of the collectors driven by the source files, not by time.

Before, every collector re-read itself when its own `refresh_seconds` expired (0 to 60 s):
a cost or a token appeared up to a minute after being written. Here a thread watches the
files each collector reads from and, when one changes, declares the interested collector
«dirty». The plancia re-reads it at once and pushes the result on the channel.

HOW AN EVENT IS NOTICED. Polling of `stat()` (mtime in ns and size), because the standard
library has no portable file watcher (inotify, FSEvents and ReadDirectoryChangesW are three
different APIs, and none is in the stdlib). Each source has its own step; the cost of a pass is
measured at every round and exposed by `Watcher.state()`, so the plancia declares it instead of
estimating it. Values measured on this repo's kanban (1774 `.md` files, `/usr/bin/python3` 3.9,
macOS):

| source       | what is watched                                   | step   | cost of a pass       |
|--------------|---------------------------------------------------|--------|----------------------|
| event_store  | `analytics/events/*.jsonl`                        | 0.1 s  | < 0.3 ms             |
| transcript   | `~/.claude/projects/<project>/*.jsonl`            | 0.25 s | ~0.2-0.7 ms (23 files)|
| config       | `factory.config.yaml`, `analytics/alert-rules.yaml`, `analytics/coordinamento/` | 1 s | < 1 ms |
| sessioni     | session registry of the clone                     | 1 s    | < 0.1 ms             |
| kanban       | `management/kanban/**/*.md`                       | 2 s    | ~100-200 ms          |

The kanban is the only expensive source: a pass costs ~0.1 s, so it is looked at every 2 s
(~5% of a core as long as someone is connected). A DECLARED limit follows: a kanban change
arrives within ~2 s plus the collector's reading, NOT within 1 s. The 1 s target holds for the
event store, the transcript and the collectors that depend on them.

The watcher runs only while there is at least one channel client: with nobody looking,
no cost. It writes nothing.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

#: Fictitious key for what is not a collector but the frame of the state (capabilities
#: on, concurrent sessions): its cache is invalidated with the same mechanism.
CONTEXT = "_context"

#: Minimum interval between two consecutive re-reads of the same collector. It only matters
#: when changes arrive in bursts: an isolated change is re-read at once. During an active
#: session the transcript changes continuously, and `tokens`/`cost_alert` launch a Python
#: subprocess (0.1-0.3 s each): without a ceiling they would run in a continuous loop.
#: The declared price: under a continuous flow the last change arrives within this
#: interval plus the reading time, not within 1 s.
MIN_REREAD_S = {"tokens": 1.0, "cost_alert": 1.0, "sprint": 0.5, "coordinamento": 2.0}

#: Collectors whose reading ages even without a file changing: for them
#: `refresh_seconds` stays as a ceiling. `sessione` goes from «active» to «paused» with time
#: alone; `sessions` drops the reservations whose TTL has expired; `cost_alert` sums over
#: sliding windows (day, week). All the others are re-read ONLY if a source changes.
TIME_DEPENDENT = frozenset({"sessione", "sessions", "cost_alert"})


def _files_in(directory: Path, pattern: str) -> list[Path]:
    try:
        return list(directory.glob(pattern)) if directory.is_dir() else []
    except OSError:
        return []


def _md_under(directory: Path) -> list[str]:
    """Recursive `*.md` with `os.scandir`: ~30% faster than `Path.rglob` on the same tree."""
    found: list[str] = []

    def down(path: str) -> None:
        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        down(entry.path)
                    elif entry.name.endswith(".md"):
                        found.append(entry.path)
        except OSError:
            pass

    down(str(directory))
    return found


def _fingerprint(paths: Iterable) -> tuple:
    """(path, mtime_ns, size) for every existing file. A vanished or new file
    changes the fingerprint as much as a modified file."""
    entries = []
    for p in paths:
        try:
            s = os.stat(p)
        except OSError:
            continue
        entries.append((str(p), s.st_mtime_ns, s.st_size))
    entries.sort()
    return tuple(entries)


@dataclass
class WatchedSource:
    """A set of files and the collectors that depend on them."""

    name: str
    collectors: tuple
    step_s: float
    #: The files to watch; `None` = the source does not yet know where to look.
    list_files: Callable[[], Iterable | None]
    # state of the round, not configuration
    fingerprint: tuple | None = None
    next_at: float = 0.0
    cost_ms: float = 0.0
    max_cost_ms: float = 0.0
    files: int = 0
    changes: int = 0

    def measure(self) -> bool:
        """Re-checks the source. `True` if it changed since the previous pass."""
        start = time.perf_counter()
        paths = self.list_files()
        if paths is None:          # the source does not yet know where to look: no fingerprint
            return False
        new = _fingerprint(paths)
        self.cost_ms = (time.perf_counter() - start) * 1000
        self.max_cost_ms = max(self.max_cost_ms, self.cost_ms)
        self.files = len(new)
        changed = self.fingerprint is not None and new != self.fingerprint
        self.fingerprint = new
        if changed:
            self.changes += 1
        return changed


def default_sources(root: Path) -> list:
    """The sources of the `visual.collectors` collectors, with the source -> collectors map.

    `tokens` and `cost_alert` depend both on the transcript (tokens and costs are counted from
    there) and on the event store: every formal step of a task writes an event, and that is the
    moment a new cost becomes interesting.
    """
    from visual.collectors.current_session import _project_directory

    root = Path(root)
    transcripts = _project_directory(root)
    # The registry path is resolved with `git rev-parse` (0.5-2.5 s measured under
    # load). Not in the watcher thread: it would stall it, and the event store with it.
    # A separate thread resolves it; until then the source has no fingerprint (`None`).
    registry: list = []
    started: list = []

    def resolve() -> None:
        try:
            from tools.session.active_sessions import registry_path
            registry.append(registry_path(root))
        except Exception:  # noqa: BLE001 — without a registry the source stays without a fingerprint, not broken
            # No fallback to a path written here: registry_path() already handles the
            # outside-git case, and an old path would count zero sessions without error (4bo).
            pass

    def sessions():
        if not started:
            started.append(True)
            threading.Thread(target=resolve, name="plancia-registry", daemon=True).start()
        return registry[:1] or None

    def config() -> list:
        coord = root / "analytics/coordinamento"
        return ([root / "factory.config.yaml", root / "analytics/alert-rules.yaml"]
                + _files_in(coord, "config-*.json") + _files_in(coord, "*/da_assegnare.yaml"))

    return [
        WatchedSource("event_store", ("events", "tokens", "cost_alert"), 0.1,
              lambda: _files_in(root / "analytics/events", "*.jsonl")),
        WatchedSource("transcript", ("sessione", "tokens", "cost_alert"), 0.25,
              lambda: _files_in(transcripts, "*.jsonl")),
        WatchedSource("config", ("tokens", "cost_alert", "coordinamento", CONTEXT), 1.0, config),
        WatchedSource("kanban", ("sprint", "coordinamento"), 2.0,
              lambda: _md_under(root / "management/kanban")),
        WatchedSource("sessioni", ("sessions", CONTEXT), 1.0, sessions),
    ]


@dataclass
class Watcher:
    """Thread that re-checks the sources and signals the collectors to re-read.

    `on_change(keys, cause)` receives the invalidated collectors; `on_each_round()` is called at
    every step (the plancia uses it to launch the deferred re-reads). Both run in the
    watcher thread: they must be short and must not wait for a reading.
    """

    sources: list
    on_change: Callable[[set, str], None]
    on_each_round: Callable[[], None] | None = None
    step_s: float = 0.1
    _stop: threading.Event = field(default_factory=threading.Event)
    _thread: threading.Thread | None = None

    @property
    def watched(self) -> set:
        return {k for f in self.sources for k in f.collectors}

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="plancia-watcher",
                                        daemon=True)
        self._thread.start()

    def stop(self, wait_s: float = 0.5) -> None:
        """The thread exits at the next step. The wait is short on purpose: the caller is
        the thread of a request that is closing, and a pass in progress (the kanban, ~0.1 s)
        must not hold it. The thread is a daemon and ends by itself."""
        self._stop.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(wait_s)

    @property
    def alive(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def state(self) -> list:
        return [{"source": f.name, "collectors": [k for k in f.collectors if k != CONTEXT],
                 "step_s": f.step_s, "file": f.files, "cost_ms": round(f.cost_ms, 2),
                 "max_cost_ms": round(f.max_cost_ms, 2), "changes": f.changes}
                for f in self.sources]

    def _run(self) -> None:
        # For each source, first the starting fingerprint and THEN the invalidation of its
        # collectors: a file changed between the two is covered, because the re-read begins
        # after the fingerprint. Source by source, not all together: otherwise the slowest source
        # (the kanban, ~0.1 s) would delay everyone's first reading.
        already_signalled: set = set()
        for f in self.sources:
            if self._stop.is_set():
                return
            try:
                f.measure()
            except Exception:  # noqa: BLE001
                pass
            f.next_at = time.monotonic() + f.step_s
            new_keys = set(f.collectors) - already_signalled
            already_signalled |= new_keys
            if new_keys:
                self._signal(new_keys, "avvio del canale")
        while not self._stop.is_set():
            now = time.monotonic()
            for f in self.sources:
                if now >= f.next_at:
                    try:
                        changed = f.measure()
                    except Exception:  # noqa: BLE001 — an unreadable source does not stop the others
                        changed = False
                    f.next_at = time.monotonic() + f.step_s
                    if changed:
                        self._signal(set(f.collectors), f"cambio in {f.name}")
            if self.on_each_round is not None:
                try:
                    self.on_each_round()
                except Exception:  # noqa: BLE001 — the next round retries
                    pass
            next_at = min([f.next_at for f in self.sources] + [time.monotonic() + self.step_s])
            self._stop.wait(max(0.0, next_at - time.monotonic()))

    def _signal(self, keys: set, cause: str) -> None:
        try:
            self.on_change(keys, cause)
        except Exception:  # noqa: BLE001
            pass
