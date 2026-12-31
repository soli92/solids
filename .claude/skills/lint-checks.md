---
name: lint-checks
description: Procedure dei 4 check eseguiti dal wiki-lint.
---
> **Struttura modulare EP-052**: i check dettagliati vivono in 10 file-famiglia
> indicizzati in `.claude/skills/lint-checks-index.md`. Questo file è il punto
> di ingresso (backward compat) e la spina dorsale dei check Class A (Check 1–4 base).
> Per i check di dettaglio ed estensioni opt-in, caricare i moduli tramite
> i trigger vincolanti nella sezione §Famiglie check — trigger vincolanti.

# Check del wiki-lint

Riferimenti: `citation-rules` (per la definizione di "claim non citato"),
`wiki-log-entry` (per il template del log report).

## Check 1 — Orphan + wikilink (scan unico)

1. `Glob wiki/**/*.md` (escludi `log.md`, `index.md`, `query/`, `lint/`).
2. Read `wiki/index.md`, estrai tutti i `[[…]]` e i path linkati.
3. Per ogni file: se non è linkato dall'index → **WARNING orphan**.
4. Read ogni pagina wiki: estrai `\[\[([^\]]+)\]\]`. Per ogni wikilink: verifica
   esista un file con slug corrispondente.
   - Wikilink che non risolve → **ERROR broken-link**.

## Check 2 — Claim senza fonte (sommario)

Per ogni `wiki/**/*.md`, identifica frasi affermative che richiedono citazione
(vedi `citation-rules` per soglia ≥ 20 parole ed esenzioni). Assenza di
`[^src: …]` o `[[…]]` entro 3 righe successive → **WARNING unsourced-claim**.
Dettaglio procedura, citation audit, heal-eligible e output: `lint-checks-citation.md`.

## Check 3 — Integrità kanban

Per ogni `management/kanban/EP-*/EP-*.md`:
- Frontmatter ha `id`, `title`, `status`, `priority`, `confidence`? Altrimenti **ERROR**.
- `id` matcha il pattern `EP-XXX` con XXX = nome cartella? Altrimenti **ERROR**.

Per ogni `US-*.md`:
- Frontmatter ha `id`, `title`, `role`, `priority`, `status`, `wiki_page`?
- `wiki_page` punta a file esistente? Altrimenti **ERROR**.

Per ogni `TSK-*.md` (v2.7):
- Frontmatter ha `id`, `sprint`, `layer`, `consumer`, `priority`, `estimate`, `status`?
- `id` univoco globalmente (cross-cartelle)?
- `layer` ∈ `{be, fe, db, qa, infra}` → altrimenti **ERROR invalid-layer**.
- `consumer` ∈ `{agent, human}` → altrimenti **ERROR invalid-consumer**.
- Campo legacy `team:` ancora presente → **WARNING deprecated-field** (v2.7,
  migrazione manuale a `layer:`).

## Check 4 — Coerenza wiki ↔ kanban

- Ogni US referenzia una pagina wiki: la pagina esiste?
- Ogni `## Storie collegate` in wiki ha solo storie esistenti?

---

## Famiglie check — Trigger vincolanti

> Ogni trigger è **fail-closed**: se il file manca → fermati e segnala. Non procedere
> con i check della famiglia se il modulo non è caricato.

### Always-on (eseguire sempre, indipendentemente dai flag config)

- Prima di eseguire i check di struttura wiki estesi (4ag, 4af, 4an e ext. Check 1),
  leggi obbligatoriamente `.claude/skills/lint-checks-wiki-structure.md`;
  se il file manca → fermati e segnala.
- Prima di eseguire i check kanban estesi (4g, 4b, 4m e ext. Check 3),
  leggi obbligatoriamente `.claude/skills/lint-checks-kanban.md`;
  se il file manca → fermati e segnala.
- Prima di eseguire i check di citazione (Check 2 dettaglio, Citation audit),
  leggi obbligatoriamente `.claude/skills/lint-checks-citation.md`;
  se il file manca → fermati e segnala.
- Prima di eseguire i check agente-QA (4ad, 4ae, 4ai, 4aj),
  leggi obbligatoriamente `.claude/skills/lint-checks-agent-qa.md`;
  se il file manca → fermati e segnala.
