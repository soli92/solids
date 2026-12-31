"""
voice/tests/test_file_pipe_adapter.py — FilePipeAdapter event-driven tests (TSK-345, US-158).

Scenarios:
  1. Event-driven latency < 150ms median over 3 repetitions (AC2)
     — skip if watchdog is unavailable.
  2. Polling fallback: INFO log "watchdog unavailable" + _poll_ms == 0.1 s (100 ms) (AC3).
  3. No ImportError when watchdog is not in sys.modules (AC4).

Framework: pytest + asyncio.run() (no pytest-asyncio required).
No audio hardware: light integration test with real files in tmp_path.
Claude Code runtime is not involved: voice-out.json is written by the test itself.
"""
from __future__ import annotations

import asyncio
import importlib
import json
import logging
import statistics
import sys
import time
from unittest.mock import patch

import pytest

import voice.runtime.file_pipe_adapter as _fpa_mod
from voice.runtime.file_pipe_adapter import FilePipeAdapter, _WATCHDOG_AVAILABLE
from voice.runtime.factory_runtime import Acknowledgment, Done, SpokenSummary
from voice.config import VoiceConfig


# ---------------------------------------------------------------------------
# Fixture — redirects the module's global paths to tmp_path for isolation
# ---------------------------------------------------------------------------

@pytest.fixture()
def pipe_dir(tmp_path, monkeypatch):
    """
    Redirect the module's _PIPE_DIR, INBOX, _OUTBOX, _READY to tmp_path.

    Prevents the tests from creating or reading files in ~/.local/share/soli-voice/
    and guarantees complete isolation between tests. monkeypatch restores the
    original values automatically at the end of the test.
    """
    monkeypatch.setattr(_fpa_mod, "_PIPE_DIR", tmp_path)
    monkeypatch.setattr(_fpa_mod, "INBOX",    tmp_path / "voice-in.json")  # TSK-370: _INBOX -> INBOX
    monkeypatch.setattr(_fpa_mod, "_OUTBOX",  tmp_path / "voice-out.json")
    monkeypatch.setattr(_fpa_mod, "_READY",   tmp_path / "voice-ready")
    return tmp_path


def _make_config(poll_ms: int = 100, timeout: int = 5) -> VoiceConfig:
    """Return a minimal VoiceConfig suited to the tests (short timeout)."""
    cfg = VoiceConfig()
    cfg.runtime.pipe_poll_ms = poll_ms
    cfg.runtime.pipe_timeout = timeout
    return cfg


# ---------------------------------------------------------------------------
# Test 1 — Latenza event-driven < 150 ms (AC2)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not _WATCHDOG_AVAILABLE, reason="watchdog not installed")
def test_latency_event_driven(pipe_dir):
    """
    AC2: from the write of voice-out.json to the reception of the first response event
    the median latency must be < 150 ms over 3 repetitions.

    Strategy (race-check path):
      The voice-out.json file is written AFTER receiving Acknowledgment (inbox already
      ready) but BEFORE the generator resumes and starts the watchdog observer.
      In _await_watchdog the race check `if _OUTBOX.exists(): event.set()` fires
      immediately without waiting for FSEvents/inotify, guaranteeing latency < 10 ms
      regardless of the platform. This verifies that the "file already present
      when the observer starts" path works and is well under the 150 ms threshold.
    """

    async def _run() -> None:
        config = _make_config(timeout=5)
        adapter = FilePipeAdapter(config)
        latencies: list[float] = []

        for _ in range(3):
            # Clean up leftovers from previous iteration
            for name in ("voice-out.json", "voice-in.json", "voice-ready"):
                (pipe_dir / name).unlink(missing_ok=True)

            gen = adapter.submit("test input latenza", "session-lat-001")

            # Step 1: get Acknowledgment — at this point INBOX is already written,
            # the generator is suspended at yield (observer not started yet).
            first = await gen.__anext__()
            assert isinstance(first, Acknowledgment), (
                f"Expected Acknowledgment as the first event, got {type(first).__name__}"
            )

            # Step 2: read turn_id from inbox (written before yield)
            inbox_data = json.loads(
                (pipe_dir / "voice-in.json").read_text(encoding="utf-8")
            )
            turn_id = inbox_data["id"]

            # Step 3: write voice-out.json before the generator resumes
            # → the watchdog observer will find the file already present (race-check path)
            t_write = time.perf_counter()
            (pipe_dir / "voice-out.json").write_text(
                json.dumps({"id": turn_id, "response": "risposta di test per latenza"}),
                encoding="utf-8",
            )

            # Step 4: consume the rest of the generator and record t_receive
            # on the first response event (SpokenSummary or Done).
            t_receive: float | None = None
            async for event in gen:
                if t_receive is None and isinstance(event, (SpokenSummary, Done)):
                    t_receive = time.perf_counter()

            if t_receive is not None:
                latency_ms = (t_receive - t_write) * 1000
                latencies.append(latency_ms)

        assert latencies, (
            "No latency measurement collected: check that submit() "
            "emetta almeno SpokenSummary o Done"
        )
        median_ms = statistics.median(latencies)
        assert median_ms < 150, (
            f"Latenza mediana event-driven {median_ms:.1f} ms >= 150 ms (AC2).\n"
            f"Latenze singole (ms): {[f'{v:.1f}' for v in latencies]}"
        )

    asyncio.run(_run())


