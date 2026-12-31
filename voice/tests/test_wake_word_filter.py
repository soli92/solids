"""voice/tests/test_wake_word_filter.py — Post-activation wake-word filter tests (TSK-338).

Scenarios:
  1. Transcript similar to the wake word → discarded (AC2)
  2. Transcript of a real command → forwarded to runtime.submit (AC3)
  3. DEBUG log contains the discarded text and the Levenshtein distance (AC4)
  4. Correctness of levenshtein() on three edge cases (AC - function)
  5. No-op when _skip_next_utterance=False → normal forwarding (AC6)

Framework: pytest + unittest.mock.AsyncMock / MagicMock.
Does not start audio hardware: unit tests of the FSM logic in isolation.
The I/O dependencies (stdin input, HW playback) are patched via asyncio.to_thread.
"""
from __future__ import annotations

import asyncio
import logging
import queue as _queue_module
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from voice.config import VoiceConfig
from voice.core.state_machine import VoiceStateMachine
from voice.vad.wake_word import levenshtein


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_config(keyword: str = "prometeus", filter_threshold: int = 3) -> VoiceConfig:
    """Minimal PTT config (no wake-word hardware, no barge-in) for the tests."""
    cfg = VoiceConfig()
    cfg.wake_word.keyword = keyword
    cfg.wake_word.filter_threshold = filter_threshold
    cfg.wake_word.enabled = False  # PTT: salta il detector hardware in IDLE
    cfg.barge_in.enabled = False
    return cfg


def _build_fsm(
    keyword: str = "prometeus",
    filter_threshold: int = 3,
) -> tuple[VoiceStateMachine, MagicMock, AsyncMock, MagicMock]:
    """
    Instantiate VoiceStateMachine with all the dependencies injected as mocks.

    Returns:
        (fsm, capture, stt, runtime)
    """
    cfg = _make_config(keyword=keyword, filter_threshold=filter_threshold)

    capture = MagicMock()
    capture.queue = _queue_module.Queue()

    vad = MagicMock()
    # feed_frame returns True on first frame: immediate VAD endpoint,
    # CATTURA loop exits after single frame without waiting for real silence.
    vad.feed_frame.return_value = True

    stt: AsyncMock = AsyncMock()
    tts = MagicMock()
    playback = MagicMock()
    runtime = MagicMock()

    router = MagicMock()
    # route returns False → runtime event-loop exits immediately (Done semantics)
    router.route = AsyncMock(return_value=False)

    fsm = VoiceStateMachine(
        config=cfg,
        capture=capture,
        vad=vad,
        stt=stt,
        tts=tts,
        playback=playback,
        runtime=runtime,
        router=router,
    )
    return fsm, capture, stt, runtime


async def _empty_async_gen(*args, **kwargs):
    """Empty async generator: simulates runtime.submit with no TTS events produced."""
    return
    yield  # pragma: no cover — makes the function an async generator


def _put_audio_frame(q: _queue_module.Queue) -> None:
    """Insert a synthetic audio frame into the queue (avoids the 'no audio' branch).

    Shape (512, 1) float32, non-zero energy because the VAD RMS gate
    requires a signal > 0.
    """
    frame = np.zeros((512, 1), dtype=np.float32)
    frame[0, 0] = 0.1
    q.put(frame)


async def _run_once_patched(fsm: VoiceStateMachine, transcript: str) -> None:
    """
    Run run_once() with minimal patches to avoid blocking I/O and hardware.

    Patches:
      - asyncio.to_thread -> async no-op (bypasses input() from stdin and HW playback)
      - stt.transcribe -> AsyncMock returning `transcript`

    The synthetic audio frame inserted into the queue before the call guarantees
    that captured_frames is not empty and audio_bytes is non-empty.

    runtime.submit must be configured before calling this function.
    """
    _put_audio_frame(fsm._capture.queue)
    fsm._stt.transcribe.return_value = transcript

    async def _noop_to_thread(func, *args, **kwargs):
        """Replaces asyncio.to_thread: returns None without running the callable."""
        return None

    with patch("asyncio.to_thread", new=_noop_to_thread):
        await fsm.run_once()


# ---------------------------------------------------------------------------
# Test 1 — Wake-word transcript discarded (AC2)
# ---------------------------------------------------------------------------


