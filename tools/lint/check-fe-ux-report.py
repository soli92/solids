#!/usr/bin/env python3
"""Check 4ac e 4y — no-auto-eval UX/UI (4ac) ed evidence-provenance dei report di review (4y).

Esecuzione a script delle specifiche in `.claude/skills/lint-checks-fe-quality.md` §4ac e §4y
(migrazione dei check LLM a script, EP-101). Opt-in: tutto dipende da `ux_ui.enabled: true`; 4ac
vuole anche `ux_ui.lint_check_4q: true`. A gate spento il check e' non applicabile e lo script lo
dice: non da' un verde.

4ac — TSK `layer: fe` con `ui_design_spec` e `ux_ui_report` che puntano a file esistenti (JSON,
path dalla radice): se `generated_by` e' presente in entrambi ed e' uguale, WARNING; esenzione con
`ux_ui_no_auto_eval_skip_reason` nel frontmatter del TSK.

4y — TSK con `ux_ui_status` in {pass, conditional} e `ux_ui_report` esistente. Per ogni finding del
report: `evidence` mancante, null o vuota; path (primo token con estensione nota) inesistente;
snippet con un token generico (`non disponibile`, `non verificabile`, `N/A`, `stimato`).

DECISIONE sulla regola «report ADR-063-eligible» (vaga nella specifica): un report e' eleggibile se
almeno un suo finding ha la chiave `evidence` (anche null): e' lo schema introdotto da ADR-063. Un
report senza alcuna chiave `evidence` e' legacy: 0 WARNING, contato in `report_legacy`.

| Codice | Sev | Check | Significato |
|---|---|---|---|
| NO_AUTO_EVAL | WARNING | 4ac | stesso agente autore di design spec e review |
| GENERATED_BY_ASSENTE | INFO | 4ac | `generated_by` assente o null in uno dei due report: check saltato, nessun WARNING |
| EVIDENCE_NON_VERIFICABILE | WARNING | 4y | finding senza evidenza verificabile |
| REPORT_NON_LEGGIBILE | INFO | 4ac, 4y | il file referenziato esiste ma non e' un JSON con la forma attesa |

Differenze dichiarate: i path in `evidence` si risolvono dalla radice o dalla cartella del report;
l'euristica «e' un path» e' il primo token con estensione di file nota, il resto e' uno snippet.

Non garantisce: che l'evidenza dica il vero (si controlla che esista, non che provi); che due nomi
diversi non siano lo stesso agente; i report in Markdown (si legge solo il JSON di schema standard);
i TSK senza i campi `ui_design_spec` / `ux_ui_report` non sono soggetti.

Uso:
    python3 tools/lint/check-fe-ux-report.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (il check non ne emette).
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_fe  # noqa: E402

GENERICI = ('non disponibile', 'non verificabile', 'n/a', 'stimato')
_PATH = re.compile(r'^[^\s]+\.(?:png|jpe?g|webp|gif|svg|md|json|txt|css|js|ts|tsx|jsx|html|py|ya?ml|log|har|webm|mp4)$', re.I)


def _json(radice, rel):
    """(dati, esiste): dati None se il file non e' un JSON a oggetto."""
    p = os.path.join(radice, rel)
    if not os.path.isfile(p):
        return None, False
    try:
        dati = json.loads(lc.leggi(p))
    except ValueError:
        return None, True
    return (dati if isinstance(dati, dict) else None), True


def _evidenza_ok(radice, cartella_report, ev):
    """(ok, motivo): l'evidenza di un finding e' verificabile?"""
    if ev is None:
        return False, 'null'
    testo = str(ev).strip()
    if not testo:
        return False, '""'
    primo = testo.split()[0].rstrip(',;:')
    if _PATH.match(primo):
        if os.path.exists(os.path.join(radice, primo)) or os.path.exists(os.path.join(cartella_report, primo)):
            return True, ''
        return False, '%s: file inesistente' % primo
    basso = testo.lower()
    for g in GENERICI:
        if g in basso:
            return False, '"%s"' % testo
    return True, ''