- Prima di eseguire i check di governance (4v, 4w, 4x, 4al, 4am),
  leggi obbligatoriamente `.claude/skills/lint-checks-governance.md`;
  se il file manca → fermati e segnala.

### Config opt-in (caricare solo se il flag corrispondente è attivo)

- Se `vcs.branch_awareness.enabled`, `kanban_publish.provider != none`
  o `content_share.enabled`: prima di eseguire i check config (4c, 4d, 4e, 4f, 4ah, 4ak),
  leggi obbligatoriamente `.claude/skills/lint-checks-config.md`;
  se il file manca → fermati e segnala.
- Se un flag `fe_correctness.*` è abilitato (es. `granularity_lint`,
  `a11y.required_on_fe_done`): prima di eseguire i check FE quality (4n, 4o, 4p, 4ac, 4y, 4ao),
  leggi obbligatoriamente `.claude/skills/lint-checks-fe-quality.md`;
  se il file manca → fermati e segnala.
- Se `compression.output.enabled` o `compression.context.enabled`:
  prima di eseguire i check compression (4s, 4u, 4aa, 4ab, 4ab-bis),
  leggi obbligatoriamente `.claude/skills/lint-checks-compression.md`;
  se il file manca → fermati e segnala.
- Se `fe_correctness.functional_oracle.enabled` o task analytics presenti nel kanban:
  prima di eseguire i check oracle-analytics (4z, 4q, 4r),
  leggi obbligatoriamente `.claude/skills/lint-checks-oracle-analytics.md`;
  se il file manca → fermati e segnala.

### EP-065 Fleet Discipline (always-on — Check 4at)

- Prima di eseguire il check disciplina d'ingresso capability (4at),
  leggi obbligatoriamente `.claude/skills/lint-checks-agent-fleet.md`;
  se il file manca → fermati e segnala.

### EP-060 Fleet Health (opt-in `refactor_agent_skills.enabled`)

- Se `refactor_agent_skills.enabled: true`: prima di eseguire il check fleet health (4ap),
  leggi obbligatoriamente `.claude/skills/lint-checks-agent-fleet.md`;
  se il file manca → fermati e segnala.

---

## Check eseguiti da script — si eseguono e si citano, non si stimano

Questi check hanno un'implementazione eseguibile che legge **tutta** la popolazione. Per
loro l'esecutore lancia lo script e ne riporta le righe (`- [SEVERITA][codice][check] ...`)
cosi' come sono: non produce finding propri, non campiona, non stima. Se lo script fallisce
li marca `NON ESEGUITO` con l'errore, senza sostituirli con una stima.

```bash
python3 tools/lint/run-deterministic.py --out wiki/lint/YYYY-MM-DD-deterministic.md
```

