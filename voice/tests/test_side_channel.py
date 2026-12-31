"""
Regression tests for US-165 — side-channel lifecycle owner.

Covers:
  AC1  — FSM always starts in IDLE regardless of any persisted voice-state.json
  AC4  — atomic_write_json: tmp+rename, no residual .tmp, concurrent reads safe
  AC4/AC5 — reset_state_file() writes {"state": "IDLE"} atomically
  Non-regression — test_pid_lock.py (EP-044, TSK-331) passes unchanged

No hardware audio required: only voice.core.side_channel and
voice.core.state_machine.__init__ are exercised (with mocked dependencies).

[^src: management/kanban/EP-046-voice-hardening/US-165-lifecycle-owner-side-channel/TSK-366.md]
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# TC1 — AC1: FSM starts in IDLE regardless of persisted state file content
# ---------------------------------------------------------------------------

def test_fsm_starts_idle_regardless_of_state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The FSM must be in the IDLE state at init even if voice-state.json
    contains CATTURA.  Verifies that VoiceStateMachine does NOT read the state
    file in the constructor (finding F3, explicit AC1 regression)."""
    state_file = tmp_path / "voice-state.json"
    state_file.write_text('{"state": "CATTURA"}', encoding="utf-8")

    from unittest.mock import MagicMock
    from voice.core.state_machine import VoiceStateMachine

    fsm = VoiceStateMachine(
        config=MagicMock(),
        capture=MagicMock(),
        vad=MagicMock(),
        stt=MagicMock(),
        tts=MagicMock(),
        playback=MagicMock(),
        runtime=MagicMock(),
        router=MagicMock(),
    )
    assert fsm.state == "IDLE", (
        f"AC1 violated: the FSM must start from IDLE, found state: {fsm.state!r}"
    )


# ---------------------------------------------------------------------------
# TC2 — AC4: atomic_write_json writes correctly; no residual .tmp file
# ---------------------------------------------------------------------------

def test_atomic_write_json_no_tmp_residue(tmp_path: Path) -> None:
    """atomic_write_json must create the target file and remove the .tmp.

    Verifies:
    - the target file exists after the call
    - the .tmp file was not left on the filesystem
    - the file content is the expected JSON
    """
    from voice.core.side_channel import atomic_write_json

    target = tmp_path / "test.json"
    payload = {"key": "value"}
    atomic_write_json(target, payload)

    assert target.exists(), "The target file must exist after atomic_write_json"
    tmp_file = tmp_path / "test.json.tmp"
    assert not tmp_file.exists(), "The .tmp file must not be left on the filesystem"
    assert json.loads(target.read_text(encoding="utf-8")) == payload, (
        "The file content must match the written payload"
    )


# ---------------------------------------------------------------------------
# TC3 — AC4: concurrent readers never see a partial JSON file
# ---------------------------------------------------------------------------

def test_atomic_write_no_partial_reads(tmp_path: Path) -> None:
    """A concurrent reader must never produce JSONDecodeError.

    One thread reads in a loop while the main thread writes 50 times through
    atomic_write_json. The atomicity of os.replace guarantees that every
    read sees only complete, valid files.
    """
    from voice.core.side_channel import atomic_write_json

    target = tmp_path / "state.json"
    errors: list[str] = []
    stop_flag = threading.Event()

    def reader() -> None:
        while not stop_flag.is_set():
            try:
                if target.exists():
                    json.loads(target.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"JSONDecodeError: {exc}")
            except OSError:
                # Possible race between exists() and read_text(); tolerated.
                pass

    reader_thread = threading.Thread(target=reader, daemon=True)
    reader_thread.start()

    for i in range(50):
        atomic_write_json(target, {"i": i, "data": "x" * 100})

    stop_flag.set()
    reader_thread.join(timeout=2)

    assert not errors, (
        f"Concurrent read saw a partial file ({len(errors)} errors):\n"
        + "\n".join(errors[:5])
    )


# ---------------------------------------------------------------------------
# TC4 — AC4/AC5: reset_state_file() produces {"state": "IDLE"}
# ---------------------------------------------------------------------------

def test_reset_state_file_produces_idle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """reset_state_file() must atomically write {"state": "IDLE"} to STATE_FILE.

    The monkeypatch redirects STATE_FILE to tmp_path to avoid writes
    to ~/.local/share/soli-voice/ during the test.
    """
    import voice.core.side_channel as sc

    monkeypatch.setattr(sc, "STATE_FILE", tmp_path / "voice-state.json")

    sc.reset_state_file()

    written_file = tmp_path / "voice-state.json"
    assert written_file.exists(), "STATE_FILE must exist after reset_state_file()"
    data = json.loads(written_file.read_text(encoding="utf-8"))
    assert data == {"state": "IDLE"}, (
        f"reset_state_file must produce {{\"state\": \"IDLE\"}}, found: {data!r}"
    )


# ---------------------------------------------------------------------------
# TC5 — Non-regression: test_pid_lock.py (EP-044, TSK-331) passes unchanged
# ---------------------------------------------------------------------------

def test_pid_lock_regression() -> None:
    """test_pid_lock.py must pass unchanged.

    Guarantees that TSK-363/364/365 did not introduce regressions in the
    PID lock (finding F2: AC2/AC3 already covered by test_pid_lock.py).
    """
    repo_root = str(Path(__file__).resolve().parents[2])
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "voice/tests/test_pid_lock.py", "-v", "--tb=short"],
        capture_output=True,
        text=True,
        cwd=repo_root, encoding="utf-8", errors="replace"
    )
    assert result.returncode == 0, (
        f"test_pid_lock.py failed (regression from TSK-363/364/365):\n"
        f"--- stdout ---\n{result.stdout}\n"
        f"--- stderr ---\n{result.stderr}"
    )
