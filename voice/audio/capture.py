"""
voice/audio/capture.py — Real-time audio capture through PortAudio (sounddevice).

Design:
- The PortAudio callback runs on the sounddevice real-time thread and must NEVER
  block (US-143 AC7, §5.3).
- numpy frames are put in the thread-safe queue through `put_nowait()`.
- `sounddevice` is imported lazily inside `start()`, not at module level,
  so importing the module does not fail if sounddevice is not installed.
- Optional AEC pre-filter (US-147 AC5): capture → AEC → VAD → ...
  If `aec_processor` is given, every frame is passed through
  `aec_processor.process(mic_frame, far_end_ref)` before being put
  in the queue. If None (default), the behaviour is identical to the previous one.

Typical use (Phase 1, sequential):
    from voice.config import load_config
    from voice.audio.capture import AudioCapture

    config = load_config()
    capture = AudioCapture(config)
    capture.start()
    try:
        while True:
            frame = capture.queue.get()   # numpy array float32, shape (chunk, channels)
            ...                            # pass to STT, etc.
    finally:
        capture.stop()
"""
from __future__ import annotations

import queue
import threading
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from voice.audio.aec import AECProcessor
    from voice.audio.playback import PlaybackFarEndSink
    from voice.config import VoiceConfig


# Default parameters for Phase 1 (sequential push-to-talk)
_DEFAULT_SAMPLERATE: int = 16000   # Hz — compatible with faster-whisper
_DEFAULT_CHANNELS: int = 1         # mono
_DEFAULT_DTYPE: str = "float32"    # sounddevice native format (no conversion)
_DEFAULT_CHUNK_MS: int = 32        # ms per chunk → blocksize = 512 frames @ 16kHz (min Silero VAD)

# Capacity of the frame queue: 100 frames of 30 ms = 3 s of audio (~63 KB/s).
FRAME_QUEUE_LIMIT: int = 100


class FrameQueue(queue.Queue):
    """Bounded thread-safe queue with a "drop the oldest" policy.

    If the consumer stalls (synchronous transcription, long VAD) the queue does
    not grow beyond `maxsize`: `put_nowait()` never blocks and never raises `Full`,
    but drops the frame at the head (the oldest) to make room for the new one.
    The old one is dropped because the consumer, when it resumes, must see the
    most recent audio (speech in progress), not what was said seconds ago.
    """

    def __init__(self, maxsize: int = FRAME_QUEUE_LIMIT) -> None:
        super().__init__(maxsize=maxsize)
        self.dropped: int = 0

    def put_nowait(self, item: object) -> None:  # type: ignore[override]
        while True:
            try:
                queue.Queue.put(self, item, block=False)
                return
            except queue.Full:
                try:
                    super().get_nowait()
                    self.dropped += 1
                except queue.Empty:
                    pass

    def put(self, item: object, block: bool = True, timeout: Optional[float] = None) -> None:  # type: ignore[override]
        self.put_nowait(item)


