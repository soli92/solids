"""
voice/tests/test_liveness_check.py — Test liveness check US-167 (TSK-373).

Scenarios (5 AC):
  TC1: is_consumer_alive() → False if CONSUMER_ALIVE does not exist (AC1).
  TC2: is_consumer_alive() → True if CONSUMER_ALIVE has a recent mtime (AC2).
  TC3: The payload written to INBOX contains schema_version='1' (AC3).
  TC4: With liveness_check=False, is_consumer_alive() → True even without a file (AC4).
  TC5: Non-FilePipeAdapter adapters inherit the default True from FactoryRuntime (AC5).

Framework: pytest + tmp_path. No audio hardware, no LLM.
Isolation: the protocol paths are redirected to tmp_path via monkeypatch.
"""
from __future__ import annotations

import asyncio
import json

import pytest

import voice.runtime.file_pipe_adapter as fp_mod
import voice.core.side_channel as sc_mod
from voice.config import VoiceConfig
from voice.runtime.factory_runtime import Acknowledgment, FactoryRuntime
from voice.runtime.file_pipe_adapter import FilePipeAdapter


# ---------------------------------------------------------------------------
# Helper: build minimal VoiceConfig with liveness and pipe fields
# ---------------------------------------------------------------------------

def _make_config(
    liveness_check: bool = True,
    consumer_alive_ttl_s: int = 10,
    pipe_timeout: int = 1,
    pipe_poll_ms: int = 100,
) -> VoiceConfig:
    """VoiceConfig with a short timeout; suited to tests without an LLM runtime."""
    cfg = VoiceConfig()
    cfg.runtime.liveness_check = liveness_check
    cfg.runtime.consumer_alive_ttl_s = consumer_alive_ttl_s
    cfg.runtime.pipe_timeout = pipe_timeout
    cfg.runtime.pipe_poll_ms = pipe_poll_ms
    return cfg


# ---------------------------------------------------------------------------
# Helper: redirect module global paths to tmp_path
# ---------------------------------------------------------------------------

def _redirect_pipe_paths(monkeypatch, tmp_path):
    """Redirect _PIPE_DIR, INBOX, _OUTBOX, _READY, CONSUMER_ALIVE to tmp_path."""
    monkeypatch.setattr(fp_mod, "_PIPE_DIR", tmp_path)
    monkeypatch.setattr(fp_mod, "_OUTBOX",  tmp_path / "voice-out.json")
    monkeypatch.setattr(fp_mod, "_READY",   tmp_path / "voice-ready")
    # INBOX imported from side_channel; patch both module and origin
    monkeypatch.setattr(fp_mod, "INBOX",    tmp_path / "voice-in.json")
    monkeypatch.setattr(sc_mod, "INBOX",    tmp_path / "voice-in.json")


# ---------------------------------------------------------------------------
# TC1 — Consumer absent → is_consumer_alive() == False (AC1)
# ---------------------------------------------------------------------------

def test_consumer_absent_returns_false(tmp_path, monkeypatch):
    """AC1: is_consumer_alive() -> False if CONSUMER_ALIVE does not exist.

    The heartbeat file is pointed to a nonexistent path: the adapter
    must detect the absence and return False without raising.
    """
    nonexistent = tmp_path / "nonexistent.alive"

    monkeypatch.setattr(sc_mod, "CONSUMER_ALIVE", nonexistent)
    monkeypatch.setattr(fp_mod, "CONSUMER_ALIVE", nonexistent)
    _redirect_pipe_paths(monkeypatch, tmp_path)

    config = _make_config(liveness_check=True, consumer_alive_ttl_s=10)
    adapter = FilePipeAdapter(config)

    result = adapter.is_consumer_alive()

    assert result is False, (
        f"is_consumer_alive() must return False with CONSUMER_ALIVE absent, "
        f"returned: {result!r}"
    )


# ---------------------------------------------------------------------------
# TC2 — Consumer with fresh alive-file → is_consumer_alive() == True (AC2)
# ---------------------------------------------------------------------------

def test_consumer_alive_fresh_file(tmp_path, monkeypatch):
    """AC2: is_consumer_alive() → True if CONSUMER_ALIVE has a recent mtime.

    The heartbeat file is created with the current mtime; with TTL=10s the file
    is fresh and the adapter must return True.
    """
    alive_file = tmp_path / "voice-consumer.alive"
    alive_file.touch()  # mtime = now

    monkeypatch.setattr(sc_mod, "CONSUMER_ALIVE", alive_file)
    monkeypatch.setattr(fp_mod, "CONSUMER_ALIVE", alive_file)
    _redirect_pipe_paths(monkeypatch, tmp_path)

    config = _make_config(liveness_check=True, consumer_alive_ttl_s=10)
    adapter = FilePipeAdapter(config)

    result = adapter.is_consumer_alive()

    assert result is True, (
        f"is_consumer_alive() must return True with a fresh CONSUMER_ALIVE, "
        f"returned: {result!r}"
    )


# ---------------------------------------------------------------------------
# TC2b — Consumer with stale alive-file → is_consumer_alive() == False (AC2)
# ---------------------------------------------------------------------------

