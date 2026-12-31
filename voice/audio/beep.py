"""voice/audio/beep.py — Confirmation beeps for the wake word and message reception.

Generates float32 sine tones for two distinct events:
  - generate_ready_beep(): single 880 Hz: "ready to listen" (wake word)
  - generate_ack_beep():   double 440→660 Hz: "message received" (after endpointing)

Playback:
  - play_beep(audio, sr): uses afplay (macOS) → CoreAudio handles the BT warmup;
    sounddevice fallback on non-macOS platforms.

No external dependencies: only numpy (+ stdlib wave/tempfile/asyncio).
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
import wave
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    pass

log = logging.getLogger(__name__)


async def play_beep(audio: np.ndarray, samplerate: int = 22050) -> None:
    """Play an audio beep.

    On macOS it uses afplay (CoreAudio), which handles the Bluetooth startup
    latency (Jabra, AirPods, etc.) better than PortAudio/sounddevice.
    On other platforms it uses sounddevice as a fallback.

    Args:
        audio:      Mono float32 array (shape N,) with the beep signal.
        samplerate: Sample rate in Hz (default 22050).
    """
    if sys.platform == "darwin":
        await _play_via_afplay(audio, samplerate)
    else:
        await _play_via_sounddevice(audio, samplerate)


async def _play_via_afplay(audio: np.ndarray, samplerate: int) -> None:
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        fname = f.name
    try:
        with wave.open(fname, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(samplerate)
            wf.writeframes(pcm.tobytes())
        proc = await asyncio.create_subprocess_exec(
            "afplay", fname,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await asyncio.wait_for(proc.wait(), timeout=5.0)
    except Exception as exc:  # noqa: BLE001
        log.warning("play_beep: afplay fallito: %s", exc)
    finally:
        try:
            os.unlink(fname)
        except OSError:
            pass


async def _play_via_sounddevice(audio: np.ndarray, samplerate: int) -> None:
    try:
        import sounddevice as sd  # noqa: PLC0415
        await asyncio.to_thread(sd.play, audio, samplerate)
        await asyncio.to_thread(sd.wait)
    except Exception as exc:  # noqa: BLE001
        log.warning("play_beep: sounddevice fallito: %s", exc)


_BT_PREAMBLE_MS = 700  # Initial silence to wake the Bluetooth driver (Jabra Evolve 65: ~500ms)


def generate_ack_beep(
    sample_rate: int = 22050,
) -> np.ndarray:
    """Double beep (440 Hz + 660 Hz) confirming that the message was received.

    It plays right after VAD endpointing, while STT and the LLM are working.
    The rising tone (440 to 660) tells this event apart from the ready_beep (880 Hz).
    It includes a silent preamble for Bluetooth devices (Jabra, AirPods, etc.).
    """
    def _tone(freq: float, ms: int, vol: float = 0.65) -> np.ndarray:
        n = int(sample_rate * ms / 1000)
        t = np.linspace(0.0, ms / 1000.0, n, endpoint=False)
        tone = (vol * np.sin(2.0 * np.pi * freq * t)).astype(np.float32)
        fade = min(int(sample_rate * 0.008), n // 4)
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        tone[:fade] *= ramp
        tone[-fade:] *= ramp[::-1]
        return tone

    preamble = np.zeros(int(sample_rate * _BT_PREAMBLE_MS / 1000), dtype=np.float32)
    gap = np.zeros(int(sample_rate * 0.04), dtype=np.float32)
    return np.concatenate([preamble, _tone(440, 80), gap, _tone(660, 80)])


def generate_ready_beep(
    freq: float = 880.0,
    duration_ms: int = 180,
    volume: float = 0.75,
    sample_rate: int = 22050,
) -> np.ndarray:
    """Generate a normalised float32 sine tone.

    Args:
        freq:        Frequency in Hz (default 880 = A5, natural "ready" tone).
        duration_ms: Duration in ms (default 180 ms).
        volume:      Amplitude [0.0–1.0] (default 0.75, with BT preamble).
        sample_rate: Sample rate in Hz (default 22050, compatible with the piper-tts output).

    Returns:
        Normalised mono float32 np.ndarray, shape (N,).
    """
    n_samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0.0, duration_ms / 1000.0, n_samples, endpoint=False)
    tone = volume * np.sin(2.0 * np.pi * freq * t).astype(np.float32)

    # 15 ms fade-in and fade-out to avoid clicks
    fade_n = int(sample_rate * 0.015)
    fade_n = min(fade_n, n_samples // 4)
    ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    tone[:fade_n] *= ramp
    tone[-fade_n:] *= ramp[::-1]

    # Silent preamble for Bluetooth devices (Jabra, AirPods, etc.)
    preamble = np.zeros(int(sample_rate * _BT_PREAMBLE_MS / 1000), dtype=np.float32)
    return np.concatenate([preamble, tone])


def generate_error_beep(
    sample_rate: int = 22050,
) -> np.ndarray:
    """Falling tone (330→220 Hz) to signal a TTS/playback error.

    It plays when piper-tts or the audio device fails, to avoid
    a silence that tells nothing (feedback #15, E2E session 2026-07-10).
    """
    def _tone(freq: float, ms: int, vol: float = 0.60) -> np.ndarray:
        n = int(sample_rate * ms / 1000)
        t = np.linspace(0.0, ms / 1000.0, n, endpoint=False)
        tone = (vol * np.sin(2.0 * np.pi * freq * t)).astype(np.float32)
        fade = min(int(sample_rate * 0.010), n // 4)
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        tone[:fade] *= ramp
        tone[-fade:] *= ramp[::-1]
        return tone

    preamble = np.zeros(int(sample_rate * _BT_PREAMBLE_MS / 1000), dtype=np.float32)
    gap = np.zeros(int(sample_rate * 0.05), dtype=np.float32)
    return np.concatenate([preamble, _tone(330, 120), gap, _tone(220, 180)])
