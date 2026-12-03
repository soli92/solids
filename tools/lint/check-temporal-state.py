#!/usr/bin/env python3
"""Check 4ab-bis — TSK XL in lavorazione o chiusi senza il file di state machine.

Esecuzione a script della specifica in `.claude/skills/lint-checks-compression.md` §4ab-bis.

Gate doppio (no-op dichiarato se manca uno): `temporal.enabled: true` e
`temporal.state_machine.required_on_xl: true` in factory.config.yaml.

Trigger: TSK con `estimate: xl` e `status` in_progress (anche `in-progress`) o done, senza il file
`<state_file_path>/<TSK-id>.json` (default `management/state`, chiave
`temporal.state_machine.state_file_path`). Esenzione: `temporal_state: false` con `notes:` non vuoto.

| Codice | Severita' | Significato |
|---|---|---|
| STATE_FILE_ASSENTE | WARNING | TSK XL in_progress/done senza state file |
| ESTIMATE_ASSENTE | INFO | TSK in_progress/done senza `estimate:` con policy `estimate-xl` e state machine attiva |

Differenze dalla specifica: `temporal_state: false` senza `notes:` NON esenta (la specifica dice
che l'opt-out e' «documentato» e lo richiede con notes, ma nel trigger cita il solo `false`: vale
la lettura piu' severa); si legge `estimate:` e non `size:`.

Non garantisce: che il file di state sia valido o aggiornato (ne verifica solo l'esistenza); che
l'estimate sia corretto.

Uso:
    python3 tools/lint/check-temporal-state.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai: solo WARNING/INFO).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_cfg_percorso as cfg  # noqa: E402

CHECK = '4ab-bis'
STATO_DEFAULT = 'management/state'
APERTI_O_CHIUSI = ('in_progress', 'in-progress', 'done')


def verifica(radice):
    stats = {'attivo': False, 'xl': 0, 'motivo': ''}
    if not cfg.vero(radice, 'temporal.enabled'):
        stats['motivo'] = "temporal.enabled non e' true"
        return [], stats
    if not cfg.vero(radice, 'temporal.state_machine.required_on_xl'):
        stats['motivo'] = "temporal.state_machine.required_on_xl non e' true"
        return [], stats
    stats['attivo'] = True
    cartella = cfg.valore(radice, 'temporal.state_machine.state_file_path', STATO_DEFAULT)
    auto = (cfg.vero(radice, 'temporal.state_machine.enabled')
            and cfg.valore(radice, 'temporal.state_machine.activation_policy', 'estimate-xl') == 'estimate-xl')
    findings = []
    for a in lc.raccogli_kanban(radice):
        if a.tipo != 'TSK' or not a.fm:
            continue
        if lc.testo_di(a.fm.get('status')).strip() not in APERTI_O_CHIUSI:
            continue
        stima = lc.testo_di(a.fm.get('estimate')).strip().lower()
        if not stima:
            if auto:
                findings.append(lc.finding(
                    'INFO', 'ESTIMATE_ASSENTE', CHECK,
                    '%s: TSK senza estimate; state machine non attivata automaticamente. '
                    'Considerare `temporal_state: true` se multi-step' % a.id, path=a.rel, tsk_id=a.id))
            continue
        if stima != 'xl':
            continue
        stats['xl'] += 1
        if os.path.isfile(os.path.join(radice, cartella, a.id + '.json')):
            continue
        if (lc.testo_di(a.fm.get('temporal_state')).strip().lower() == 'false'
                and lc.testo_di(a.fm.get('notes')).strip()):
            continue
        findings.append(lc.finding(
            'WARNING', 'STATE_FILE_ASSENTE', CHECK,
            '%s (estimate: xl) %s senza state file %s/%s.json. Attivare temporal.state_machine.enabled: true '
            'o aggiungere temporal_state: false con notes' % (
                a.id, lc.testo_di(a.fm.get('status')).strip(), cartella, a.id),
            path=a.rel, tsk_id=a.id))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] non applicabile: %s' % (CHECK, stats['motivo']))
    elif not findings:
        diag.append('[%s] OK — %d TSK xl in lavorazione o chiusi, tutti con state file o esenti' % (CHECK, stats['xl']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
