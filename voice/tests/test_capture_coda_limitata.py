"""La coda dei frame di cattura e' limitata e scarta i frame piu' vecchi.

Nessun hardware audio: il callback si chiama direttamente con frame sintetici.
"""
from __future__ import annotations

import numpy as np

from voice.audio.capture import AudioCapture, LIMITE_FRAME_CODA


def _frame(i: int) -> "np.ndarray":
    return np.full((4, 1), float(i), dtype="float32")


def test_callback_senza_consumatore_non_cresce_oltre_il_limite():
    cap = AudioCapture(config=None)
    n = LIMITE_FRAME_CODA * 3
    for i in range(n):
        cap._audio_callback(_frame(i), 4, None, None)
    assert cap.queue.qsize() <= LIMITE_FRAME_CODA


def test_restano_i_frame_piu_recenti_in_ordine():
    cap = AudioCapture(config=None)
    n = LIMITE_FRAME_CODA + 25
    for i in range(n):
        cap._audio_callback(_frame(i), 4, None, None)
    visti = []
    while not cap.queue.empty():
        visti.append(int(cap.queue.get_nowait()[0, 0]))
    assert visti == list(range(n - LIMITE_FRAME_CODA, n))


def test_coda_dello_spike_ha_la_stessa_politica():
    from voice.audio.capture import CodaFrame

    q = CodaFrame(5)
    for i in range(12):
        q.put(i)
    assert [q.get_nowait() for _ in range(q.qsize())] == [7, 8, 9, 10, 11]
