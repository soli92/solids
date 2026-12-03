#!/usr/bin/env python3
"""Check 4ad — TSK QA in `failed` senza `failure_classification`.

Esecuzione a script della specifica in `.claude/skills/lint-checks-agent-qa.md` §4ad.

Gate (no-op dichiarato se manca uno dei due): `qa_layer.failure_taxonomy.enabled: true` e
`routing.qa: agent` in factory.config.yaml.

Trigger (AND): `layer: qa`, `status: failed`, `failure_classification` assente/vuoto/null e
(`run_count > 5` oppure data di creazione piu' vecchia di 7 giorni). Senza `run_count` ne'
una data (`created_at`, in mancanza `updated`) la riga e' saltata: nessun falso positivo su dati
incompleti.

| Codice | Severita' | Significato |
|---|---|---|
| QA_SENZA_CLASSIFICAZIONE | WARNING | TSK qa `failed` datato senza `failure_classification` |

Differenze dalla specifica: i giorni in `failed` sono contati da `updated` (la specifica non ha
un campo di entrata in `failed`); il messaggio e' quello del formato di output, non il template
lungo.

Non garantisce: che il valore di `failure_classification` sia uno dell'enum (non lo valida); che
la classificazione sia corretta; la data reale di ingresso in `failed` (il frontmatter non la
registra).

Uso:
    python3 tools/lint/check-qa-failure-classification.py [--root <factory>] [--oggi YYYY-MM-DD] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai: solo WARNING).
"""
from __future__ import annotations

import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_cfg_percorso as cfg  # noqa: E402

CHECK = '4ad'
SOGLIA_RUN = 5
SOGLIA_GIORNI = 7


def _data(valore):
    try:
        return dt.date.fromisoformat(lc.testo_di(valore).strip()[:10])
    except ValueError:
        return None


def _intero(valore):
    try:
        return int(lc.testo_di(valore).strip())
    except ValueError:
        return None


def verifica(radice, oggi):
    stats = {'attivo': False, 'tsk_qa_failed': 0, 'motivo': ''}
    if not cfg.vero(radice, 'qa_layer.failure_taxonomy.enabled'):
        stats['motivo'] = "qa_layer.failure_taxonomy.enabled non e' true"
        return [], stats
    if cfg.valore(radice, 'routing.qa', '') != 'agent':
        stats['motivo'] = "routing.qa non e' agent"
        return [], stats
    stats['attivo'] = True
    findings = []
    for a in lc.raccogli_kanban(radice):
        if a.tipo != 'TSK' or not a.fm:
            continue
        if lc.testo_di(a.fm.get('layer')).strip() != 'qa' or lc.testo_di(a.fm.get('status')).strip() != 'failed':
            continue
        stats['tsk_qa_failed'] += 1
        if lc.testo_di(a.fm.get('failure_classification')).strip().lower() not in ('', 'null', '~'):
            continue
        run = _intero(a.fm.get('run_count'))
        creato = _data(a.fm.get('created_at')) or _data(a.fm.get('updated'))
        if run is None and creato is None:
            continue
        vecchio = creato is not None and (oggi - creato).days > SOGLIA_GIORNI
        if not ((run is not None and run > SOGLIA_RUN) or vecchio):
            continue
        aggiornato = _data(a.fm.get('updated')) or creato
        giorni = (oggi - aggiornato).days if aggiornato else 0
        findings.append(lc.finding(
            'WARNING', 'QA_SENZA_CLASSIFICAZIONE', CHECK,
            '%s (qa, failed): nessuna failure_classification da %d giorni. Aggiungere APPLICATION_BUG | '
            'SSR_BUG | TEST_BUG | INFRASTRUCTURE | FLAKY per attivare il routing' % (a.id, giorni),
            path=a.rel, tsk_id=a.id, giorni=giorni))
    return findings, stats


def main(argv=None):
    ap = lc.parser(__doc__)
    ap.add_argument('--oggi', help='data di riferimento (YYYY-MM-DD, default: oggi)')
    args = ap.parse_args(argv)
    args.root = os.path.abspath(args.root)
    oggi = _data(args.oggi) if args.oggi else dt.date.today()
    findings, stats = verifica(args.root, oggi)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] non applicabile: %s' % (CHECK, stats['motivo']))
    elif not findings:
        diag.append('[%s] OK — %d TSK qa in failed, nessuno senza classificazione' % (CHECK, stats['tsk_qa_failed']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