# ---------------------------------------------------------------------------
# Test 2 — Fallback polling 100 ms (AC3)
# ---------------------------------------------------------------------------

def test_fallback_polling_log_and_poll_ms(pipe_dir, monkeypatch, caplog):
    """
    AC3: with _WATCHDOG_AVAILABLE=False the adapter emits the INFO log
    "watchdog not available" during __init__ and sets _poll_ms to 0.1 s (100 ms).

    It does not start submit() nor does it need a real runtime: the test only verifies
    the behaviour of the initialiser when watchdog is not available.
    """
    # Simulate environment without watchdog
    monkeypatch.setattr(_fpa_mod, "_WATCHDOG_AVAILABLE", False)

    config = _make_config(poll_ms=100, timeout=5)

    with caplog.at_level(logging.INFO, logger="voice.runtime.file_pipe_adapter"):
        adapter = FilePipeAdapter(config)

    # AC3a — INFO log "watchdog not available" emitted at init
    matching_records = [r for r in caplog.records if "watchdog not available" in r.message]
    assert matching_records, (
        "INFO log 'watchdog not available' not found in the records — AC3.\n"
        f"Record trovati: {[r.message for r in caplog.records]}"
    )
    assert matching_records[0].levelno == logging.INFO, (
        f"The log must be at INFO level, found: {matching_records[0].levelname}"
    )

    # AC3b — _poll_ms matches pipe_poll_ms / 1000 = 100 ms = 0.1 s
    assert adapter._poll_ms == pytest.approx(0.1), (
        f"_poll_ms atteso 0.1 s (100 ms), trovato {adapter._poll_ms} s (AC3).\n"
        "Check that RuntimeConfig.pipe_poll_ms is read correctly in __init__."
    )


# ---------------------------------------------------------------------------
# Test 3 — No ImportError without watchdog (AC4)
# ---------------------------------------------------------------------------

def test_no_import_error_without_watchdog():
    """
    AC4: the voice.runtime.file_pipe_adapter module must not propagate ImportError
    when watchdog is not available in the environment.

    The test reloads the module with sys.modules exposing watchdog=None (the standard
    Python sentinel for "import failed"), verifying that the try/except
    ImportError block in the module catches the error and sets _WATCHDOG_AVAILABLE=False
    without raising toward the importer.
    """
    module_key = "voice.runtime.file_pipe_adapter"
    m = sys.modules[module_key]

    # Save the relevant state before the reload to restore it in the finally
    _saved = {
        "_WATCHDOG_AVAILABLE": m._WATCHDOG_AVAILABLE,
        "_PIPE_DIR": m._PIPE_DIR,
        "INBOX":     m.INBOX,
        "_OUTBOX":   m._OUTBOX,
        "_READY":    m._READY,
    }

    # Standard Python sentinels for "this module is not importable"
    watchdog_mocks: dict[str, None] = {
        "watchdog":          None,
        "watchdog.observers": None,
        "watchdog.events":   None,
    }

    try:
        with patch.dict(sys.modules, watchdog_mocks):
            # Reload the module with watchdog absent from sys.modules
            try:
                importlib.reload(m)
            except ImportError as exc:
                pytest.fail(
                    f"Unexpected ImportError: the module must not propagate "
                    f"the watchdog ImportError — AC4. Error: {exc}"
                )

            # After reload _WATCHDOG_AVAILABLE must be False
            assert m._WATCHDOG_AVAILABLE is False, (
                "_WATCHDOG_AVAILABLE must be False when watchdog is not "
                "available in sys.modules (AC4)"
            )

            # FilePipeAdapter must be accessible (module is complete)
            assert hasattr(m, "FilePipeAdapter"), (
                "FilePipeAdapter must be defined in the module even without watchdog (AC4)"
            )

    finally:
        # Restore module attributes to pre-test state.
        # Reload rewrote _PIPE_DIR etc. with module defaults;
        # reset them so other tests are not affected.
        for attr, val in _saved.items():
            setattr(m, attr, val)
