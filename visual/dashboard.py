"""Observable state of the plancia: the `Dashboard` class.

It lives here, outside `visual.server`, because the server is the bottleneck of every
new endpoint. `visual.server` re-exports it: the tests and the existing imports do not change.
"""
from __future__ import annotations

import concurrent.futures
import json
import queue
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from visual import PATTERN_VERSION_EXPECTED, __version__
from visual.data_status import PANEL_CAPABILITY
from visual.channel import VisualChannel
from visual.collectors.base import Reading, failure_reason
from visual.config import VisualConfig
from visual import access_log
from visual.graph import Graph, register
from visual.invalidation import (CONTEXT, TIME_DEPENDENT, MIN_REREAD_S,
                                  Watcher, default_sources)
from visual.chat import Conversation
from visual.submit import Submitter
from visual.voice_channel import VoiceChannel

#: «Dipendenze» panel (stage 2 of the knowledge graph): it exists only with the capability on.
GRAPH_CAPABILITY = "grafo_conoscenza"


def _collectors():
    """The list of collectors is read from `visual.server` at every use: that is where the
    tests replace it, and where the `COLLECTORS` alias is documented."""
    import visual.server as server
    return server.COLLECTORS


class Dashboard:
    """Observable state. It writes nothing on the factory. Only exception, opt-in and off
    by default: the access log (`visual.access_log`), see `identity()`."""

    def __init__(self, root: Path, config: VisualConfig) -> None:
        self.root, self.config = root, config
        self.channel = VisualChannel()
        self.started_at = datetime.now(timezone.utc)
        # Long-lived executor, NEVER inside a `with`. Leaving a `with` block calls
        # `shutdown(wait=True)`, which waits for every future still running: the
        # per-collector deadline then became purely decorative, because the request
        # blocked anyway until the end of the slowest reading.
        # Here a late reading continues in the background and its outcome is
        # discarded; the next request starts a new one. It cannot pile up without
        # limit: the only collector that leaves the process has its own timeout.
        self._pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=len(_collectors()) * 3, thread_name_prefix="plancia-lettura")
        self._cache: dict[str, list] = {}      # last successful reading, per collector
        # Last UNAVAILABLE outcome (source off or unreadable), per collector. It is not the
        # cache: successful readings stay servable even if a re-read fails, this one does
        # not. It only serves to avoid falling back to «reading in progress» for an already known state.
        self._unavailable_outcome: dict[str, list] = {}
        self._pending: dict[str, concurrent.futures.Future] = {}
        # State shared between the HTTP requests (one per thread), the pool readers and
        # the source watcher: all under a single lock, never held during a reading.
        self._lock = threading.RLock()
        self._instances: dict = {}               # collector factory -> instance kept alive
        self._latest: dict[str, list] = {}     # last finished reading, even an unsuccessful one
        self._started_at: dict[str, float] = {}
        self._dirty: dict[str, str] = {}     # collector -> why it must be re-read
        self._subscribers: list = []              # clients of the push channel
        self._watcher: Watcher | None = None
        self._sequence = 0
        self._context_cache: dict = {}
        self._concurrency_in_flight: concurrent.futures.Future | None = None
        self._context_at = 0.0
        self._context_signature: str | None = None
        # The knowledge graph lives in memory: no file, no collector of the observation cycle
        # (it is built only if someone queries the panel).
        self.graph = register(root, Graph(root))
        self.access_log = access_log.AccessLog(
            root / "analytics", access_log.is_enabled(root))
        self.submitter = Submitter(root, self.channel,
                                   timeout_seconds=config.runtime_timeout_seconds)
        # The voice channel is a SECOND CONSUMER of the same flow, not a second
        # system: it registers on the Tee built for parity (US-295). Always
        # registered, active only on request — with the channel off `consume()` only filters,
        # and keeps counting the artifacts it did not speak.
        self.voice = VoiceChannel(root)
        self.submitter.tee.add(self.voice)
        # The conversation (EP-134): one thread in memory over the same queue; it writes nothing.
        self.chat = Conversation(self.submitter)

    def active_capabilities(self) -> set[str]:
        """The `factory.config.yaml` blocks with `enabled: true`. The plancia's actions
        are derived from here and not from a hand-written list (US-290 AC1):
        turning a capability on makes it appear without touching the plancia."""
        try:
            text = (self.root / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            # Fail-open on reads: no readable config means no capability is on (every panel
            # reads "spenta"), never a crashed request.
            return set()
        active, block = set(), None
        for line in text.splitlines():
            if line[:1].isalpha():
                block = line.split(":")[0]
            elif block and re.match(r"  enabled:\s*true", line):
                active.add(block)
            elif block and re.match(r"\s+[a-z_]+:\s*$", line):
                pass
        # sub-blocks in the form `parent.child` used by the catalog
        for parent, child in re.findall(r"^([a-z_]+):[\s\S]{0,4000}?\n  ([a-z_]+):\n    enabled: true",
                                        text, re.M):
            active.add(f"{parent}.{child}")
        return active

    def graph_enabled(self) -> bool:
        """The panel depends on `active_capabilities()`, not on a hand-written list.
        An unreadable config means «off»: the panel does not appear, the plancia does not break."""
        try:
            return GRAPH_CAPABILITY in self.active_capabilities()
        except OSError:
            return False

    def concurrency(self) -> dict:
        """US-291 — detects another active session on the same repo and DECLARES it.

        It does not arbitrate: no lock, no lease, no attempt to resolve the
        contention. It is the position EP-064 reached on the kanban after measuring
        its cost, and it is not re-deliberated here. Visibility is at the write cycle
        of the claims file: **minutes, not seconds**, and it is declared.
        """
        from visual.collectors.sessions import SessionCollector
        readings = SessionCollector(self.root).read()
        first = readings[0]
        if not first.available:
            return {"other_sessions": None, "observable": False, "reason": first.reason,
                    "arbitrates": False}
        entries = first.value if isinstance(first.value, list) else []
        return {
            "other_sessions": len(entries),
            "observable": True,
            "entries": entries,
            "observation_age_s": round(first.age_seconds(), 1),
            "arbitrates": False,
            "warning": (
                f"{len(entries)} altra/e sessione/i risultano attive su questo repo. "
                "La plancia NON impedisce il conflitto e NON garantisce alcuna latenza: "
                "il lavoro delle altre sessioni si vede solo quando lo pubblicano, quindi dopo qualche minuto."
            ) if entries else None,
        }

    def identity(self) -> dict:
        expected = PATTERN_VERSION_EXPECTED
        actual = self.config.pattern_version or "?"
        return {
            # The name the page carries at the top: `visual_channel.titolo`, default «Plancia».
            # Whoever opens the page recognises their own project, not the tool.
            "title": self.config.title,
            "plancia_version": __version__,
            "pattern_version": actual,
            "pattern_version_expected": expected,
            "pattern_version_drift": bool(actual and actual != expected),
            "root": str(self.root),
            "started_at": self.started_at.isoformat(),
            "stale_after_seconds": self.config.stale_after_seconds,
            # No longer read-only (ADR-EP121-001, revokes US-288): the plancia writes within the
            # ADR's perimeter, from the single point `visual/writer.py`. The access log
            # (opt-in, off by default) remains a separate exception, named below.
            "read_only": False,
            "write_scope": "ADR-EP121-001",
            "read_only_exceptions": (["registro_accessi"] if self.access_log.enabled else []),
        }

    # ── reading the collectors: a single path, for /api/state and for the channel ─────────

    def _is_valid(self, c, fresh) -> bool:
        """Can the cache of `c` be served without re-reading?

        With the channel on, for a collector whose sources are watched the EVENT decides: the
        cache is valid until a source changes. `refresh_seconds` stays only as a ceiling,
        because some readings age even without a file changing (the session goes from
        «active» to «paused» with the mere passing of time). With the channel off, as before.
        """
        if not fresh:
            return False
        if self._watcher is not None and c.key in self._watcher.watched:
            if c.key in self._dirty:
                return False
            return (c.key not in TIME_DEPENDENT or not c.refresh_seconds
                    or fresh[0].age_seconds() < c.refresh_seconds)
        return bool(c.refresh_seconds) and fresh[0].age_seconds() < c.refresh_seconds

    def _read(self, c) -> concurrent.futures.Future:
        """Starts the reading of `c` in the pool. On completion the cache is updated and the channel
        receives the panel: nobody needs to pick it up on the next round."""
        with self._lock:
            job = self._pool.submit(c.read)
            self._pending[c.key] = job
            self._started_at[c.key] = time.monotonic()
            cause = self._dirty.pop(c.key, None)
        job.add_done_callback(lambda f, c=c, cause=cause: self._finished(c, f, cause))
        return job

    def _finished(self, c, job, cause) -> None:
        try:
            readings = job.result()
        except Exception as problem:  # noqa: BLE001 — a failure is data
            readings = [Reading.unavailable(c.key, c.source,
                                           failure_reason(problem, c.key))]
        with self._lock:
            if self._pending.get(c.key) is job:
                del self._pending[c.key]
            if any(r.available for r in readings):
                self._cache[c.key] = readings
                self._unavailable_outcome.pop(c.key, None)
            else:
                self._unavailable_outcome[c.key] = readings
            self._latest[c.key] = readings
            listening = bool(self._subscribers)
        if listening:
            panel = self._panel(c, readings)
            panel.update(loading=False, cause=cause or "lettura richiesta dallo stato")
            self._publish("panel", panel)
            self._launch_dirty()

    def _known(self, key: str):
        """The last known outcome of a source, the MOST RECENT: if the last reading failed,
        that failure (with its age); otherwise the last successful reading. `None` only for a
        source never read. `_unavailable_outcome` is emptied at every successful reading, so if
        it exists it is more recent than the cache: serving the cache would make the source
        oscillate between observable and not while re-reading (TSK-1146, fix after closing)."""
        with self._lock:
            return self._unavailable_outcome.get(key) or self._cache.get(key)

    def _in_flight_for(self, key: str) -> float | None:
        """Seconds since the start of the reading IN FLIGHT for `key`; `None` if none is in flight
        (queued among the dirty ones, or already finished): then there is no duration to compare
        with the limit. The start is recorded once per reading (`_read`) and is not renewed while
        it stays in flight: the duration grows until the reading ends."""
        with self._lock:
            started = self._started_at.get(key) if key in self._pending else None
        return round(max(0.0, time.monotonic() - started), 1) if started is not None else None

    def _disabled_by_config(self, key: str) -> bool:
        """The capability that turns the source on is off in `factory.config.yaml` (table
        declared in `visual.data_status`). Unreadable config: no source is called off."""
        block = PANEL_CAPABILITY.get(key)
        if not block:
            return False
        try:
            return block not in self.active_capabilities()
        except OSError:
            return False

    def _panel(self, c, readings) -> dict:
        readings = [r.as_dict(self.config.stale_after_seconds) for r in readings]
        panel = {
            "key": c.key,
            "title": c.title,
            "description": c.description,
            "source": c.source,
            # Observable if AT LEAST one reading is. Fail-open on reads.
            "observable": any(r["available"] for r in readings),
            "readings": readings,
        }
        # Off by choice, not failed: the panel says so itself, so the Overview, the header line
        # and the announcement count like the Data status section (TSK-1250, finding 5').
        if not panel["observable"] and self._disabled_by_config(c.key):
            panel["disabled"] = True
        return panel

    def _instance(self, factory):
        """The collector of this plancia for `factory`: only one, kept alive between readings.

        Building a new one at every reading threw away its instance caches (the offset-based
        reading of the flow, the already-read transcripts of the sub-agents). The caches stay in
        the process memory and are invalidated by file fingerprint, not by time: see the
        individual collectors.
        """
        with self._lock:
            instance = self._instances.get(factory)
            if instance is None:
                instance = self._instances[factory] = factory(self.root)
            return instance

    def observe(self) -> dict:
        """Reads all the sources IN PARALLEL, each with its own deadline.

        Sequential was wrong in a non-obvious way: `visual.collectors.tokens` launches
        a subprocess, and until it answered the page stayed empty —
        all four panels stalled because of one. «A broken collector does not
        bring down the others» (US-281 AC3) also holds when the failure is slowness.
        """
        collectors = [self._instance(factory) for factory in _collectors()]
        start = time.monotonic()

        # Expensive sources are not re-read at every cycle: the last successful reading is
        # served, with its true age. It would only lie if `Reading` did not carry
        # `observed_at` — and it does, so the view marks it stale by itself.
        #
        # A reading that overruns the deadline is not thrown away: it stays in flight and, when it
        # ends, updates the cache by itself (`_finished`). Discarding it would mean paying for it
        # every time and never showing it — which is exactly how the token ledger behaved:
        # intermittently slow, hence intermittently «unobservable».
        jobs = []
        for c in collectors:
            with self._lock:
                in_flight = self._pending.get(c.key)
                known = self._unavailable_outcome.get(c.key) or self._cache.get(c.key)
                valid = self._is_valid(c, known)
            if in_flight is not None and in_flight.done():
                jobs.append((c, in_flight))       # finished, outcome not yet recorded
            elif in_flight is not None or valid:
                jobs.append((c, None))          # already in flight: another is not started
            else:
                jobs.append((c, self._read(c)))

        panels: list[dict] = []
        for collector, job in jobs:                      # order = order of the collectors
            # No known value and a reading in flight: the source is «loading», and the server
            # says for how long (TSK-1250 D4). Recognising it from the text of the reason was fragile.
            in_flight = False
            if job is None:
                known = self._known(collector.key)
                in_flight = known is None
                readings = known or [Reading.unavailable(
                    collector.key, collector.source,
                    "prima lettura in corso: il valore comparirà al prossimo aggiornamento")]
            else:
                # INDIVIDUAL deadline, measured from the common start: a patient collector
                # does not impose its wait on the others. With a shared deadline, a 0.5 s
                # source waited for the 4 s of its slowest neighbour.
                remaining = max(0.0, start + collector.deadline_seconds - time.monotonic())
                try:
                    readings = job.result(timeout=remaining)
                except concurrent.futures.TimeoutError:
                    known = self._known(collector.key)
                    in_flight = known is None
                    readings = known or [Reading.unavailable(
                        collector.key, collector.source,
                        f"lettura in corso da oltre {collector.deadline_seconds:.1f}s: "
                        f"comparirà al prossimo aggiornamento")]
            panel = self._panel(collector, readings)
            if in_flight:
                panel.update(loading=True, loading_for_s=self._in_flight_for(collector.key))
            panels.append(panel)
        return {
            "identity": self.identity(),
            "panels": panels,
            "turn": self.channel.snapshot(),
            "write": {**self.submitter.status(),
                      "actions": self.submitter.actions(self.active_capabilities()),
                      "commands": self.submitter.actions(self.active_capabilities(), include_all=True)},
            "concurrency": self.concurrency(),
            "voice": self.voice.state().as_dict(),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }

    # ── push channel (SSE): subscribers, invalidation, frame ───────────────────────────
    #
    # The channel does NOT call `observe()`: `observe()` waits until the deadline of each
    # collector, and cold coordination takes seven times as long. Here no
    # response waits for a reading. The initial state is composed from what exists (cache or
    # «reading in progress» with its reason), and every panel goes out by itself, as a message
    # of its own, as soon as its reading ends. The slow collector does not hold the others back.

    def subscribe(self, maximum: int, queue_max: int = 256):
        """A channel client. `None` if the subscribers are already `maximum`.

        The first subscriber turns on the source watcher; the last to leave turns it off:
        with nobody looking, the plancia spends nothing to notice changes.
        """
        with self._lock:
            if len(self._subscribers) >= maximum:
                return None
            subscriber = Subscriber(queue.Queue(maxsize=queue_max))
            self._subscribers.append(subscriber)
            if self._watcher is None:
                self._watcher = Watcher(default_sources(self.root),
                                                on_change=self._invalidate,
                                                on_each_round=self._round)
                self._context_signature = None
                self._watcher.start()
        return subscriber

    def unsubscribe(self, subscriber) -> None:
        with self._lock:
            # Not `list.remove`: the write ban on the AST reads it by name.
            self._subscribers = [i for i in self._subscribers if i is not subscriber]
            stopped = None
            if not self._subscribers and self._watcher is not None:
                # The dirty ones stay: `observe()` re-reads them on the next request.
                stopped, self._watcher = self._watcher, None
        if stopped is not None:
            stopped.stop()

    @property
    def subscribers(self) -> int:
        with self._lock:
            return len(self._subscribers)

    def watcher_state(self) -> list:
        watcher = self._watcher
        return watcher.state() if watcher is not None else []

    def _invalidate(self, keys: set, cause: str) -> None:
        with self._lock:
            for key in keys:
                if key == CONTEXT:
                    self._context_cache["_sporca"] = True
                else:
                    self._dirty.setdefault(key, cause)
        self._launch_dirty()

    def _time_threshold(self, c, watched: set) -> float:
        """After how long a collector is re-read even without any change of its sources.

        Watched: only the event, unless the reading ages by itself (`TIME_DEPENDENT`,
        which keep `refresh_seconds` as a ceiling, or the old polling step if it is 0).
        Not watched (a collector without a source declared in `visual.invalidation`): its
        `refresh_seconds`, or the old polling step, because otherwise it would never
        be re-read.
        """
        if c.key in watched and c.key not in TIME_DEPENDENT:
            return float("inf")
        return c.refresh_seconds or UNWATCHED_REREAD_S

    def _round(self) -> None:
        """Called by the watcher at every step: time-based expiries, deferred re-reads,
        frame of the state."""
        watcher = self._watcher
        watched = watcher.watched if watcher is not None else set()
        with self._lock:
            for factory in _collectors():
                key = factory.key
                if key in self._pending or key in self._dirty:
                    continue
                latest = self._latest.get(key)
                if latest is None:
                    self._dirty[key] = "prima lettura"
                elif latest[0].age_seconds() >= self._time_threshold(factory, watched):
                    self._dirty[key] = "lettura scaduta per tempo"
        self._launch_dirty()
        now = time.monotonic()
        if now - self._context_at >= CONTEXT_STEP_S:
            self._context_at = now
            context = self.context()
            signature = json.dumps(_without_volatile(context), sort_keys=True, default=str)
            if signature != self._context_signature:
                # The first one too: the initial state may have gone out with the concurrency
                # still «loading». A `context` equal to the one already seen costs little.
                self._context_signature = signature
                self._publish("context", context)

    def _launch_dirty(self) -> None:
        """Re-reads the dirty collectors that do not already have a reading in flight, respecting
        the minimum interval between two re-reads (`MIN_REREAD_S`)."""
        now = time.monotonic()
        # Choice and start under the same lock: the watcher and the readers that
        # finish call it, and between the choice and the start another thread would launch the same reading.
        with self._lock:
            for factory in _collectors():
                key = factory.key
                if key not in self._dirty or key in self._pending:
                    continue
                if now - self._started_at.get(key, -1e9) < MIN_REREAD_S.get(key, 0.0):
                    continue                   # deferred: a later round launches it
                self._read(self._instance(factory))

    def context(self) -> dict:
        """What surrounds the panels: turn, writing, concurrency, voice.

        Turn, writing and voice are in memory. The capabilities read the config (~10 ms):
        they are re-read inline when the cache is invalidated. Concurrency is not: it reads the
        session registry, and under load 1.3-3.9 s were measured. It is not in the critical
        path: until there is a value it declares «reading in progress», and the value
        arrives as `context` as soon as ready. An expired cache (change of the config or of the
        registry, or `CONTEXT_CEILING_S`) keeps serving the old value, with its age,
        while the new one is computed.
        """
        with self._lock:
            cache = self._context_cache
            expired = time.monotonic() - cache.get("_a", 0.0) > CONTEXT_CEILING_S or cache.get("_sporca")
            capability = None if expired else cache.get("capability")
            concurrency = cache.get("concorrenza")
        if capability is None:
            capability = self.active_capabilities()
            with self._lock:
                self._context_cache["capability"] = capability
        if expired or concurrency is None:
            self._compute_concurrency()
        if concurrency is None:
            concurrency = {"other_sessions": None, "observable": False, "arbitrates": False,
                           "loading": True,
                           "reason": "lettura del registro sessioni in corso: arriva appena pronta"}
        return {
            "turn": self.channel.snapshot(),
            "write": {**self.submitter.status(), "actions": self.submitter.actions(capability),
                      "commands": self.submitter.actions(capability, include_all=True)},
            "concurrency": concurrency,
            "voice": self.voice.state().as_dict(),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }

    def _compute_concurrency(self) -> None:
        with self._lock:
            if self._concurrency_in_flight is not None:
                return
            self._context_cache["_sporca"] = False
            self._context_cache["_a"] = time.monotonic()
            self._concurrency_in_flight = self._pool.submit(self.concurrency)
        self._concurrency_in_flight.add_done_callback(self._concurrency_ready)

    def _concurrency_ready(self, job) -> None:
        try:
            value = job.result()
        except Exception as problem:  # noqa: BLE001
            value = {"other_sessions": None, "observable": False, "arbitrates": False,
                      "reason": f"{type(problem).__name__}: {problem}"}
        with self._lock:
            self._concurrency_in_flight = None
            self._context_cache["concorrenza"] = value
        # The next `_round` compares the signature and publishes the `context` if it changed.

    def panels_without_waiting(self) -> list:
        """The panels as of the last reading of each source, WITHOUT waiting for any reading: the
        semantics of `/api/stato-dati` (TSK-1250, coordination decision of 2026-11-27).

        Compared with `observe()`: same known outcome per source (`_known`, the most recent between
        failure and successful reading, TSK-1146), but no wait for the deadline and no re-read of an
        already known source (`/api/state` and the channel refresh it; the age stays true, so an
        old source is called stale). What changes for a source NEVER read: `observe()` started the
        reading and waited for it until its deadline, and could answer with the value; here the
        reading is started and the answer is at once «loading», with `loading_for_s` from the
        start. The value arrives at the next render.

        Compared with `snapshot()`: that one serves the cache before a more recent failure (fine
        for the initial state of the channel, not for saying the state of a source)."""
        panels = []
        for factory in _collectors():
            c = self._instance(factory)
            known = self._known(c.key)
            with self._lock:
                in_flight = c.key in self._pending
            if known is None and not in_flight:
                self._read(c)
            readings = known or [Reading.unavailable(
                c.key, c.source, "prima lettura in corso: il valore comparirà al prossimo aggiornamento")]
            panel = self._panel(c, readings)
            if known is None:
                panel.update(loading=True, loading_for_s=self._in_flight_for(c.key))
            panels.append(panel)
        return panels

    def snapshot(self) -> dict:
        """The complete state, in the shape of `/api/state`, WITHOUT waiting for any reading.

        Each panel carries in addition `loading`: true if a reading is in flight or there is
        no value yet. A panel never read declares «reading in progress» with its
        reason and arrives as a message of its own as soon as ready.
        """
        panels = []
        for factory in _collectors():
            c = self._instance(factory)
            with self._lock:
                readings = self._cache.get(c.key) or self._latest.get(c.key)
                in_flight = c.key in self._pending or c.key in self._dirty
            if readings is None:
                readings = [Reading.unavailable(
                    c.key, c.source, "lettura in corso: il valore arriva appena pronto")]
                in_flight = True
            panel = self._panel(c, readings)
            panel["loading"] = in_flight
            if in_flight and not panel["observable"]:
                panel["loading_for_s"] = self._in_flight_for(c.key)
            panels.append(panel)
        return {"identity": self.identity(), "panels": panels, **self.context()}

    def _publish(self, kind: str, data: dict) -> None:
        with self._lock:
            self._sequence += 1
            message = (kind, self._sequence, data)
            for subscriber in list(self._subscribers):
                try:
                    subscriber.queue.put_nowait(message)
                except queue.Full:
                    # A client that does not read must not make memory grow without limit:
                    # it is closed, and it reconnects receiving the whole state.
                    subscriber.overflowed = True

    def reading_now(self) -> list:
        with self._lock:
            return sorted(set(self._pending) | set(self._dirty))


class Subscriber:
    """A channel client: its queue and the signal that it is not keeping up."""

    def __init__(self, work_queue: "queue.Queue") -> None:
        self.queue = work_queue
        self.overflowed = False


#: How often a collector without `refresh_seconds` that has no watched sources
#: or whose reading ages by itself is re-read by time. It is the old polling step.
UNWATCHED_REREAD_S = 5.0
#: How often the frame of the state (turn, writing, voice) is compared: they are in memory.
CONTEXT_STEP_S = 0.25
#: Ceiling of the capability and concurrency cache, even without any file change.
CONTEXT_CEILING_S = 10.0
#: Fields that change at every reading and by themselves do not make a context a new one.
_VOLATILE = {"observed_at", "elapsed_seconds", "observation_age_s", "age_minutes"}


def _without_volatile(value):
    if isinstance(value, dict):
        return {k: _without_volatile(v) for k, v in value.items() if k not in _VOLATILE}
    if isinstance(value, list):
        return [_without_volatile(v) for v in value]
    return value
