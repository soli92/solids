"""voice/tts/base.py — abstract TTS interface.

Module importable without external dependencies (lazy import in the submodules).
The only dependency is numpy, which is part of the standard [voice] environment.
"""

from abc import ABC, abstractmethod

import numpy as np


class TTSBase(ABC):
    """Abstract interface for Text-to-Speech engines.

    All the concrete implementations return mono float32 PCM audio
    normalised to [-1.0, 1.0].

    Recommended async use (from state_machine or router):
        audio: np.ndarray = await asyncio.to_thread(tts.synthesize, text)
    """

    @abstractmethod
    def synthesize(self, text: str) -> np.ndarray:
        """Synthesize *text* into mono float32 PCM audio.

        Args:
            text: Text to synthesize.

        Returns:
            Mono float32 np.ndarray, values in [-1.0, 1.0].
            Shape: (N,) where N is the number of samples.
            Empty array if the synthesis produces no output.
        """
        ...
