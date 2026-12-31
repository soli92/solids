"""
Unit tests for the pid_lock() context manager — TSK-331 (US-159).

Covers 4 acceptance criteria:
  AC2  — double instance: live process → SystemExit code != 0, PID in stderr
  AC3  — stale lock: file overwritten with the current PID, no SystemExit
  AC4  — cleanup: PID file removed after leaving the context manager
  AC6  — auto-create directory: implicit mkdir -p before the write

No audio hardware involved: the tests import only `pid_lock` from voice.app,
which depends only on the stdlib (os, pathlib, contextlib, sys).
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from voice.app import pid_lock


# ---------------------------------------------------------------------------
# AC2 — double instance: live process → SystemExit != 0 + PID in stderr
# ---------------------------------------------------------------------------

def test_pid_lock_alive_process_exits_with_nonzero_code(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """If the PID file contains the PID of the current process (certainly alive),
    pid_lock must raise SystemExit with a code != 0."""
    pid_file = tmp_path / "voice.pid"
    pid_file.write_text(str(os.getpid()), encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        with pid_lock(pid_file):
            pass  # must not be reached

    assert exc_info.value.code != 0


def test_pid_lock_alive_process_stderr_contains_pid(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """If the PID file contains the PID of the current process (certainly alive),
    the message on stderr must include that PID."""
    pid_file = tmp_path / "voice.pid"
    own_pid = os.getpid()
    pid_file.write_text(str(own_pid), encoding="utf-8")

    with pytest.raises(SystemExit):
        with pid_lock(pid_file):
            pass

    captured = capsys.readouterr()
    assert str(own_pid) in captured.err


# ---------------------------------------------------------------------------
# AC3 — stale lock: nonexistent PID → file overwritten, no SystemExit
# ---------------------------------------------------------------------------

def test_pid_lock_stale_lock_does_not_raise(tmp_path: Path) -> None:
    """If the PID file contains a nonexistent PID (stale lock),
    pid_lock must not raise SystemExit."""
    pid_file = tmp_path / "voice.pid"
    pid_file.write_text("99999999", encoding="utf-8")

    # Must not raise anything
    with pid_lock(pid_file):
        pass


def test_pid_lock_stale_lock_overwrites_with_current_pid(tmp_path: Path) -> None:
    """After acquiring the lock over a stale lock, the file must contain
    the PID of the current process, not the previous value."""
    pid_file = tmp_path / "voice.pid"
    pid_file.write_text("99999999", encoding="utf-8")

    with pid_lock(pid_file):
        content = pid_file.read_text(encoding="utf-8").strip()
        assert content == str(os.getpid()), (
            f"Expected current PID {os.getpid()}, found {content!r}"
        )


# ---------------------------------------------------------------------------
# AC4 — cleanup: PID file removed after exiting context manager
# ---------------------------------------------------------------------------

def test_pid_lock_removes_pid_file_on_exit(tmp_path: Path) -> None:
    """After leaving the `with pid_lock(...)` block, the PID file must have
    been removed (cleanup guaranteed by the inner finally)."""
    pid_file = tmp_path / "voice.pid"

    with pid_lock(pid_file):
        assert pid_file.exists(), "The PID file must exist inside the context"

    assert not pid_file.exists(), "The PID file must be removed after leaving the context"


def test_pid_lock_pid_file_exists_during_context(tmp_path: Path) -> None:
    """While the `with` block runs, the PID file must exist
    and contain the PID of the current process."""
    pid_file = tmp_path / "voice.pid"

    with pid_lock(pid_file):
        assert pid_file.exists()
        assert pid_file.read_text(encoding="utf-8").strip() == str(os.getpid())


# ---------------------------------------------------------------------------
# AC6 — auto-create directory: implicit mkdir -p before write
# ---------------------------------------------------------------------------

def test_pid_lock_creates_missing_parent_directory(tmp_path: Path) -> None:
    """pid_lock must create the parent directory if it does not exist,
    without raising FileNotFoundError."""
    nested_dir = tmp_path / "nonexistent" / "subdir"
    pid_file = nested_dir / "voice.pid"

    assert not nested_dir.exists(), "The directory must not pre-exist"

    with pid_lock(pid_file):
        assert nested_dir.exists(), "The directory must have been created"
        assert pid_file.exists(), "The PID file must have been created"


def test_pid_lock_created_directory_contains_correct_pid(tmp_path: Path) -> None:
    """After the automatic creation of the directory, the PID file must contain
    the PID of the current process."""
    nested_dir = tmp_path / "auto" / "created"
    pid_file = nested_dir / "voice.pid"

    with pid_lock(pid_file):
        content = pid_file.read_text(encoding="utf-8").strip()
        assert content == str(os.getpid())
