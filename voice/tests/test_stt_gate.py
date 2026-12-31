"""Structural STT gate test US-169 EP-046.

Verifies:
  TC1 — AC1: primary gate discards a segment with high no_speech_prob and compression_ratio
  TC2 — AC2: real speech segment accepted
  TC3 — AC3: metadata OK but text in the blacklist → discarded by the secondary blacklist
  TC4 — AC4: WARNING log with metadata for every segment (discarded and accepted)
  TC5 — AC5: threshold override via config
  TC6 — AC6: calibration comment present in the source voice/config.py

No audio hardware, no real STT model — mock segments via SimpleNamespace.
"""
import logging
import pathlib
import re
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from voice.stt.faster_whisper_stt import FasterWhisperSTT


# ---------------------------------------------------------------------------
# faster-whisper segment mock fixture
# ---------------------------------------------------------------------------

def make_segment(no_speech_prob: float, compression_ratio: float, text: str):
    return SimpleNamespace(
        no_speech_prob=no_speech_prob,
        compression_ratio=compression_ratio,
        text=text,
    )


def _make_stt_with_segments(segments, threshold_nsp=0.6, threshold_cr=2.4):
    """Create a FasterWhisperSTT with a mock model that returns the given segments."""
    stt = FasterWhisperSTT(
        model_size="tiny",
        language="it",
        no_speech_prob_threshold=threshold_nsp,
        compression_ratio_threshold=threshold_cr,
    )
    model_mock = MagicMock()
    model_mock.transcribe.return_value = (segments, MagicMock())
    stt._model = model_mock
    return stt


# ---------------------------------------------------------------------------
# TC1 — AC1: primary gate discards segment (high no_speech_prob AND high compression_ratio)
# ---------------------------------------------------------------------------

def test_tc1_primary_gate_discards_segment():
    """Segment no_speech_prob=0.85, compression_ratio=7.7 → discarded before the blacklist."""
    seg = make_segment(no_speech_prob=0.85, compression_ratio=7.7, text="Qualcosa di silenzioso")
    stt = _make_stt_with_segments([seg])

    audio = np.zeros(16000, dtype=np.float32)
    result = stt._transcribe_sync(audio, 16000)

    assert result == "", f"Expected an empty string, got: {result!r}"


# ---------------------------------------------------------------------------
# TC2 — AC2: real speech segment accepted
# ---------------------------------------------------------------------------

def test_tc2_speech_segment_accepted():
    """Segment no_speech_prob=0.1, compression_ratio=1.5 → accepted."""
    seg = make_segment(no_speech_prob=0.1, compression_ratio=1.5, text="Ciao come stai")
    stt = _make_stt_with_segments([seg])

    audio = np.zeros(16000, dtype=np.float32)
    result = stt._transcribe_sync(audio, 16000)

    assert "Ciao come stai" in result


# ---------------------------------------------------------------------------
# TC3 — AC3: metadata OK but text in the blacklist → discarded by the secondary blacklist
# ---------------------------------------------------------------------------

def test_tc3_secondary_blacklist():
    """Segment with OK metadata but hallucination text → discarded by the blacklist in transcribe()."""
    seg = make_segment(
        no_speech_prob=0.1,
        compression_ratio=1.5,
        text="Sottotitoli a cura di QTSS Prometeus",
    )
    stt = _make_stt_with_segments([seg])

    # _transcribe_sync does not apply blacklist (secondary layer in transcribe())
    raw = stt._transcribe_sync(np.zeros(16000, dtype=np.float32), 16000)
    assert "Sottotitoli" in raw, "The primary gate must not discard this segment"

    # Verify blacklist in transcribe() discards it (simulates full path)
    audio_bytes = (np.zeros(16000, dtype=np.float32) * 32767).astype(np.int16).tobytes()
    import asyncio

    # Patch _transcribe_sync to return hallucination text
    with patch.object(stt, "_transcribe_sync", return_value="Sottotitoli a cura di qtss"):
        final = asyncio.run(stt.transcribe(
            (np.ones(16000, dtype=np.float32) * 0.1 * 32767).astype(np.int16).tobytes(),
            sample_rate=16000,
        ))
    assert final == "", f"The secondary blacklist should have discarded the text, got: {final!r}"


# ---------------------------------------------------------------------------
# TC4 — AC4: log WARNING with metadata per segment (discarded and accepted)
# ---------------------------------------------------------------------------

def test_tc4_warning_log_per_segment(caplog):
    """Every segment (discarded and accepted) must produce a WARNING log with metadata."""
    segments = [
        make_segment(no_speech_prob=0.85, compression_ratio=7.7, text="silenzio"),
        make_segment(no_speech_prob=0.1, compression_ratio=1.5, text="parola"),
    ]
    stt = _make_stt_with_segments(segments)

    with caplog.at_level(logging.WARNING, logger="voice.stt.faster_whisper_stt"):
        stt._transcribe_sync(np.zeros(16000, dtype=np.float32), 16000)

    warning_records = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warning_records) == 2, f"Expected 2 WARNINGs, got {len(warning_records)}"

    for record in warning_records:
        assert "no_speech_prob" in record.message
        assert "compression_ratio" in record.message
        assert "is_speech" in record.message


# ---------------------------------------------------------------------------
# TC5 — AC5: threshold override via config
# ---------------------------------------------------------------------------

def test_tc5_custom_threshold_override():
    """Custom thresholds no_speech_prob=0.5, compression_ratio=2.0 — borderline segment discarded."""
    # no_speech_prob=0.55 is above custom threshold 0.5 but below default 0.6 → discarded
    seg = make_segment(no_speech_prob=0.55, compression_ratio=1.5, text="borderline")
    stt = _make_stt_with_segments([seg], threshold_nsp=0.5, threshold_cr=2.0)

    result = stt._transcribe_sync(np.zeros(16000, dtype=np.float32), 16000)
    assert result == "", f"With the custom threshold 0.5 the segment should have been discarded, got: {result!r}"

    # With default thresholds (0.6) same segment would be accepted
    stt_default = _make_stt_with_segments([seg])
    result_default = stt_default._transcribe_sync(np.zeros(16000, dtype=np.float32), 16000)
    assert "borderline" in result_default


# ---------------------------------------------------------------------------
# TC6 — AC6: calibration comment present in voice/config.py source
# ---------------------------------------------------------------------------

def test_tc6_calibration_comment_in_config():
    """The comment above compression_ratio_threshold documents the calibration.

    Until 2026-07-10 it had to say «NON calibrato» (C6 ADR-EP046-001); commit
    5eab42e7 calibrated the threshold and replaced the warning with the measured outcome.
    Now we check that the outcome is there: date and sample, not a generic warning.
    """
    config_path = pathlib.Path(__file__).parent.parent / "config.py"
    lines = config_path.read_text(encoding="utf-8").splitlines()
    i = next(n for n, r in enumerate(lines) if r.strip().startswith("compression_ratio_threshold: float"))
    comment = "\n".join(r for r in lines[max(0, i - 8):i] if r.strip().startswith("#"))
    assert re.search(r"Calibra\w* \d{4}-\d{2}-\d{2}", comment) and "sample" in comment, (
        "The calibration comment (date and sample) is missing above "
        "compression_ratio_threshold in voice/config.py (C6 ADR-EP046-001)"
    )