def test_wake_word_utterance_discarded():
    """
    AC2: with _skip_next_utterance=True and transcript == wake word (distance 0 < threshold 3),
    runtime.submit is NOT called and the flag is reset to False.
    """
    fsm, _capture, _stt, runtime = _build_fsm()

    # Simulate moment right after wake_word_detected (TSK-335)
    fsm._skip_next_utterance = True

    runtime.submit = MagicMock(side_effect=lambda *a, **kw: _empty_async_gen())

    asyncio.run(_run_once_patched(fsm, "prometeus"))

    runtime.submit.assert_not_called()
    assert fsm._skip_next_utterance is False, (
        "_skip_next_utterance must be reset to False after the filter"
    )


# ---------------------------------------------------------------------------
# Test 2 — Real command transcript forwarded (AC3)
# ---------------------------------------------------------------------------


def test_real_command_is_forwarded():
    """
    AC3: with _skip_next_utterance=True but a distant transcript (distance >> threshold),
    runtime.submit IS called with the transcribed text and the flag is reset.
    """
    fsm, _capture, _stt, runtime = _build_fsm()
    fsm._skip_next_utterance = True

    submit_calls: list[tuple[str, str]] = []

    async def _tracking_gen(text: str, session_id: str):
        submit_calls.append((text, session_id))
        return
        yield  # pragma: no cover

    runtime.submit = MagicMock(side_effect=lambda *a, **kw: _tracking_gen(*a, **kw))

    asyncio.run(_run_once_patched(fsm, "apri il kanban"))

    assert len(submit_calls) == 1, (
        "runtime.submit must be called exactly once"
    )
    assert submit_calls[0][0] == "apri il kanban", (
        "runtime.submit must receive the original transcribed text"
    )
    assert fsm._skip_next_utterance is False, (
        "_skip_next_utterance must be reset also when the text is forwarded"
    )


# ---------------------------------------------------------------------------
# Test 3 — DEBUG log with discarded text and distance (AC4)
# ---------------------------------------------------------------------------


def test_debug_log_distance(caplog: pytest.LogCaptureFixture):
    """
    AC4: when the transcript is discarded, the DEBUG log reports the discarded
    text and the computed Levenshtein distance value.

    The expected logger is 'voice.core.state_machine' (log = logging.getLogger(__name__)).
    The expected message is: "Wake-word utterance discarded: 'prometeus' (Levenshtein distance=0)"
    """
    fsm, _capture, _stt, runtime = _build_fsm()
    fsm._skip_next_utterance = True
    runtime.submit = MagicMock(side_effect=lambda *a, **kw: _empty_async_gen())

    with caplog.at_level(logging.DEBUG, logger="voice.core.state_machine"):
        asyncio.run(_run_once_patched(fsm, "prometeus"))

    assert "prometeus" in caplog.text, (
        "The DEBUG log must contain the discarded text ('prometeus')"
    )
    assert "distance=0" in caplog.text, (
        "The DEBUG log must contain the computed distance (0 for an identical string)"
    )


# ---------------------------------------------------------------------------
# Test 4 — levenshtein() correctness
# ---------------------------------------------------------------------------


def test_levenshtein_correctness():
    """
    Verifies the correctness of levenshtein() for the three cases documented in the DoD of TSK-336:
      - identical string -> distance 0
      - one added character ('prometheus' vs 'prometeus') -> distance 1
      - completely different text -> distance > threshold (3)
    """
    assert levenshtein("prometeus", "prometeus") == 0
    assert levenshtein("prometeus", "prometheus") == 1
    assert levenshtein("apri il kanban", "prometeus") > 3


# ---------------------------------------------------------------------------
# Test 5 — No-op without wake word (AC6)
# ---------------------------------------------------------------------------


def test_no_op_without_wake_word():
    """
    AC6: when _skip_next_utterance=False (default, no wake word activation),
    the filter is a transparent no-op: runtime.submit is called normally
    for any text, regardless of the distance from the wake word.
    """
    fsm, _capture, _stt, runtime = _build_fsm()

    # Verify flag is False by default (never activated)
    assert fsm._skip_next_utterance is False

    submit_calls: list[tuple[str, str]] = []

    async def _tracking_gen(text: str, session_id: str):
        submit_calls.append((text, session_id))
        return
        yield  # pragma: no cover

    runtime.submit = MagicMock(side_effect=lambda *a, **kw: _tracking_gen(*a, **kw))

    asyncio.run(_run_once_patched(fsm, "qualsiasi comando"))

    assert len(submit_calls) == 1, (
        "runtime.submit must be called even without wake word activation"
    )
    assert submit_calls[0][0] == "qualsiasi comando"
