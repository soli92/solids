"""Voice channel as the second consumer of the same flow (EP-067 US-295).

It is not a second system: it is the audio channel attached to the `Tee` already built for
parity. Voice and screen read **the same sequence of events**, so there are not
two truths to reconcile — there is one sequence and two renderings.

**THE CONTRACT'S NON-NEGOTIABLE INVARIANT LIVES HERE.** `Artifact.content` never
reaches the synthesiser. The filter is `visual.channel.tts_payload`, the
**same** one the visual channel uses to decide what would be speakable: a
second copy of the rule would be a second chance to get it wrong. The audio
channel already has its own choke point in `voice/core/router.py` (PATTERN §30,
allowlist and not denylist); this is its equivalent on the plancia's path.

The TTS model is loaded on the FIRST activation, not at start-up: the plancia must
start in a second even on a machine without voice, and whoever does not activate the
channel must not pay its cost.
"""
from __future__ import annotations

import os
import queue
import sys
import threading
from dataclasses import dataclass
from typing import Any

from visual.channel import tts_payload

#: Beyond this length the summary becomes a monologue. The contract says the TTS gets
#: the spoken SUMMARY, not the whole text: truncating is consistent, not a shortcut.
MAX_CHARACTERS = 400


def _piper_missing() -> str:
    # piper is per-machine: often in a venv the plancia was not started with. Name the
    # interpreter so the fix is obvious (install piper-tts there, or start with that one).
    return (f"manca il programma che legge ad alta voce: piper-tts non è installato nel "
            f"Python della plancia ({sys.executable}); installalo lì oppure avvia la "
            f"plancia con il Python in cui c'è piper")


def _model_dir(configuration) -> str:
    # Same resolution as PiperTTS: config (already merged with PIPER_MODEL_DIR from the
    # environment or .env.voice-local), then the variable, then the current directory.
    return os.path.expanduser(configuration.tts.model_dir
                              or os.environ.get("PIPER_MODEL_DIR", "") or ".")


@dataclass
class VoiceState:
    active: bool
    available: bool
    reason: str | None
    voice: str | None
    spoken: int
    queued: int
    dropped_artifacts: int

    def as_dict(self) -> dict:
        return {
            "active": self.active, "available": self.available, "reason": self.reason,
            "voice": self.voice, "spoken": self.spoken, "queued": self.queued,
            # Explicit counter: how many times the invariant had to work. If it stays
            # at zero forever it does not mean it is useless — it means that upstream
            # nobody has yet tried to make an artifact speak.
            "unspoken_artifacts": self.dropped_artifacts,
        }


class VoiceChannel:
    """TTS consumer. It registers on the `Tee`; it knows neither the runtime nor the plancia."""

    def __init__(self, root) -> None:
        self.root = root
        self._tts: Any = None
        self._voice: str | None = None
        self._reason: str | None = None
        self._active = False
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._spoken = 0
        self._dropped = 0

    # -- availability ---------------------------------------------------------
    def _load(self) -> bool:
        if self._tts is not None:
            return True
        try:
            from voice.config import load_config
            from voice.tts.piper_tts import PiperTTS
        except ImportError:
            self._reason = _piper_missing()
            return False
        try:
            configuration = load_config()
            if not getattr(configuration, "enabled", False):
                self._reason = "il canale vocale è spento nella configurazione della factory"
                return False
            # `~` must be expanded: the model lives under the home and the constructor does not
            # expand it by itself. It is the kind of detail that makes an activation fail with a
            # message that talks about something else.
            self._tts = PiperTTS(voice=configuration.tts.voice,
                                 model_dir=_model_dir(configuration))
            self._voice = configuration.tts.voice
        except Exception as problem:  # noqa: BLE001
            self._reason = f"{type(problem).__name__}: {str(problem).splitlines()[0][:160]}"
            return False
        self._reason = None
        return True

    def available(self) -> tuple[bool, str | None]:
        """Does not load the model: answers from the prerequisites.

        Loading in order to answer «is it available?» would cost a second at every
        refresh of the view, i.e. every five seconds, for a question that does not
        change. The cost is paid at activation, once.
        """
        if self._tts is not None:
            return True, None
        try:
            from voice.config import load_config
            from voice.tts.piper_tts import import_piper
            import_piper()
        except ImportError:
            return False, _piper_missing()
        try:
            configuration = load_config()
        except Exception as problem:  # noqa: BLE001
            return False, f"configurazione vocale illeggibile: {problem}"
        if not getattr(configuration, "enabled", False):
            return False, "il canale vocale è spento nella configurazione della factory"
        model = os.path.join(_model_dir(configuration),
                               f"{configuration.tts.voice}.onnx")
        if not os.path.isfile(model):
            return False, f"modello vocale non trovato: {model}"
        return True, None

    # -- switching on ---------------------------------------------------------
    def activate(self) -> dict:
        if self._active:
            return self.state().as_dict()
        if not self._load():
            return {**self.state().as_dict(), "available": False, "reason": self._reason}
        self._active = True
        self._thread = threading.Thread(target=self._speak, daemon=True, name="plancia-voce")
        self._thread.start()
        self.say("Canale vocale attivo. Leggo la stessa sequenza dello schermo.")
        return self.state().as_dict()

    def deactivate(self) -> dict:
        if self._active:
            self._active = False
            self._queue.put(None)          # wakes the thread so it exits
        return self.state().as_dict()

    # -- consumption ----------------------------------------------------------
    def consume(self, event: Any) -> None:
        """Interface of the `Tee`. The only point where an event becomes speech."""
        text = tts_payload(event)        # same filter as the visual channel, not a copy
        if text is None:
            if type(event).__name__ == "Artifact":
                self._dropped += 1
            return
        if self._active:
            self.say(text)

    def say(self, text: str) -> None:
        self._queue.put(text[:MAX_CHARACTERS])

    def _speak(self) -> None:
        import sounddevice as sd
        while self._active:
            text = self._queue.get()
            if text is None:
                break
            try:
                audio = self._tts.synthesize(text)
                sd.play(audio, getattr(self._tts, "sample_rate", 22050))
                sd.wait()
                self._spoken += 1
            except Exception:  # noqa: BLE001 — an unspoken sentence does not stop the channel
                continue

    def state(self) -> VoiceState:
        available, reason = self.available()
        return VoiceState(active=self._active, available=available,
                         reason=reason or self._reason, voice=self._voice,
                         spoken=self._spoken, queued=self._queue.qsize(),
                         dropped_artifacts=self._dropped)
