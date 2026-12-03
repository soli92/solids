"""Helper comuni dei check FE/UX di /lint (4n, 4o, 4p, 4ac, 4y, 4z).

Un punto solo per: lettura di un blocco top-level di factory.config.yaml (gate opt-in), raccolta dei
TSK `layer: fe`, sezione `## DoD FE — stati obbligatori`, estimate in ore e lettura di un
percorso del frontmatter. Nessun check vive qui: solo cio' che serve a piu' di uno.

Convenzione dei gate: un flag vale solo se e' esattamente `true`. Assente, `false` o qualunque
altro valore = spento (R.P3, opt-in totale); lo script chiamante lo dichiara come non applicabile
invece di dare un verde.

Non garantisce: i valori di config scritti in forma non supportata da `lint_comune._mini_yaml`
(mappe inline `{...}` come valore di una chiave) non si leggono e il flag risulta spento.
"""
from __future__ import annotations

import os
import re

import lint_comune as lc

DOD_FE = re.compile(r'^##\s+DoD FE\b.*stati obbligatori', re.I)
_TITOLO = re.compile(r'^#{1,2}\s')
_CHECKED = re.compile(r'^\s*-\s*\[x\]\s+', re.I)
_ORE = re.compile(r'^(\d+(?:\.\d+)?)\s*h?$', re.I)


def blocco_config(radice, nome):
    """Dict del blocco top-level `<nome>:` di factory.config.yaml ({} se manca)."""
    cfg = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(cfg):
        return {}
    m = re.search(r'^%s:[ \t]*(?:#[^\n]*)?\n((?:[ \t]+[^\n]*\n?|[ \t]*\n)*)' % re.escape(nome), lc.leggi(cfg), re.M)
    if not m:
        return {}
    righe = [r for r in m.group(1).splitlines() if not r.lstrip().startswith('- ')]
    try:
        return lc._mini_yaml(righe, 1)
    except ValueError:
        return {}


def valore(blocco, *percorso):
    """Valore annidato di un blocco; None se manca un livello."""
    cur = blocco
    for k in percorso:
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def acceso(blocco, *percorso):
    return valore(blocco, *percorso) is True


def tsk_fe(radice):
    """TSK del kanban (archivio incluso) con `layer: fe`."""
    return [a for a in lc.raccogli_kanban(radice)
            if a.tipo == 'TSK' and lc.testo_di((a.fm or {}).get('layer')).strip().lower() == 'fe']


def campo(art, chiave):
    return lc.testo_di((art.fm or {}).get(chiave)).strip()


def sezione(testo, intestazione):
    """Righe della sezione che inizia con `intestazione` (regex su una riga `## ...`) fino al
    titolo successivo di livello 1-2; None se la sezione manca. Il frontmatter e' escluso."""
    righe = testo.split('\n')
    if righe and righe[0].strip() == '---':
        for i in range(1, len(righe)):
            if righe[i].strip() == '---':
                righe = righe[i + 1:]
                break
    dentro, out = False, []
    for r in righe:
        if not dentro:
            if intestazione.match(r):
                dentro = True
            continue
        if _TITOLO.match(r):
            break
        out.append(r)
    return out if dentro else None


def stati_controllati(righe):
    """Numero di checkbox `- [x]` in una sezione."""
    return sum(1 for r in righe if _CHECKED.match(r))


def ore(estimate):
    """Estimate come ore (`16h`, `16`, `1.5h`); None per taglie (S/M/L) o valori non numerici."""
    m = _ORE.match(lc.testo_di(estimate).strip())
    return float(m.group(1)) if m else None


def num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(default)
