#!/usr/bin/env python3
"""Check 4ae — test in quarantena QA oltre la soglia di run.

Esecuzione a script della specifica in `.claude/skills/lint-checks-agent-qa.md` §4ae.

Gate (no-op dichiarato se spento): `qa_layer.flakiness_detection.enabled: true` in
factory.config.yaml. Soglia: `qa_layer.flakiness_detection.stale_threshold` (default 100).
Legge `analytics/qa/quarantine.json` (`{"quarantined": [...]}`, accettata anche una lista nuda).
File assente o senza voci = nessun finding, dichiarato.

| Codice | Severita' | Significato |
|---|---|---|
| QUARANTENA_SCADUTA | WARNING | voce `status: quarantined` con `quarantined_since_runs > stale_threshold` |
| QUARANTENA_ILLEGGIBILE | WARNING | `quarantine.json` presente ma non JSON valido: non si finge un verde |

Contano solo le voci `quarantined` (non `released` ne' `monitoring`); soglia con `>` stretto;
voce senza `quarantined_since_runs` saltata.

Differenze dalla specifica: QUARANTENA_ILLEGGIBILE non e' nella specifica (che tace sul JSON
corrotto); il messaggio e' una riga sola, con gli stessi campi del formato di output.

Non garantisce: che `quarantined_since_runs` sia aggiornato (lo scrive qa-dev a fine sessione);
che il test sia davvero flaky; che il registro sia completo.

Uso:
    python3 tools/lint/check-qa-quarantine.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai: solo WARNING).
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_cfg_percorso as cfg  # noqa: E402

CHECK = '4ae'
REGISTRO = os.path.join('analytics', 'qa', 'quarantine.json')
SOGLIA_DEFAULT = 100


def _numero(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def verifica(radice):
    stats = {'attivo': False, 'registro': False, 'voci': 0, 'motivo': ''}
    if not cfg.vero(radice, 'qa_layer.flakiness_detection.enabled'):
        stats['motivo'] = "qa_layer.flakiness_detection.enabled non e' true"
        return [], stats
    stats['attivo'] = True
    soglia = _numero(cfg.valore(radice, 'qa_layer.flakiness_detection.stale_threshold', SOGLIA_DEFAULT))
    if soglia is None:
        soglia = SOGLIA_DEFAULT
    path = os.path.join(radice, REGISTRO)
    if not os.path.isfile(path):
        stats['motivo'] = '%s assente' % REGISTRO.replace(os.sep, '/')
        return [], stats
    stats['registro'] = True
    rel = REGISTRO.replace(os.sep, '/')
    try:
        dati = json.loads(lc.leggi(path) or 'null')
    except ValueError as e:
        return [lc.finding('WARNING', 'QUARANTENA_ILLEGGIBILE', CHECK,
                           '%s non e\' JSON valido (%s): check non verificabile' % (rel, e), path=rel)], stats
    voci = dati.get('quarantined') if isinstance(dati, dict) else dati
    voci = [v for v in (voci or []) if isinstance(v, dict)]
    stats['voci'] = len(voci)
    findings = []
    for v in voci:
        if v.get('status') != 'quarantined':
            continue
        run = _numero(v.get('quarantined_since_runs'))
        if run is None or not run > soglia:
            continue
        run_t = int(run) if run == int(run) else run
        findings.append(lc.finding(
            'WARNING', 'QUARANTENA_SCADUTA', CHECK,
            "test '%s' in quarantena da %s run (score: %s). Quarantinato il: %s. Azione suggerita: risolvere "
            "il flakiness o eliminare il test. Soglia: stale_threshold=%s run." % (
                v.get('test_id'), run_t, v.get('last_score'), v.get('quarantined_at'),
                int(soglia) if soglia == int(soglia) else soglia),
            path=rel, test_id=v.get('test_id')))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] non applicabile: %s' % (CHECK, stats['motivo']))
    elif not stats['registro']:
        diag.append('[%s] nessun finding: %s (primo avvio o nessun test flaky)' % (CHECK, stats['motivo']))
    elif not findings:
        diag.append('[%s] OK — %d voci in quarantine.json, nessuna scaduta' % (CHECK, stats['voci']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
