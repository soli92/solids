"""Gate della parola chiave davanti al trascrittore.

Fuori sessione il segmento si trascrive solo se il rilevatore della parola chiave scatta su
quell'audio; altrimenti il trascrittore non viene chiamato e il parlato non diventa mai testo.
Dentro sessione il gate e' trasparente: tutto si trascrive.

Se il rilevatore sa giudicare un segmento intero (`rileva_segmento`, TSK-1233) il gate lo usa: la
parola si cerca dovunque cada nel segmento. Altrimenti chiama `process_chunk` su finestre da 80 ms.
Il tasso di rilevamento su audio reale non e' misurato qui: lo misura `voice/tools/misura_parola.py`.
"""
from __future__ import annotations

from typing import Callable, Iterable

import numpy as np

SR = 16000
FINESTRA = 1280   # campioni per chiamata al rilevatore (80 ms a 16 kHz)


class GateParola:
    """trascrittore: audio -> parti. rilevatore: oggetto con process_chunk(chunk, sample_rate) -> bool.
    in_sessione: callable senza argomenti, True se la sessione di review e' aperta."""

    def __init__(self, trascrittore: Callable, rilevatore, in_sessione: Callable[[], bool]):
        self.trascrittore, self.rilevatore, self.in_sessione = trascrittore, rilevatore, in_sessione
        self.scattato = 0
        self.trattenuti = 0

    def _scatta(self, audio: np.ndarray) -> bool:
        if hasattr(self.rilevatore, "rileva_segmento"):
            return bool(self.rilevatore.rileva_segmento(audio, SR))
        for i in range(0, len(audio), FINESTRA):
            if self.rilevatore.process_chunk(audio[i:i + FINESTRA], SR):
                return True
        return False

    def __call__(self, audio: np.ndarray) -> Iterable:
        if self.in_sessione():
            return self.trascrittore(audio)
        if self._scatta(audio):
            self.scattato += 1
            return self.trascrittore(audio)
        self.trattenuti += 1
        return []