def test_consumer_alive_stale_file(tmp_path, monkeypatch):
    """AC2, the missing case: heartbeat older than the TTL -> False.

    Without this test the age was computed as time.monotonic() - st_mtime: two
    different clocks (monotonic starts from an arbitrary origin, mtime is system
    time), hugely negative age, always <= TTL. A consumer dead for hours
    looked alive as long as the file existed. TC2 with the fresh file did not see it.
    """
    import os
    import time

    alive_file = tmp_path / "voice-consumer.alive"
    alive_file.touch()
    un_ora_fa = time.time() - 3600
    os.utime(alive_file, (un_ora_fa, un_ora_fa))

    monkeypatch.setattr(sc_mod, "CONSUMER_ALIVE", alive_file)
    monkeypatch.setattr(fp_mod, "CONSUMER_ALIVE", alive_file)
    _redirect_pipe_paths(monkeypatch, tmp_path)

    adapter = FilePipeAdapter(_make_config(liveness_check=True, consumer_alive_ttl_s=10))

    result = adapter.is_consumer_alive()

    assert result is False, (
        f"is_consumer_alive() must return False with a CONSUMER_ALIVE 1 h old "
        f"and TTL 10 s, returned: {result!r}"
    )


# ---------------------------------------------------------------------------
# TC3 — The inbox payload contains schema_version='1' (AC3)
# ---------------------------------------------------------------------------

def test_submit_payload_has_schema_version(tmp_path, monkeypatch):
    """AC3: the payload written to INBOX by submit() contains schema_version='1'.

    Strategy: we run submit() and consume only the first event (Acknowledgment),
    which is emitted after INBOX has already been written atomically.
    We close the generator before polling/watchdog so as not to wait for the timeout.
    We verify the content of INBOX.
    """
    inbox_path = tmp_path / "voice-in.json"

    monkeypatch.setattr(fp_mod, "INBOX",   inbox_path)
    monkeypatch.setattr(sc_mod, "INBOX",   inbox_path)
    _redirect_pipe_paths(monkeypatch, tmp_path)

    config = _make_config(pipe_timeout=1, pipe_poll_ms=100)
    adapter = FilePipeAdapter(config)

    async def _consume_first_event():
        gen = adapter.submit("test utterance", "sess-001")
        # INBOX written before first yield (Acknowledgment).
        # Use generator context manager to ensure aclose().
        async for _event in gen:
            # First event: Acknowledgment — INBOX already written at this point.
            break  # aclose() called automatically by async for

    try:
        asyncio.run(asyncio.wait_for(_consume_first_event(), timeout=3.0))
    except asyncio.TimeoutError:
        pass  # Safety: wait_for should not trigger (INBOX written before yield)
    except Exception:
        pass  # Ignore generator errors after the Acknowledgment

    assert inbox_path.exists(), (
        "voice-in.json not found: atomic_write_json did not write INBOX before the "
        "first yield. Check that submit() calls atomic_write_json(INBOX, ...) "
        "prima di 'yield Acknowledgment(...)'."
    )
    data = json.loads(inbox_path.read_text(encoding="utf-8"))
    assert data.get("schema_version") == "1", (
        f"schema_version expected '1', found: {data.get('schema_version')!r}\n"
        f"Full INBOX payload: {data}\n"
        f"Check that SCHEMA_VERSION (voice.core.side_channel) is '1' and that "
        f"submit() includes it in the payload."
    )


# ---------------------------------------------------------------------------
# TC4 — liveness_check=False → is_consumer_alive() == True always (AC4)
# ---------------------------------------------------------------------------

def test_liveness_check_false_always_returns_true(tmp_path, monkeypatch):
    """AC4: with liveness_check=False, is_consumer_alive() -> True even without a file.

    EP-044 backward compat: with the check disabled the behaviour is identical
    to the EP-044 adapters, which have no pre-flight gate.
    """
    nonexistent = tmp_path / "nonexistent.alive"

    monkeypatch.setattr(sc_mod, "CONSUMER_ALIVE", nonexistent)
    monkeypatch.setattr(fp_mod, "CONSUMER_ALIVE", nonexistent)
    _redirect_pipe_paths(monkeypatch, tmp_path)

    config = _make_config(liveness_check=False)
    adapter = FilePipeAdapter(config)

    result = adapter.is_consumer_alive()

    assert result is True, (
        f"With liveness_check=False, is_consumer_alive() must return True "
        f"regardless of the presence of CONSUMER_ALIVE, returned: {result!r}"
    )


# ---------------------------------------------------------------------------
# TC5 — Mock adapter → is_consumer_alive() == True (default ABC) (AC5)
# ---------------------------------------------------------------------------

def test_non_file_pipe_adapter_always_alive():
    """AC5: non-FilePipeAdapter adapters inherit the default True from FactoryRuntime.

    D2 non-regression check: all the existing adapters (mock, ollama,
    claude-code, cursor, anthropic, custom-loop) that do not override
    is_consumer_alive() must return True.
    """

    class _MockRuntime(FactoryRuntime):
        """Minimal implementation to test the ABC default."""

        async def submit(self, text: str, session_id: str):  # type: ignore[override]
            # Empty async generator — satisfies AbstractMethod contract.
            return
            yield  # noqa: unreachable — required to make this an async generator

        async def cancel(self, session_id: str) -> None:
            pass

        async def aclose(self) -> None:
            pass

    runtime = _MockRuntime()
    result = runtime.is_consumer_alive()

    assert result is True, (
        f"FactoryRuntime.is_consumer_alive() must return True by default "
        f"(no override), returned: {result!r}"
    )
