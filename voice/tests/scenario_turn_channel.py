"""Deterministic scenario of the turn-based channel, without hardware or model.

A full turn in continuous conversation (IDLE, CATTURA, TRASCRIZIONE, ELABORAZIONE, PARLATO, IDLE)
and a turn with the handsfree voice command. It returns the observable events in order: writes
of the state files, speech synthesis and playback, routed events, texts sent to the runtime and
transitions of the automaton. Timestamps and random identifiers are normalised.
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


class _Collector(logging.Handler):
    def __init__(self, events):
        super().__init__(level=logging.INFO)
        self.events = events

    def emit(self, record):
        m = record.getMessage()
        if m.startswith("FSM:"):
            self.events.append(["log", m])


def _normalize(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if k not in ("ts", "id")}


def record(config: VoiceConfig | None = None) -> list:
    events: list = []
    cfg = config or VoiceConfig()
    cfg.wake_word.enabled = False
    cfg.barge_in.enabled = False

    capture = MagicMock()
    capture.queue = _queue.Queue()
    def start():
        events.append(["capture", "start"])
        capture.queue.put(np.zeros((160, 1), dtype=np.float32))   # after the initial drain
    capture.start.side_effect = start
    capture.stop.side_effect = lambda: events.append(["capture", "stop"])
    vad = MagicMock()
    vad.feed_frame.return_value = True
    vad.speech_started = True
    stt = AsyncMock()
    tts = MagicMock()
    tts.synthesize.side_effect = lambda t: (events.append(["tts", t]), np.zeros(1, dtype=np.float32))[1]
    playback = MagicMock()
    playback.play.side_effect = lambda *_: events.append(["playback"])
    runtime = MagicMock()
    runtime.is_consumer_alive.return_value = True

    texts = iter(["vorrei lo stato del progetto", "attiva handsfree"])

    async def transcribe(*_):
        t = next(texts)
        events.append(["stt", t])
        return t
    stt.transcribe.side_effect = transcribe

    async def submit(text, sid):
        events.append(["submit", text])
        for e in (Acknowledgment("ci lavoro"), SpokenSummary("Tre task aperti."), Done()):
            yield e
    runtime.submit = submit

    async def route(ev):
        events.append(["route", type(ev).__name__, getattr(ev, "text", None)])
        return not isinstance(ev, Done)
    router = MagicMock()
    router.route = route

    fsm = _sm.VoiceStateMachine(config=cfg, capture=capture, vad=vad, stt=stt, tts=tts,
                                playback=playback, runtime=runtime, router=router)
    fsm._continuous_mode = True

    def write(path, payload):
        events.append(["file", getattr(path, "name", str(path)), _normalize(payload)])

    async def play_beep(synth, sr):
        events.append(["beep", sr])

    async def sleep(_s):
        return None

    orig = (_sm.atomic_write_json, _beep.play_beep, _sm.asyncio.sleep)
    h = _Collector(events)
    _sm.log.addHandler(h)
    old_level = _sm.log.level
    _sm.log.setLevel(logging.INFO)
    _sm.atomic_write_json = write
    _beep.play_beep = play_beep
    _sm.asyncio.sleep = sleep
    try:
        for _ in range(2):
            asyncio.run(fsm.run_once())
    finally:
        _sm.atomic_write_json, _beep.play_beep, _sm.asyncio.sleep = orig
        _sm.log.removeHandler(h)
        _sm.log.setLevel(old_level)
    return events
