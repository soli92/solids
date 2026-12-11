"""The visual channel of the `FactoryRuntime` contract (US-280).

`wiki/concepts/voice-channel-factory.md` §Principio cardine lists *Visual
(screen/editor/terminal)* as a channel of equal rank, and the invariant on `Artifact`
in §Interfaccia FactoryRuntime states that the content «reaches only the visual
channel (structured stdout in the MVP)». This module replaces that parenthesis: the
channel stops being a placeholder.

The contract is NOT modified. It is imported and consumed here; `git diff voice/` must
stay empty in every task of this epic.

INHERITED INVARIANT, in the opposite direction: `Artifact.content` never leaves here
towards a speech-synthesis component. The audio channel has a router that prevents it
upstream; this channel offers no way back. `tts_payload()` exists precisely to make the
rule executable instead of hoped for, and is checked by a regression test.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from voice.runtime.factory_runtime import (
    Acknowledgment, Artifact, Done, Error, Progress, Question, SpokenSummary,
)

MAX_TIMELINE = 200

#: Types the contract routes exclusively to the visual channel.
VISUAL_ONLY = (Artifact,)

#: Types the contract routes (also) to the TTS.
SPEAKABLE = (Acknowledgment, SpokenSummary, Question, Error)


def kind_of(event: Any) -> str:
    return type(event).__name__.lower()


def tts_payload(event: Any) -> str | None:
    """What of this event may be spoken. `None` = nothing.

    The only place where the visual channel decides what would be legitimate to pass to
    the TTS. For `Artifact` the answer is `None` **always**, and the US-280 regression
    test fails if this function returns its content.
    """
    if isinstance(event, Artifact):
        return None
    if isinstance(event, SPEAKABLE):
        return getattr(event, "text", None) or getattr(event, "message", None)
    return None


@dataclass
class TurnState:
    """Observable state of a turn, as the screen sees it."""

    acknowledged_at: float | None = None
    acknowledgment: str | None = None
    progress: dict | None = None
    summary: str | None = None
    artifacts: list[dict] = field(default_factory=list)
    question: str | None = None
    error: str | None = None
    done: bool = False
    started_at: float = field(default_factory=time.time)

    @property
    def ack_latency_ms(self) -> float | None:
        if self.acknowledged_at is None:
            return None
        return round((self.acknowledged_at - self.started_at) * 1000, 1)

    @property
    def phase(self) -> str:
        if self.error:
            return "errore"
        if self.question:
            return "attesa-risposta"     # the human gate: the most important state
        if self.done:
            return "concluso"
        if self.progress or self.acknowledgment:
            return "in-lavorazione"
        return "inattivo"


class VisualChannel:
    """Consumer of the seven `RuntimeEvent` types. Thread-safe, no disk I/O."""

    def __init__(self, max_timeline: int = MAX_TIMELINE) -> None:
        self._lock = threading.Lock()
        self._turn = TurnState()
        self._timeline: deque[dict] = deque(maxlen=max_timeline)
        self._last_at: float | None = None

    # -- ingestion ------------------------------------------------------------
    def consume(self, event: Any) -> dict:
        """Absorbs an event and returns its visual rendering."""
        now = time.time()
        rendered: dict = {"kind": kind_of(event), "at": now, "speakable": tts_payload(event)}

        with self._lock:
            turn = self._turn
            if isinstance(event, Acknowledgment):
                turn.acknowledged_at = now
                turn.acknowledgment = event.text
                rendered["text"] = event.text

            elif isinstance(event, Progress):
                # pct=None -> INDETERMINATE progress. A bar stuck at zero would say
                # «no progress», which is something else.
                turn.progress = {"text": event.text, "pct": event.pct,
                                 "indeterminate": event.pct is None}
                rendered.update(turn.progress)

            elif isinstance(event, SpokenSummary):
                turn.summary = event.text
                rendered["text"] = event.text

            elif isinstance(event, Artifact):
                item = {"kind": event.kind, "content": event.content, "at": now}
                turn.artifacts.append(item)
                rendered.update({"artifact_kind": event.kind, "content": event.content})
                rendered["speakable"] = None   # explicit: never speakable

            elif isinstance(event, Question):
                turn.question = event.text
                rendered["text"] = event.text

            elif isinstance(event, Error):
                turn.error = event.message
                rendered["text"] = event.message

            elif isinstance(event, Done):
                turn.done = True

            else:
                rendered["kind"] = "sconosciuto"
                rendered["text"] = repr(event)

            self._timeline.append(rendered)
            self._last_at = now
        return rendered

    def begin_turn(self) -> None:
        with self._lock:
            self._turn = TurnState()

    def answer_question(self) -> None:
        """The gate has been resolved. Wave C will link it to a `submit()`."""
        with self._lock:
            self._turn.question = None

    # -- observation ----------------------------------------------------------
    def snapshot(self) -> dict:
        with self._lock:
            turn = self._turn
            return {
                "phase": turn.phase,
                "acknowledgment": turn.acknowledgment,
                "ack_latency_ms": turn.ack_latency_ms,
                "progress": turn.progress,
                "summary": turn.summary,
                "question": turn.question,
                "error": turn.error,
                "done": turn.done,
                "artifacts": list(turn.artifacts),
                "artifact_count": len(turn.artifacts),
                # Declared delay: a channel that lags behind the other says so,
                # instead of looking up to date (US-295).
                "delay_s": None if self._last_at is None else round(time.time() - self._last_at, 2),
                "timeline": list(self._timeline)[-40:][::-1],
            }
