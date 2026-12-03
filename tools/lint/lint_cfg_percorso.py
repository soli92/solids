"""Lettura di un valore annidato di factory.config.yaml per percorso (`temporal.state_machine.enabled`).

Parser a righe per indentazione, senza PyYAML: stesso esito su ogni macchina. Vale la prima
occorrenza del percorso. Serve ai check opt-in, che hanno un gate nella config.
"""
from __future__ import annotations

import os
import re

import lint_comune as lc

_RIGA = re.compile(r'^(\s*)([A-Za-z_][\w.-]*):\s*(.*)$')


def _scalare(grezzo):
    v = grezzo.strip()
    if v[:1] in '"\'':
        chiusa = v.find(v[0], 1)
        return v[1:chiusa] if chiusa > 0 else v[1:]
    return v.split(' #', 1)[0].strip()


def valore(radice, percorso, default=None):
    """Valore scalare (str) al percorso puntato; `default` se config o chiave mancano."""
    cfg = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(cfg):
        return default
    voluto = percorso.split('.')
    pila = []  # (indentazione, chiave)
    for raw in lc.leggi(cfg).splitlines():
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        m = _RIGA.match(raw)
        if not m:
            continue
        ind = len(m.group(1))
        while pila and ind <= pila[-1][0]:
            pila.pop()
        pila.append((ind, m.group(2)))
        if [k for _, k in pila] == voluto:
            v = _scalare(m.group(3))
            return v if v != '' else default
    return default


def vero(radice, percorso):
    return str(valore(radice, percorso, 'false')).lower() == 'true'
