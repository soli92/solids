"""Scenario deterministico del canale a turni, senza hardware ne' modello.

Un turno completo in conversazione continua (IDLE, CATTURA, TRASCRIZIONE, ELABORAZIONE, PARLATO, IDLE)
e un turno col comando vocale handsfree. Restituisce gli eventi osservabili in ordine: scritture
dei file di stato, sintesi e riproduzione vocale, eventi instradati, testi inviati al runtime e
transizioni dell'automa. Gli istanti e gli identificatori casuali sono normalizzati.
"""
from __future__ import annotations

import asyncio
import logging
import queue as _queue
from unittest.mock import AsyncMock, MagicMock

import numpy as np

import voice.audio.beep as _beep
import voice.core.state_machine as _sm
from voice.config import VoiceConfig
from voice.runtime.factory_runtime import Acknowledgment, Done, SpokenSummary


class _Raccolta(logging.Handler):
    def __init__(self, eventi):
        super().__init__(level=logging.INFO)
        self.eventi = eventi

    def emit(self, record):
        m = record.getMessage()
        if m.startswith("FSM:"):
            self.eventi.append(["log", m])


def _normalizza(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if k not in ("ts", "id")}


def registra(config: VoiceConfig | None = None) -> list:
    eventi: list = []
    cfg = config or VoiceConfig()
    cfg.wake_word.enabled = False
    cfg.barge_in.enabled = False

    capture = MagicMock()
    capture.queue = _queue.Queue()
    def avvia():
        eventi.append(["capture", "start"])
        capture.queue.put(np.zeros((160, 1), dtype=np.float32))   # dopo lo svuotamento iniziale
    capture.start.side_effect = avvia
    capture.stop.side_effect = lambda: eventi.append(["capture", "stop"])
    vad = MagicMock()
    vad.feed_frame.return_value = True
    vad.speech_started = True
    stt = AsyncMock()
    tts = MagicMock()
    tts.synthesize.side_effect = lambda t: (eventi.append(["tts", t]), np.zeros(1, dtype=np.float32))[1]
    playback = MagicMock()
    playback.play.side_effect = lambda *_: eventi.append(["playback"])
    runtime = MagicMock()
    runtime.is_consumer_alive.return_value = True

    testi = iter(["vorrei lo stato del progetto", "attiva handsfree"])

    async def trascrivi(*_):
        t = next(testi)
        eventi.append(["stt", t])
        return t
    stt.transcribe.side_effect = trascrivi

    async def submit(text, sid):
        eventi.append(["submit", text])
        for e in (Acknowledgment("ci lavoro"), SpokenSummary("Tre task aperti."), Done()):
            yield e
    runtime.submit = submit

    async def instrada(ev):
        eventi.append(["route", type(ev).__name__, getattr(ev, "text", None)])
        return not isinstance(ev, Done)
    router = MagicMock()
    router.route = instrada

    fsm = _sm.VoiceStateMachine(config=cfg, capture=capture, vad=vad, stt=stt, tts=tts,
                                playback=playback, runtime=runtime, router=router)
    fsm._continuous_mode = True

    def scrivi(path, payload):
        eventi.append(["file", getattr(path, "name", str(path)), _normalizza(payload)])

    async def play_beep(synth, sr):
        eventi.append(["beep", sr])

    async def dormi(_s):
        return None

    orig = (_sm.atomic_write_json, _beep.play_beep, _sm.asyncio.sleep)
    h = _Raccolta(eventi)
    _sm.log.addHandler(h)
    old_level = _sm.log.level
    _sm.log.setLevel(logging.INFO)
    _sm.atomic_write_json = scrivi
    _beep.play_beep = play_beep
    _sm.asyncio.sleep = dormi
    try:
        for _ in range(2):
            asyncio.run(fsm.run_once())
    finally:
        _sm.atomic_write_json, _beep.play_beep, _sm.asyncio.sleep = orig
        _sm.log.removeHandler(h)
        _sm.log.setLevel(old_level)
    return eventi
