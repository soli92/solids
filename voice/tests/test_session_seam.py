"""Test seam session-owner US-170 EP-046.

Verifies:
  TC1 — AC1: SessionContext and VoiceSessionManager importable with the right structure
  TC2 — AC3: should_reset() returns False in all scenarios
  TC3 — AC5: existing suite regression (import smoke test)
"""
import pytest

from voice.core.session import SessionContext, VoiceSessionManager


# ---------------------------------------------------------------------------
# TC1 — AC1: interface present and correct
# ---------------------------------------------------------------------------

def test_tc1_interface_present():
    """SessionContext and VoiceSessionManager importable with the right attributes and methods."""
    ctx = SessionContext()
    assert isinstance(ctx.session_id, str) and len(ctx.session_id) > 0
    assert isinstance(ctx.started_at, str) and "T" in ctx.started_at  # ISO 8601

    mgr = VoiceSessionManager()
    assert hasattr(mgr, "should_reset") and callable(mgr.should_reset)
    assert hasattr(mgr, "end") and callable(mgr.end)


# ---------------------------------------------------------------------------
# TC2 — AC3: should_reset() = False in all scenarios
# ---------------------------------------------------------------------------

def test_tc2_should_reset_always_false():
    """should_reset() must return False in all cases (no-op)."""
    mgr = VoiceSessionManager()
    assert mgr.should_reset() is False
    assert mgr.should_reset() is False
    assert mgr.should_reset() is False


# ---------------------------------------------------------------------------
# TC3 — AC5: existing suite regression (import smoke test)
# ---------------------------------------------------------------------------

def test_tc3_regression_import_voice_modules():
    """The main modules of the voice/ package must import without errors."""
    import voice.core.session  # noqa: F401
    import voice.core.side_channel  # noqa: F401
    import voice.config  # noqa: F401
    # Existing VoiceSession and new_session unchanged
    from voice.core.session import VoiceSession, new_session
    s = new_session()
    assert isinstance(s, VoiceSession)
    assert s.turn_count == 0
