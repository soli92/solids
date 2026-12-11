"""Parity between the audio channel and the visual channel (EP-067 US-295).

The contract is **asymmetric by construction**: voice and screen carry different
things — `SpokenSummary` to the TTS, `Artifact` to the screen only. Parity therefore does
not mean duplication: it means that the two channels describe the **same state**,
because they derive from the **same sequence of events**.

The way to guarantee it is not to reconcile two sources, it is to not have two. `Tee`
distributes a single flow to N consumers, in order, and each consumer applies its own
filter. So a divergence is not unlikely: it is **impossible by construction**, unless
a consumer raises — and in that case it is recorded instead of being left to vanish.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Protocol


class Consumer(Protocol):
    def consume(self, event: Any) -> Any: ...


class Tee:
    """One flow, N consumers, one order."""

    def __init__(self, *consumers: Consumer | Callable[[Any], Any]) -> None:
        self._consumers = list(consumers)
        self._lock = threading.Lock()
        self.counted = 0
        self.last_at: float | None = None
        #: Failures of a consumer. They do not propagate to the others — a broken channel
        #: must not shut down the other — but they are not lost either: an `except: pass`
        #: here would make the divergence invisible, the only outcome worse than having it.
        self.failures: list[dict] = []

    def add(self, consumer: Consumer | Callable[[Any], Any]) -> None:
        with self._lock:
            self._consumers.append(consumer)

    def dispatch(self, event: Any) -> None:
        with self._lock:
            consumers = list(self._consumers)
            self.counted += 1
            self.last_at = time.time()
        for consumer in consumers:
            try:
                function = getattr(consumer, "consume", consumer)
                function(event)
            except Exception as problem:  # noqa: BLE001
                self.failures.append({
                    "consumer": type(consumer).__name__,
                    "event": type(event).__name__,
                    "error": f"{type(problem).__name__}: {problem}",
                    "at": time.time(),
                })

    def status(self) -> dict:
        delay = None if self.last_at is None else round(time.time() - self.last_at, 2)
        return {
            "consumers": len(self._consumers),
            "events_distributed": self.counted,
            # A lagging channel DECLARES it. It does not pretend to be up to date.
            "last_event_delay_s": delay,
            "failures": self.failures[-5:],
            "in_parity": not self.failures,
        }
