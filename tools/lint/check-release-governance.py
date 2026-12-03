#!/usr/bin/env python3
"""Check 4w, 4x e 4al — governance di release: RUN-REPORT, CHANGELOG, GATE-REPORT.

Esecuzione a script delle specifiche in `.claude/skills/lint-checks-governance.md` §4w, §4x, §4al e
nelle foglie `references/lint-checks-governance/check-4w-run-report-schema.md`,
`check-4x-changelog-validation.md`, `check-4al-changelog-gate-coherence.md` (migrazione dei check
LLM a script). Stessi input: CHANGELOG.md, `validation/runs/`, `validation/release-gates/`.

| Codice | Check | Severita' | Regola |
|---|---|---|---|
| run-report-frontmatter-invalid | 4w.a | ERROR | niente frontmatter, o `pre_check_status` assente / fuori da pending|pass|fail |
| run-report-section-missing | 4w.b | ERROR | uno per ogni heading §1..§9 mancante |
| run-report-verdict-incoherent | 4w.c | ERROR | `review_status: pass` con `pre_check_status` pending|fail |
| changelog-validation-evidence-missing | 4x | WARNING | versione del CHANGELOG senza `## Validation evidence (v<ver>)` e senza GATE-REPORT |
| changelog-gate-report-missing | 4al | ERROR | «Gate vX PASS» nel CHANGELOG senza `validation/release-gates/vX/GATE-REPORT.md` |
| changelog-gate-report-bypass | 4al | WARNING | quel GATE-REPORT contiene `verdict: bypass` |

Gate: 4w e 4x solo con `release_governance.battle_test_gate.enabled: true` (altrimenti nessun
finding); 4al sempre attivo, CHANGELOG assente = nessun finding.

Differenze dichiarate dalle specifiche (la forma reale dei file non e' quella che il testo assume):
- 4w, GAP DECISO: il glob della specifica e' `validation/runs/*/RUN-REPORT.md`; i RUN-REPORT
  piatti `validation/runs/RUN-REPORT-<versione>-<n>.md` (la forma in uso dalla v2.33) NON sono
  coperti dalla specifica e lo script non li valida: estendere il glob farebbe nascere ERROR che
  la specifica non ha deciso. Lo script li conta nelle statistiche (`run_report_piatti_non_coperti`)
  e la diagnostica li nomina, cosi' il buco resta visibile.
- 4x: l'intestazione di versione del CHANGELOG e' `## [vX.Y.Z]` (con parentesi quadre) oltre a
  `## vX.Y.Z`; `[Unreleased]` non e' una versione. Le versioni <= 2.18 sono esenti, come in 4al
  (il gate di validazione non esisteva). L'evidenza si cerca in tutto il CHANGELOG
  (`## Validation evidence (v<ver>)`, anche con suffisso `[gate-pass]`/`[gate-bypassed]`), la
  esenzione `validation_evidence_skip: true` nel blocco della versione.
- 4al: la regex della specifica `Gate v([0-9]+\\.[0-9]+) PASS` non riconosce le versioni con patch
  (`Gate v2.37.0 PASS`, la forma reale): qui il patch e' opzionale e la cartella cercata porta la
  versione scritta nel CHANGELOG (`v2.37.0`). Una versione citata piu' volte da' un solo finding.

Non garantisce: che le sezioni §1..§9 siano compilate con un contenuto sensato (solo che esistono);
che il `verdict` del GATE-REPORT sia vero; che le firme dei RUN-REPORT siano autentiche; la
validita' dei RUN-REPORT piatti.

Uso:
    python3 tools/lint/check-release-governance.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR.
"""
from __future__ import annotations

import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

SEZIONI = ['Pre-check meccanico', 'Capability attivate', 'Backlog esercitato', 'Cosa ha funzionato',
           'Cosa si è rotto', 'Capability NON esercitate', 'Lezioni', 'Indipendenza del campione', 'Firma']
PRE_CHECK = {'pending', 'pass', 'fail'}
GATE_PERCORSO = ('release_governance', 'battle_test_gate', 'enabled')


def _flag(radice, percorso):
    """Valore (stringa minuscola) di una chiave annidata di factory.config.yaml, scansione a
    indentazione; '' se manca."""
    path = os.path.join(radice, 'factory.config.yaml')
    if not os.path.isfile(path):
        return ''
    pila = []
    for riga in lc.leggi(path).splitlines():
        if not riga.strip() or riga.lstrip().startswith('#'):
            continue
        m = re.match(r'^(\s*)([A-Za-z_][\w-]*):\s*([^\s#]*)', riga)
        if not m:
            continue
        ind = len(m.group(1))
        while pila and pila[-1][0] >= ind:
            pila.pop()
        if tuple(k for _, k in pila) + (m.group(2),) == tuple(percorso):
            return m.group(3).strip('"\'').lower()
        pila.append((ind, m.group(2)))
    return ''


def _fm(testo):
    m = re.match(r'^---\n(.*?)\n---\n', testo, re.S)
    return lc.frontmatter_da_testo(testo) if m else None


# ---------------------------------------------------------------- 4w

