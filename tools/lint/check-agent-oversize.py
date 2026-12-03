#!/usr/bin/env python3
"""Check 4ap — unita' di contesto agentica sopra soglia (WARNING-only, opt-in).

Esecuzione a script della specifica in `.claude/skills/lint-checks-agent-fleet.md` §4ap (migrazione
dei check LLM a script). Conta le righe di corpo (dopo il frontmatter) di ogni `.md` in
`.claude/agents/` e `.claude/skills/` con le funzioni di `tools/refactor/analizza_target.py`
(`read_lines`, `metriche`), importate e non riscritte: lo script e lo strumento di refactor
misurano allo stesso modo.

| Codice | Severita' | Regola |
|---|---|---|
| unita-sopra-soglia-critica | WARNING | corpo > `refactor_agent_skills.thresholds.error` (default 500) |
| unita-sopra-soglia-raccomandazione | WARNING | corpo > `thresholds.warning` (default 300) e <= error |
| analizza-target-assente | INFO | `tools/refactor/analizza_target.py` assente: check saltato (fail-open, R.FH3) |

Trigger: `refactor_agent_skills.enabled: true`. Spento o blocco assente il check e' un no-op
dichiarato (0 finding); `--forza` lo esegue comunque, per misurare lo stato della flotta senza
accendere la capability (non lo registra nel runner).

Escluse come nella specifica: ogni path con una cartella `evals/` e `references/refactor/`.

Soglie, quale vale (la tavola ne aveva segnalate due incoerenti): il lint usa 500 (critica) e 300
(raccomandazione), cioe' `thresholds.error` e `thresholds.warning` della config, che sono anche le costanti
di `analizza_target.py`. Il «<= 250» del gate G7 di `verifica_flotta.py` e' `thresholds.body_target`: l'obiettivo
dopo un refactor, non una soglia di segnalazione. Il lint dice quando conviene rifattorizzare, G7 verifica
l'esito: due ruoli, nessuna contraddizione. Il testo della specifica e' allineato a questa lettura.

Non garantisce: che il corpo lungo sia un difetto (una skill di riferimento puo' essere lunga a ragione);
nessuna stima di costi o risparmi; non applica alcun refactor (`/refactor` resta una scelta del maintainer).

Uso:
    python3 tools/lint/check-agent-oversize.py [--root <factory>] [--forza] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai: solo WARNING/INFO).
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4ap'
ANALIZZA = os.path.join('tools', 'refactor', 'analizza_target.py')
CARTELLE = (os.path.join('.claude', 'agents'), os.path.join('.claude', 'skills'))
SOGLIE_DEFAULT = {'error': 500, 'warning': 300}


def _blocco(radice):
    """(abilitato, soglie) dal blocco `refactor_agent_skills:` di factory.config.yaml; None se il blocco manca."""
    path = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path):
        return None
    m = re.search(r'^refactor_agent_skills:[^\n]*\n((?:[ \t]+[^\n]*\n?|[ \t]*\n)*)', lc.leggi(path), re.M)
    if not m:
        return None
    abilitato, soglie, sotto = False, dict(SOGLIE_DEFAULT), None
    for riga in m.group(1).splitlines():
        if not riga.strip() or riga.lstrip().startswith('#'):
            continue
        ind = len(riga) - len(riga.lstrip())
        k = re.match(r'^\s*([A-Za-z_]\w*):\s*([^\s#]*)', riga)
        if not k:
            continue
        if ind == 2:
            sotto = k.group(1)
            if sotto == 'enabled':
                abilitato = k.group(2).lower() == 'true'
        elif ind > 2 and sotto == 'thresholds' and k.group(1) in soglie and re.fullmatch(r'\d+', k.group(2)):
            soglie[k.group(1)] = int(k.group(2))
    return abilitato, soglie


def _analizza(radice):
    path = os.path.join(radice, ANALIZZA)
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location('analizza_target_4ap', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _escluso(rel):
    parti = rel.replace(os.sep, '/').split('/')
    return 'evals' in parti or 'references/refactor' in '/'.join(parti)


def unita(radice):
    out = []
    for cartella in CARTELLE:
        base = os.path.join(radice, cartella)
        for dirpath, dirnomi, files in os.walk(base):
            dirnomi.sort()
            for f in sorted(files):
                rel = os.path.relpath(os.path.join(dirpath, f), radice)
                if f.endswith('.md') and not _escluso(rel):
                    out.append(rel)
    return out


def verifica(radice, forza=False):
    blocco = _blocco(radice)
    stats = {'attivo': False, 'unita': 0, 'critiche': 0, 'raccomandate': 0}
    if blocco is None or not (blocco[0] or forza):
        return [], stats
    soglie = blocco[1]
    mod = _analizza(radice)
    if mod is None:
        return [lc.finding('INFO', 'analizza-target-assente', CHECK,
                           '%s assente — check saltato (R.FH3 fail-open)' % ANALIZZA.replace(os.sep, '/'))], stats
    stats['attivo'] = True
    findings = []
    for rel in unita(radice):
        _, corpo, _ = mod.metriche(mod.read_lines(os.path.join(radice, rel)))
        stats['unita'] += 1
        if corpo > soglie['error']:
            stats['critiche'] += 1
            findings.append(lc.finding('WARNING', 'unita-sopra-soglia-critica', CHECK,
                                       '%s: corpo %d righe > %d (soglia critica)' % (rel, corpo, soglie['error']), path=rel))
        elif corpo > soglie['warning']:
            stats['raccomandate'] += 1
            findings.append(lc.finding('WARNING', 'unita-sopra-soglia-raccomandazione', CHECK,
                                       '%s: corpo %d righe > %d (soglia di raccomandazione)' % (rel, corpo, soglie['warning']), path=rel))
    return findings, stats


def main(argv=None):
    ap = lc.parser(__doc__)
    ap.add_argument('--forza', action='store_true', help='esegue anche con refactor_agent_skills.enabled spento (solo misura)')
    args = ap.parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root, args.forza)
    diag = []
    if not stats['attivo'] and not findings:
        diag.append('[%s] refactor_agent_skills non abilitato (o blocco assente): no-op' % CHECK)
    elif findings and stats['attivo']:
        diag.append('[%s] %d unita\' sopra soglia su %d (%d critiche). Azione: /refactor <file> (fleet-doctor); nessuna azione automatica.'
                    % (CHECK, len(findings), stats['unita'], stats['critiche']))
    elif stats['attivo']:
        diag.append('[%s] OK — %d unita\', nessuna sopra soglia' % (CHECK, stats['unita']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
