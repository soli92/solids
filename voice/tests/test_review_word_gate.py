"""Keyword gate: fake detector, transcriber with a spy, synthetic audio."""
import numpy as np

from voice.review import word_gate
from voice.review.word_gate import WordGate

AUDIO = (np.sin(np.linspace(0, 400, 16000 * 2)) * 0.1).astype(np.float32)


class Detector:
    def __init__(self, fires):
        self.fires, self.calls = fires, 0

    def process_chunk(self, chunk, sample_rate=16000):
        self.calls += 1
        return self.fires


class Spy:
    def __init__(self):
        self.calls = 0

    def __call__(self, audio):
        self.calls += 1
        return ["parte"]


def test_outside_a_session_without_the_keyword_nothing_is_ever_transcribed():
    spy, detector = Spy(), Detector(False)
    gate = WordGate(spy, detector, lambda: False)
    for _ in range(5):
        assert list(gate(AUDIO)) == []
    assert detector.calls > 0          # precondition: the detector really listened
    assert spy.calls == 0


def test_outside_a_session_with_the_keyword_it_is_transcribed():
    spy = Spy()
    gate = WordGate(spy, Detector(True), lambda: False)
    assert list(gate(AUDIO)) == ["parte"]
    assert spy.calls == 1


def test_inside_a_session_everything_is_transcribed():
    spy, detector = Spy(), Detector(False)
    gate = WordGate(spy, detector, lambda: True)
    for _ in range(3):
        assert list(gate(AUDIO)) == ["parte"]
    assert spy.calls == 3
    assert detector.calls == 0


def test_mutation_gate_always_open_turns_the_ac1_test_red(monkeypatch):
    # The faulty gate always transcribes: the same scenario of AC1 must fail.
    monkeypatch.setattr(WordGate, "__call__", lambda self, audio: self.transcriber(audio))
    spy = Spy()
    gate = WordGate(spy, Detector(False), lambda: False)
    list(gate(AUDIO))
    assert spy.calls == 1        # with the defect the spy fires: the AC1 test (== 0) would be red
    assert word_gate.WordGate is WordGate
