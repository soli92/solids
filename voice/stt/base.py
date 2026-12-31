from abc import ABC, abstractmethod


class BaseSTT(ABC):
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, sample_rate: int = 16000) -> str:
        """Return the transcribed text.

        Args:
            audio_bytes: Raw audio in int16 PCM format (little-endian).
                         If empty, returns an empty string without external calls.
            sample_rate: Sampling rate in Hz (default 16000).

        Returns:
            Transcribed text as a string. Empty string if audio_bytes is empty.
        """
        ...