class AudioCapture:
    """
    Real-time audio capture from a PortAudio device.

    The `_audio_callback` callback runs on the real-time PortAudio thread and puts
    every numpy frame in the thread-safe `queue` using `put_nowait()` (non-blocking,
    never blocks; US-143 AC7).

    Public attributes:
        queue   — thread-safe `queue.Queue`; every element is a numpy array
                  float32 with shape `(blocksize, channels)`.

    Example:
        capture = AudioCapture(config)
        capture.start()
        frame = capture.queue.get()   # blocks until a frame arrives
        capture.stop()
    """

    def __init__(
        self,
        config: "VoiceConfig",
        aec_processor: Optional["AECProcessor"] = None,
        far_end_sink: Optional["PlaybackFarEndSink"] = None,
    ) -> None:
        """
        Initialise AudioCapture.

        Args:
            config:        VoiceConfig from `voice.config`. The input device (if
                           set in config.audio.input_device) is used
                           as the default in `start()` when device_index is not
                           given.
            aec_processor: optional AECProcessor for echo cancellation
                           (US-147 AC5). If None, no AEC processing
                           (full backward compat). Position in the chain:
                           capture → AEC → queue → VAD → STT.
            far_end_sink:  optional PlaybackFarEndSink that provides the
                           TTS signal being played as the far-end reference for the AEC.
                           None in Phase 1 (sequential push-to-talk): the processor
                           handles reference_frame=None with pass-through (AC4).
        """
        self._config = config
        # Compute the default blocksize: _DEFAULT_CHUNK_MS ms @ _DEFAULT_SAMPLERATE
        self._default_blocksize: int = max(
            1, int(_DEFAULT_SAMPLERATE * _DEFAULT_CHUNK_MS / 1000)
        )  # = 480 frame @ 16kHz + 30ms

        # Bounded thread-safe queue (FRAME_QUEUE_LIMIT): if the caller does not drain it,
        # the oldest frames are dropped (circular buffer).
        self._queue: queue.Queue = FrameQueue()

        # Optional AEC pre-filter (US-147 AC5): capture -> AEC -> VAD
        # If None: no AEC processing (implicit NoOpProcessor, zero overhead).
        self._aec_processor: Optional["AECProcessor"] = aec_processor
        # Far-end sink: provides the TTS frames being played as the AEC reference.
        # None in Phase 1 (push-to-talk: capture and playback do not overlap).
        self._far_end_sink: Optional["PlaybackFarEndSink"] = far_end_sink

        # Internal state
        self._stream: Optional[object] = None
        self._lock = threading.Lock()

    @property
    def queue(self) -> queue.Queue:
        """Thread-safe queue where the callback puts the numpy frames (float32)."""
        return self._queue

    def start(
        self,
        device_index: Optional[int] = None,
        samplerate: int = _DEFAULT_SAMPLERATE,
        channels: int = _DEFAULT_CHANNELS,
        dtype: str = _DEFAULT_DTYPE,
    ) -> None:
        """
        Start the PortAudio stream and register the real-time callback.

        Explicit parameters override the defaults. When `device_index` is
        None, `config.audio.input_device` (a name string) is used if set,
        otherwise the system default input device.

        Idempotent call: if the stream is already open, it does nothing.

        Args:
            device_index:  integer index of the PortAudio device (None = use config
                           or the default device).
            samplerate:    sampling rate in Hz (default 16000).
            channels:      number of channels (default 1, mono).
            dtype:         numpy type for the frames ('float32' default, recommended
                           for sounddevice).

        Raises:
            ImportError: if sounddevice is not installed.
        """
        # Lazy import: sounddevice is only loaded when called (not at module level)
        try:
            import sounddevice as sd  # noqa: PLC0415
        except ImportError as exc:
            raise ImportError(
                "sounddevice not found. "
                "Install the voice dependencies: pip install '.[voice]'"
            ) from exc

        with self._lock:
            if self._stream is not None:
                return  # already started, no-op

            # Resolve the device: priority → explicit argument → config → default
            device = device_index
            if device is None and self._config.audio.input_device is not None:
                device = self._config.audio.input_device  # device name string

            blocksize = self._default_blocksize

            import logging as _log  # noqa: PLC0415
            _log.getLogger(__name__).info(
                "AudioCapture: opening stream device=%r samplerate=%d blocksize=%d",
                device, samplerate, blocksize,
            )
            try:
                dev_info = sd.query_devices(device, "input")
                _log.getLogger(__name__).info(
                    "AudioCapture: selected device → '%s'", dev_info.get("name", "?")
                )
            except Exception:  # noqa: BLE001
                pass
            self._stream = sd.InputStream(
                samplerate=samplerate,
                channels=channels,
                dtype=dtype,
                blocksize=blocksize,
                device=device,
                callback=self._audio_callback,
            )
            self._stream.start()

    def stop(self) -> None:
        """
        Stop the capture and close the PortAudio stream.

        Idempotent: it can be called several times without raising.
        """
        with self._lock:
            if self._stream is None:
                return
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None

    def _audio_callback(
        self,
        indata: "np.ndarray",  # noqa: F821
        frames: int,
        time_info: object,
        status: object,
    ) -> None:
        """
        PortAudio callback: runs on the sounddevice real-time thread.

        Position in the chain: capture -> AEC (pre-filter) -> queue -> VAD -> STT
        (US-147 AC5). The AEC processor is applied here, right after the frame
        is captured, before it is put in the queue for the VAD.

        CONSTRAINT (US-143 AC7): this method must NEVER block.
        It uses `put_nowait()` (non-blocking); if the queue is full the oldest
        frame is dropped to make room for the new one (the queue is bounded
        to FRAME_QUEUE_LIMIT frames), so the real-time budget and memory stay constant.

        Args:
            indata:      numpy array float32 with shape `(blocksize, channels)` holding
                         the audio samples of the current chunk.
            frames:      number of frames in the chunk (= blocksize).
            time_info:   dict with PortAudio timing (unused in Phase 1).
            status:      PortAudio status flags (overflow, underflow, etc.).
        """
        # Defensive copy: indata is a temporary buffer that sounddevice may
        # reuse after the callback returns.
        frame = indata.copy()

        # AEC pre-filter (US-147 AC5): capture → AEC → VAD.
        # If aec_processor is None: no processing (zero overhead, backward compat).
        # If aec_processor is set, every frame goes through the processor before
        # being put in the queue, removing the TTS echo before the VAD.
        if self._aec_processor is not None:
            # Flatten to mono (N,) for AECProcessor.process(): indata is already float32
            # for _DEFAULT_DTYPE='float32'. If multi-channel, take the first channel.
            mic_mono = frame[:, 0] if frame.ndim > 1 else frame.ravel()
            # Far-end reference: the next len(mic) samples of the TTS clip (from the sink),
            # same length as the microphone; zeros if the clip is over.
            # None in Phase 1 (sequential push-to-talk: capture and playback do not
            # overlap). The processor handles reference_frame=None with
            # graceful pass-through (US-147 AC4).
            ref = (
                self._far_end_sink.read(len(mic_mono))
                if self._far_end_sink is not None
                else None
            )
            processed = self._aec_processor.process(mic_mono, ref)
            # Reshape (N,) → (N, 1) for compatibility with the downstream consumers
            # (e.g. _drain_queue in state_machine.py, which does audio[:, 0] on shape
            # (total_frames, channels)).
            frame = processed.reshape(-1, 1)

        # FrameQueue.put_nowait does not block and does not raise Full: when full it drops the oldest.
        self._queue.put_nowait(frame)
