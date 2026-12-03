#!/usr/bin/env python3
"""Check 4ak e 4ah — coerenza di due blocchi opt-in di factory.config.yaml (WARNING/INFO).

Esecuzione a script delle specifiche in `.claude/skills/lint-checks-config.md` §4ak (content_share)
e §4ah (branch_awareness), migrazione dei check LLM a script. Un solo script perche' entrambi
leggono solo factory.config.yaml (e, per 4ah, `.factory-branches.yaml`) e sono inattivi a blocco
assente o spento: il costo del check e' una lettura.

| Codice | Check | Severita' | Regola |
|---|---|---|---|
| content-share-config-incomplete | 4ak | WARNING | `content_share.enabled: true` con uno di pat_env, secret_env, source_repo_slug, source_repo assente o vuoto (un solo finding per config) |
| invalid-dispatch-gate | 4ah | WARNING | `dispatch_gate` fuori da off, warn, block |
| invalid-auto-align | 4ah | WARNING | `auto_align` fuori da off, propose |
| invalid-branch-awareness-bool | 4ah | WARNING | `enabled`, `preflight`, `drift_check` non true/false |
| branch-awareness-subflag-without-enabled | 4ah | WARNING | `preflight: true`, `dispatch_gate` != off o `drift_check: true` con `enabled` false |
| branch-awareness-degenerate-mode | 4ah | INFO | `enabled: true` con `vcs.mode` monorepo, external o none |
| factory-branches-unknown-target | 4ah | WARNING | un target di `.factory-branches.yaml` non e' un `name` di `code_paths` |

Scelte dichiarate dove la specifica e' muta: `enabled` assente vale `false` (e' il default
documentato), quindi un sotto-flag attivo senza `enabled` e' segnalato come con `enabled: false`;
il `vcs.mode` di un blocco e' quello del `vcs:` che lo contiene (top-level o dentro una voce di
`code_paths`); senza `code_paths` il solo nome valido e' `default` (promozione del `code_path:` legacy);
un valore booleano non riconosciuto e' un finding, non un valore ignorato.

Non garantisce: che i nomi in pat_env e secret_env esistano nell'ambiente, che il repo
sorgente esista, che il PAT abbia i permessi giusti (/share fallisce in Fase 0, non qui); nessun
comando git, quindi nessun controllo sul branch effettivo.

Uso:
    python3 tools/lint/check-config-coherence.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CONFIG = 'factory.config.yaml'
MANIFEST = '.factory-branches.yaml'
CAMPI_4AK = ('pat_env', 'secret_env', 'source_repo_slug', 'source_repo')
DISPATCH_GATE = ('off', 'warn', 'block')
AUTO_ALIGN = ('off', 'propose')
MODE_DEGENERI = ('monorepo', 'external', 'none')

_CHIAVE = re.compile(r'^(\s*)(- +)?([A-Za-z_][\w-]*):(.*)$')


class Nodo:
    __slots__ = ('chiave', 'valore', 'indent', 'figli', 'padre')

    def __init__(self, chiave, valore, indent, padre):
        self.chiave, self.valore, self.indent, self.padre, self.figli = chiave, valore, indent, padre, []

    def figlio(self, chiave):
        for n in self.figli:
            if n.chiave == chiave:
                return n
        return None


def _scalare(grezzo):
    v = grezzo.split(' #')[0].strip()
    if v.startswith('#'):
        v = ''
    return v.strip('"\'')


def albero(testo):
    """Albero chiave -> figli per indentazione. Le voci di lista diventano un nodo `-`; i blocchi
    `|` e `>` sono saltati. Non e' un parser YAML: legge cio' che serve a questi due check."""
    radice = Nodo(None, '', -1, None)
    pila = [radice]
    salta_oltre = None
    for riga in testo.splitlines():
        if not riga.strip() or riga.lstrip().startswith('#'):
            continue
        ind = len(riga) - len(riga.lstrip())
        if salta_oltre is not None:
            if ind > salta_oltre:
                continue
            salta_oltre = None
        m = _CHIAVE.match(riga)
        if not m:
            continue
        ind = len(m.group(1))
        if m.group(2):
            while pila[-1].indent >= ind:
                pila.pop()
            voce = Nodo('-', '', ind, pila[-1])
            pila[-1].figli.append(voce)
            pila.append(voce)
            ind += len(m.group(2))
        while pila[-1].indent >= ind:
            pila.pop()
        nodo = Nodo(m.group(3), _scalare(m.group(4)), ind, pila[-1])
        pila[-1].figli.append(nodo)
        pila.append(nodo)
        if nodo.valore[:1] in ('|', '>'):
            salta_oltre = ind
    return radice


def _discendenti(nodo):
    for f in nodo.figli:
        yield f
        yield from _discendenti(f)


def check_content_share(radice_albero):
    blocco = radice_albero.figlio('content_share')
    if blocco is None:
        return []
    abilitato = blocco.figlio('enabled')
    if abilitato is None or abilitato.valore.lower() != 'true':
        return []
    mancanti = [c for c in CAMPI_4AK if not (blocco.figlio(c) and blocco.figlio(c).valore)]
    if not mancanti:
        return []
    return [lc.finding('WARNING', 'content-share-config-incomplete', '4ak',
                       'content_share abilitato ma uno o piu\' campi obbligatori sono vuoti (%s). /share fallira\' in Fase 0 '
                       '(Pre-flight). Compilare i campi mancanti in factory.config.yaml o disabilitare content_share.enabled: false. '
                       'Vedi wiki/runbooks/content-share-setup.md.' % ', '.join(mancanti), path=CONFIG)]


def _bool(blocco, nome):
    n = blocco.figlio(nome)
    if n is None:
        return None, False
    v = n.valore.lower()
    return (v == 'true'), v not in ('true', 'false')


def check_branch_awareness(radice_albero):
    out, blocchi = [], [n for n in _discendenti(radice_albero) if n.chiave == 'branch_awareness']
    for b in blocchi:
        gate = b.figlio('dispatch_gate').valore if b.figlio('dispatch_gate') else None
        align = b.figlio('auto_align').valore if b.figlio('auto_align') else None
        if gate is not None and gate not in DISPATCH_GATE:
            out.append(lc.finding('WARNING', 'invalid-dispatch-gate', '4ah',
                                  'invalid dispatch_gate %r (ammessi: %s)' % (gate, ', '.join(DISPATCH_GATE)), path=CONFIG))
        if align is not None and align not in AUTO_ALIGN:
            out.append(lc.finding('WARNING', 'invalid-auto-align', '4ah',
                                  'invalid auto_align %r (ammessi: %s)' % (align, ', '.join(AUTO_ALIGN)), path=CONFIG))
        valori = {}
        for nome in ('enabled', 'preflight', 'drift_check'):
            valori[nome], errato = _bool(b, nome)
            if errato:
                out.append(lc.finding('WARNING', 'invalid-branch-awareness-bool', '4ah',
                                      '%s = %r, atteso true|false' % (nome, b.figlio(nome).valore), path=CONFIG))
        attivo = bool(valori['enabled'])
        sotto = valori['preflight'] or valori['drift_check'] or (gate not in (None, 'off') and gate in DISPATCH_GATE)
        if sotto and not attivo:
            out.append(lc.finding('WARNING', 'branch-awareness-subflag-without-enabled', '4ah',
                                  'branch_awareness: sotto-flag attivo con enabled: false (il layer e\' no-op finche\' enabled resta false, R.B10)',
                                  path=CONFIG))
        modo = b.padre.figlio('mode') if b.padre is not None else None
        if attivo and modo is not None and modo.valore in MODE_DEGENERI:
            out.append(lc.finding('INFO', 'branch-awareness-degenerate-mode', '4ah',
                                  'branch_awareness degenere su mode %s (single-HEAD): nessun effetto pratico' % modo.valore,
                                  path=CONFIG))
    return out, bool(blocchi)


def nomi_code_paths(radice_albero):
    cp = radice_albero.figlio('code_paths')
    nomi = {n.figlio('name').valore for n in (cp.figli if cp else []) if n.chiave == '-' and n.figlio('name')}
    if not nomi and radice_albero.figlio('code_path') is not None:
        nomi = {'default'}
    return nomi


def targets_manifest(testo):
    """Chiavi sotto `targets:` di `.factory-branches.yaml`."""
    t = albero(testo).figlio('targets')
    return [n.chiave for n in t.figli] if t else []


def check_manifest(radice, radice_albero):
    path = os.path.join(radice, MANIFEST)
    if not os.path.isfile(path):
        return []
    nomi = nomi_code_paths(radice_albero)
    return [lc.finding('WARNING', 'factory-branches-unknown-target', '4ah',
                       '.factory-branches.yaml: target %s non in code_paths' % t, path=MANIFEST)
            for t in targets_manifest(lc.leggi(path)) if t not in nomi]


def verifica(radice):
    path = os.path.join(radice, CONFIG)
    stats = {'attivo': os.path.isfile(path), '4ak': False, '4ah': False}
    if not stats['attivo']:
        return [], stats
    a = albero(lc.leggi(path))
    cs = a.figlio('content_share')
    stats['4ak'] = bool(cs and cs.figlio('enabled') and cs.figlio('enabled').valore.lower() == 'true')
    ba, presente = check_branch_awareness(a)
    stats['4ah'] = presente
    manifest = check_manifest(radice, a) if presente else []
    return check_content_share(a) + ba + manifest, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[4ak/4ah] nessun %s, check non applicabile' % CONFIG)
    elif not findings:
        diag.append('[4ak/4ah] OK — 4ak %s, 4ah %s' % ('attivo' if stats['4ak'] else 'inattivo (content_share spento o assente)',
                                                    'attivo' if stats['4ah'] else 'inattivo (nessun blocco branch_awareness)'))
    return lc.emetti(args, '4ak,4ah', findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
