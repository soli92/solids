"""The conversation with the factory: one thread, in memory, over the queue of `Submitter` (EP-134).

ADR-EP134-001: a message is a turn of `Submitter.send()`, with the same queue, confirmation class and
deadline as the commands; the answer is the full text `Artifact`, the turn's `Progress` events are its
steps. Messages of a thread continue the same CLI session (`--resume`, TSK-1406) when the runtime can;
when it cannot, the thread says so instead of pretending.

This module writes no file: the thread lives in the plancia's process and is lost on restart. The
transcripts of the sessions stay where the runtime already writes them.
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from visual.submit import RuntimeUnavailable, Submitter, Turn

#: Messages kept in the thread: the oldest leave first. In memory only.
MAX_MESSAGES = 50

#: Statuses of `Submitter.send()` that put a message in the thread.
_ACCEPTED = {"avviato", "in-coda"}

#: The consequence the confirmation of a message names (shown to people, Italian): the one certain effect of a
#: message, instead of the generic text of an unclassified command (UX/UI review of TSK-1408, F2).
MESSAGE_CONSEQUENCE = ("Il messaggio avvia una sessione della factory: consuma token e puo' modificare i file "
                       "del repository, come una richiesta scritta nel terminale.")


@dataclass
class Message:
    """A message of the person and what the factory did with it."""

    id: str
    text: str
    sent_at: float
    turn: Turn
    #: The thread id the turn continued, read when it started; `None` for the first of a thread.
    continued: str | None = None
    reply: str | None = None
    steps: list[str] = field(default_factory=list)
    question: str | None = None
    error: str | None = None

    def as_dict(self) -> dict:
        return {"id": self.id, "text": self.text, "sent_at": self.sent_at, "turn": self.turn.id,
                "status": self.turn.status, "reply": self.reply, "steps": list(self.steps),
                "question": self.question, "error": self.error,
                "continues_session": self.continued is not None}


class Conversation:
    """One thread of messages; the queue, the confirmation and the deadline are the `Submitter`'s."""

    def __init__(self, submitter: Submitter) -> None:
        self.submitter = submitter
        self._messages: list[Message] = []
        #: The CLI session the next message continues: from `thread_of` of the last finished turn.
        self._thread: str | None = None
        self._lock = threading.Lock()

    # -- continuity ------------------------------------------------------------
    def continuity(self) -> dict:
        """Whether the messages of this thread continue one session, with the reason when they do not."""
        try:
            runtime = self.submitter.runtime()
        except RuntimeUnavailable as problem:
            return {"supported": None, "session": None,
                    "reason": f"non verificabile: il runtime non è disponibile ({problem})"}
        if getattr(runtime, "supports_threads", False):
            return {"supported": True, "session": self._thread, "reason": None}
        return {"supported": False, "session": None,
                "reason": f"ogni messaggio è una sessione nuova: l'adapter {type(runtime).__name__} "
                          "non continua una conversazione"}

    def _current_thread(self) -> str | None:
        with self._lock:
            return self._thread

    # -- events ----------------------------------------------------------------
    def _on_event(self, message: Message, turn: Turn, event: Any) -> None:
        from voice.runtime.factory_runtime import Acknowledgment, Artifact, Error, Progress, Question

        if event is None:
            self._finished(turn)
            return
        with self._lock:
            if isinstance(event, Acknowledgment) and message.continued is None:
                message.continued = self._thread
            elif isinstance(event, Progress):
                message.steps.append(event.text)
            elif isinstance(event, Artifact) and event.kind == "text":
                message.reply = event.content
            elif isinstance(event, Question):
                message.question = event.text
            elif isinstance(event, Error):
                message.error = event.message

    def _finished(self, turn: Turn) -> None:
        """A turn of the thread ended: the next message continues the session it declared."""
        try:
            runtime = self.submitter.runtime()
        except RuntimeUnavailable:
            return
        if not getattr(runtime, "supports_threads", False):
            return
        session = runtime.thread_of(turn.id)
        if session:
            with self._lock:
                self._thread = session

    # -- verbs -----------------------------------------------------------------
    def send(self, text: str, *, confirm: bool = False) -> dict:
        """Queues a message: the same answers as `/api/invia` (`conferma-richiesta`, `in-coda`, `avviato`,
        `non-disponibile`, `argomento-mancante`), plus the message id when it entered the thread."""
        # The turn may start, and emit, before `send` returns: its events wait here until the message
        # exists, then are replayed in order. One lock per message keeps replay and new events in order.
        holder: dict[str, Any] = {"m": None, "pending": []}
        order = threading.Lock()

        def observer(turn: Turn, event: Any) -> None:
            with order:
                if holder["m"] is None:
                    holder["pending"].append((turn, event))
                else:
                    self._on_event(holder["m"], turn, event)

        outcome = self.submitter.send(text, confirm=confirm, thread_from=self._current_thread,
                                      observer=observer)
        if outcome.get("status") == "conferma-richiesta":
            return {**outcome, "consequence": MESSAGE_CONSEQUENCE}
        if outcome.get("status") not in _ACCEPTED:
            return outcome
        turn = self.submitter.find(outcome["turn"])
        if turn is None:   # finished and archived before we looked: never seen in practice, said anyway
            return {**outcome, "message": None}
        message = Message(id=str(uuid.uuid4())[:8], text=text, sent_at=time.time(), turn=turn)
        with self._lock:
            self._messages.append(message)
            del self._messages[:-MAX_MESSAGES]
        with order:
            holder["m"] = message
            for turn_seen, event in holder["pending"]:
                self._on_event(message, turn_seen, event)
            holder["pending"].clear()
        return {**outcome, "message": message.id}

    def stop(self, message_id: str) -> dict:
        """Stops a message, queued or running, through `Submitter.stop` (`FactoryRuntime.cancel()`)."""
        with self._lock:
            message = next((m for m in self._messages if m.id == message_id), None)
        if message is None:
            return {"status": "nessun-messaggio", "reason": "nessun messaggio con questo id nel filo"}
        return {**self.submitter.stop(message.turn.id), "message": message_id}

    def reset(self) -> dict:
        """A new thread: the messages are forgotten and the next one starts a fresh session. Refused while
        a message of the thread is queued or running."""
        with self._lock:
            busy = [m.id for m in self._messages if not m.turn.finished]
            if busy:
                return {"status": "occupato",
                        "reason": "un messaggio del filo è in coda o in corso: fermalo o aspetta che finisca"}
            self._messages.clear()
            self._thread = None
        return {"status": "nuovo-filo"}

    def view(self) -> dict:
        """The thread as the page reads it."""
        with self._lock:
            messages = [m.as_dict() for m in self._messages]
        return {"messages": messages, "continuity": self.continuity(), "max_messages": MAX_MESSAGES,
                "in_memory": True}
