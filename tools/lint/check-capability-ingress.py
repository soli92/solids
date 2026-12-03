#!/usr/bin/env python3
"""Check 4at — disciplina d'ingresso di una capability (ERROR).

Aggancio al runner dell'esecutore gia' esistente: `tests/test_fleet_contract.py` (asse 4). Le
funzioni (`ingress_violations`, `allowlist_eccedenze`, `grandfathering_allowlist`,
`capability_keys`, `ceremony_of`) NON sono riscritte ne' spostate: il wrapper carica il modulo del
contract test e le chiama, cosi' lo script e il test non possono divergere e il contract test
non si indebolisce di una riga (decisione di design: wrapper, non estrazione).

| Codice | Severita' | Regola |
|---|---|---|
| capability-con-cerimonia | ERROR | capability fuori allowlist con >= 1 classe di cerimonia (PATTERN, §7, lint, runbook, concept) |
| allowlist-assente | ERROR | nessuna voce fra i marker ALLOWLIST-GRANDFATHERING |
| allowlist-oltre-il-tetto | ERROR | piu' voci del tetto congelato nel contract test |
| allowlist-duplicate | ERROR | voci ripetute |
| allowlist-fantasma | ERROR | voci che non sono una capability di factory.config.yaml |
| contract-non-caricabile | WARNING | pytest o il contract test assenti: check NON VERIFICABILE, non verde |

Non garantisce: la condizione di falsificazione di §23.8 (passo 5 della specifica, metrica
dell'osservatore) e le altre asserzioni dell'asse 4 del contract test (le deroghe del tetto, i
testi del file del check), che restano al solo pytest. Il modulo del contract test legge
la propria radice (la factory che lo contiene): `--root` sceglie quale contract test caricare.
Senza `tests/test_fleet_contract.py` (derivate) il check e' un no-op dichiarato.

Uso:
    python3 tools/lint/check-capability-ingress.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4at'
CONTRACT = os.path.join('tests', 'test_fleet_contract.py')
SKILL = '.claude/skills/lint-checks-agent-fleet.md'


def carica(radice):
    """(modulo, errore): il contract test come modulo, senza eseguirne i test."""
    path = os.path.join(radice, CONTRACT)
    if not os.path.isfile(path):
        return None, None
    try:
        spec = importlib.util.spec_from_file_location('test_fleet_contract_4at', path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod, None
    except Exception as e:  # pytest assente, osservatore rotto, ...: non si finge un verde
        return None, '%s: %s' % (type(e).__name__, e)


def verifica(radice):
    mod, errore = carica(radice)
    stats = {'attivo': mod is not None or errore is not None, 'capability': 0, 'allowlist': 0}
    if errore:
        return [lc.finding('WARNING', 'contract-non-caricabile', CHECK,
                           'contract test non caricabile, check NON VERIFICABILE (%s)' % errore, path=CONTRACT)], stats
    if mod is None:
        return [], stats
    findings = []
    voci = mod.grandfathering_allowlist()
    stats['allowlist'] = len(voci)
    stats['capability'] = len(mod.capability_keys())
    if not voci:
        findings.append(lc.finding('ERROR', 'allowlist-assente', CHECK,
                                   "nessuna voce fra i marker ALLOWLIST-GRANDFATHERING: il bucket di ingresso e' l'intera factory",
                                   path=SKILL))
    ecc = mod.allowlist_eccedenze()
    if 'oltre_il_tetto' in ecc:
        n, tetto = ecc['oltre_il_tetto']
        findings.append(lc.finding('ERROR', 'allowlist-oltre-il-tetto', CHECK,
                                   "allowlist di %d voci, tetto congelato %d (puo' solo scendere)" % (n, tetto), path=SKILL))
    for chiave, codice in (('duplicate', 'allowlist-duplicate'), ('fantasma', 'allowlist-fantasma')):
        if chiave in ecc:
            findings.append(lc.finding('ERROR', codice, CHECK, 'allowlist: %s' % ', '.join(ecc[chiave]), path=SKILL))
    for key, classi in sorted(mod.ingress_violations().items()):
        prove = '; '.join('%s: %s' % (c, ', '.join(p[:3])) for c, p in sorted(classi.items()))
        findings.append(lc.finding('ERROR', 'capability-con-cerimonia', CHECK,
                                   "%s e' fuori allowlist e porta cerimonia (%s)" % (key, prove), path='factory.config.yaml'))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] nessun %s, check non applicabile' % (CHECK, CONTRACT))
    elif not findings:
        diag.append('[%s] OK — %d capability, allowlist di %d voci, nessuna cerimonia fuori allowlist'
                    % (CHECK, stats['capability'], stats['allowlist']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
