"""voice/vad/webrtc_vad.py — WebRTC VAD wrapper (lightweight, frame-based fallback).

Importable without webrtcvad installed: the webrtcvad import is lazy.

To install the dependencies:
    pip install -e ".[voice]"
    # or: pip install webrtcvad-wheels  (prebuilt wheels, recommended)

WebRTC VAD works on 10, 20 or 30 ms frames at 8000, 16000, 32000, 48000 Hz.
The frame length in bytes must be exactly:
    frame_bytes = sample_rate * frame_ms // 1000 * 2   (PCM 16-bit mono)
"""

from __future__ import annotations

from voice.vad.base import VADBase

# Frame durations allowed by webrtcvad (ms)
_VALID_FRAME_MS = (10, 20, 30)

# Sample rates allowed by webrtcvad (Hz)
_VALID_SAMPLE_RATES = (8000, 16000, 32000, 48000)


class WebRTCVAD(VADBase):
    """VAD based on WebRTC (webrtcvad library), lightweight and deterministic.

    Designed as a GPU-free alternative to SileroVAD. It does not need torch.
    The webrtcvad import is lazy: the constructor does not fail if the library
    is not installed; the failure happens on the first call to is_speech().

    Args:
        aggressiveness: Aggressiveness level (0=least aggressive, 3=most);
                        default 2. Controls how much low-volume speech is filtered out.
        sample_rate:    Sampling rate (default 16000 Hz).
                        Allowed values: 8000, 16000, 32000, 48000.
    """

    def __init__(
        self,
        aggressiveness: int = 2,
        sample_rate: int = 16000,
    ) -> None:
        if aggressiveness not in range(4):
            raise ValueError(
                f"aggressiveness must be 0, 1, 2 or 3, got: {aggressiveness}"
            )
        if sample_rate not in _VALID_SAMPLE_RATES:
            raise ValueError(
                f"WebRTCVAD only supports sample_rate in {_VALID_SAMPLE_RATES}, "
                f"got: {sample_rate}"
            )
        self.aggressiveness = aggressiveness
        self.sample_rate = sample_rate

        # Lazy init — valorizzato al primo is_speech()
        self._vad = None

    # ------------------------------------------------------------------
    # Private lazy-initialisation method
    # ------------------------------------------------------------------

    def _ensure_vad(self) -> None:
        """Create the webrtcvad.Vad instance on first use (lazy init).

        Raises:
            ImportError: If webrtcvad is not installed.
        """
        if self._vad is not None:
            return

        try:
            import webrtcvad  # noqa: PLC0415
        except ImportError as exc:
            raise ImportError(
                "webrtcvad is not installed. To enable WebRTCVAD run:\n"
                "    pip install -e '.[voice]'\n"
                "or: pip install webrtcvad-wheels"
            ) from exc

        self._vad = webrtcvad.Vad(self.aggressiveness)

    # ------------------------------------------------------------------
    # VADBase interface
    # ------------------------------------------------------------------

    def is_speech(self, frame: bytes, samplerate: int) -> bool:
        """Classify the audio frame with WebRTC VAD.

        The frame must last 10, 20 or 30 ms at sample_rate Hz,
        encoded as 16-bit little-endian mono PCM.

        Args:
            frame:      Chunk of raw 16-bit little-endian mono PCM audio.
            samplerate: Sampling rate in Hz.

        Returns:
            True if the frame contains speech.

        Raises:
            ImportError: If webrtcvad is not installed (on first use).
            ValueError:  If samplerate or the frame size are not valid.
        """
        if samplerate not in _VALID_SAMPLE_RATES:
            raise ValueError(
                f"WebRTCVAD only supports sample_rate in {_VALID_SAMPLE_RATES}, "
                f"got: {samplerate}"
            )

        # Check that the frame length matches an allowed duration
        num_samples = len(frame) // 2  # PCM 16-bit = 2 bytes/sample
        frame_ms = num_samples * 1000 // samplerate
        if frame_ms not in _VALID_FRAME_MS:
            expected = {
                ms: samplerate * ms // 1000 * 2
                for ms in _VALID_FRAME_MS
            }
            raise ValueError(
                f"WebRTCVAD requires frames of 10, 20 or 30 ms. "
                f"Frame received: {len(frame)} bytes ({frame_ms} ms at {samplerate} Hz). "
                f"Expected sizes at {samplerate} Hz: {expected}"
            )

        self._ensure_vad()
        return self._vad.is_speech(frame, samplerate)
