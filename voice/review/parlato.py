"""Annunciatore della review vocale: solo gli eventi in allowlist arrivano al sintetizzatore.

L'elenco e' una allowlist (come TTS_ALLOWED in voice/core/router.py): un tipo nuovo di evento
resta muto finche' non viene aggiunto qui di proposito. Cio' che non e' ammesso e' scartato e
contato, mai pronunciato.
"""
from __future__ import annotations

import subprocess
import sys
from typing import Callable, Optional

AMMESSI: frozenset[str] = frozenset({"consenso", "inizio", "fine", "pausa", "riprendi", "stop",
                                     "esito_navigazione"})

# Esiti della navigazione scritti dal navigatore in `<trascrizione>.esiti.jsonl` (TSK-1237). Si pronunciano
# solo quelli senza effetto visibile sulla pagina, con una frase FISSA: il testo della richiesta non viaggia
# sul canale e quindi non si pronuncia mai. Le navigazioni riuscite restano mute: si vedono.
ESITI_NAVIGAZIONE: frozenset[str] = frozenset({"eseguita", "ripiego", "nessuna_azione",
                                               "agente_non_disponibile", "errore"})
FRASI_ESITO: dict[str, str] = {
    "nessuna_azione": "Non c'è un comando per questo sulla pagina.",
    "agente_non_disponibile": "L'agente non è disponibile.",
}


def frase_esito(esito: object) -> Optional[str]:
    """Frase fissa per un esito da pronunciare, None per tutti gli altri (anche sconosciuti)."""
    return FRASI_ESITO.get(esito) if isinstance(esito, str) else None

Backend = Callable[[str], None]


def backend_say(frase: str, voce: str = "Alice") -> None:
    subprocess.Popen(["say", "-v", voce, frase])


def backend_piper(frase: str) -> None:
    import sounddevice as sd  # import tardivo: serve solo con piper installato
    from voice.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    sd.play(tts.synthesize(frase), tts.sample_rate)


def backend_predefinito() -> Backend:
    """Piper di default; `say` su macOS."""
    return backend_say if sys.platform == "darwin" else backend_piper


class Annunciatore:
    def __init__(self, backend: Optional[Backend] = None, ammessi: frozenset[str] = AMMESSI):
        self.backend = backend or backend_predefinito()
        self.ammessi = ammessi
        self.pronunciati = 0
        self.scartati = 0

    def annuncia(self, tipo: str, frase: str) -> bool:
        if tipo not in self.ammessi:
            self.scartati += 1
            return False
        self.backend(frase)
        self.pronunciati += 1
        return True
