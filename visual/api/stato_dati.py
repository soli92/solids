"""`GET /api/stato-dati`: una riga per fonte con stato esplicito (guasti e spenti separati).

Sottile involucro: legge i pannelli SENZA attendere alcuna lettura (`pannelli_senza_attesa`, TSK-1250:
lo stato di ogni fonte all'ultima lettura) e delega a `visual.stato_dati`. Con `observe()`, come
`/api/state`, la risposta aspettava le scadenze dei collettori e il settore arrivava a schermo dopo
il secondo che la plancia garantisce (test_latenza_sse).
"""
from __future__ import annotations

from visual.stato_dati import spente_da_config, stato_dei_dati


def _stato_dati(h) -> None:
    pannelli = h.plancia.pannelli_senza_attesa()
    try:
        attive = h.plancia.capability_attive()
    except OSError:
        attive = None          # config illeggibile: nessuna fonte si dichiara spenta
    spente = spente_da_config(pannelli, attive) if attive is not None else {}
    h._json(stato_dei_dati(pannelli, spente))


ROTTE_GET = {"/api/stato-dati": _stato_dati}
