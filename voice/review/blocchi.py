"""Trigger a blocchi dell'estrattore: scatta ogni N minuti o a una pausa lunga, mai a vuoto.

L'orologio e' iniettato (secondi monotoni). Un giro scatta solo se ci sono segmenti oltre il cursore
e, in piu', o sono passati `n_minuti` dall'ultimo giro o l'ultimo segmento risale a piu' di `pausa_s`
secondi fa. Dopo un giro il cursore avanza: lo stesso cursore non fa scattare due volte.
"""
from __future__ import annotations

import time
from typing import Callable


class TriggerBlocchi:
    def __init__(self, n_minuti: float = 5, pausa_s: float = 30, orologio: Callable[[], float] | None = None):
        if n_minuti <= 0 or pausa_s <= 0:
            raise ValueError("n_minuti e pausa_s devono essere positivi")
        self.n_s = n_minuti * 60
        self.pausa_s = pausa_s
        self.orologio = orologio or time.monotonic
        self._ultimo_giro = self.orologio()
        self._ultimo_segmento: float | None = None
        self._cursore_servito: str | None = None
        self._ultimo_id: str | None = None

    def segmento(self, id_segmento: str) -> None:
        """Registra l'arrivo di un segmento."""
        self._ultimo_id = id_segmento
        self._ultimo_segmento = self.orologio()

    def da_eseguire(self, forza: bool = False) -> bool:
        """`forza` salta i tempi (chiusura della sessione) ma non il «niente di nuovo»."""
        if self._ultimo_id is None or self._ultimo_id == self._cursore_servito:
            return False  # niente di nuovo: nessun costo a vuoto
        if forza:
            return True
        ora = self.orologio()
        if ora - self._ultimo_giro >= self.n_s:
            return True
        return self._ultimo_segmento is not None and ora - self._ultimo_segmento > self.pausa_s

    def giro_fatto(self, fino_a: str | None = None) -> None:
        """Da chiamare dopo il giro: il cursore avanza e il conteggio dei minuti riparte.
        `fino_a`: ultimo segmento che il giro ha visto (un giro asincrono finisce quando ne sono arrivati altri)."""
        self._cursore_servito = fino_a or self._ultimo_id
        self._ultimo_giro = self.orologio()
