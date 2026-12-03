#!/usr/bin/env python3
"""Check 4o e 4p — TSK FE `done` senza scan a11y (4o) o senza review UX/UI (4p) verificate.

Esecuzione a script delle specifiche in `.claude/skills/lint-checks-fe-quality.md` §4o e §4p
(migrazione dei check LLM a script, EP-101). Opt-in separati: `a11y.required_on_fe_done` (4o) e
`ux_ui.required_on_fe_done` (4p), ciascuno con un `required_from` facoltativo (AAAA-MM-GG): i TSK chiusi
prima di quella data, o senza `closed_at`, sono esenti e contati a parte. Un gate spento o assente rende quel check non applicabile e lo
script lo dice: non da' un verde.

Trigger (AND): `layer: fe`, `status: done`, e lo stato del TSK (`a11y_status` / `ux_ui_status`)
non e' `pass` (4o: nemmeno `skip` motivato; 4p: solo `skip` motivato oltre a `pass`). Layer uguale
a `fe` esatto, non il segmento (`fe/a11y` non e' `fe`: la specifica dice `layer == 'fe'`).

| Codice | Sev | Check | Significato |
|---|---|---|---|
| A11Y_MANCANTE | WARNING | 4o | `a11y_status` assente, `pending`, `major`, `critical` o altro valore non ammesso |
| A11Y_SKIP_SENZA_MOTIVO | WARNING | 4o | `a11y_status: skip` senza `a11y_skip_reason` |
| UXUI_MANCANTE | WARNING | 4p | `ux_ui_status` assente, `pending`, `conditional`, `reject` o altro valore |
| UXUI_SKIP_SENZA_MOTIVO | WARNING | 4p | `ux_ui_status: skip` senza `ux_ui_skip_reason` |

Differenza dichiarata dalla specifica: 4o ammette `skip` solo con motivazione (come 4p); la riga
«NOT a11y_status IN [pass, skip]» della specifica e' letta insieme all'esenzione parziale, che
segnala lo `skip` senza motivo con il messaggio dedicato.

Non garantisce: che lo scan o la review siano stati eseguiti davvero (si legge solo il campo del
frontmatter, non il report); che la motivazione di uno `skip` sia sensata; i TSK con `layer`
composto (`be, qa`) non sono FE.

Uso:
    python3 tools/lint/check-fe-a11y-ux.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (il check non ne emette).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_fe  # noqa: E402

# (check, blocco config, campo stato, campo motivo, codice mancante, codice skip, tag, comando, ADR/US)
REGOLE = (
    ('4o', 'a11y', 'a11y_status', 'a11y_skip_reason', 'A11Y_MANCANTE', 'A11Y_SKIP_SENZA_MOTIVO',
     'scan a11y', '/a11y', 'ADR-016, US-027'),
    ('4p', 'ux_ui', 'ux_ui_status', 'ux_ui_skip_reason', 'UXUI_MANCANTE', 'UXUI_SKIP_SENZA_MOTIVO',
     'review UX/UI', '/ux-ui-review', 'ADR-020, US-032'),
)


def verifica(radice):
    attivi, dal = {}, {}
    for check, blocco, *_ in REGOLE:
        cfg = lint_fe.blocco_config(radice, blocco)
        attivi[check] = lint_fe.acceso(cfg, 'required_on_fe_done')
        # required_from (AAAA-MM-GG): la regola vale per i TSK chiusi da quella data; senza closed_at = prima
        dal[check] = str(lint_fe.valore(cfg, 'required_from') or '').strip().strip('"\'')
    stats = {'attivo': dict(attivi), 'tsk_fe': 0, 'fe_done': 0, 'esenti_prima_di_required_from': 0}
    findings = []
    if not any(attivi.values()):
        return findings, stats
    for art in lint_fe.tsk_fe(radice):
        stats['tsk_fe'] += 1
        if lint_fe.campo(art, 'status').lower() != 'done':
            continue
        stats['fe_done'] += 1
        for check, _, campo_stato, campo_motivo, cod_manca, cod_skip, cosa, comando, rif in REGOLE:
            if not attivi[check]:
                continue
            if dal[check] and (lint_fe.campo(art, 'closed_at') or '0000-00-00')[:10] < dal[check]:
                stats['esenti_prima_di_required_from'] += 1
                continue
            stato = lint_fe.campo(art, campo_stato).lower()
            if stato == 'pass':
                continue
            if stato == 'skip':
                if lint_fe.campo(art, campo_motivo):
                    continue
                findings.append(lc.finding('WARNING', cod_skip, check,
                                           '%s ha %s: skip ma manca %s. Aggiungere motivazione.' % (
                                               art.id, campo_stato, campo_motivo), path=art.rel))
                continue
            findings.append(lc.finding('WARNING', cod_manca, check,
                                       '%s FE done senza %s verificata (%s: %s). Eseguire `%s %s` o aggiungere '
                                       '`%s: skip` con `%s: <motivazione>`. Vedi %s.' % (
                                           art.id, cosa, campo_stato, stato or 'assente', comando, art.id,
                                           campo_stato, campo_motivo, rif), path=art.rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    for check, blocco, *_ in REGOLE:
        if not stats['attivo'][check]:
            diag.append('[%s] %s.required_on_fe_done non e\' true: check non applicabile' % (check, blocco))
    if any(stats['attivo'].values()):
        diag.append('[4o/4p] %d TSK FE, %d done; %d verifiche esenti perche\' chiuse prima di required_from' % (
            stats['tsk_fe'], stats['fe_done'], stats['esenti_prima_di_required_from']))
    return lc.emetti(args, '4o/4p', findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
