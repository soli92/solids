"""
voice/core/side_channel.py — Lifecycle owner of the voice channel protocol files.

Centralises:
- Path constants of the side channel (~/.local/share/soli-voice/)
- SCHEMA_VERSION for format evolution without breakage
- atomic_write_json: atomic POSIX write (tmp+os.replace)
- reset_state_file: helper to reset to the IDLE state

EP-041 constraints: stdlib only (pathlib, os, json, typing).
The module can also be imported with voice_channel.enabled: false
without side effects (no audio/STT/TTS/hardware imports).

Prerequisite of TSK-364, TSK-365, TSK-370, TSK-371.
[^src: management/kanban/EP-046-voice-hardening/US-165-lifecycle-owner-side-channel/TSK-363.md]
"""

from pathlib import Path
import os
import json
from typing import Any

# ---------------------------------------------------------------------------
# Path constants: a single root for all the voice protocol files
# ---------------------------------------------------------------------------

SOLI_VOICE_DIR: Path = Path.home() / ".local" / "share" / "soli-voice"
"""Root directory of the voice side channel. Created on demand by atomic_write_json."""

STATE_FILE: Path = SOLI_VOICE_DIR / "voice-state.json"
"""Current state of the voice FSM (e.g. {"state": "IDLE"})."""

INBOX: Path = SOLI_VOICE_DIR / "voice-in.json"
"""Inbound file pipe: command written by the LLM toward the voice module."""

READY: Path = SOLI_VOICE_DIR / "voice-ready"
"""Sentinel file: its presence means the voice consumer is ready to accept input."""

PID_FILE: Path = SOLI_VOICE_DIR / "voice.pid"
"""PID of the main voice process (single instance, EP-044 US-159)."""

CONSUMER_ALIVE: Path = SOLI_VOICE_DIR / "voice-consumer.alive"
"""Liveness marker of the consumer; updated periodically by the voice loop."""

# ---------------------------------------------------------------------------
# Schema version
# ---------------------------------------------------------------------------

SCHEMA_VERSION: str = "1"
"""
Format version of the voice-state.json and voice-in.json protocol files.
Increment it when the structure changes in a non-backward-compatible way.
It lets readers detect files written by incompatible versions.
"""

# ---------------------------------------------------------------------------
# Atomic I/O
# ---------------------------------------------------------------------------


def atomic_write_json(path: Path, data: dict) -> None:
    """Write *data* to *path* through the tmp+os.replace pattern (atomic on POSIX).

    The temporary file is created in the same directory as *path*
    (path.with_suffix(path.suffix + ".tmp")), guaranteeing that tmp and target
    live on the same filesystem. os.replace is therefore atomic on POSIX:
    no reader will ever see a partially written file.

    The parent directory is created automatically if missing.

    Parameters
    ----------
    path : Path
        Path of the destination file.
    data : dict
        Data to serialise as JSON (UTF-8 encoding, indent=2).

    Raises
    ------
    OSError
        Propagated without silent interception if the write or the replace
        fails (e.g. permissions, read-only filesystem).
    """
    # Make sure the directory exists before opening the tmp file.
    path.parent.mkdir(parents=True, exist_ok=True)

    tmp: Path = path.with_suffix(path.suffix + ".tmp")
    # Write to the temporary file in the same directory as the target.
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    # Atomically replace tmp -> path (POSIX: rename(2) is atomic).
    os.replace(tmp, path)


def reset_state_file() -> None:
    """Atomically write {"state": "IDLE"} to STATE_FILE.

    Typically called at startup of the voice module or after an error
    to guarantee a known, consistent FSM state.

    Raises
    ------
    OSError
        Propagated if the write to STATE_FILE fails.
    """
    atomic_write_json(STATE_FILE, {"state": "IDLE"})


# ---------------------------------------------------------------------------
# Public exports
# ---------------------------------------------------------------------------

__all__ = [
    "SOLI_VOICE_DIR",
    "STATE_FILE",
    "INBOX",
    "READY",
    "PID_FILE",
    "CONSUMER_ALIVE",
    "SCHEMA_VERSION",
    "atomic_write_json",
    "reset_state_file",
]