def check_4w(radice):
    out, n = [], 0
    for path in sorted(glob.glob(os.path.join(radice, 'validation', 'runs', '*', 'RUN-REPORT.md'))):
        rel = os.path.relpath(path, radice).replace(os.sep, '/')
        testo = lc.leggi(path)
        if 'TEMPLATE' in rel or re.search(r'\[REFERENCE-ONLY', testo):
            continue
        n += 1
        slug = os.path.basename(os.path.dirname(path))
        fm = _fm(testo)
        pre = lc.testo_di((fm or {}).get('pre_check_status')).strip().strip('"\'')
        if fm is None or pre not in PRE_CHECK:
            out.append(lc.finding('ERROR', 'run-report-frontmatter-invalid', '4w',
                                  'RUN-REPORT %s: frontmatter mancante o pre_check_status invalido (atteso pending|pass|fail). '
                                  'Schema obbligatorio quando battle_test_gate.enabled: true. (ADR-032 §C)' % slug, path=rel))
            continue
        for i, nome in enumerate(SEZIONI, 1):
            if not re.search(r'^## §%d %s\s*$' % (i, re.escape(nome)), testo, re.M):
                out.append(lc.finding('ERROR', 'run-report-section-missing', '4w',
                                      'RUN-REPORT %s: sezione §%d (%s) mancante. Vedi validation/CRITERIA.md §5 per il template fields '
                                      'e validation/runs/TEMPLATE/RUN-REPORT.md per lo schema. (ADR-032 §C)' % (slug, i, nome), path=rel))
        if lc.testo_di(fm.get('review_status')).strip().strip('"\'') == 'pass' and pre in ('pending', 'fail'):
            out.append(lc.finding('ERROR', 'run-report-verdict-incoherent', '4w',
                                  'RUN-REPORT %s: review_status: pass incoerente con pre_check_status: %s (la review umana parte solo se '
                                  'pre-check pass). Vedi validation/CRITERIA.md §Principio. (ADR-032 §A)' % (slug, pre), path=rel))
    piatti = len(glob.glob(os.path.join(radice, 'validation', 'runs', 'RUN-REPORT-*.md')))
    return out, n, piatti


# ---------------------------------------------------------------- 4x

_VERSIONE = re.compile(r'^##\s+\[?v(\d+\.\d+(?:\.\d+)?)\]?(?=[\s\]—-]|$)', re.M)


def _esente_pre_gate(versione):
    maj, mnr = versione.split('.')[:2]
    return int(maj) == 2 and int(mnr) <= 18


def check_4x(radice, changelog):
    out, n = [], 0
    if changelog is None:
        return out, n
    teste = list(_VERSIONE.finditer(changelog))
    for i, m in enumerate(teste):
        ver = 'v' + m.group(1)
        if _esente_pre_gate(m.group(1)):
            continue
        n += 1
        blocco = changelog[m.start(): teste[i + 1].start() if i + 1 < len(teste) else len(changelog)]
        evidenza = re.search(r'^##\s+Validation evidence \(%s\)' % re.escape(ver), changelog, re.M)
        gate = os.path.isfile(os.path.join(radice, 'validation', 'release-gates', ver, 'GATE-REPORT.md'))
        skip = re.search(r'validation_evidence_skip:\s*true', blocco)
        if not evidenza and not gate and not skip:
            out.append(lc.finding('WARNING', 'changelog-validation-evidence-missing', '4x',
                                  "CHANGELOG.md %s: sezione '## Validation evidence (%s)' assente e GATE-REPORT.md non trovato "
                                  "(validation/release-gates/%s/). Invocare `/release %s --dry-run` prima del tag per produrre l'evidenza. "
                                  "(ADR-034 §A, ADR-033 §I)" % (ver, ver, ver, ver), path='CHANGELOG.md'))
    return out, n


# ---------------------------------------------------------------- 4al

_GATE_PASS = re.compile(r'Gate v([0-9]+\.[0-9]+(?:\.[0-9]+)?) PASS')


def check_4al(radice, changelog):
    out, viste = [], []
    if changelog is None:
        return out, viste
    for ver in _GATE_PASS.findall(changelog):
        if ver in viste:
            continue
        viste.append(ver)
        if _esente_pre_gate(ver):
            continue
        rel = 'validation/release-gates/v%s/GATE-REPORT.md' % ver
        path = os.path.join(radice, rel)
        if not os.path.isfile(path):
            out.append(lc.finding('ERROR', 'changelog-gate-report-missing', '4al',
                                  'CHANGELOG dichiara Gate v%s PASS ma %s mancante.' % (ver, rel), path='CHANGELOG.md'))
        elif 'verdict: bypass' in lc.leggi(path):
            out.append(lc.finding('WARNING', 'changelog-gate-report-bypass', '4al',
                                  'GATE-REPORT v%s ha verdict: bypass (non pass).' % ver, path=rel))
    return out, viste


def verifica(radice):
    cl = os.path.join(radice, 'CHANGELOG.md')
    changelog = lc.leggi(cl) if os.path.isfile(cl) else None
    findings, stats = [], {'gate_attivo': _flag(radice, GATE_PERCORSO) == 'true'}
    if stats['gate_attivo']:
        f, n, piatti = check_4w(radice)
        findings += f
        stats.update(run_report_validati=n, run_report_piatti_non_coperti=piatti)
        f, n = check_4x(radice, changelog)
        findings += f
        stats['versioni_changelog_4x'] = n
    f, viste = check_4al(radice, changelog)
    findings += f
    stats['gate_pass_dichiarati'] = len(viste)
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = ['[4w,4x,4al] battle_test_gate %s; %s; Gate PASS dichiarati nel CHANGELOG: %d' % (
        'attivo' if stats['gate_attivo'] else 'spento (4w e 4x non eseguiti)',
        ('%d RUN-REPORT validati, %d versioni del CHANGELOG esaminate (4x); %d RUN-REPORT piatti NON coperti dal glob di 4w' % (
            stats['run_report_validati'], stats['versioni_changelog_4x'], stats['run_report_piatti_non_coperti']))
        if stats['gate_attivo'] else '-', stats['gate_pass_dichiarati'])]
    return lc.emetti(args, '4w,4x,4al', findings, diag, stats)


if __name__ == '__main__':
    try:  # console Windows cp1252
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
