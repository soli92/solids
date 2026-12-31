"""
voice/runtime/factory_runtime.py — Abstract FactoryRuntime interface and event taxonomy.

This module defines the contract (§7) between the voice layer and any LLM runtime.
FactoryRuntime is the only point of contact: it receives text + session_id and returns an
async stream of typed events.

Contract §7.2:
  - submit() MUST emit Acknowledgment within a few hundred ms for long jobs.
  - Artifact.content must NEVER be passed to any TTS component (US-145 AC3).
    Only SpokenSummary, Acknowledgment and Question are routed to the TTS via the router.
  - cancel() is idempotent: calling it several times for the same session_id causes no errors.
  - aclose() releases resources and may be called even if no submit() is running.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Union


# ---------------------------------------------------------------------------
# Event taxonomy (output of the runtime toward the voice layer)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Acknowledgment:
    """
    Immediate acknowledgment of receipt («ci sto lavorando...»).

    It must be emitted within a few hundred ms of the start of processing
    (contract §7.2: responsiveness for long jobs).
    Destination: TTS queue (spoken right away by the speech synthesizer).
    """
    text: str


@dataclass(frozen=True)
class Progress:
    """
    Optional progress update during processing.

    pct: completion percentage, None if not available.
    Destination: visual channel (progress bar); possibly a short announcement to the TTS.
    """
    text: str
    pct: float | None = None


@dataclass(frozen=True)
class SpokenSummary:
    """
    Summary of the processing, meant to be spoken by the TTS.

    It is the ONLY LLM response text routed to the TTS queue.
    Produced by the router (voice/core/router.py), which extracts the spoken summary
    from the raw runtime stream.
    Destination: TTS queue (via the router, the only authorised path).
    """
    text: str


@dataclass(frozen=True)
class Artifact:
    """
    Structured artifact produced by the processing (code, diff, log, JSON, table...).

    NON-NEGOTIABLE INVARIANT — contract §4.2 and US-145 AC3:
      Artifact.content must NEVER be passed to any TTS component.
      The router (voice/core/router.py) guarantees that it reaches only
      the visual channel (structured stdout in the MVP). There is no code path
      that transfers this field to piper_tts or to any other synthesizer.

    kind: category of the artifact (e.g. "text", "code", "diff", "json", "table").
    content: raw content — NEVER to the TTS.
    Destination: visual channel ONLY.
    """
    kind: str
    content: str


@dataclass(frozen=True)
class Question:
    """
    Clarification question that requires a spoken answer from the user.

    Interrupts the current flow while waiting for voice input.
    Destination: TTS queue (the text is spoken to prompt an answer).
    """
    text: str


@dataclass(frozen=True)
class Done:
    """
    End-of-processing signal. Closes the current turn.

    Always the last event emitted by submit() on success.
    The state machine (voice/core/state_machine.py) uses Done to move
    from ELABORAZIONE to PARLATO (when at least one SpokenSummary is in the TTS queue)
    or straight to IDLE (if no spoken text was produced).
    """


@dataclass(frozen=True)
class Error:
    """
    Error during LLM processing or in the handling of the tool loop.

    message: human-readable description of the error (short, speakable).
    Destination: TTS queue (short version) + visual channel (detail).
    Always the last event emitted by submit() on a fatal error.
    """
    message: str


# Union type: every event that FactoryRuntime.submit() can emit
RuntimeEvent = Union[Acknowledgment, Progress, SpokenSummary, Artifact, Question, Done, Error]


# ---------------------------------------------------------------------------
# Abstract interface
# ---------------------------------------------------------------------------

class FactoryRuntime(ABC):
    """
    Contract §7 — the only point of contact between the voice layer and the LLM runtime.

    The voice layer (state_machine, router) does not know the implementation details
    of the runtime: it interacts only through this interface. This makes it possible to
    replace the concrete implementation (e.g. from CustomLoopAdapter to a future
    AgentSDKAdapter) without changing any voice component.

    Behaviour contract (§7.2):
      - submit() MUST emit Acknowledgment within a few hundred ms
        for jobs that need non-immediate processing.
      - Artifact.content must NEVER be passed to any TTS component (US-145 AC3).
      - cancel() is idempotent: calling it several times for the same session_id is safe.
      - aclose() releases resources safely even if no submit() is running.

    Concrete MVP implementation: CustomLoopAdapter (Option B, custom LLM+tool loop).
    See: voice/runtime/custom_loop_adapter.py

    Thread continuity (EP-134, ADR-EP134-001): a turn may continue the conversation of an earlier one.
    An adapter that can do it sets ``supports_threads = True``, takes the id of the thread in
    ``submit(..., thread=...)`` and gives the id to continue from with ``thread_of(session_id)`` once the
    turn is over. An adapter that cannot keeps the default ``False``: it accepts the argument and ignores
    it, and the caller reads ``supports_threads`` to say so instead of pretending the turn continued.
    """

    #: Whether ``submit(..., thread=...)`` continues an earlier conversation. Read by the caller.
    supports_threads: bool = False

    def thread_of(self, session_id: str) -> str | None:
        """The thread id a later turn passes to continue after turn ``session_id``; ``None`` when the
        adapter has no continuity or the turn produced none (it failed before the runtime answered)."""
        return None

    @abstractmethod
    async def submit(
        self, text: str, session_id: str, thread: str | None = None
    ) -> AsyncIterator[RuntimeEvent]:
        """
        Send the user directive to the LLM runtime and iterate over the response events.

        The method is an async generator: the voice layer consumes it with::

            async for event in runtime.submit(text, session_id):
                await router.dispatch(event)

        Contract:
          - MUST emit Acknowledgment as the first event, within a few hundred ms.
          - MUST emit Done (or Error) as the last event of the turn.
          - MUST check the cancel flag on every yield and end cleanly
            when cancel(session_id) is called (barge-in, Phase 3 US-144).
          - MUST NOT block the asyncio event loop: slow operations (HTTP calls,
            tool execution) must run on asyncio tasks or in an executor.

        Args:
            text: text transcribed by the STT (user directive in natural language).
            session_id: unique identifier of the current turn (UUID or string).
            thread: id of the thread to continue (from ``thread_of`` of an earlier turn), or ``None`` for
                a fresh conversation. Ignored when ``supports_threads`` is ``False``.

        Yields:
            RuntimeEvent: typed sequence of events in emission order.
        """
        ...

    @abstractmethod
    async def cancel(self, session_id: str) -> None:
        """
        Interrupt the processing in progress for the given session.

        Sets the cancel signal that the submit() generator checks on every yield.
        It does not block: it returns immediately; ending cleanly is up to the generator.

        Idempotent: calling it on a session_id that is not active, already completed or already
        cancelled raises nothing. Used for barge-in (Phase 3, US-144) and shutdown.

        Args:
            session_id: identifier of the session to interrupt.
        """
        ...

    @abstractmethod
    async def aclose(self) -> None:
        """
        Release the runtime resources (executor, HTTP/LLM connections, internal cache).

        Called by the state machine at the end of the voice session or on an
        unrecoverable fatal error. Idempotent: calling it several times is safe.
        """
        ...

    def is_consumer_alive(self) -> bool:
        """Pre-flight liveness check of the consumer. Default True (no producer/consumer decoupling).
        Overridden in FilePipeAdapter for TTL freshness on voice-consumer.alive.

        All the existing adapters (mock, ollama, claude-code, cursor, anthropic,
        custom-loop) inherit this default True → EP-044 behaviour unchanged.
        """
        return True