| Check | Script (anche singolarmente, `--json`) |
|---|---|
| 1, 4, 4ag | `python3 tools/lint/check-wiki-structure.py [--oggi YYYY-MM-DD]` |
| 3, 4as, 4b | `python3 tools/lint/check-kanban-integrity.py` |
| 4au | `python3 tools/lint/check-status-rollup.py` |
| 4am | `python3 tools/lint/check-version-coherence.py` |
| 4ar | `python3 tools/lint/check-expired-sunset.py .` |
| 4aq | `python3 tools/lint/check-portable-paths.py` |
| 4ax | `python3 tools/lint/check-submodule-ignore.py .` |
| 4bb | `python3 tools/lint/check-log-append-guard.py [--storia N] .` |
| 4bc | `python3 tools/lint/check-gap-closures.py .` |
| 4bd | `python3 tools/lint/check-gaps-append-guard.py [--storia N] .` |
| 4be | `python3 tools/lint/check-date-lavoro.py .` |
| 4bf, 4bg | `python3 tools/lint/check_dati_derivati.py .` |
| 4bn | `python3 tools/lint/check_marcatori_conflitto.py .` (marcatori di conflitto su HEAD nei file in coda; WARNING) |
| 4bo | `python3 tools/lint/check_lettori_registro_sessioni.py --root .` (lettori diretti di `memory/active-sessions.yaml` senza `registry_path()`; WARNING) |
| 4bp | `python3 tools/lint/check-agent-reparto.py --root .` (ogni `.claude/agents/*.md` ha `reparto:` tra gli otto reparti; ERROR) |
| 4bq | `python3 tools/lint/check_approvazione_corrente.py --root .` (pagine `approved` cambiate dopo `approved_at:`, WARNING; senza data, INFO) |
| 4br | `python3 tools/lint/check_unit_paths.py --root .` (percorsi del repo citati fra backtick in `.claude/{commands,skills,agents}/` che non esistono, WARNING; perimetro e esenzioni nella docstring) |
| 4bh | `python3 tools/lint/check_evidenza_test_be.py --root .` (regola `lint.kanban.be_test_evidence`, default off) |
| 4bi | `python3 tools/lint/check_tracciabilita_design.py --root .` (chiave `design_traceability`, default off; no-op senza report W1) |
| 4bj | `python3 tools/lint/check-secrets.py --root .` (gitleaks; assente = WARNING NON_VERIFICABILE; ERROR da `required_from` della guardia, vedi `CAPABILITIES.md` §controlli_sicurezza) |
| 2 (solo audit citazioni) | `python3 tools/lint/check-citation-audit.py --root .` (path e `§` delle `[^src: ...]` in `wiki/`; i claim senza fonte `unsourced-claim` restano all'LLM) |
| 4ap | `python3 tools/lint/check-agent-oversize.py --root .` (unita' agenti/skill sopra soglia; WARNING; no-op a `refactor_agent_skills.enabled: false`, `--forza` per misurare) |
| 4ak, 4ah | `python3 tools/lint/check-config-coherence.py --root .` (content_share completo; branch_awareness enum, sotto-flag, mode, manifest; WARNING, 4ah degenere INFO) |
| 4at | `python3 tools/lint/check-capability-ingress.py --root .` (wrapper di `tests/test_fleet_contract.py`, asse 4; ERROR; senza pytest NON VERIFICABILE = WARNING) |
| 4bk | `python3 tools/lint/check-ingest-agent-tools.py --root .` (eccezioni a scadenza in `ingest_agent_tools`) |
| 4bl | `python3 tools/lint/check-settings-paths.py --root .` (legge solo `.claude/settings.json`) |
| 4g | `python3 tools/lint/check-depends-on.py --root .` (depends_on, cicli, code_path, blocked_by dei TSK, blocco `scheduler:`; il drift `## Dependencies` e' solo candidato INFO) |
| 4ai | `python3 tools/lint/check-agent-infrastructure.py --root .` (tool, skill e comandi referenziati dagli agenti; WARNING) |
| 4aj, 4bm | `python3 tools/lint/check-model-tier.py --root .` (`model:` degli agenti contro il registro `models:`; ERROR) |
| 4ad | `python3 tools/lint/check-qa-failure-classification.py --root .` (gate `qa_layer.failure_taxonomy.enabled` e `routing.qa: agent`, default off; WARNING) |
| 4ae | `python3 tools/lint/check-qa-quarantine.py --root .` (gate `qa_layer.flakiness_detection.enabled`, default off; legge `analytics/qa/quarantine.json`, assente = nessun finding dichiarato; WARNING) |
| 4ab-bis | `python3 tools/lint/check-temporal-state.py --root .` (gate `temporal.enabled` e `temporal.state_machine.required_on_xl`, default off; WARNING, INFO per estimate assente) |
| 4aa, 4u, 4s.1 | `python3 tools/lint/check-event-store.py --root .` (legge `analytics/events/*.jsonl`; gate `compression.output.consistency_check.required_on_chain` e `temporal.budget.required_on_wave_close`, default off; store assente = INFO non verificabile; WARNING) |
| 4j | `python3 tools/lint/check_target_tsk.py --root .` (regola `lint.kanban.tsk_target`, default off) |
| 4c | `python3 tools/lint/check-config-topologia.py --root .` (topology, routing e agenti dev; ERROR/WARNING) |
| 4d | `python3 tools/lint/check-config-vcs.py --root .` (`vcs.mode`, `.gitmodules`, `.factory-lock`, ultime 10 voci `develop` con `**VCS mode:**`; ERROR/WARNING) |
| 4e | `python3 tools/lint/check-config-manifest.py --root .` (`raw/.extraction-manifest.json` contro `raw/`, schema `*.kb.json`, collisioni fra adapter; ERROR/WARNING) |
| 4q | `python3 tools/lint/check-task-measurement.py --root .` (TSK done senza `cost_event_log`/`effort_hours`; WARNING, gate `analytics.measurement.required_on_done`) |
| 4w, 4x, 4al | `python3 tools/lint/check-release-governance.py --root .` (schema dei RUN-REPORT in `validation/runs/*/`, evidenza di validazione nel CHANGELOG, GATE-REPORT dichiarati; 4w/4x con `battle_test_gate.enabled`, 4al sempre) |
| 4m | `python3 tools/lint/check-risk-classification.py --root .` (`risk_classification` di EP/US/TSK contro `management/risk-registry.md`; WARNING) |
| 4f | `python3 tools/lint/check-publisher.py --root .` (blocco `kanban_publish`, agente e skill del provider, `external_id` degli artefatti, ultime 10 voci `publish` del log) |
| 4n | `python3 tools/lint/check-fe-granularity.py --root .` (TSK FE con sezione `## DoD FE` grossi e con molti stati; opt-in `fe_correctness.granularity_lint`; WARNING) |
| 4o, 4p | `python3 tools/lint/check-fe-a11y-ux.py --root .` (TSK FE done senza `a11y_status` / `ux_ui_status` verificati; opt-in `a11y.required_on_fe_done`, `ux_ui.required_on_fe_done`; WARNING) |
| 4ac, 4y | `python3 tools/lint/check-fe-ux-report.py --root .` (stesso `generated_by` in design e review; evidenza dei finding non verificabile; opt-in `ux_ui.enabled`; WARNING) |
| 4z | `python3 tools/lint/check-functional-oracle-spec.py --root .` (spec di accettazione referenziata esistente, `kind` nella whitelist di 8; opt-in `fe_correctness.functional_oracle.enabled`; ERROR/WARNING) |

Gli script applicano le regole di queste skill come sono scritte. Exit 0 sempre (il lint
riporta, non blocca); `--strict` da' exit 1 se c'e' almeno un ERROR. `--root <path>` esegue
su un'altra factory o su uno snapshot. Tutti gli altri check restano a lettura.

Le regole dei Check 1, 3, 4 e 4au che variano per factory (campi obbligatori e raccomandati,
severita' del layer, ID duplicati, scope sui soli aperti, orfani per raggiungibilita', campi data)
si dichiarano nel blocco `lint:` di `factory.config.yaml`; senza blocco valgono quelle del master
(`tools/lint/lint_comune.py`, `REGOLE_DEFAULT`). I check della sola factory si aggiungono in
`tools/lint/checks_locali.py` (lista `CHECKS`, script relativo alla radice): il runner li esegue
dopo i propri e l'upgrade non li tocca. La loro documentazione sta in
`.claude/skills/references/lint-checks-locali/<check>.md` (stessa ragione: cartella che il master non ha).

## Ordine di esecuzione consigliato

0. `tools/lint/run-deterministic.py` — i check della tabella qui sopra, in un colpo
1. Check 1 + `lint-checks-wiki-structure.md` — struttura, wikilink, 4ag/4af/4an
2. Check 2 + `lint-checks-citation.md` — citazioni, citation audit, output report
3. Check 3 + `lint-checks-kanban.md` — kanban integrità, 4g/4b/4m
4. Check 4 (coerenza wiki ↔ kanban, corpo kanban)
5. `lint-checks-governance.md` — 4v/4w/4x/4al/4am (sempre)
6. `lint-checks-agent-qa.md` — 4ad/4ae/4ai/4aj (sempre)
7. `lint-checks-config.md` — 4c/4d/4e/4f/4ah/4ak (se flag config attivi)
8. `lint-checks-fe-quality.md` — 4n/4o/4p/4ac/4y/4ao (se flag FE attivi)
9. `lint-checks-compression.md` — 4s/4u/4aa/4ab/4ab-bis (se compression attivo)
10. `lint-checks-oracle-analytics.md` — 4z/4q/4r (se oracle/analytics attivi)
11. `lint-checks-agent-fleet.md` — 4at (sempre) + 4ap (se `refactor_agent_skills.enabled`)
