"""
voice/audio/playback.py — Synchronous audio playback via sounddevice (PortAudio).

Design:
- `play()` is synchronous: blocks until data has been played.
  In Phase 1 sequentiality is intentional (US-143 Technical Notes).
  For use inside `asyncio`, wrap with `asyncio.to_thread(playback.play, ...)`.
- `abort()` stops playback immediately (barge-in Phase 3, US-144).
  In Phase 1 used for flush on error.
- `stop()` performs an orderly drain then closes the device.
- `sounddevice` is imported lazily inside each method that needs it.
- `PlaybackFarEndSink` (US-147 Phase 4): thread-safe sample buffer with a read
  cursor that receives each TTS clip during playback and hands the next frame to
  AudioCapture as far-end reference for echo cancellation (capture → AEC → VAD → STT).

Typical usage (Phase 1, sequential):
    playback = AudioPlayback(config)
    playback.play(audio_array, samplerate=22050)
    # blocks until audio finishes

    # Emergency interrupt (e.g. barge-in Phase 3):
    playback.abort()
"""
from __future__ import annotations

import collections
import logging
import threading
from typing import TYPE_CHECKING, Optional

log = logging.getLogger(__name__)

if TYPE_CHECKING:
    import numpy as np


# ---------------------------------------------------------------------------
# PlaybackFarEndSink — thread-safe circular buffer for far-end signal
# ---------------------------------------------------------------------------

def resample_linear(signal: "np.ndarray", from_rate: int, to_rate: int) -> "np.ndarray":
    """Resample a mono float32 signal by linear interpolation (TSK-1281).

    Output length is round(len * to_rate / from_rate); sample i of the output
    is the input evaluated at time i / to_rate. Same rate: returned unchanged.
    """
    import numpy as _np  # noqa: PLC0415  # lazy: avoided when AEC disabled

    if from_rate <= 0 or to_rate <= 0:
        raise ValueError(f"sample rate non valido: {from_rate} -> {to_rate}")
    x = _np.asarray(signal, dtype=_np.float32)
    if from_rate == to_rate or len(x) == 0:
        return x
    n_out = int(round(len(x) * to_rate / from_rate))
    t_out = _np.arange(n_out, dtype=_np.float64) * (from_rate / to_rate)
    return _np.interp(t_out, _np.arange(len(x), dtype=_np.float64), x).astype(_np.float32)


class PlaybackFarEndSink:
    """
    Thread-safe sample buffer with a read cursor for the far-end reference.

    AudioPlayback queues every TTS clip with `push()`; AudioCapture consumes the
    reference in its real-time callback with `read(n)`, which returns the next
    `n` samples and advances the cursor. The reference therefore moves forward
    with the capture callbacks (one frame per callback) instead of always
    repeating the beginning of the clip (US-147 Phase 4).

    When the queued samples run out (clip finished or nothing played) `read()`
    pads with zeros, so the result always has exactly `n` samples.

    Sample rate: the reference is kept at the capture rate (`samplerate`,
    default 16 kHz like AudioCapture). A clip pushed with a different rate
    (piper TTS: 22050 Hz) is resampled by linear interpolation before being
    queued, so one capture frame of `n` samples covers the same time span of
    the clip (TSK-1281). No anti-alias filter: content above the capture
    Nyquist (8 kHz) folds back, acceptable for an echo reference.

    Limit: the cursor follows the capture clock, not the loudspeaker; the
    acoustic output latency is not compensated.

    Thread-safety: push(), read() and clear() are protected by threading.Lock.

    Args:
        max_samples: upper bound on queued, not yet read samples (default
                     960000 = 60 s @ 16 kHz). Beyond it the oldest are dropped.
        samplerate:  rate of the capture that reads the reference (default
                     16000 Hz, AudioCapture's default).
    """

    def __init__(self, max_samples: int = 960_000, samplerate: int = 16_000) -> None:
        self._samplerate = samplerate
        self._chunks: collections.deque = collections.deque()
        self._offset = 0  # read cursor inside _chunks[0]
        self._queued = 0  # samples not yet read
        self._max_samples = max_samples
        self._lock = threading.Lock()

    @property
    def samplerate(self) -> int:
        """Rate of the queued reference (the capture rate)."""
        return self._samplerate

    def push(self, frame: "np.ndarray", samplerate: Optional[int] = None) -> None:
        """Queue samples after the ones already queued (thread-safe).

        Args:
            frame:      PCM float32, shape (N,) mono: a TTS clip or part of it.
            samplerate: rate of `frame` in Hz. None, or equal to the capture
                        rate, queues it as is; otherwise it is resampled to
                        the capture rate first.
        """
        if samplerate is not None and samplerate != self._samplerate:
            frame = resample_linear(frame, samplerate, self._samplerate)
        with self._lock:
            self._chunks.append(frame)
            self._queued += len(frame)
            while self._queued > self._max_samples and self._chunks:
                head = self._chunks[0]
                excess = self._queued - self._max_samples
                available = len(head) - self._offset
                if excess >= available:
                    self._chunks.popleft()
                    self._offset = 0
                    self._queued -= available
                else:
                    self._offset += excess
                    self._queued -= excess

    def read(self, n: int) -> "np.ndarray":
        """Return the next `n` samples and advance the cursor (thread-safe).

        Pads with zeros when fewer than `n` samples are queued. Callable from
        the PortAudio callback real-time thread.
        """
        import numpy as _np  # noqa: PLC0415  # lazy: avoided when AEC disabled

        out = _np.zeros(n, dtype=_np.float32)
        with self._lock:
            filled = 0
            while filled < n and self._chunks:
                head = self._chunks[0]
                take = min(n - filled, len(head) - self._offset)
                out[filled:filled + take] = head[self._offset:self._offset + take]
                filled += take
                self._offset += take
                self._queued -= take
                if self._offset >= len(head):
                    self._chunks.popleft()
                    self._offset = 0
        return out

    def clear(self) -> None:
        """Drop every queued sample (e.g. on barge-in)."""
        with self._lock:
            self._chunks.clear()
            self._offset = 0
            self._queued = 0


