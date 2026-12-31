"""voice/vad/base.py — Abstract Voice Activity Detection interface.

Module importable without external dependencies (lazy import in the submodules).
No module-level dependencies: stdlib only.
"""

from abc import ABC, abstractmethod


class VADBase(ABC):
    """Abstract interface for a voice activity detector (VAD).

    Concrete implementations (SileroVAD, WebRTCVAD) must import their own
    dependencies lazily to stay importable on environments without
    torch / webrtcvad installed.
    """

    @abstractmethod
    def is_speech(self, frame: bytes, samplerate: int) -> bool:
        """Return True if the audio frame contains speech.

        Args:
            frame: Chunk of raw 16-bit little-endian PCM audio.
            samplerate: Sampling rate in Hz (e.g. 16000).

        Returns:
            True if the frame is classified as speech, False otherwise.
        """
        ...
