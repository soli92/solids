"""The capture frame queue is bounded and drops the oldest frames.

No audio hardware: the callback is called directly with synthetic frames.
"""
from __future__ import annotations

import numpy as np

from voice.audio.capture import AudioCapture, FRAME_QUEUE_LIMIT


def _frame(i: int) -> "np.ndarray":
    return np.full((4, 1), float(i), dtype="float32")


def test_callback_without_consumer_does_not_grow_past_the_limit():
    cap = AudioCapture(config=None)
    n = FRAME_QUEUE_LIMIT * 3
    for i in range(n):
        cap._audio_callback(_frame(i), 4, None, None)
    assert cap.queue.qsize() <= FRAME_QUEUE_LIMIT


def test_the_most_recent_frames_remain_in_order():
    cap = AudioCapture(config=None)
    n = FRAME_QUEUE_LIMIT + 25
    for i in range(n):
        cap._audio_callback(_frame(i), 4, None, None)
    seen = []
    while not cap.queue.empty():
        seen.append(int(cap.queue.get_nowait()[0, 0]))
    assert seen == list(range(n - FRAME_QUEUE_LIMIT, n))


def test_the_spike_queue_has_the_same_policy():
    from voice.audio.capture import FrameQueue

    q = FrameQueue(5)
    for i in range(12):
        q.put(i)
    assert [q.get_nowait() for _ in range(q.qsize())] == [7, 8, 9, 10, 11]
