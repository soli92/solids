"""
voice/core/session.py — Tracks the context of a single voice session.

Every session is born with a short unique identifier (first 8 chars of a uuid4)
and records the start time and the number of completed turns.

Typical use (from the state machine):

    from voice.core.session import new_session

    session = new_session()
    turn_id = session.new_turn()    # es. "a3f2b1c4-t1"
    # pass turn_id or session.session_id to runtime.submit(...)
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone


class VoiceSession:
    """Context of a voice session.

    Attributes:
        session_id:  Short unique identifier (e.g. ``"a3f2b1c4"``).
                     Derived from the first 8 characters of a uuid4. Passed to
                     FactoryRuntime.submit() as session_id.
        started_at:  Unix timestamp (float) of the creation moment.
                     Compatible with the DoD field of US-143 AC2 (``started_at: float``).
        turn_count:  Number of turns completed in the session (starts at 0).
    """

    def __init__(self) -> None:
        self.session_id: str = str(uuid.uuid4())[:8]
        self.started_at: float = time.time()
        self.turn_count: int = 0

    @property
    def started_at_dt(self) -> datetime:
        """Start timestamp as a UTC datetime (convenience)."""
        return datetime.fromtimestamp(self.started_at, tz=timezone.utc)

    def new_turn(self) -> str:
        """Increment the turn counter and return the ID of the current turn.

        Format: ``"{session_id}-t{turn_count}"``, e.g. ``"a3f2b1c4-t1"``.

        Returns:
            Identifier string of the turn (passed to runtime.submit() as
            session_id if per-turn granularity is wanted).
        """
        self.turn_count += 1
        return f"{self.session_id}-t{self.turn_count}"

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"VoiceSession("
            f"session_id={self.session_id!r}, "
            f"started_at={self.started_at:.3f}, "
            f"turn_count={self.turn_count})"
        )


def new_session() -> VoiceSession:
    """Create and return a new VoiceSession.

    Factory function (DoD US-143 AC2): equivalent to ``VoiceSession()``,
    exported as a named entry point for semantic clarity.

    Returns:
        VoiceSession with a unique session_id and turn_count=0.
    """
    return VoiceSession()


# ---------------------------------------------------------------------------
# Seam session-owner (US-170 EP-046)
# ---------------------------------------------------------------------------

from dataclasses import dataclass, field  # noqa: E402


@dataclass
class SessionContext:
    """Identifying context of a voice session.
    Candidate owner: VoiceSessionManager (seam US-170 EP-046).
    """
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class VoiceSessionManager:
    """Candidate owner of the session context quality.
    No-op interface: should_reset() always returns False.
    The semantic timeout is out of scope; see voice/docs/session-owner-gap.md.
    """
    def __init__(self) -> None:
        self.context = SessionContext()

    def should_reset(self) -> bool:
        """Hook for future session-reset logic. Always False (no-op)."""
        return False

    def end(self) -> None:
        """Stub called at the end of the session. Future implementation."""
        pass
