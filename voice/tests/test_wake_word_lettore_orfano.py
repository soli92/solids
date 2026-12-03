"""Lettura dalla coda del microfono: un task cancellato non lascia un thread che consuma il frame dopo."""
from __future__ import annotations

import asyncio
import queue
import time
from types import SimpleNamespace

import numpy as np

from voice.vad import wake_word as ww

ATTESA = getattr(ww, "ATTESA_FRAME_S", 0.5)


def _rilevatore() -> ww.WakeWordDetector:
    det = ww.WakeWordDetector.__new__(ww.WakeWordDetector)
    det._richiedi_caricato = lambda: None
    det.azzera = lambda: None
    det.process_chunk = lambda frame, sr: True
    det.ultima_distanza = 0.0
    det.soglia_dtw = 0.0
    return det


def test_cancellazione_non_lascia_lettore_orfano_che_ruba_il_frame():
    async def scenario() -> int:
        capture = SimpleNamespace(queue=queue.Queue())
        task = asyncio.ensure_future(_rilevatore().wait_for_wake_word(capture))
        await asyncio.sleep(0.1)  # il thread del pool e' in attesa sulla coda
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await asyncio.sleep(ATTESA * 3)  # il thread orfano deve essere terminato
        capture.queue.put(np.zeros(480, np.float32))
        await asyncio.sleep(0.2)
        return capture.queue.qsize()

    assert asyncio.run(scenario()) == 1, "il frame successivo e' stato consumato dal lettore orfano"


def test_lettore_successivo_riceve_il_frame():
    async def scenario() -> float:
        capture = SimpleNamespace(queue=queue.Queue())
        det = _rilevatore()
        t1 = asyncio.ensure_future(det.wait_for_wake_word(capture))
        await asyncio.sleep(0.1)
        t1.cancel()
        try:
            await t1
        except asyncio.CancelledError:
            pass
        await asyncio.sleep(ATTESA * 3)
        capture.queue.put(np.zeros(480, np.float32))
        t0 = time.monotonic()
        await asyncio.wait_for(det.wait_for_wake_word(capture), 2)
        return time.monotonic() - t0

    assert asyncio.run(scenario()) < 1.5