class AudioPlayback:
    """
    Synchronous numpy audio playback via sounddevice.

    Thread-safety: `abort()` is designed to be called from a thread
    different from `play()`. Internal state is protected by `threading.Event`.
    """

    def __init__(self, config: "VoiceConfig") -> None:  # noqa: F821
        """
        Initialize AudioPlayback with voice config.

        Args:
            config: VoiceConfig from `voice.config`. In Phase 1 config is
                    used for potential future overrides (output device, etc.).
        """
        self._config = config
        # Output device: device name string or None (system default)
        self._output_device = config.audio.output_device  # type: ignore[attr-defined]
        self._abort_event = threading.Event()
        # Far-end sink for AEC (Phase 4, US-147): None by default (no AEC active).
        # Set via set_far_end_sink() by the assembler (voice/app.py) when
        # config.aec.enabled=True.
        self._far_end_sink: Optional["PlaybackFarEndSink"] = None

    def set_far_end_sink(self, sink: "PlaybackFarEndSink") -> None:
        """Set the far-end sink for AEC (US-147 Phase 4).

        The TTS clip is queued in the sink via push() before playback
        starts. AudioCapture reads the next frame from the sink at every
        callback as far-end reference for AECProcessor.

        Args:
            sink: PlaybackFarEndSink instance shared with AudioCapture.
        """
        self._far_end_sink = sink

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def play(self, audio_data: "np.ndarray", samplerate: int = 22050) -> None:
        """
        Play a numpy array synchronously (blocking).

        Clears the abort flag before starting playback so a previous call to
        `abort()` does not contaminate the next playback.

        Args:
            audio_data:  float32 numpy array with audio samples. Shape
                         `(n_samples,)` mono or `(n_samples, channels)` stereo.
            samplerate:  sample rate in Hz (default 22050,
                         typical piper TTS output).

        Raises:
            ImportError: if sounddevice is not installed.
        """
        try:
            import sounddevice as sd  # noqa: PLC0415
        except ImportError as exc:
            raise ImportError(
                "sounddevice non trovato. "
                "Installa le dipendenze vocali: pip install '.[voice]'"
            ) from exc

        # Reset flag: abort() called before play() must not stop current play.
        self._abort_event.clear()

        # Far-end sink (AEC Phase 4, US-147): notify TTS frame as reference
        # far-end before playback starts. AudioCapture reads the most recent
        # frame from the sink during the AEC callback. Normalized to mono (N,) float32.
        if self._far_end_sink is not None:
            import numpy as _np  # noqa: PLC0415  # lazy: avoided when AEC disabled
            _ref = _np.asarray(audio_data, dtype=_np.float32)
            if _ref.ndim > 1:
                _ref = _ref[:, 0]
            self._far_end_sink.push(_ref, samplerate=samplerate)

        # sounddevice.play() is non-blocking; sounddevice.wait() blocks
        # until playback finishes (or until abort() calls stop()).
        sd.play(audio_data, samplerate=samplerate)
        try:
            # Polling loop to honor abort event without busy-wait.
            # sounddevice.wait() blocks without timeout; use get_stream to
            # check abort flag with 50 ms granularity.
            import time as _time  # noqa: PLC0415

            while sd.get_stream().active:
                if self._abort_event.is_set():
                    sd.stop()
                    break
                _time.sleep(0.05)
        except Exception as _poll_exc:  # noqa: BLE001
            # Stream already closed or other non-critical error — do not propagate.
            # WARNING log makes PaErrorCode -9986 and similar visible.
            log.warning("AudioPlayback: errore polling stream: %s", _poll_exc)

    def abort(self) -> None:
        """
        Stop playback in progress immediately (buffer drop).

        Thread-safe: can be called from any thread.
        If no playback is in progress, this is a no-op.
        """
        try:
            import sounddevice as sd  # noqa: PLC0415
        except ImportError:
            return

        self._abort_event.set()
        try:
            sd.stop()
        except Exception:  # noqa: BLE001
            pass

    def stop(self) -> None:
        """
        Wait for current playback to finish (orderly drain) then close.

        Unlike `abort()`, does not interrupt buffers already started.
        Used for clean module shutdown.
        """
        try:
            import sounddevice as sd  # noqa: PLC0415
        except ImportError:
            return

        try:
            sd.wait()
        except Exception:  # noqa: BLE001
            pass
