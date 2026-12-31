"""Keyword gate in front of the transcriber.

Outside a session the segment is transcribed only if the keyword detector fires on that audio;
otherwise the transcriber is not called and the speech never becomes text.
Inside a session the gate is transparent: everything is transcribed.

If the detector can judge a whole segment (`detect_segment`, TSK-1233) the gate uses it: the keyword is searched
wherever it falls in the segment. Otherwise it calls `process_chunk` on 80 ms windows.
The detection rate on real audio is not measured here: `voice/tools/measure_word.py` measures it.
"""
from __future__ import annotations

from typing import Callable, Iterable

import numpy as np

SR = 16000
WINDOW = 1280   # samples per call to the detector (80 ms at 16 kHz)


class WordGate:
    """transcriber: audio -> parts. detector: object with process_chunk(chunk, sample_rate) -> bool.
    in_session: callable without arguments, True if the review session is open."""

    def __init__(self, transcriber: Callable, detector, in_session: Callable[[], bool]):
        self.transcriber, self.detector, self.in_session = transcriber, detector, in_session
        self.fired = 0
        self.held_back = 0

    def _fires(self, audio: np.ndarray) -> bool:
        if hasattr(self.detector, "detect_segment"):
            return bool(self.detector.detect_segment(audio, SR))
        for i in range(0, len(audio), WINDOW):
            if self.detector.process_chunk(audio[i:i + WINDOW], SR):
                return True
        return False

    def __call__(self, audio: np.ndarray) -> Iterable:
        if self.in_session():
            return self.transcriber(audio)
        if self._fires(audio):
            self.fired += 1
            return self.transcriber(audio)
        self.held_back += 1
        return []
