#!/usr/bin/env python3
"""Check 4m — coerenza `risk_classification` del frontmatter contro il Risk Registry.

Esecuzione a script della specifica in `.claude/skills/lint-checks-kanban.md` §4m (migrazione dei
check LLM a script). Per ogni EP/US/TSK del kanban (archivio incluso) con un blocco
`risk_classification:` nel frontmatter, confronta `tier` e `premortem_ref` con
`management/risk-registry.md`. WARNING-only (R.P3 opt-in totale): mai ERROR.

| Codice | Sotto-check | Regola |
|---|---|---|
| drift_tier | 4m.1 | `tier` tiger-* e il Registry ha una sezione per l'artefatto, ma nessuna sua riga ha quel tier |
| missing_registry_row | 4m.2 | `tier` tiger-*, Registry esistente, nessuna sezione per l'artefatto |
| broken_premortem_ref | 4m.3 | `premortem_ref` (`path` o `path#anchor`) non risolvibile: file assente o ancora assente |

No-op: artefatto senza blocco `risk_classification:` (o senza campi); Registry assente = 4m.1 e
4m.2 saltano, resta 4m.3.

Formato del Registry su cui lo script si fonda (verificato su management/risk-registry.md): una
sezione per run di `/premortem`, con intestazione `## Pre-Mortem: ...` (solo dopo la riga
`## Sezioni pre-mortem`), una riga `**Target**: ...` e una tabella a 9 colonne
`# | Risk | Category | Tier | Urgency | ...`.

Scelte dichiarate dove la specifica e' muta:
- «Sezione per quel target»: la sezione la cui intestazione o riga `**Target**` cita l'ID
  dell'artefatto (EP-042, US-017, TSK-103) come token. Una sezione che ha per target un file wiki
  non riguarda nessun artefatto del kanban.
- Tier del Registry -> tier del frontmatter: Tiger+LB = tiger-launch-blocking, Tiger+FF =
  tiger-fast-follow, Tiger+Track = tiger-track, Paper Tiger = paper-tiger, Elephant = elephant
  (e `elephant-track`, presente in uso). Il drift scatta se NESSUNA riga della sezione ha il tier
  del frontmatter (il Registry non lega una riga all'artefatto: `risk_id` e `#` non sono lo stesso id).
- Ancora di `premortem_ref`: risolta se il file contiene un'intestazione markdown il cui slug
  (stile GitHub) la eguaglia, oppure un'intestazione/riga che cita `#ancora` in un `**Anchor**`
  o un `<a id>`/`{#ancora}`. Il path si risolve dalla radice della factory.

Non garantisce: che il contenuto della riga o del report citato sia pertinente all'artefatto;
che il `tier` sia giusto (solo che coincide col Registry); i tier `high-impact`, `paper-tiger` ed
`elephant` per 4m.2 (la specifica lo prevede solo per tiger-*); i campi `reviewed_by`.

Uso:
    python3 tools/lint/check-risk-classification.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

CHECK = '4m'
REGISTRY = 'management/risk-registry.md'
_FM = re.compile(r'^---\n(.*?)\n---\n', re.S)


def blocco_rischio(testo):
    """Dict dei campi di `risk_classification:` dal frontmatter, o None se il blocco manca/e' vuoto."""
    m = _FM.match(testo)
    if not m:
        return None
    campi, dentro = {}, False
    for riga in m.group(1).splitlines():
        if not dentro:
            dentro = bool(re.match(r'^risk_classification:\s*(#.*)?$', riga))
            continue
        if riga.strip() and not riga.startswith((' ', '\t')):
            break
        k = re.match(r'^\s+([A-Za-z_][\w-]*):\s*(.*)$', riga)
        if k:
            v = re.split(r'\s+#', k.group(2), 1)[0].strip().strip('"\'')
            campi.setdefault(k.group(1), v)
    return campi or None


def _tier_registry(tier, urgenza):
    t, u = tier.strip().lower(), urgenza.strip().upper()
    if t == 'tiger':
        return {'LB': {'tiger-launch-blocking'}, 'FF': {'tiger-fast-follow'}, 'TRACK': {'tiger-track'}}.get(u, set())
    if t == 'paper tiger':
        return {'paper-tiger'}
    if t == 'elephant':
        return {'elephant', 'elephant-track'}
    return set()


