#!/usr/bin/env python3
"""Check 4z — acceptance-spec del Functional Oracle: file esistente e `kind` nella whitelist.

Esecuzione a script della specifica in `.claude/skills/lint-checks-oracle-analytics.md` §4z
(migrazione dei check LLM a script, EP-101). Opt-in: `fe_correctness.functional_oracle.enabled:
true`. A flag spento o assente il check e' non applicabile e lo script lo dice: non da' un verde, e
`code_quality/acceptance/**` non viene letto.

Per ogni TSK (qualunque layer) con `functional_acceptance_spec:` valorizzato nel frontmatter:

| Codice | Sev | Sotto-check | Significato |
|---|---|---|---|
| ACCEPTANCE_SPEC_MANCANTE | ERROR | 4z.1 | il file referenziato non esiste o non e' leggibile (fail-loud, ADR-065 §E) |
| ACCEPTANCE_SPEC_KIND_SCONOSCIUTO | WARNING | 4z.2 | un'asserzione ha un `kind` fuori dagli otto della whitelist (una volta per kind) |

Whitelist: selector_visible, selector_absent, attr_equals, text_matches, canvas_pixel_variance,
storage_key_present, console_no_error, network_no_5xx.

Differenze dichiarate: il path e' relativo alla radice della factory; i `kind` si leggono dal blocco
`assertions:` con un'espressione regolare, non con un parser YAML completo (uno `scenario: []` o
una spec senza asserzioni non da' finding, come da scenario 7 della specifica).

Non garantisce: la validita' dello schema oltre i `kind` (parametri, `thresholds`, `fixtures`: sta
all'engine e a `.claude/schemas/acceptance-spec.schema.yaml`); che la spec sia vera o eseguibile;
le spec referenziate da un path con `..` oltre la radice (non risolte meglio di un file assente).

Uso:
    python3 tools/lint/check-functional-oracle-spec.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (il 4z.1).
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_fe  # noqa: E402

CHECK = '4z'
WHITELIST = ('selector_visible', 'selector_absent', 'attr_equals', 'text_matches',
             'canvas_pixel_variance', 'storage_key_present', 'console_no_error', 'network_no_5xx')
_TOP = re.compile(r'^[A-Za-z_][\w-]*:')
_KIND = re.compile(r'(?:^|[\s{,-])kind:\s*["\']?([\w.-]+)["\']?')


def kind_usati(testo):
    """I `kind` delle asserzioni, nell'ordine di comparsa e senza ripetizioni."""
    dentro, visti = False, []
    for riga in testo.split('\n'):
        if _TOP.match(riga):
            dentro = riga.startswith('assertions:')
            continue
        if not dentro or riga.lstrip().startswith('#'):
            continue
        m = _KIND.search(riga.split(' #')[0])
        if m and m.group(1) not in visti:
            visti.append(m.group(1))
    return visti


def verifica(radice):
    cfg = lint_fe.blocco_config(radice, 'fe_correctness')
    stats = {'attivo': lint_fe.acceso(cfg, 'functional_oracle', 'enabled'), 'tsk': 0, 'con_spec': 0, 'spec_lette': 0}
    findings = []
    if not stats['attivo']:
        return findings, stats
    for art in lc.raccogli_kanban(radice):
        if art.tipo != 'TSK':
            continue
        stats['tsk'] += 1
        spec = lint_fe.campo(art, 'functional_acceptance_spec')
        if not spec:
            continue
        stats['con_spec'] += 1
        p = os.path.join(radice, spec)
        testo = None
        if os.path.isfile(p):
            try:
                testo = lc.leggi(p)
            except OSError:
                testo = None
        if testo is None:
            findings.append(lc.finding('ERROR', 'ACCEPTANCE_SPEC_MANCANTE', CHECK,
                                       '%s: functional_acceptance_spec: \'%s\' referenziata ma file assente (o illeggibile). '
                                       'Con fe_correctness.functional_oracle.enabled: true la spec e\' obbligatoria. Creare il file '
                                       'o correggere il path. Vedi ADR-065 §E, .claude/schemas/acceptance-spec.schema.yaml. [4z.1]' % (
                                           art.id, spec), path=art.rel))
            continue
        stats['spec_lette'] += 1
        for k in kind_usati(testo):
            if k not in WHITELIST:
                findings.append(lc.finding('WARNING', 'ACCEPTANCE_SPEC_KIND_SCONOSCIUTO', CHECK,
                                           '%s: acceptance-spec \'%s\' usa kind \'%s\' non riconosciuto (whitelist ADR-065 §C). '
                                           'Verificare che il kind sia supportato dall\'engine o aggiornare la spec. '
                                           'Vedi ADR-065 §C, .claude/schemas/acceptance-spec.schema.yaml. [4z.2]' % (
                                               art.id, spec, k), path=art.rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    if not stats['attivo']:
        diag.append('[%s] fe_correctness.functional_oracle.enabled non e\' true: check non applicabile' % CHECK)
    else:
        diag.append('[%s] %d TSK, %d con functional_acceptance_spec, %d spec lette' % (
            CHECK, stats['tsk'], stats['con_spec'], stats['spec_lette']))
    return lc.emetti(args, CHECK, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
