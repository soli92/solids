#!/usr/bin/env python3
"""run-deterministic.py — esegue in un colpo i check di /lint che hanno un'implementazione eseguibile.

Per questi check l'esecutore del lint (wiki-lint) riporta le righe prodotte, senza ricostruirle,
stimarle o campionarle. I check non elencati restano a lettura (2 citazioni, 4c-4f config,
4g scheduler, 4m risk, citation audit, ...).

  1, 4, 4ag   struttura wiki: orphan, broken-link, storie collegate, staleness  check-wiki-structure.py
  3, 4as, 4b  integrita' kanban, assignee, question                            check-kanban-integrity.py
  4au         roll-up di stato TSK -> US -> epica e sprint.md                  check-status-rollup.py
  4am         coerenza delle versioni dichiarate                               check-version-coherence.py
  4ar         annotazioni SUNSET scadute                                       check-expired-sunset.py
  4aq         path portabili su Windows (git ls-files della factory)           check-portable-paths.py
  4ax         ignore = dirty sui submodule (.gitmodules letto come testo)       check-submodule-ignore.py
  4bb         wiki/log.md append-only (detective, ultimo commit del log)       check-log-append-guard.py
  4bc         chiusure dei gap non verificate sulla wiki                        check-gap-closures.py
  4bd         wiki/gaps.md append-only (detective, ultimo commit dei gap)       check-gaps-append-guard.py
  4be         date di lavoro dei TSK (started_at/closed_at) dalla data di adozione  check-date-lavoro.py
  4bf, 4bg    ordine di wiki/log.md e contatore «## Sources (N)» dell'index    check_dati_derivati.py
  4bh         TSK be done senza evidenza di test (TSK qa con ## Esito), default off  check_evidenza_test_be.py
  4bi         tracciabilita' ADR -> US -> TSK, solo forma, default off            check_tracciabilita_design.py
  4bj         segreti nei file tracciati (oracolo gitleaks; WARN, NON_VERIFICABILE = WARN)  check-secrets.py
  4bk         lettori di contenuto non fidato con Bash (WARN; eccezioni con scadenza) check-ingest-agent-tools.py
  4bl         path assoluti o fuori repo in .claude/settings.json (WARN)            check-settings-paths.py
  4bm         model: degli agenti coerente con il registro models:              check-model-tier.py
  4bn         marcatori di conflitto nei file in coda su HEAD (WARN)            check_marcatori_conflitto.py
  4bo         lettori diretti di memory/active-sessions.yaml senza registry_path() (WARN)  check_lettori_registro_sessioni.py
  4bp         ogni agente ha reparto: tra gli otto reparti                       check-agent-reparto.py
  4bq         approvazione delle pagine wiki corrente (approved_at, WARN/INFO)   check_approvazione_corrente.py
  4br         percorsi del repo citati nelle unita' .claude che non esistono (WARN)  check_unit_paths.py
  4aa, 4u, 4s.1 Check sull'event store: chain senza anchor (4aa), wave senza governor (4u), chain senza consistency (4s.1)  check-event-store.py
  4ab-bis     TSK XL in lavorazione o chiusi senza state file (WARNING, opt-in)  check-temporal-state.py
  4ae         Quarantena QA scaduta oltre stale_threshold (WARNING, opt-in)  check-qa-quarantine.py
  4ad         TSK qa in failed senza failure_classification (WARNING, opt-in)  check-qa-failure-classification.py
  4j          TSK aperti degli agenti senza repository risolvibile, default off      check_target_tsk.py
  4q          TSK done senza event log o effort (required_on_done)                 check-task-measurement.py
  4f          coerenza del Publisher (kanban_publish, external_id, log publish)    check-publisher.py
  4at         disciplina d'ingresso capability (wrapper del contract test, asse 4)  check-capability-ingress.py
  4ak, 4ah    coerenza di content_share e branch_awareness in factory.config.yaml    check-config-coherence.py
  4ap         unita' agenti/skill sopra soglia, solo con refactor_agent_skills.enabled  check-agent-oversize.py
  2 (meta')   audit delle citazioni [^src: ...] in wiki/ (path e sezione); claim senza fonte NO  check-citation-audit.py
  4m          risk_classification contro il Risk Registry (WARN)                   check-risk-classification.py
  4w, 4x, 4al schema dei RUN-REPORT, evidenza nel CHANGELOG, GATE-REPORT          check-release-governance.py
  (locali)    check della sola factory, dichiarati in tools/lint/checks_locali.py

USO:
  python3 tools/lint/run-deterministic.py                       # riepilogo + righe per check (markdown)
  python3 tools/lint/run-deterministic.py --json
  python3 tools/lint/run-deterministic.py --out wiki/lint/YYYY-MM-DD-deterministic.md
  python3 tools/lint/run-deterministic.py --root <factory> --solo 1,3,4au   # solo alcuni gruppi
  python3 tools/lint/run-deterministic.py --oggi YYYY-MM-DD     # data di riferimento di 4ag
  python3 tools/lint/run-deterministic.py --jobs N              # sottoprocessi in parallelo (default 4; 1 = sequenziale)

Solo stdlib. Read-only sull'albero di lavoro e sullo stato della factory: scrive solo, in
modo temporaneo, uno snapshot del kanban fuori dal repo (tempfile.mkdtemp(), rimosso a fine run,
anche se un check fallisce) e, in futuro, la propria cache in <git common dir>/factory-cache/;
con FACTORY_CACHE=off nulla oltre al file di --out. Exit 0 sempre (il lint riporta, non
blocca); con --strict exit 1 se almeno un check segnala ERROR o termina con errore.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))

# (check coperti, descrizione, script, argomenti; {root} e {oggi} sostituiti a runtime)
CHECKS = [
    (('1', '4', '4ag'), 'Struttura wiki: orphan, broken-link, storie collegate, staleness',
     'check-wiki-structure.py', ['--root', '{root}', '--oggi', '{oggi}']),
    (('3', '4as', '4b'), "Integrita' kanban, assignee, question",
     'check-kanban-integrity.py', ['--root', '{root}']),
    (('4au',), 'Roll-up di stato TSK -> US -> epica e sprint.md',
     'check-status-rollup.py', ['--root', '{root}']),
    (('4am',), 'Coerenza delle versioni dichiarate',
     'check-version-coherence.py', ['--root', '{root}']),
    (('4ar',), 'Annotazioni SUNSET scadute',
     'check-expired-sunset.py', ['{root}']),
    (('4aq',), 'Path portabili su Windows',
     'check-portable-paths.py', []),
    (('4ax',), 'ignore = dirty sui submodule di .gitmodules',
     'check-submodule-ignore.py', ['{root}']),
    (('4bb',), 'wiki/log.md append-only (ultimo commit che lo tocca)',
     'check-log-append-guard.py', ['{root}']),
    (('4bc',), 'Chiusure dei gap verificate sulla wiki',
     'check-gap-closures.py', ['{root}']),
    (('4bd',), 'wiki/gaps.md append-only (ultimo commit che lo tocca)',
     'check-gaps-append-guard.py', ['{root}']),
    (('4be',), 'Date di lavoro dei TSK (started_at, closed_at) dalla data di adozione',
     'check-date-lavoro.py', ['{root}']),
    (('4bf', '4bg'), "Ordine delle voci di wiki/log.md e contatore Sources dell'index",
     'check_dati_derivati.py', ['{root}']),
    (('4bh',), 'Evidenza di test sui TSK layer be chiusi (regola lint.kanban.be_test_evidence)',
     'check_evidenza_test_be.py', ['--root', '{root}']),
    (('4bi',), "Tracciabilita' decisione -> requisito -> task (design_traceability, solo forma)",
     'check_tracciabilita_design.py', ['--root', '{root}']),
    (('4bj',), "Segreti nei file tracciati (oracolo gitleaks; WARN; ERROR da secrets_guard.required_from)",
     'check-secrets.py', ['--root', '{root}', '--oggi', '{oggi}']),
    (('4bl',), 'Path assoluti o fuori repo in .claude/settings.json (WARN; ERROR da settings_paths_check.required_from)',
     'check-settings-paths.py', ['--root', '{root}', '--oggi', '{oggi}']),
    (('4bk',), 'Agenti che leggono contenuto non fidato con Bash nei tools (WARN; ERROR da ingest_agent_tools.required_from)',
     'check-ingest-agent-tools.py', ['--root', '{root}', '--oggi', '{oggi}']),
    (('4g',), 'depends_on e scheduler: tipo, orfani, cicli, code_path, blocked_by, blocco scheduler:',
     'check-depends-on.py', ['--root', '{root}']),
    (('4ai',), 'Integrita\' del layer agenti: tool in whitelist, skill e comandi referenziati esistenti',
     'check-agent-infrastructure.py', ['--root', '{root}']),
    (('4aj', '4bm'), "model: degli agenti coerente con il registro models: (fuori registro, override disatteso)",
     'check-model-tier.py', ['--root', '{root}']),
    (('4bn',), 'Marcatori di conflitto nei file in coda e append-only su HEAD (WARN)',
     'check_marcatori_conflitto.py', ['{root}']),
    (('4bo',), 'Lettori diretti di memory/active-sessions.yaml, senza registry_path() (WARN)',
     'check_lettori_registro_sessioni.py', ['--root', '{root}']),
    (('4bp',), 'Agenti senza reparto: o con reparto fuori dagli otto (ERROR)',
     'check-agent-reparto.py', ['--root', '{root}']),
    (('4bq',), "Pagine wiki approved cambiate dopo approved_at: o senza data (WARN/INFO)",
     'check_approvazione_corrente.py', ['--root', '{root}']),
    (('4br',), "Percorsi del repo citati fra backtick nelle unita' .claude che non esistono (WARN)",
     'check_unit_paths.py', ['--root', '{root}']),
    (('4ad',), 'TSK qa in failed senza failure_classification (WARNING, opt-in)',
     'check-qa-failure-classification.py', ['--root', '{root}']),
    (('4ae',), 'Quarantena QA scaduta oltre stale_threshold (WARNING, opt-in)',
     'check-qa-quarantine.py', ['--root', '{root}']),
    (('4ab-bis',), 'TSK XL in lavorazione o chiusi senza state file (WARNING, opt-in)',
     'check-temporal-state.py', ['--root', '{root}']),
    (('4aa', '4u', '4s.1'), "Check sull'event store: chain senza anchor (4aa), wave senza governor (4u), chain senza consistency (4s.1)",
     'check-event-store.py', ['--root', '{root}']),
    (('4j',), 'Repository risolvibile sui TSK aperti degli agenti (regola lint.kanban.tsk_target)',
     'check_target_tsk.py', ['--root', '{root}']),
    (('4c',), 'Coerenza topology, routing e agenti dev (routing-missing-agent, orphan-dev-agent, invalid-topology)',
     'check-config-topologia.py', ['--root', '{root}']),
    (('4d',), 'Coerenza VCS: vcs.mode, .gitmodules, .factory-lock, ultime voci develop con VCS mode (WARN/ERROR)',
     'check-config-vcs.py', ['--root', '{root}']),
    (('4e',), 'Manifest raw/.extraction-manifest.json contro i file di raw/, schema kb.json, collisioni fra adapter',
     'check-config-manifest.py', ['--root', '{root}']),
    (('4q',), 'TSK done senza event log o effort (analytics.measurement.required_on_done)',
     'check-task-measurement.py', ['--root', '{root}']),
    (('4f',), 'Coerenza del Publisher: kanban_publish, agente e mapping, external_id, voci publish del log',
     'check-publisher.py', ['--root', '{root}']),
    (('4at',), "Disciplina d'ingresso di una capability (contract test asse 4 agganciato)",
     'check-capability-ingress.py', ['--root', '{root}']),
    (('4ak', '4ah'), 'content_share (4ak) e branch_awareness (4ah): coerenza della config',
     'check-config-coherence.py', ['--root', '{root}']),
    (('4ap',), "Unita' di contesto agentica sopra soglia (opt-in: refactor_agent_skills.enabled)",
     'check-agent-oversize.py', ['--root', '{root}']),
    (('2',), "Check 2, solo l'audit delle citazioni [^src: path §sez] in wiki/ (i claim senza fonte restano all'LLM)",
     'check-citation-audit.py', ['--root', '{root}']),
    (('4n',), 'Granularita\' dei TSK FE (State Matrix DoD; opt-in fe_correctness.granularity_lint)',
     'check-fe-granularity.py', ['--root', '{root}']),
    (('4o', '4p'), 'TSK FE done senza scan a11y (4o) o review UX/UI (4p) verificate (WARN; opt-in required_on_fe_done)',
     'check-fe-a11y-ux.py', ['--root', '{root}']),
    (('4ac', '4y'), 'no-auto-eval UX/UI (4ac) ed evidence-provenance dei report di review (4y) (WARN; opt-in ux_ui.enabled)',
     'check-fe-ux-report.py', ['--root', '{root}']),
    (('4z',), 'acceptance-spec del Functional Oracle: file esistente (ERROR) e kind in whitelist (WARN); opt-in functional_oracle.enabled',
     'check-functional-oracle-spec.py', ['--root', '{root}']),
    (('4m',), 'risk_classification dei TSK/US/EP contro il Risk Registry (drift tier, riga mancante, premortem_ref rotto)',
     'check-risk-classification.py', ['--root', '{root}']),
    (('4w', '4x', '4al'), 'RUN-REPORT (schema), CHANGELOG (Validation evidence) e GATE-REPORT delle release',
     'check-release-governance.py', ['--root', '{root}']),
]
SEV = re.compile(r'^\s*(?:-\s*)?\[?(ERROR|WARNING|INFO)[\]\s]')
LOCALI = 'tools/lint/checks_locali.py'
JOBS_DEFAULT = 4
# check che lanciano pytest (scrive .pytest_cache): mai in parallelo con gli altri, eseguiti da soli dopo
DA_SOLI = {'check-capability-ingress.py'}


def checks_locali(radice):
    """Check della sola factory, in `tools/lint/checks_locali.py` (file che il master non ha, quindi
    mai in conflitto all'upgrade): una lista `CHECKS` nella stessa forma, con lo script relativo
    alla radice della factory. Un file illeggibile e' un errore esplicito, non un silenzio."""
    p = os.path.join(radice, LOCALI)
    if not os.path.isfile(p):
        return []
    ns = {}
    exec(compile(lc.leggi(p), p, 'exec'), ns)  # file della factory stessa, non input esterno
    return [(tuple(ids), nome, script, list(arg)) for ids, nome, script, arg in ns['CHECKS']]


def esegui(script, argomenti, radice, oggi, extra_env=None):
    # script con un path (check locali) relativo alla radice della factory, altrimenti accanto al runner
    percorso = os.path.join(radice, script) if '/' in script else os.path.join(QUI, script)
    cmd = [sys.executable, percorso] + [a.format(root=radice, oggi=oggi) for a in argomenti]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **(extra_env or {}))  # figli: output UTF-8 anche su cp1252
    r = subprocess.run(cmd, cwd=radice, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    righe = (r.stdout + r.stderr).rstrip().splitlines()
    conta = {s: 0 for s in lc.SEVERITA}
    for line in righe:
        m = SEV.match(line)
        if m:
            conta[m.group(1)] += 1
    # script che segnala solo con l'exit code: un errore resta un errore, non un silenzio
    if r.returncode != 0 and conta['ERROR'] == 0:
        conta['ERROR'] = 1
    mostrato = 'python3 %s %s' % (script if '/' in script else 'tools/lint/' + script,
                                  ' '.join(a.format(root='.', oggi=oggi) for a in argomenti))
    return {'exit': r.returncode, 'conteggi': conta, 'output': righe, 'comando': mostrato.strip()}


def main(argv=None):
    ap = lc.parser(__doc__)
    ap.add_argument('--solo', help='gruppi da eseguire, per ID di check (es. 1,3,4au)')
    ap.add_argument('--oggi', help='data di riferimento per 4ag (YYYY-MM-DD, default: oggi)')
    ap.add_argument('--jobs', type=int, default=JOBS_DEFAULT,
                    help='sottoprocessi in parallelo (default %d; 1 = esecuzione sequenziale)' % JOBS_DEFAULT)
    args = ap.parse_args(argv)
    oggi = args.oggi or dt.date.today().isoformat()
    radice = os.path.abspath(args.root)
    voluti = {x.strip() for x in args.solo.split(',')} if args.solo else None
    scelti = [c for c in CHECKS + checks_locali(radice) if voluti is None or voluti & set(c[0])]

    tmp = None
    extra_env = {}
    if os.environ.get('FACTORY_CACHE', '').lower() != 'off':
        try:  # snapshot del kanban letto una volta, condiviso dai check; se fallisce i check leggono da soli
            tmp = tempfile.mkdtemp(prefix='factory-kanban-')
            snap = os.path.join(tmp, 'kanban.json')
            lc.scrivi_snapshot_kanban(radice, snap)
            extra_env[lc.SNAPSHOT_ENV] = snap
        except Exception:
            extra_env = {}

    def lancia(c):
        return esegui(c[2], c[3], radice, oggi, extra_env)

    esiti = [None] * len(scelti)
    try:
        if args.jobs <= 1:
            for i, c in enumerate(scelti):
                esiti[i] = lancia(c)
        else:
            paralleli = [i for i, c in enumerate(scelti) if c[2] not in DA_SOLI]
            with ThreadPoolExecutor(max_workers=args.jobs) as ex:
                for i, r in zip(paralleli, ex.map(lambda k: lancia(scelti[k]), paralleli)):
                    esiti[i] = r
            for i, c in enumerate(scelti):  # quelli che scrivono (pytest): da soli, a pool concluso
                if esiti[i] is None:
                    esiti[i] = lancia(c)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    risultati = [dict(check=', '.join(c[0]), nome=c[1], **r) for c, r in zip(scelti, esiti)]

    tot = {s: sum(r['conteggi'][s] for r in risultati) for s in lc.SEVERITA}
    if args.json:
        testo = json.dumps({'oggi': oggi, 'totale': tot, 'risultati': risultati}, indent=2, ensure_ascii=False)
    else:
        out = ['## Check eseguiti da script', '',
               'Data di riferimento: %s. Comando: `python3 tools/lint/run-deterministic.py`.' % oggi, '',
               '| Check | Cosa | ERROR | WARNING | INFO | Exit |', '|---|---|---|---|---|---|']
        for r in risultati:
            c = r['conteggi']
            out.append('| %s | %s | %d | %d | %d | %d |' % (r['check'], r['nome'], c['ERROR'], c['WARNING'],
                                                            c['INFO'], r['exit']))
        out += ['', '**Totale script**: %d ERROR, %d WARNING, %d INFO' % (tot['ERROR'], tot['WARNING'], tot['INFO']), '']
        for r in risultati:
            out += ['### %s — %s' % (r['check'], r['nome']), '', '`%s`' % r['comando'], '', '```']
            out += r['output'] or ['(nessun output)']
            out += ['```', '']
        testo = '\n'.join(out)
    print(testo)
    if args.out:
        lc.scrivi_out(radice, args.out, testo)
    return 1 if args.strict and tot['ERROR'] else 0


if __name__ == '__main__':
    try:  # console Windows cp1252 (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:  # script copiato da solo (test, snapshot): nessun lint_comune accanto
        pass
    sys.exit(main())