def sezioni_registry(radice):
    """Lista di (intestazione, testo_target, set di tier del frontmatter equivalenti) o None se manca il file."""
    path = os.path.join(radice, REGISTRY)
    if not os.path.isfile(path):
        return None
    sezioni, corrente, dopo = [], None, False
    for riga in lc.leggi(path).splitlines():
        if re.match(r'^##\s+Sezioni pre-mortem\b', riga):
            dopo = True
            continue
        if re.match(r'^##\s', riga):
            corrente = None
            if dopo and re.match(r'^##\s+Pre-?Mortem\b', riga, re.I):
                corrente = {'titolo': riga, 'target': '', 'tier': set()}
                sezioni.append(corrente)
            continue
        if corrente is None:
            continue
        if re.match(r'^\*\*Target\*\*', riga) or (not corrente['target'] and '**Target**' in riga):
            corrente['target'] = riga
        celle = lc.celle(riga) if riga.lstrip().startswith('|') else []
        if len(celle) >= 9 and celle[0].strip('* ').isdigit():
            corrente['tier'] |= _tier_registry(celle[3], celle[4])
    return sezioni


def _cita(testo, ident):
    return bool(re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(ident), testo))


def _slug(titolo):
    s = re.sub(r'[`*_~]', '', titolo.strip().lower())
    s = re.sub(r'[^\w\- ]', '', s, flags=re.U)
    return s.replace(' ', '-')


def ancora_risolvibile(testo, ancora):
    ancora = ancora.lstrip('#').lower()
    for riga in testo.splitlines():
        m = re.match(r'^#{1,6}\s+(.*?)\s*#*\s*$', riga)
        if m and _slug(m.group(1)) == ancora:
            return True
    return bool(re.search(r'(?:#|id=["\'])%s(?:["\'}>\s`)\]]|$)' % re.escape(ancora), testo.lower(), re.M))


def verifica(radice):
    sezioni = sezioni_registry(radice)
    findings, con_blocco, n_ref = [], 0, 0
    for a in lc.raccogli_kanban(radice):
        if a.tipo not in ('EP', 'US', 'TSK'):
            continue
        rc = blocco_rischio(a.testo)
        if rc is None:
            continue
        con_blocco += 1
        tier, ref = rc.get('tier', ''), rc.get('premortem_ref', '')
        if tier.startswith('tiger-') and sezioni is not None:
            mie = [s for s in sezioni if _cita(s['titolo'] + ' ' + s['target'], a.id)]
            if not mie:
                findings.append(lc.finding('WARNING', 'missing_registry_row', CHECK,
                                           '%s: missing_registry_row — esegui /premortem %s' % (a.id, a.id), path=a.rel, sotto='4m.2'))
            elif not any(tier in s['tier'] for s in mie):
                reg = sorted(set().union(*(s['tier'] for s in mie))) or ['nessuna riga con tier riconosciuto']
                findings.append(lc.finding('WARNING', 'drift_tier', CHECK,
                                           '%s: drift_tier — frontmatter=%s, registry=%s (suggerimento: riconciliare)' % (
                                               a.id, tier, ', '.join(reg)), path=a.rel, sotto='4m.1'))
        if ref:
            n_ref += 1
            percorso, _, ancora = ref.partition('#')
            file = os.path.join(radice, percorso)
            if not percorso or not os.path.isfile(file) or (ancora and not ancora_risolvibile(lc.leggi(file), ancora)):
                findings.append(lc.finding('WARNING', 'broken_premortem_ref', CHECK,
                                           '%s: broken_premortem_ref — %s' % (a.id, ref), path=a.rel, sotto='4m.3'))
    return findings, {'con_blocco': con_blocco, 'con_premortem_ref': n_ref,
                      'sezioni_registry': None if sezioni is None else len(sezioni)}


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[%s] %d artefatti con risk_classification, %d con premortem_ref, sezioni del Registry: %s' % (
        CHECK, stats['con_blocco'], stats['con_premortem_ref'],
        'Registry assente' if stats['sezioni_registry'] is None else stats['sezioni_registry'])]
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
