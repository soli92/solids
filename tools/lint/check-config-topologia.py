#!/usr/bin/env python3
"""Check 4c — coerenza topology / filesystem / routing (always-on se esiste factory.config.yaml).

Esecuzione a script della specifica in `.claude/skills/lint-checks-config.md` §4c (migrazione dei check LLM
a script, EP-101). Codici:

| Codice | Sev. | Condizione |
|---|---|---|
| `routing-missing-agent` | ERROR | `routing.X: agent` (X in be, fe, db, qa) senza `.claude/agents/X-dev.md` |
| `orphan-dev-agent` | ERROR | `.claude/agents/X-dev.md` presente con `routing.X` diverso da `agent` |
| `invalid-topology` | ERROR | `topology:` fuori dall'insieme ammesso |
| `dev-agents-without-code-path` | WARNING | topologia con dev ma nessun percorso di codice configurato |
| `tsk-consumer-no-agent` | WARNING | TSK `consumer: agent` il cui layer non ha `<layer>-dev.md` |

Non garantisce: che il contenuto degli agenti sia valido; che `code_path` esista sul disco (lo fa 4d);
il layer di un TSK senza `layer:` nel frontmatter (e' saltato). Un `<X>-dev.md` con X fuori da
`routing:` e' un orfano. Senza blocco `routing:` i due check di routing non girano.

Uso: python3 tools/lint/check-config-topologia.py [--root <factory>] [--json] [--strict]
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_config as cfg  # noqa: E402

CHECK = '4c'
TOPOLOGIE = {'knowledge-only', 'plan-only', 'full-stack-agents', 'hybrid-be-agents', 'hybrid-fe-agents', 'custom'}
LAYER_DEV = ('be', 'fe', 'db', 'qa')


def verifica(radice):
    path_cfg = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path_cfg):
        return [], {'config': False}
    testo = lc.leggi(path_cfg)
    findings = []
    agenti = os.path.join(radice, '.claude', 'agents')
    nomi = {f[:-3] for f in os.listdir(agenti) if f.endswith('.md')} if os.path.isdir(agenti) else set()
    dev = {n[:-4] for n in nomi if n.endswith('-dev')}
    routing_righe = cfg.blocco(testo, 'routing')
    routing = dict(cfg.chiavi_sotto(routing_righe))
    if routing_righe is not None:
        for x in LAYER_DEV:
            if routing.get(x) == 'agent' and x not in dev:
                findings.append(lc.finding('ERROR', 'routing-missing-agent', '4c',
                                           "routing.%s: agent ma .claude/agents/%s-dev.md non esiste." % (x, x),
                                           path='factory.config.yaml'))
        for x in sorted(dev):
            if routing.get(x) != 'agent':
                findings.append(lc.finding('ERROR', 'orphan-dev-agent', '4c',
                                           ".claude/agents/%s-dev.md presente ma routing.%s non e' 'agent'." % (x, x),
                                           path='.claude/agents/%s-dev.md' % x))
    topologia = cfg.scalare(testo, 'topology')
    if topologia is not None and topologia not in TOPOLOGIE:
        findings.append(lc.finding('ERROR', 'invalid-topology', '4c',
                                   "topology '%s' non ammessa (ammesse: %s)." % (topologia, ', '.join(sorted(TOPOLOGIE))),
                                   path='factory.config.yaml'))
    if topologia and dev and (topologia.startswith(('full-stack', 'hybrid-')) or topologia == 'custom'):
        code_path = cfg.scalare(testo, 'code_path') or ''
        multi = any(set(e.get('layers', [])) & dev for e in cfg.code_paths(testo))
        if not code_path and not multi:
            findings.append(lc.finding('WARNING', 'dev-agents-without-code-path', '4c',
                                       "topologia '%s' con dev-agent ma nessun code_path ne' code_paths per i loro layer." % topologia,
                                       path='factory.config.yaml'))
    arts = [a for a in lc.raccogli_kanban(radice) if a.tipo == 'TSK']
    for a in sorted(arts, key=lambda a: a.id):
        if lc.testo_di(a.fm.get('consumer')) == 'agent':
            layer = lc.testo_di(a.fm.get('layer'))
            if layer and layer not in dev:
                findings.append(lc.finding('WARNING', 'tsk-consumer-no-agent', '4c',
                                           "%s: consumer: agent ma .claude/agents/%s-dev.md non esiste (serve /dev esplicito)." % (a.id, layer),
                                           path=a.rel))
    return findings, {'config': True, 'tsk': len(arts), 'dev': len(dev)}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = [] if findings else ['[%s] OK — topologia, routing e agenti dev coerenti' % CHECK]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
