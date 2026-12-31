"""Reading from the microphone queue: a cancelled task does not leave a thread that consumes the next frame."""
from __future__ import annotations

import asyncio
import queue
import time
from types import SimpleNamespace

import numpy as np

from voice.vad import wake_word as ww

FRAME_WAIT = getattr(ww, "FRAME_WAIT_S", 0.5)


def _detector() -> ww.WakeWordDetector:
    det = ww.WakeWordDetector.__new__(ww.WakeWordDetector)
    det._require_loaded = lambda: None
    det.reset = lambda: None
    det.process_chunk = lambda frame, sr: True
    det.last_distance = 0.0
    det.soglia_dtw = 0.0
    return det


def test_cancellation_leaves_no_orphan_reader_that_steals_the_frame():
    async def scenario() -> int:
        capture = SimpleNamespace(queue=queue.Queue())
        task = asyncio.ensure_future(_detector().wait_for_wake_word(capture))
        await asyncio.sleep(0.1)  # the pool thread is waiting on the queue
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await asyncio.sleep(FRAME_WAIT * 3)  # the orphan thread must have terminated
        capture.queue.put(np.zeros(480, np.float32))
        await asyncio.sleep(0.2)
        return capture.queue.qsize()

    assert asyncio.run(scenario()) == 1, "the next frame was consumed by the orphan reader"


def test_next_reader_receives_the_frame():
    async def scenario() -> float:
        capture = SimpleNamespace(queue=queue.Queue())
        det = _detector()
        t1 = asyncio.ensure_future(det.wait_for_wake_word(capture))
        await asyncio.sleep(0.1)
        t1.cancel()
        try:
            await t1
        except asyncio.CancelledError:
            pass
        await asyncio.sleep(FRAME_WAIT * 3)
        capture.queue.put(np.zeros(480, np.float32))
        t0 = time.monotonic()
        await asyncio.wait_for(det.wait_for_wake_word(capture), 2)
        return time.monotonic() - t0

    assert asyncio.run(scenario()) < 1.5
