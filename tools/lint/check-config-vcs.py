#!/usr/bin/env python3
"""Check 4d — coerenza VCS (always-on se `factory.config.yaml` ha `vcs.mode`).

Esecuzione a script della specifica in `.claude/skills/lint-checks-config.md` §4d (migrazione dei check LLM
a script, EP-101). Legge il blocco top-level `vcs:` (il blocco legacy; i `vcs` dentro `code_paths` non si
controllano). Codici:

| Codice | Sev. | Condizione |
|---|---|---|
| `vcs-mode-mismatch` | ERROR | `none` con `code_path` non vuoto; `monorepo` con `code_path` assoluto o con `..` |
| `missing-submodule-path` | ERROR | `submodule` senza `vcs.submodule_path` |
| `missing-gitmodules` | ERROR | `submodule` senza `.gitmodules` al root |
| `submodule-not-declared` | ERROR | `<submodule_path>` assente da `.gitmodules` |
| `submodule-not-initialized` | WARNING | `<submodule_path>/.git` non esiste |
| `sibling-code-path-not-found` | WARNING | `sibling` con `code_path` valorizzato ma inesistente |
| `sibling-not-git-repo` | WARNING | `sibling` con `code_path` esistente ma senza `.git` |
| `invalid-branch-strategy` | ERROR | `branch_strategy` fuori da shared, per-tsk, per-sprint |
| `invalid-commit-coupling` | ERROR | `commit_coupling` fuori da pin, float |
| `missing-factory-lock` | WARNING | `commit_coupling: pin` senza `.factory-lock` |
| `develop-without-vcs-info` | WARNING | `vcs.mode` diverso da monorepo/none e almeno una delle ultime 10 voci `develop` di `wiki/log.md` senza `**VCS mode:**` |

Non garantisce: `branch_strategy` e `commit_coupling` assenti sono il default e non danno finding (la
specifica li verifica «se presenti»); `external` non ha controlli; le voci del log sono quelle del solo
`wiki/log.md` (non degli archivi). Differenza dalla specifica: le voci del log sono intestazioni
`## [data] develop | titolo`, non blocchi `chiave: valore`, quindi `parse_blocks` di `log_tail_check.py`
non si applica e le voci si leggono per intestazione. Il finding `develop-without-vcs-info` e' uno solo,
con l'elenco delle voci mancanti nei dettagli.

Uso: python3 tools/lint/check-config-vcs.py [--root <factory>] [--json] [--strict]
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_config as cfg  # noqa: E402

CHECK = '4d'
STRATEGIE = {'shared', 'per-tsk', 'per-sprint'}
COUPLING = {'pin', 'float'}
ULTIME = 10
_INTESTAZIONE = re.compile(r'^## \[[^\]]*\]\s*develop\b.*$', re.M)
_VCS_MODE = re.compile(r'\*\*VCS mode:?\*\*')


def _voci_develop(testo):
    """(intestazione, corpo) di ogni voce `develop`, in ordine di file."""
    parti = list(re.finditer(r'^## .*$', testo, re.M))
    out = []
    for i, m in enumerate(parti):
        if _INTESTAZIONE.match(m.group(0)):
            fine = parti[i + 1].start() if i + 1 < len(parti) else len(testo)
            out.append((m.group(0), testo[m.end():fine]))
    return out


def _gitmodules(testo):
    return {m.group(1).strip() for m in re.finditer(r'^\s*path\s*=\s*(.+)$', testo, re.M)}


def verifica(radice):
    path_cfg = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path_cfg):
        return [], {'vcs': False}
    testo = lc.leggi(path_cfg)
    vcs = cfg.blocco(testo, 'vcs')
    modo = cfg.sotto(vcs, 'mode')
    if not modo:
        return [], {'vcs': False}
    findings = []
    code_path = cfg.scalare(testo, 'code_path') or ''

    def f(sev, codice, msg, path='factory.config.yaml'):
        findings.append(lc.finding(sev, codice, '4d', msg, path=path))

    if modo == 'none' and code_path != '':
        f('ERROR', 'vcs-mode-mismatch', "vcs.mode: none richiede code_path vuoto (trovato '%s')." % code_path)
    elif modo == 'monorepo':
        assoluto = code_path.startswith(('/', '~', '\\')) or re.match(r'^[A-Za-z]:[\\/]', code_path)
        fuori = '..' in re.split(r'[\\/]', code_path)
        if assoluto or fuori:
            f('ERROR', 'vcs-mode-mismatch', "vcs.mode: monorepo richiede code_path relativo e dentro il repo (trovato '%s')." % code_path)
    elif modo == 'submodule':
        sp = (cfg.sotto(vcs, 'submodule_path') or '').strip('/')
        gm = os.path.join(radice, '.gitmodules')
        if not sp:
            f('ERROR', 'missing-submodule-path', 'vcs.mode: submodule senza vcs.submodule_path.')
        else:
            if not os.path.isfile(gm):
                f('ERROR', 'missing-gitmodules', 'vcs.mode: submodule ma .gitmodules non esiste al root.', path='.gitmodules')
            elif sp not in _gitmodules(lc.leggi(gm)):
                f('ERROR', 'submodule-not-declared', "'%s' non e' dichiarato in .gitmodules." % sp, path='.gitmodules')
            if not os.path.exists(os.path.join(radice, sp, '.git')):
                f('WARNING', 'submodule-not-initialized',
                  "submodule '%s' non inizializzato (git submodule update --init --recursive)." % sp, path=sp)
    elif modo == 'sibling' and code_path:
        dest = os.path.join(radice, code_path)
        if not os.path.exists(dest):
            f('WARNING', 'sibling-code-path-not-found', "code_path '%s' non esiste (puo' essere pre-clone)." % code_path)
        elif not os.path.exists(os.path.join(dest, '.git')):
            f('WARNING', 'sibling-not-git-repo', "code_path '%s' esiste ma non e' un repository git." % code_path)
    strategia = cfg.sotto(vcs, 'branch_strategy')
    if strategia is not None and strategia not in STRATEGIE:
        f('ERROR', 'invalid-branch-strategy', "branch_strategy '%s' non ammessa (shared, per-tsk, per-sprint)." % strategia)
    coupling = cfg.sotto(vcs, 'commit_coupling')
    if coupling is not None and coupling not in COUPLING:
        f('ERROR', 'invalid-commit-coupling', "commit_coupling '%s' non ammesso (pin, float)." % coupling)
    if coupling == 'pin' and not os.path.isfile(os.path.join(radice, '.factory-lock')):
        f('WARNING', 'missing-factory-lock', 'commit_coupling: pin ma .factory-lock non esiste (crealo o passa a float).',
          path='.factory-lock')
    voci = []
    log = os.path.join(radice, 'wiki', 'log.md')
    # **VCS mode:** nelle voci develop serve solo con piu' repo (submodule, sibling, external), dove dice in quale
    # repo si e' lavorato; con monorepo o none il valore e' unico e sta gia' in factory.config.yaml (decisione 2026-11-25)
    if os.path.isfile(log) and modo not in ('monorepo', 'none'):
        voci = _voci_develop(lc.leggi(log))[-ULTIME:]
        senza = [h for h, corpo in voci if not _VCS_MODE.search(corpo)]
        if senza:
            findings.append(lc.finding(
                'WARNING', 'develop-without-vcs-info', '4d',
                "%d delle ultime %d voci develop di wiki/log.md senza **VCS mode:** (retrocompat pre-v2.8 ammessa)." % (len(senza), len(voci)),
                path='wiki/log.md', dettagli=[h[:110] for h in senza]))
    return findings, {'vcs': True, 'modo': modo, 'voci_develop': len(voci)}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = [] if findings else ['[%s] OK — vcs.mode %s coerente' % (CHECK, stats.get('modo', 'n/d'))]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
