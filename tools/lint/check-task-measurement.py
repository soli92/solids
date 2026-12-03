#!/usr/bin/env python3
"""Check 4q — TSK done senza event log o effort (Task Analytics Measurement).

Esecuzione a script della specifica in `.claude/skills/lint-checks-oracle-analytics.md` §4q
(migrazione dei check LLM a script). Legge tutti i TSK del kanban (archivio incluso) e il flag
`analytics.measurement.required_on_done` di factory.config.yaml.

| Codice | Severita' | Regola |
|---|---|---|
| done-without-measurement | WARNING | TSK `status: done` senza `cost_event_log` (e, se umano, senza `effort_hours`) |

Gate: `required_on_done` assente o diverso da `true` -> nessun finding (no-op totale).
Esenzione: `analytics_skip: true` con `reason:` valorizzato; senza `reason` il finding resta.

Condizione agente/umano, resa esplicita (la specifica la lascia a una parentesi):
- `actor_type: human`: il TSK e' coperto da `cost_event_log` OPPURE da `effort_hours`;
  scatta solo se mancano entrambi.
- qualunque altro `actor_type` (agent, assente): conta solo `cost_event_log`; `effort_hours`
  non lo copre, perche' la specifica lo richiede solo per l'umano.
«Assente o vuoto» vale per entrambi i campi (stringa vuota, lista vuota, `[]`, `null`, `~`).

Non garantisce: che `cost_event_log` punti a un file esistente o con eventi veri, ne' che
`effort_hours` sia plausibile; la presenza del campo e' l'unica cosa misurata. Non legge il
event store (`analytics/events`). Mai ERROR (R.P3 opt-in totale).

Uso:
    python3 tools/lint/check-task-measurement.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4q'
_VUOTI = {'', '[]', 'null', '~', 'none'}
PERCORSO = ('analytics', 'measurement', 'required_on_done')


def _flag_attivo(radice):
    """True se analytics.measurement.required_on_done vale true. Scansione a indentazione:
    il blocco `analytics:` contiene mappe inline che il mini-YAML comune non accetta."""
    path = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path):
        return False
    pila = []  # (indentazione, chiave) degli antenati
    for riga in lc.leggi(path).splitlines():
        if not riga.strip() or riga.lstrip().startswith('#'):
            continue
        m = re.match(r'^(\s*)([A-Za-z_][\w-]*):\s*([^\s#]*)', riga)
        if not m:
            continue
        ind = len(m.group(1))
        while pila and pila[-1][0] >= ind:
            pila.pop()
        chiavi = tuple(k for _, k in pila) + (m.group(2),)
        if chiavi == PERCORSO:
            return m.group(3).strip('"\'').lower() == 'true'
        pila.append((ind, m.group(2)))
    return False


def _presente(valore):
    return lc.testo_di(valore).strip().strip('"\'').lower() not in _VUOTI


def _vero(valore):
    return lc.testo_di(valore).strip().strip('"\'').lower() == 'true'


def verifica(radice):
    if not _flag_attivo(radice):
        return [], {'attivo': False, 'tsk_done': 0, 'esenti': 0}
    findings, done, esenti = [], 0, 0
    for a in lc.raccogli_kanban(radice):
        fm = a.fm or {}
        if a.tipo != 'TSK' or lc.testo_di(fm.get('status')).strip() != 'done':
            continue
        done += 1
        if _vero(fm.get('analytics_skip')) and _presente(fm.get('reason')):
            esenti += 1
            continue
        coperto = _presente(fm.get('cost_event_log'))
        if not coperto and lc.testo_di(fm.get('actor_type')).strip().lower() == 'human':
            coperto = _presente(fm.get('effort_hours'))
        if not coperto:
            findings.append(lc.finding(
                'WARNING', 'done-without-measurement', CHECK,
                '%s: done senza event log/effort. Verificare che `record_task_event` (US-033) sia attivo '
                'o aggiungere `effort_hours` manuale.' % a.id, path=a.rel))
    return findings, {'attivo': True, 'tsk_done': done, 'esenti': esenti}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[%s] %s' % (CHECK, 'required_on_done non attivo: nessun controllo' if not stats['attivo'] else
                         '%d TSK done, %d esenti, %d senza misura' % (stats['tsk_done'], stats['esenti'], len(findings)))]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