def verifica(radice):
    ux = lint_fe.blocco_config(radice, 'ux_ui')
    abilitato = lint_fe.acceso(ux, 'enabled')
    stats = {'attivo': {'4ac': abilitato and lint_fe.acceso(ux, 'lint_check_4q'), '4y': abilitato},
             'tsk': 0, 'coppie_4ac': 0, 'report_4y': 0, 'report_legacy': 0}
    findings = []
    if not abilitato:
        return findings, stats
    for art in lc.raccogli_kanban(radice):
        if art.tipo != 'TSK':
            continue
        stats['tsk'] += 1
        spec, rep = lint_fe.campo(art, 'ui_design_spec'), lint_fe.campo(art, 'ux_ui_report')
        if stats['attivo']['4ac'] and lint_fe.campo(art, 'layer').lower() == 'fe' and spec and rep \
                and not lint_fe.campo(art, 'ux_ui_no_auto_eval_skip_reason'):
            d_spec, ok_spec = _json(radice, spec)
            d_rep, ok_rep = _json(radice, rep)
            if ok_spec and ok_rep:
                stats['coppie_4ac'] += 1
                if d_spec is None or d_rep is None:
                    findings.append(lc.finding('INFO', 'REPORT_NON_LEGGIBILE', '4ac',
                                               '%s: report non leggibile come JSON (%s), check 4ac saltato' % (
                                                   art.id, spec if d_spec is None else rep), path=art.rel))
                else:
                    g1, g2 = d_spec.get('generated_by'), d_rep.get('generated_by')
                    if not g1 or not g2:
                        findings.append(lc.finding('INFO', 'GENERATED_BY_ASSENTE', '4ac',
                                                   '%s: generated_by assente in %s, check 4ac saltato' % (
                                                       art.id, spec if not g1 else rep), path=art.rel))
                    elif g1 == g2:
                        findings.append(lc.finding('WARNING', 'NO_AUTO_EVAL', '4ac',
                                                   '%s: lo stesso agente (%s) risulta autore sia del deliverable Design '
                                                   '(ui_design_spec) sia della review UX (ux_ui_report). Verificare il vincolo '
                                                   'no-auto-eval (ADR-020 §H). Se intenzionale, aggiungere '
                                                   'ux_ui_no_auto_eval_skip_reason nel frontmatter TSK.' % (art.id, g1),
                                                   path=art.rel))
        if stats['attivo']['4y'] and lint_fe.campo(art, 'ux_ui_status').lower() in ('pass', 'conditional') and rep:
            dati, esiste = _json(radice, rep)
            if not esiste:
                continue
            if dati is None:
                findings.append(lc.finding('INFO', 'REPORT_NON_LEGGIBILE', '4y',
                                           '%s: report non leggibile come JSON (%s), check 4y saltato' % (art.id, rep),
                                           path=art.rel))
                continue
            lista = dati.get('findings')
            lista = [f for f in lista if isinstance(f, dict)] if isinstance(lista, list) else []
            if not any('evidence' in f for f in lista):
                stats['report_legacy'] += 1
                continue
            stats['report_4y'] += 1
            cartella = os.path.dirname(os.path.join(radice, rep))
            for i, f in enumerate(lista, 1):
                ok, motivo = _evidenza_ok(radice, cartella, f.get('evidence'))
                if not ok:
                    ident = str(f.get('id') or f.get('rubric_ref') or '#%d' % i)
                    findings.append(lc.finding('WARNING', 'EVIDENCE_NON_VERIFICABILE', '4y',
                                               '%s: finding %s in %s senza evidenza verificabile (evidence: %s). Verificare '
                                               'che la review sia stata eseguita con tool visivi callable o in modalita\' '
                                               'no-visual con Read/Grep. Vedi ADR-063 §B, US-067.' % (
                                                   art.id, ident, rep, motivo), path=art.rel))
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    for check, gate in (('4ac', 'ux_ui.enabled e ux_ui.lint_check_4q'), ('4y', 'ux_ui.enabled')):
        if not stats['attivo'][check]:
            diag.append('[%s] %s non sono true: check non applicabile' % (check, gate))
    if any(stats['attivo'].values()):
        diag.append('[4ac/4y] %d TSK, %d coppie design/review, %d report con evidence (%d legacy)' % (
            stats['tsk'], stats['coppie_4ac'], stats['report_4y'], stats['report_legacy']))
    return lc.emetti(args, '4ac/4y', findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
