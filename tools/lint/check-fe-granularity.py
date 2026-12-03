#!/usr/bin/env python3
"""Check 4n — granularita' dei TSK FE (State Matrix DoD).

Esecuzione a script della specifica in `.claude/skills/lint-checks-fe-quality.md` §4n (migrazione
dei check LLM a script, EP-101). Opt-in: `fe_correctness.granularity_lint: true`. A flag spento o
assente il check e' non applicabile e lo dice, non da' un verde.

Trigger (AND): TSK `layer: fe`, sezione `## DoD FE — stati obbligatori` presente, `estimate` in
ore > `fe_correctness.granularity.max_estimate_hours` (default 8) e checkbox `[x]` nella sezione
> `max_states` (default 3). Confronto stretto `>`.

| Codice | Sev | Significato |
|---|---|---|
| GRANULARITA_FE | WARNING | TSK FE grosso E con molti stati: considerare scomposizione |
| ESTIMATE_NON_IN_ORE | INFO | la sezione supera `max_states` ma l'estimate e' una taglia (S/M/L), non ore: la soglia in ore non e' valutabile |

Differenza dichiarata dalla specifica: la specifica parla di ore (`16h`); il corpus usa taglie
(XS/S/M/L). Una taglia non si converte in ore (sarebbe una soglia inventata): non e' valutabile e
si segnala come INFO solo se la sezione supera gia' `max_states`.

Non garantisce: che la scomposizione sia la risposta giusta (decide il TPM); i TSK senza la sezione
`## DoD FE` (legacy) non sono soggetti; non legge `states_checked` fuori dalla sezione.

Uso:
    python3 tools/lint/check-fe-granularity.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (il check non ne emette).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_fe  # noqa: E402

CHECK = '4n'


def verifica(radice):
    cfg = lint_fe.blocco_config(radice, 'fe_correctness')
    stats = {'attivo': lint_fe.acceso(cfg, 'granularity_lint'), 'tsk_fe': 0, 'con_sezione': 0,
             'estimate_non_in_ore': 0}
    if not stats['attivo']:
        return [], stats
    max_ore = lint_fe.num(lint_fe.valore(cfg, 'granularity', 'max_estimate_hours'), 8)
    max_stati = lint_fe.num(lint_fe.valore(cfg, 'granularity', 'max_states'), 3)
    findings = []
    for art in lint_fe.tsk_fe(radice):
        stats['tsk_fe'] += 1
        righe = lint_fe.sezione(art.testo, lint_fe.DOD_FE)
        if righe is None:
            continue
        stats['con_sezione'] += 1
        stati = lint_fe.stati_controllati(righe)
        if stati <= max_stati:
            continue
        grezzo = lc.testo_di(art.fm.get('estimate'))
        h = lint_fe.ore(grezzo)
        if h is None:
            stats['estimate_non_in_ore'] += 1
            findings.append(lc.finding('INFO', 'ESTIMATE_NON_IN_ORE', CHECK,
                                       'TSK %s: copre %d stati FE (> %g) ma `estimate: %s` non e\' in ore: soglia non valutabile' % (
                                           art.id, stati, max_stati, grezzo), path=art.rel))
            continue
        if h > max_ore:
            findings.append(lc.finding('WARNING', 'GRANULARITA_FE', CHECK,
                                       'TSK %s ha `estimate: %gh` (> %g) e copre %d stati FE (> %g): considerare scomposizione. '
                                       'Vedi US-022 / fe-agent-correctness-strategy §Leva 5' % (
                                           art.id, h, max_ore, stati, max_stati), path=art.rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] fe_correctness.granularity_lint non e\' true: check non applicabile' % CHECK)
    else:
        diag.append('[%s] %d TSK FE, %d con la sezione `## DoD FE`, %d con estimate non in ore' % (
            CHECK, stats['tsk_fe'], stats['con_sezione'], stats['estimate_non_in_ore']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
