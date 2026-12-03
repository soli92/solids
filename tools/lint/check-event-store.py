#!/usr/bin/env python3
"""Check 4aa, 4u e 4s.1 — i check che leggono l'event store `analytics/events/*.jsonl`.

Esecuzione a script delle specifiche in `.claude/skills/lint-checks-compression.md` §4aa, §4u, §4s.1.
4s.2 (R.C7 su `aggressive`) non e' qui. Lettore comune: `lint_event_store.py`.

Gate (ognuno no-op dichiarato se spento):
- 4aa e 4s.1: `compression.output.consistency_check.required_on_chain: true`;
- 4u: `temporal.budget.required_on_wave_close: true`.

| Codice | Check | Severita' | Significato |
|---|---|---|---|
| CHAIN_SENZA_ANCHOR | 4aa | WARNING | TSK con `chain_depth > warn_threshold_chain_depth` (default 3) senza `anchor_propagated` fra i suoi ultimi 10 eventi |
| CHAIN_SENZA_CONSISTENCY | 4s.1 | WARNING | chain con `chain_depth > 3` senza alcun evento `consistency_decision` |
| WAVE_SENZA_GOVERNOR | 4u | WARNING | wave con `wave_completed` senza `governor_decision` della stessa wave |
| EVENT_STORE_ASSENTE | 4aa, 4u, 4s.1 | INFO | gate acceso ma `analytics/events/` assente o senza eventi: nessuna verifica possibile |
| EVENTO_ILLEGGIBILE | — | INFO | righe dello store non JSON o non oggetto, saltate |

Schema degli eventi assunto (la specifica non lo fissa): `state`, `task_id`, `ts`; `chain_id` e
`chain_depth` per le chain; `wave_id` per le wave (in mancanza `task_id`, come scrive il governor).
Una chain e' l'insieme di eventi con lo stesso `chain_id` (in mancanza, lo stesso `task_id`); la sua
profondita' e' il massimo `chain_depth`. Per 4u un `governor_decision` e' della wave se ha la stessa
chiave; se c'e' un `wave_started` della stessa wave, deve cadere fra i due `ts`.

Esenzioni: `consistency_check_skip_reason` / `temporal_budget_skip_reason` non vuoti nel frontmatter
del TSK (per task_id, o wave_id che e' un TSK) o come campo dell'evento. I «metadata handoff» e il
«wave plan» della specifica non sono leggibili da qui: non si leggono.

Un event store assente o vuoto (in un clone pulito la cartella e' gitignorata) NON da' un verde:
INFO EVENT_STORE_ASSENTE e riga di diagnostica «non verificabile».

Non garantisce: che lo store sia completo; che il consistency-checker sia stato davvero eseguito
(vede solo l'evento); le esenzioni nei metadata handoff e nel wave plan.

Uso:
    python3 tools/lint/check-event-store.py [--root <factory>] [--json] [--strict]
Exit code: 0 anche con finding; con --strict 1 se c'e' almeno un ERROR (qui mai).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_comune as lc  # noqa: E402
import lint_cfg_percorso as cfg  # noqa: E402
import lint_event_store as es  # noqa: E402

NOME = '4aa, 4u, 4s.1'
GATE_CHAIN = 'compression.output.consistency_check.required_on_chain'
GATE_WAVE = 'temporal.budget.required_on_wave_close'
SOGLIA_4S1 = 3
SOGLIA_4AA = 3
LOOKBACK = 10


def _vuoto(v):
    return not str(v if v is not None else '').strip()


def _esente(chiavi_tsk, campo, eventi, tsk_fm):
    """Esenzione motivata: campo non vuoto nel frontmatter di un TSK o in un evento."""
    for t in chiavi_tsk:
        if not _vuoto(tsk_fm.get(t, {}).get(campo)):
            return True
    return any(not _vuoto(e.get(campo)) for e in eventi)


def _check_4s1_4aa(eventi, tsk_fm, soglia_4aa):
    findings = []
    chain = {}
    for e in eventi:
        if es.profondita(e) is None:
            continue
        chiave = e.get('chain_id') or e.get('task_id')
        if chiave:
            chain.setdefault(str(chiave), []).append(e)
    for chiave in sorted(chain):
        evs = chain[chiave]
        profondo = max(es.profondita(e) for e in evs)
        tasks = {str(e['task_id']) for e in evs if e.get('task_id')}
        if profondo > SOGLIA_4S1:
            decisa = any(e.get('state') == 'consistency_decision'
                         and (e.get('chain_id') == chiave or str(e.get('task_id')) in tasks) for e in eventi)
            if not decisa and not _esente(tasks, 'consistency_check_skip_reason', evs, tsk_fm):
                findings.append(lc.finding(
                    'WARNING', 'CHAIN_SENZA_CONSISTENCY', '4s.1',
                    "chain '%s' ha chain_depth: %d (> %d) senza alcun evento state: consistency_decision. "
                    "Eseguire il consistency-checker o aggiungere consistency_check_skip_reason" % (
                        chiave, profondo, SOGLIA_4S1), chain=chiave))
    per_task = {}
    for e in eventi:
        if e.get('task_id'):
            per_task.setdefault(str(e['task_id']), []).append(e)
    for tid in sorted(per_task):
        evs = per_task[tid]
        prof = [es.profondita(e) for e in evs if es.profondita(e) is not None]
        if not prof or max(prof) <= soglia_4aa:
            continue
        if _esente([tid], 'consistency_check_skip_reason', evs, tsk_fm):
            continue
        if any(e.get('state') == 'anchor_propagated' for e in evs[-LOOKBACK:]):
            continue
        findings.append(lc.finding(
            'WARNING', 'CHAIN_SENZA_ANCHOR', '4aa',
            "chain '%s' depth > %d senza decision_anchor loggato negli ultimi %d eventi: rischio T3 (context rot). "
            "Attivare compression.output.decision_anchor.enabled: true o aggiungere consistency_check_skip_reason "
            "al TSK" % (tid, soglia_4aa, LOOKBACK), task_id=tid))
    return findings


def _check_4u(eventi, tsk_fm):
    findings = []

    def chiave(e):
        return str(e.get('wave_id') or e.get('task_id') or '')
    visti = set()
    for e in eventi:
        if e.get('state') != 'wave_completed':
            continue
        k = chiave(e)
        if not k or k in visti:
            continue
        visti.add(k)
        stesse = [x for x in eventi if chiave(x) == k]
        inizio = next((str(x.get('ts')) for x in stesse if x.get('state') == 'wave_started' and x.get('ts')), None)
        fine = str(e.get('ts') or '')
        trovata = False
        for g in stesse:
            if g.get('state') != 'governor_decision':
                continue
            ts = str(g.get('ts') or '')
            if ts and inizio and fine and not (inizio <= ts <= fine):
                continue
            trovata = True
            break
        if trovata or _esente([k], 'temporal_budget_skip_reason', stesse, tsk_fm):
            continue
        findings.append(lc.finding(
            'WARNING', 'WAVE_SENZA_GOVERNOR', '4u',
            'wave %s: chiusa (state: wave_completed) senza evento state: governor_decision '
            '(required_on_wave_close: true). Invocare temporal-budget-governor o aggiungere '
            'temporal_budget_skip_reason' % k, wave=k))
    return findings


def verifica(radice):
    chain_on = cfg.vero(radice, GATE_CHAIN)
    wave_on = cfg.vero(radice, GATE_WAVE)
    stats = {'gate': {'4aa': chain_on, '4s.1': chain_on, '4u': wave_on}, 'store': 'non_letto',
             'eventi': 0, 'illeggibili': 0}
    if not (chain_on or wave_on):
        return [], stats
    eventi, stato, illeggibili = es.leggi_eventi(radice)
    stats.update(store=stato, eventi=len(eventi), illeggibili=illeggibili)
    attivi = [c for c, on in (('4aa', chain_on), ('4s.1', chain_on), ('4u', wave_on)) if on]
    findings = []
    if illeggibili:
        findings.append(lc.finding('INFO', 'EVENTO_ILLEGGIBILE', NOME,
                                   '%d righe di analytics/events non sono JSON-oggetto: saltate' % illeggibili))
    if stato != 'presente':
        for c in attivi:
            findings.append(lc.finding(
                'INFO', 'EVENT_STORE_ASSENTE', c,
                'analytics/events/ %s: check non verificabile (gate acceso, nessun evento da leggere)' % (
                    'assente' if stato == 'assente' else 'senza eventi')))
        return findings, stats
    tsk_fm = {a.id: a.fm for a in lc.raccogli_kanban(radice) if a.tipo == 'TSK' and a.fm}
    if chain_on:
        soglia = cfg.valore(radice, 'compression.output.consistency_check.warn_threshold_chain_depth', SOGLIA_4AA)
        try:
            soglia = int(soglia)
        except (TypeError, ValueError):
            soglia = SOGLIA_4AA
        findings += _check_4s1_4aa(eventi, tsk_fm, soglia)
    if wave_on:
        findings += _check_4u(eventi, tsk_fm)
    return findings, stats


def main(argv=None):
    args = lc.parser(__doc__).parse_args(argv)
    args.root = os.path.abspath(args.root)
    findings, stats = verifica(args.root)
    diag = []
    for c in ('4aa', '4s.1', '4u'):
        if not stats['gate'][c]:
            diag.append('[%s] non applicabile: gate spento (%s)' % (c, GATE_WAVE if c == '4u' else GATE_CHAIN))
    if stats['store'] in ('assente', 'vuoto'):
        diag.append('[%s] event store %s: non verificabile' % (NOME, stats['store']))
    elif stats['store'] == 'presente' and not any(f['sev'] == 'WARNING' for f in findings):
        diag.append('[%s] OK — %d eventi letti, nessun finding' % (NOME, stats['eventi']))
    return lc.emetti(args, NOME, findings, diag, stats)


if __name__ == '__main__':
    try:
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
