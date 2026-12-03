"""Lettore comune dell'event store `analytics/events/*.jsonl` per i check che ne dipendono.

Un evento e' una riga JSON (oggetto). Si leggono i file in ordine di nome (`<YYYY-MM>.jsonl`) e,
dentro il file, per riga: l'ordine degli eventi e' quello di scrittura. Una riga non JSON o non
oggetto non interrompe la lettura: si conta in `illeggibili`.

Campi usati dai check: `state`, `task_id`, `ts`, e dove presenti `wave_id`, `chain_id`,
`chain_depth`, `temporal_budget_skip_reason`, `consistency_check_skip_reason`.

Stato dello store (`stato`):
- `assente`: la cartella non esiste (in un clone pulito `analytics/events/` e' gitignorato);
- `vuoto`: la cartella esiste ma non ha eventi leggibili;
- `presente`.
"""
from __future__ import annotations

import json
import os

import lint_comune as lc

CARTELLA = os.path.join('analytics', 'events')


def leggi_eventi(radice):
    """(eventi, stato, illeggibili). Ogni evento e' il dict della riga, piu' `_file` e `_riga`."""
    cartella = os.path.join(radice, CARTELLA)
    if not os.path.isdir(cartella):
        return [], 'assente', 0
    eventi, illeggibili = [], 0
    for nome in sorted(f for f in os.listdir(cartella) if f.endswith('.jsonl')):
        for n, riga in enumerate(lc.leggi(os.path.join(cartella, nome)).splitlines(), 1):
            if not riga.strip():
                continue
            try:
                ev = json.loads(riga)
            except ValueError:
                illeggibili += 1
                continue
            if not isinstance(ev, dict):
                illeggibili += 1
                continue
            ev['_file'], ev['_riga'] = nome, n
            eventi.append(ev)
    return eventi, ('presente' if eventi else 'vuoto'), illeggibili


def profondita(ev):
    """`chain_depth` come intero, None se assente o non numerico."""
    v = ev.get('chain_depth')
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None
