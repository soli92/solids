---
id: log
type: log
title: Wiki Log
status: draft
created: 2026-06-15
updated: 2026-07-17
---

# Wiki Log

`YYYY-MM-DD HH:MM | <agent> | <operazione> | <target> | <note>`

## Entries

2026-09-08 | docs-dev | upgrade v2.33 → v2.42 | .claude/ + factory.config.yaml + PATTERN.md + CLAUDE.md | 9 delta cumulativi additivi (v2.34..v2.42): Code Intelligence Stack EP-054 (§33), Semantic Purpose Layer EP-055 (§34), Wiki Keeper 2.0 EP-056 (§35), Ponytail Decision Ladder EP-057, MCP Server EP-058, Backport portale-servizi EP-059 (release-manager + tpm-reconcile + deep-functional-probe + statusline-ledger), Fleet Health EP-060 (§36 fleet-doctor + refactor-agent-skills), Session Observability EP-061+EP-062 (§37). Tutti opt-in default off. Backward compat totale v2.33.
2026-06-15 | docs-dev | bootstrap | solids | Factory minimale v2.21 scaffoldata per EP-019 design intelligence run v2.21.0.
2026-06-15 | docs-dev | TSK-001 done | wiki/concepts/design-system-overview.md | Overview scopo + architettura token + theming + consumer.
2026-06-15 | docs-dev | TSK-002 done | wiki/concepts/token-architecture.md | Struttura directory, naming base/semantici, come creare tema, CSS output.
2026-06-15 | docs-dev | TSK-003 done | wiki/concepts/component-inventory.md | Inventario 56 componenti categorizati per tipo.
2026-06-15 | docs-dev | TSK-004 done | design_&_architecture/token-naming-convention.md | Standard naming + critic pass 4 finding (R.N1..R.N4).
2026-06-15 | docs-dev | TSK-005 done | design_&_architecture/a11y-token-audit.md | WCAG AA audit coppie colore: 2 finding a rischio.
2026-06-15 | docs-dev | TSK-006 done | design_&_architecture/ep019-critic-report-solids.md | Critic report globale EP-019 sprint solids.
2026-06-15 | docs-dev | TSK-007 done | design_&_architecture/theme-spec-brutalist.md | Theme spec brutalist: zero radius, zero shadow, max contrast.
2026-07-17 | wiki-keeper | ingest | docs/raw/bonifica-repo-2026-07-17.txt | Bonifica repository 2026-07-17: 4 problemi critici risolti (icone duplicate, import path rotto, git corrotto, adapter Claude Code assente). Commit 87818cc. Pattern factory v2.33 post-bonifica.
2026-07-17 | wiki-keeper | create | wiki/incidents/bonifica-2026-07-17.md | Incident report bonifica: 4 incidenti, 18 artefatti prodotti, rischi residui. Status: closed.
2026-07-17 | wiki-keeper | create | wiki/decisions/da-001-icon-source-of-truth.md | DA-001: conservare glyphs-themed.tsx come source of truth icone tematiche.
2026-07-17 | wiki-keeper | create | wiki/decisions/da-002-icons-bridge-pattern.md | DA-002: bridge src/lib/icons/index.ts per compatibilita' registry shadcn.
2026-07-17 | wiki-keeper | create | wiki/decisions/da-003-gitignore-root-anchored.md | DA-003: pattern /solids/ root-anchored per non ignorare registry/solids/.
2026-07-17 | wiki-keeper | create | wiki/decisions/da-004-claude-worktrees-gitignored.md | DA-004: .claude/worktrees/ gitignored (checkout isolati Claude Code).
2026-07-17 | wiki-keeper | update | wiki/entities/soli-frames.md | Arricchita con frontmatter completo, descrizione piattaforma, flusso dispatch, invarianti R.CS1..R.CS4, stato factory solids.
2026-07-17 | wiki-keeper | update | wiki/index.md | Aggiunte sezioni Entities, Runbooks, Decisions, Incidents con tutti i riferimenti.
2026-07-17 | wiki-keeper | update | wiki/log.md | Aggiornato updated date + aggiunte entry ingest 2026-07-17.
2026-07-17 | wiki-keeper | ingest | docs/raw/analisi-repository-2026-07-17.txt | Analisi repository 2026-07-17: struttura docs/, 8 finding consistency check factory, mappa conoscenza emersa. Nuove pagine concept + gaps aperti.
2026-07-17 | wiki-keeper | create | wiki/concepts/design-principles.md | 6 principi SoliDS da principles.mdx (Token-first, Semantic over visual, Framework agnostic, SSOT, Progressive adoption, A11y by default). Status: draft.
2026-07-17 | wiki-keeper | create | wiki/concepts/icon-system.md | Sistema icone post-bonifica: SolidsIcon wrapper, glyphs/glyphs-themed, bridge @/lib/icons, icone tematiche, registry shadcn. Status: draft.
2026-07-17 | wiki-keeper | create | wiki/concepts/brand-assets.md | Brand assets docs/brand-assets/: soli-icons, soli-category-icons, workspace-icons, workspace-icons-normalized. Status: draft.
2026-07-17 | wiki-keeper | create | wiki/concepts/docs-structure.md | Anatomia docs/: foundations MDX (8 file), pipeline raw/inbox, roadmap stato corrente, doc root-level. Status: draft.
2026-07-17 | wiki-keeper | create | wiki/gaps.md | 5 gap aperti da analisi-repository-2026-07-17 (design_&_architecture/ misplaced, AI_LOG.md, AGENTS.md, MDX non ingested, registry/shadcn docs). 2 finding gia' risolti documentati.
2026-07-17 | wiki-keeper | update | wiki/index.md | Aggiunte 4 nuove pagine concepts (design-principles, icon-system, brand-assets, docs-structure).
2026-07-17 | wiki-keeper | ingest | AI_LOG.md | Storico 58 commit sviluppo AI-assisted: 5 fasi, decisioni architetturali, problemi risolti, pattern ricorrenti, integrazione soli-prof.
2026-07-17 | wiki-keeper | create | wiki/concepts/development-history.md | Storico sviluppo SoliDS: 5 fasi (token/shadcn bridge, registry/Storybook, kit UI/temi, Turbopack/steampunk, a11y/font/test), debiti tecnici, commit notevoli. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/registry-model-1.md | Architettura registry Model 1: flusso consumer, namespace @solids, blocchi shadcn CLI, workflow manutentori, alternative senza namespace.
2026-07-17 | wiki-keeper | create | wiki/concepts/registry-model-1.md | Registry Model 1: setup CSS/Tailwind/shadcn, blocchi @solids/solids-ui, build registry, sync-registry.mjs. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/shadcn-integration.md | Guida integrazione shadcn/ui: compatibility layer shadcn.css, setup Next.js, temi data-theme, token CSS variables, mapping shadcn vars, utility sd-*.
2026-07-17 | wiki-keeper | create | wiki/concepts/shadcn-integration.md | Integrazione shadcn/ui: setup rapido, 12 temi, solo-variables mode, mapping shadcn→SoliDS, classi utility. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/roadmap.mdx | Roadmap: stato attuale (token, test, CSS pipeline, Storybook, registry), prossimi step, visione DS.
2026-07-17 | wiki-keeper | create | wiki/concepts/roadmap.md | Roadmap SoliDS: completato (token, pipeline CSS, Storybook, registry shadcn), prossimi step a11y/framework/stories. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/typography.mdx | Tipografia: famiglie semantiche --sd-font-*, font per tutti i 12 temi, scale dimensioni/pesi, utility CSS.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/typography.md | Typography foundations: token --sd-font-*, font per tema (Inter/DM Sans/JetBrains default, Source Serif 4/Cinzel fantasy, ecc.), CDN Google Fonts. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/spacing.mdx | Spacing: scala numerica --sd-space-0..64, alias semantici, regole fondamentali.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/spacing.md | Spacing foundations: scala --sd-space-1 (4px) ... --sd-space-6 (24px), alias semantici, regole anti-arbitrary. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/colors.mdx | Colors: catalogo token semantico completo (text, bg, border, intent, icon, brand).
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/colors.md | Colors foundations: catalogo token semantico per gruppo (text, background, border, intent, icon, componenti). Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/radius.mdx | Radius: token --sd-radius-none..full, valori per tema, utility CSS, linee guida.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/radius.md | Border Radius foundations: token --sd-radius-*, valori --sd-radius-md per tema (4px cyberpunk/sasuke → 12px light/dark), utility. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/tokens.mdx | Tokens pipeline: struttura JSON (base/semantic/themes), ordine import CSS (variables→themes→shadcn→base→utilities), token motion MD3.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/tokens.md | Tokens pipeline: struttura dist/tokens/tokens.json, pipeline CSS 5-step, token easing/duration MD3. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/themes.mdx | Themes: 12 temi, token chiave per ciascuno (text/bg/primary/font/radius), attivazione data-theme, Tailwind dark:, CDN font.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/themes.md | Themes foundations: 12 temi con token chiave esatti, attivazione data-theme, comportamento prefers-color-scheme, CDN font. Status: draft.
2026-07-17 | wiki-keeper | ingest | docs/foundations/accessibility-and-motion.mdx | A11y e motion: WCAG 2.2/MD3/HIG, focus visibile, reduced-motion, touch target 44px, utility .sd-min-touch-target/.sd-link/.sd-transition-emphasized.
2026-07-17 | wiki-keeper | create | wiki/concepts/foundations/accessibility-and-motion.md | A11y e Motion foundations: token layout.touch-target-min, utility motion, tabella riferimenti repo. Status: draft.
2026-07-17 | wiki-keeper | integrate | wiki/concepts/icon-system.md | Integrati docs/foundations/icons.mdx: px esatti size (16/20/24/32), gallery 24 icone base, tutti i componenti brand pack (mono/gold/theme-aware), custom icon pattern, esempi themed icons.
2026-07-17 | wiki-keeper | integrate | wiki/concepts/design-principles.md | Integrati docs/principles.mdx: testo autoritativo diretto per tutti e 6 i principi, riferimento a WCAG/MD3/HIG per principio A11y.
2026-07-17 | wiki-keeper | update | wiki/index.md | Aggiunte 4 nuove pagine concepts (development-history, registry-model-1, shadcn-integration, roadmap) + sezione Concepts/Foundations con 7 pagine. Aggiornata lista sources frontmatter.
2026-07-17 | wiki-keeper | close-gap | wiki/gaps.md | Chiusi: GAP-002 (AI_LOG.md ingested → development-history.md), GAP-004 (MDX foundations ingested), GAP-005 (registry-model-1.md + shadcn-integration.md ingested).

## [2026-11-11] upgrade | factory 2.42 → 2.45 (+ EP-090 dal branch feat/ep-090-mestiere-ui del master)

- **entry_type**: upgrade
- **trigger**: richiesta del maintainer: aggiornare all'ultima versione e abilitare le capability per testare EP-090
- **sources**: `tools/factory-upgrade-apply.py --meta-source <master>` (COPY 793, REPLACE 5, CONFLICT 148); backup `.factory-upgrade-backup/2.42-to-2.45-20261111-1511/`
- **files touched**: `.claude/`, `tools/`, `schemas/`, `adapters/cursor/templates/`, `PATTERN*.md`, `factory.config.yaml`
- **note**: i 150 conflitti NON erano personalizzazioni: 76 versioni upstream vecchie (blob presenti nella storia del master) e 74 conversioni Cursor dello scaffold v2.33 (`mdc:.cursor/...` dentro `.claude/`). Sostituiti dal master, originali in `conflitti/` del backup. Righe locali del PATTERN (40): testo upstream v2.27-v2.37, nessuna nota propria. Re-dry-run: COPY 0 REPLACE 0 CONFLICT 0. Accese: `topology: custom`, `ui_craft.*`, `code_quality.enabled`, `fe_correctness.functional_oracle.enabled`, `prototyping.enabled` + `variants: 3`. 6 ERROR di lint preesistenti (wiki content-share, EP-001).

## [2026-11-11] review | test delle capability EP-090 su soli-ds

- **entry_type**: review
- **trigger**: test delle capability di EP-090 del master sul design system
- **sources**: `code_quality/reports/motion-review-2026-11-11.md`, `code_quality/worst-case/2026-11-11-lista-membri/`, `output/prototypes/toast-notifica/index.html`
- **files touched**: `src/stories/lista-membri.{stories.tsx,fixtures.ts}`, report e screenshot in `code_quality/`, prototipo in `output/`, `vendor/`, correzioni del master alle skill EP-090
- **note**: proposte non applicate, sono decisioni di design. Motion: 23 finding (focus animato su ogni Tab, reduced-motion che azzera tutto, `origin-top-center` e `animate-caret-blink` senza CSS, `animate-in` con `ease` di default). Caso peggiore: 9 rotture (AvatarImage senza `object-cover`, email che esce a zoom 200%, troncamento silenzioso, badge a capo, nome mancante, iniziali con emoji, BiDi, 1284 righe senza virtualizzazione, plurale). Varianti del toast: Quieta / Pila / Banner, la scelta e' umana.

## [2026-11-13] upgrade | factory 2.45 → 2.46

- **entry_type**: upgrade
- **trigger**: richiesta del maintainer di aggiornare la flotta dopo EP-096 del master (perimetro unico installer/upgrade)
- **sources**: `tools/factory-upgrade-apply.py --prune-meta-only` dal master (main 6b0c0575 + fix/upgrade-gitattributes); classificazione dei CONFLICT per impronta git contro `git rev-list --all --objects` del master
- **files touched**: PATTERN.md e moduli (replace), 27 file di `.claude/` e `adapters/cursor/templates/` e `tools/tests/test_verify_vendor_multi.py` sostituiti dal master (tutti versioni storiche del master, nessuna personalizzazione; originali in `.factory-upgrade-backup/`), nuovi `tools/factory_scope.py`, `tools/tests/test_factory_scope.py`, `CAPABILITIES.md` per derivata, `.gitattributes`, `analytics/` (file di framework), rimossi `.claude/commands/release.md` e `tools/tests/test_installer.py` (solo meta-framework), `factory.config.yaml`
- **note**: in `factory.config.yaml` il blocco `factory:` diventa `project:` (lo schema e `smlib.factory_name` leggono `project.name`: prima il nome non si leggeva) e si toglie `wiki_purpose:` (chiave inesistente nel master, spenta, nessun lettore). Prima falliva `test_config_schema_coverage` anche su main; ora `pytest tools/tests` → 1174 passed, 25 skipped. Il driver di merge di `wiki/log.md` si registra in locale con `python3 tools/vcs/install_factory_hooks.py`.

## [2026-11-26] ingest | raw/2026-11-26-material-design-novita-2026.md

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest del report sulle novita' di Material Design (M3 Expressive) prima del confronto con i token di soli-ds
- **sources**: `raw/2026-11-26-material-design-novita-2026.md`
- **files touched**: creati `wiki/sources/material-design-novita-2026-11-26.md` e `wiki/concepts/material-3-expressive-2026.md`; aggiunti rimandi e note «M3 pre-Expressive» (sezioni Aggiornamenti) in `wiki/concepts/foundations/{spacing,radius,accessibility-and-motion,tokens,typography}.md` e `wiki/concepts/design-principles.md`; `wiki/gaps.md` (GAP-006..GAP-009 aperti); `wiki/index.md`
- **note**: nessun valore di token modificato, il refactor del codice non e' fatto. Gap aperti dagli scarti della sezione 9 (motion durata+easing vs molle, raggi, spaziatura, breakpoint). La sorgente dichiara la sezione 9 «non verificata a fondo»; il target 48 vs 44px (GAP-008) e' un'osservazione aggiunta dal keeper, non della sorgente. `wiki/purpose.md` descrive il meta-framework, non soli-ds: non applicato come contesto.

## [2026-11-26] develop | EP-002 US-002: token Material 3 Expressive additivi (TSK-008..013)

- **entry_type**: develop
- **trigger**: richiesta del maintainer di allineare soli-ds alle direttive M3 Expressive dopo l'ingest del report
- **sources**: `raw/2026-11-26-material-design-novita-2026.md`; tabella ufficiale molla→curva per il web e scala corner lette da m3.material.io/styles/motion/overview/specs e /styles/shape/corner-radius-scale
- **files touched (dichiarati)**: `src/tokens/base.json` (measurement, breakpoint, motion, layout.touch-target-material), `src/tokens/semantic.json` (corner, motion.spring), `src/tokens/themes/*.json` (12 temi, blocco corner), `scripts/build.mjs` (blocco `[data-motion="standard"]`), `src/css/utilities.css` (.sd-motion*, .sd-corner-*, .sd-touch-target-material), `src/css/tailwind.css` (ease-sd-*, @theme breakpoint), `scripts/tokens-sanity.mjs`, `docs/foundations/{spacing,radius,accessibility-and-motion,tokens}.mdx`, `management/kanban/EP-002-*`, `management/kanban/sprint.md`
- **verifica**: dist confrontato con la fotografia pre-modifica (0 righe rimosse, 0 token cambiati, 192 aggiunti); `npm run test:tokens` con i nuovi controlli M3, mutazione rossa (corner light 30px → FAIL); Chromium sul CSS generato (schema expressive/standard, corner per tema, 48px, reduced motion); `@tailwindcss/node` compila medium:/expanded:/large:/extra-large: e ease-sd-*; `npm test` exit 0
- **note**: tutto additivo, release minor. Restano decisioni del maintainer (breaking, 3.0.0): default `.sd-transition*` sulle molle, `--sd-radius-2xl/3xl` 20/24 → 28/32, target 44 → 48. Preset Tailwind v3 non toccato (legacy). Non coperti: typography emphasized (15 stili), layout scaffold come componenti
- **rilascio**: `@soli92/solids@2.1.0` pubblicata su npm (dist-tag latest) e GitHub Release v2.1.0 dal run Release 45818317065 sul commit 7d8071c, su autorizzazione del maintainer

## [2026-11-26] develop | EP-002 US-003: default allineati a M3 Expressive, rilascio 3.0.0 (TSK-014..017)

- **entry_type**: develop
- **trigger**: decisione del maintainer: eseguire in una major le tre «Decisioni aperte» di US-002
- **files touched (dichiarati)**: `src/tokens/base.json`, `src/tokens/semantic.json`, `src/tokens/themes/*.json` (radius 2xl/3xl per tema, touch target 48), `src/css/utilities.css` (.sd-transition*, .sd-link, .sd-min-touch-target), `src/css/base.css` (curva unica con reduced motion), `scripts/tokens-sanity.mjs`, `README.md` (migrazione 2.x → 3.0), `docs/foundations/{radius,accessibility-and-motion,tokens}.mdx`, kanban US-003 e TSK-014..017, EP-002 chiusa
- **verifica**: diff del dist contro la 2.1.0 limitato ai tre cambi; `tokens-sanity` con mutazione rossa; Chromium (raggi per tema, 48px, curve delle transizioni, schema standard, reduced motion); `npm test` exit 0
- **difetto trovato**: con reduced motion il colore ereditava la curva spatial con overshoot (anche `.sd-motion*` in 2.1.0); corretto in `base.css`
- **rilascio**: `@soli92/solids@3.0.0` su npm (latest) e GitHub Release v3.0.0 dal run Release 45820336531 sul commit e119b5a, su decisione del maintainer
- **note**: restano GAP-010 (typography emphasized, scaffold come componenti) e GAP-011 (overlay di `tailwind.css` ancora su `--sd-easing-ease-out`)

## [2026-11-26] develop | EP-003: scala tipografica M3, scaffold, overlay sulle molle (TSK-018..020)

- **entry_type**: develop
- **trigger**: richiesta del maintainer di chiudere GAP-010 e GAP-011
- **sources**: `TypeScaleTokens.kt` di Compose Material 3 (androidx-main), perche' m3.material.io carica i token da un servizio non leggibile; pagine m3.material.io su scaffold, breakpoint e applying type
- **files touched (dichiarati)**: `src/tokens/base.json` (typescale), `src/css/utilities.css` (type scale, scaffold), `src/css/tailwind.css` (overlay, accordion), `src/css/base.css` (`--tw-ease` con reduced motion), `scripts/tokens-sanity.mjs`, `docs/foundations/{typography,layout,accessibility-and-motion}.mdx`, `README.md`, kanban EP-003 (US-004..006, TSK-018..020)
- **verifica**: diff del dist contro la 3.0.0; `tokens-sanity` con due mutazioni rosse (peso emphasized, curva di uscita); Chromium a 400/900/1700px (scaffold, visibilita' per breakpoint, tipografia, variabili degli overlay); `npm test` exit 0 con la pagina Storybook «Layout scaffold»
- **difetto trovato**: le utility tipografiche leggevano `--sd-typescale-*-font`, risolto su `:root`, quindi un `[data-theme]` annidato non cambiava font (fantasy restava DM Sans); ora leggono `--sd-font-heading`/`--sd-font-body`, coperto da `tokens-sanity`
- **note**: commit c0a1ee2 non ancora pushato (il push pubblica la 3.1.0 su npm: in attesa del maintainer). Residui in GAP-012: language height, drag handle, levitate, reflow

## [2026-11-26] develop | EP-004: language height, drag handle, levitate, reflow (TSK-021, GAP-012)

- **entry_type**: develop
- **trigger**: richiesta del maintainer di chiudere GAP-012
- **files touched (dichiarati)**: `src/scaffold/{pane-resize,index}.ts` (nuovo export `./scaffold` con tipi), `scripts/build.mjs` (transpile + dichiarazioni), `package.json` (export, `test:scaffold`), `src/tokens/base.json` (`language-height`), `src/css/utilities.css`, `scripts/{tokens-sanity,scaffold-test}.mjs`, `docs/foundations/{layout,typography}.mdx`, `README.md`, kanban EP-004
- **verifica**: `test:scaffold` sulla logica pura dal dist (due attese sbagliate nel test, corrette: 385 e 386 sono fuori soglia da entrambe le larghezze); `tokens-sanity`; Chromium via HTTP locale (interlinea per lingua, tastiera, trascinamento con aggancio 405 → 412, persistenza dopo reload, focus del dialog, adaptive e reflow a 400/700/900/1300px); `npm test` exit 0; dist contro la 3.1.0: cambiano solo le 30 line-height `.sd-type-*`, identiche per il latino
- **note**: commit 1bbdc50 non pushato in attesa del maintainer (rilascio 3.2.0). Residui in GAP-013

## [2026-11-26] develop | EP-005: interlinee M3 ufficiali, scaffold React, difetti dalla plancia (TSK-022, TSK-023)

- **entry_type**: develop
- **trigger**: richiesta del maintainer di chiudere GAP-013; difetti segnalati dalla sessione della plancia del master adottando soli-ds 3.1.0 (LICENSE vuoto, contrasto dei colori di stato e di border-strong)
- **sources**: database token di Material caricato da m3.material.io (`_dsm/data/dsdb-m3/2026-11-19_06-20-01/TYPOGRAPHY.*.json`), trovato registrando le richieste di rete della pagina: smentisce che i valori per categoria non fossero leggibili
- **files touched (dichiarati)**: commit e2a9fa3 (base.json typescale-language, utilities.css, scaffold.tsx, lib/pane-resize.ts, storia, registry, sync-registry, tokens-sanity, docs typography/layout) e 083c9a0 (LICENSE, semantic.json e 12 temi con intent-*-text e border-strong, tailwind.css, docs colors); kanban EP-005
- **verifica**: `tokens-sanity` (tabella ufficiale 15×4, contrasto calcolato in JS su 12 temi, LICENSE); `tsc --noEmit` sui file nuovi; storia React in Chromium (400/900/1700px, tastiera, nessun errore); `npm test` exit 0; dei token cambiano solo i tre `border-strong` (le righe `info-border` solo per la virgola)
- **difetto trovato in verifica**: in reflow verticale il pannello ridimensionabile aveva altezza fissa 360px (presente in 3.2.0), corretto
- **rilascio**: `@soli92/solids@3.3.0` dal run Release 45850855036, su autorizzazione del maintainer

## [2026-11-27] develop | EP-006: spessori di bordo e anello di focus M3 (TSK-024)

- **entry_type**: develop
- **trigger**: richiesta della plancia del master (usava `--sd-measurement-space25/50` per i bordi); decisione del maintainer del 27/11: anello di focus a 3px come M3
- **sources**: DSDB di m3.material.io (`TOKEN_TABLE`): `md.comp.button.*.outlined.outline.width` 1/2/3dp, `md.sys.state.focus-indicator.thickness` 3dp e `outer-offset` 2dp
- **files touched (dichiarati)**: commit 8ef7cfe (base.json border-width e focus-indicator, utilities.css, base.css, tokens-sanity, docs tokens e accessibility-and-motion, README); kanban EP-006 (US-010, TSK-024), sprint.md
- **verifica**: `tokens-sanity` (valori e nessuno spessore scritto a mano); `npm test` exit 0; Chromium contro il pacchetto 3.3.0 scaricato da npm: bordi identici, cambiano solo l'anello di focus (2 → 3px) e l'anello interno della maniglia dello scaffold (2 → 3px)
- **note**: sospeso il 26/11 sera su branch locale, ripreso e chiuso il 27/11; il commit wip e' stato sostituito da 8ef7cfe. Rilascio 3.4.0 in attesa dell'ok al push
[2026-12-02 12:24] ux-ui-review src/ → conditional
[2026-12-02 12:40] ux-ui-design solids-m3-expressive (brief: review 12-24) → wireframe
[2026-12-02 14:32] ux-ui-review http://localhost:6107 (storybook solids-m3 iter2) → conditional

## [2026-12-02] develop | EP-007: Material 3 Expressive sul modello shadcn (US-011..US-016)

- **entry_type**: develop
- **trigger**: review UX/UI 2026-12-02 (F-01..F-15, iter 2 N-01..N-13, entrambe conditional); decisioni del maintainer: M3 Expressive sul modello shadcn, rilascio 4.0.0, AA su 12 temi
- **sources**: `code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md`, `.../uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md`, `design/m3-expressive/{spec,implementation-brief}.md`
- **pagine wiki**: create `concepts/m3-expressive-shadcn.md`, `decisions/da-005-m3-expressive-sul-modello-shadcn.md`, `da-006-rilascio-4-0-0-cambi-di-default.md`, `da-007-aa-su-12-temi.md`; aggiornate `index.md`, `gaps.md`, `concepts/material-3-expressive-2026.md`, `concepts/component-inventory.md`
- **gap**: GAP-016 registrato chiuso (F-01..F-15, N-01..N-13 corretti), GAP-017 aperto (OQ-2..OQ-5, N-06, N-10, N-12, F-12/F-13 residui)
- **note**: rilascio 4.0.0 in attesa del maintainer; guida di migrazione 3.x → 4.0 da scrivere

## [2026-12-02] ingest | GAP-017: F-12 e F-13 residui resi voci esplicite

- **entry_type**: ingest
- **trigger**: decisione dell'utente (2026-12-02) di tracciare i residui F-12/F-13 della review iter 2 in GAP-017
- **sources**: `code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md` (F-12 parziale, F-13 parziale)
- **pagine wiki**: aggiornata `gaps.md` (GAP-017 voci 5 e 6 esplicitate, nessun duplicato)
- **gap**: GAP-017 resta APERTO

## [2026-12-02] ingest | Guida di migrazione 3.x → 4.0 redatta

- **entry_type**: ingest
- **trigger**: richiesta del maintainer (2026-12-02): registrare che la guida di migrazione 3.x → 4.0 e' stata scritta
- **sources**: `docs/migration-4.0.mdx`, `README.md` (sezione «Migrazione 3.x → 4.0»), `.storybook/main.ts` (`remark-gfm` 4.0.1 nell'addon docs; prima le tabelle Markdown di `docs/**/*.mdx` erano mostrate come testo grezzo)
- **pagine wiki**: aggiornate `gaps.md` (GAP-017 voce 8 risolta, le altre invariate) e `decisions/da-006-rilascio-4-0-0-cambi-di-default.md` (riga «Conseguenze» sulla guida, ora con rimando)
- **gap**: GAP-017 resta APERTO (voci 1-7 ancora aperte)

## [2026-12-03] upgrade | factory 2.46 → 2.50

- **entry_type**: upgrade
- **trigger**: richiesta del maintainer (coordinata dalla sessione del master): aggiornare solids alla v2.50.0
- **sources**: `tools/factory-upgrade-apply.py --apply` dal master al tag `v2.50.0` (6caa07c0); delta cumulativi 2.47, 2.48, 2.49, 2.50; backup `.factory-upgrade-backup/2.46-to-2.50-20261203-1241/` (ignorato)
- **files touched**: COPY 456 (agenti security-interpreter e storage-operator, comandi security-scan, storage, minio, wiki-correct, review-vocale, check 4bi/4bn-4bq, strumenti di lint, test, plancia), STALE 323 sostituiti dal master (mai toccati dalla factory), REPLACE `PATTERN.md`, `PATTERN-runtime.md`, `PATTERN-governance.md`; `factory.config.yaml` (blocchi nuovi tutti spenti: grafo_conoscenza, design_traceability, object_storage_access, secrets_guard, scanner_identity, security_scan, suppression_check, ingest_agent_tools, settings_paths_check; chiavi annidate nuove in a11y, ux_ui, analytics, voice_channel, visual_channel), `.gitignore` (+51 voci, fra cui `security/reports/`)
- **note**: CONFLICT 0. ENTRAMBI 1 (`tools/tests/test_factory_scope.py`): il file della factory era identico alla base, presa la versione del master (uguale alla proposta di merge-file). Righe locali del PATTERN: PATTERN.md e PATTERN-runtime.md identici a v2.46.0 (nessuna nota propria); le 2 di PATTERN-governance.md (link resi testo) coincidono col testo v2.50. Indice: i file di `code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/` restano tracciati (il `.gitignore` del master li ignora; `git rm --cached` non eseguito, decisione del maintainer). Lint kanban `--strict`: 4 ERROR preesistenti, identici su origin/main prima dell'upgrade (layer qa in TSK-013/017, campi mancanti in EP-001/US-001). Coerenza versioni OK, lettori del registro sessioni OK. Il CHANGELOG npm (release-please) non e' toccato.

## [2026-12-03] lint | kanban: 4 ERROR di check-kanban-integrity corretti

- **entry_type**: lint
- **trigger**: richiesta del maintainer dopo l'upgrade a 2.50 (4 ERROR preesistenti di `check-kanban-integrity.py --strict`)
- **files touched**: TSK-013 e TSK-017 `layer: qa` → `fe` (come gli altri TSK di test, TSK-018 e TSK-021; `routing:` dichiara solo docs e fe); EP-001 `priority: P1`, `confidence: medium`; US-001 `role`, `priority: P1`, `wiki_page: wiki/design/ep019-critic-report-solids.md`
- **note**: lint `--strict` 0 ERROR, 0 WARNING (restano 5 INFO sui chiusi senza campi). Stato di EP-001/US-001 (`in-progress`) non toccato.

## [2026-12-03] promote | EP-001 e US-001 chiuse

- **entry_type**: promote
- **trigger**: richiesta del maintainer (2026-12-03)
- **files touched**: `EP-001.md`, `US-001.md`: `status: in-progress` → `done`, `started_at`/`closed_at: 2026-06-15`
- **note**: stato derivato dai TSK: TSK-001..TSK-007 tutti `done`, US-001 senza tabella AC. Date di lavoro dalle righe del 2026-06-15 di questo log, non dalla data di registrazione. Lint `--strict` 0 ERROR, Check 4be OK.

## [2026-12-03 10:27] ingest | 12 report di ricerca sul logo (raw/2026-12-03-logo-*.md)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest dei 12 report `type: research-report` come base di conoscenza per il rifacimento del logo di SoliDS (oggi coincidente col marchio personale «soli»); il protocollo di creazione del logo e' il passo successivo, non incluso
- **sources**: `raw/2026-12-03-logo-audit-logo-attuale.md`, `-chermayeff-geismar-haviv.md`, `-paul-rand-maestri.md`, `-processo-wheeler-airey.md`, `-bierut-pentagram-sistemi.md`, `-costruzione-geometria-ottica.md`, `-responsive-piccole-dimensioni.md`, `-linee-guida-piattaforme.md`, `-tutela-marchio.md`, `-logotipo-tipografia.md`, `-ricerca-accademica-valutazione.md`, `-brand-guidelines-consegna-svg.md`
- **pagine wiki create**: 12 `sources/logo-*.md` (una per report); 10 `concepts/logo-*.md` (`logo-criteri-buon-logo`, `logo-processo-design`, `logo-costruzione-geometrica-vettoriale`, `logo-responsive-varianti-favicon`, `logo-vincoli-piattaforme`, `logo-logotipo-tipografia`, `logo-sistema-fisso-vs-flessibile`, `logo-linee-guida-consegna-svg-react`, `logo-valutazione-e-test`, `logo-tutela-marchio-licenze`); 4 `entities/` (`chermayeff-geismar-haviv`, `paul-rand`, `pentagram`, `euipo`); `syntheses/logo-indice.md` (indice del tema, indicazioni operative, conflitti C1-C17); tutte `status: draft`
- **pagine wiki aggiornate**: `concepts/brand-assets.md` (sezione `## Aggiornamenti (v2026-12-03)`: SVG ricalcati, viewBox non quadrati, manifest con taglie errate, correzione dell'affermazione sulle versioni «theme-aware»; citato l'audit); `index.md`; `gaps.md`
- **gap**: aperti GAP-018 (ricerca di anteriorita' su «soli»/«SoliDS» da fare a mano), GAP-019 (rifacimento asset), GAP-020 (fonti primarie non lette), GAP-021 (citazioni da riverificare), GAP-022 (specifiche di piattaforma non verificate), GAP-023 (carattere di partenza e grafia), GAP-024 (evidenza accademica parziale), GAP-025 (tutela: IA, marchio di fatto, EULA font, policy fork), GAP-026 (decisioni di progetto non risolte dalle fonti)
- **note**: Fase 1 non delegata a `wiki-keeper-worker` (nessuno strumento di lancio sub-agent disponibile in questa sessione): lettura e analisi dei 12 raw fatte direttamente dal keeper; il merge di Fase 1.bis e' nei conflitti C1-C17 di `syntheses/logo-indice.md`. Mantenuti i marcatori [F]/[I] dei report e i «non verificata»; citazioni dei report da ricontrollare sull'originale (GAP-021). Pagine con titolo omonimo source/concept (`logo-logotipo-tipografia`): link qualificati con `sources/` o `concepts/`. Nessuna modifica a `raw/`, `src/`, `registry/`. `wiki/purpose.md` descrive il meta-framework, non SoliDS: non applicato come contesto. Non e' consulenza legale (tutela del marchio). Se attivo `wiki_search`, reindex consigliato (`/wiki-search reindex`).

## [2026-12-03 10:45] ingest | raw/2026-12-03-logo-decisioni-brand.md (DA-008)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest del registro di decisione sul nuovo logo (D1 ambito, D2 struttura, adozione del protocollo `.claude/skills/logo-creation-protocol.md`, draft)
- **sources**: `raw/2026-12-03-logo-decisioni-brand.md`
- **pagine wiki create**: `decisions/da-008-marchio-personale-soli-tre-forme.md` (accepted; interpretazione «simbolo = monogramma» marcata [I] da confermare; dato di contrasto dell'oro `#a77b00`), `sources/logo-decisioni-brand.md` (draft)
- **pagine wiki aggiornate**: `syntheses/logo-indice.md` (Aggiornamenti: C3 chiuso per SoliDS, protocollo esistente, correzione §7), `concepts/logo-sistema-fisso-vs-flessibile.md` e `concepts/logo-logotipo-tipografia.md` (rimando breve a DA-008), `concepts/brand-assets.md` (contrasto dell'oro), `index.md`, `gaps.md`
- **gap**: GAP-026 PARZIALMENTE RISOLTO (ambito e struttura da DA-008; restano astratto/figurativo, descrittivita', numero di proposte, valori numerici, variante per tema, regola di contrasto, modello di licenza); GAP-023 (grafia «soli»/«Soli») resta APERTO
- **note**: citazioni dell'autore trascritte alla lettera. Il file della skill non e' stato riletto, citato solo come riassunto nel raw. Nessuna modifica a `raw/`, `src/`, `registry/`, `.claude/`. Se attivo `wiki_search`, reindex consigliato.

## [2026-12-03 14:18] ingest | raw/2026-12-03-logo-decisioni-brand.md (grafia «Soli», chiude GAP-023)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest incrementale della sezione «Aggiornamenti (v2026-12-03)» (grafia «Soli», decisa dall'autore)
- **sources**: `raw/2026-12-03-logo-decisioni-brand.md` §Aggiornamenti (v2026-12-03)
- **pagine wiki aggiornate**: `gaps.md` (GAP-023 RISOLTO; nota in GAP-026), `decisions/da-008-marchio-personale-soli-tre-forme.md`, `concepts/logo-logotipo-tipografia.md`, `concepts/brand-assets.md` (sezioni Aggiornamenti, non distruttive)
- **gap**: GAP-023 RISOLTO (grafia «Soli»; carattere: lettere ridisegnate, DM Sans/Archivo OFL solo riferimento, conferma al G3 formale); rischio omonimia Google Project Soli (C13) da verificare in F4
- **note**: allineate anche `sources/logo-decisioni-brand.md`, `sources/logo-logotipo-tipografia.md` e `syntheses/logo-indice.md` (sezioni Aggiornamenti). Nessuna modifica a `raw/`, `src/`, `registry/`, `design/`.

## [2026-12-03 17:30] ingest | raw/2026-12-03-logo-adozione-marchio-v1.md (DA-009)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest del registro di adozione del marchio «Soli» v1.0.0 (F0-F5 chiuse)
- **sources**: `raw/2026-12-03-logo-adozione-marchio-v1.md`
- **pagine wiki create**: `decisions/da-009-adozione-marchio-soli-v1.md` (accepted), `sources/logo-adozione-marchio-v1.md` (draft)
- **pagine wiki aggiornate**: `concepts/brand-assets.md`, `decisions/da-008-marchio-personale-soli-tre-forme.md`, `syntheses/logo-indice.md`, `gaps.md` (note in GAP-026, GAP-018, GAP-019), `index.md` (sezioni Aggiornamenti, non distruttive)
- **gap**: GAP-026 ancora PARZIALMENTE RISOLTO (valori per dimensione minima, overshoot, zona sicura; aperti licenza del marchio e variante per tema); GAP-018 APERTO (rischio accettato); GAP-019 APERTO fino a G6
- **note**: contrasti e misure dichiarati dalla fonte, non ricalcolati. Nessuna modifica a `raw/`, `src/`, `registry/`, `design/`. Se attivo `wiki_search`, reindex consigliato.

## [2026-12-03 18:45] ingest | raw/2026-12-03-logo-linee-guida-e-integrazione.md (linee guida logo, F6, G6)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest delle linee guida del marchio «Soli» v1, integrazione F6 e verifiche G6
- **sources**: `raw/2026-12-03-logo-linee-guida-e-integrazione.md`
- **pagine wiki create**: `concepts/logo-linee-guida-soli-v1.md` (draft), `sources/logo-linee-guida-integrazione.md` (draft)
- **pagine wiki aggiornate**: `gaps.md` (GAP-019 CHIUSO; nota in GAP-026), `decisions/da-009-adozione-marchio-soli-v1.md`, `concepts/brand-assets.md`, `syntheses/logo-indice.md`, `sources/logo-adozione-marchio-v1.md`, `index.md` (sezioni Aggiornamenti, non distruttive)
- **gap**: GAP-019 CHIUSO (controlli manuali residui: favicon in browser reale, README dopo il merge, avatar, conferma licenza); GAP-026 ancora PARZIALMENTE RISOLTO (variante per tema applicata; licenza del marchio aperta); GAP-018 APERTO
- **note**: esiti delle verifiche e misure dichiarati dalla fonte, non rieseguiti. Nessuna modifica a `raw/`, `src/`, `registry/`, `design/`. Se attivo `wiki_search`, reindex consigliato.

## [2026-12-03 19:20] ingest | raw/2026-12-03-logo-linee-guida-e-integrazione.md (minor G6 risolti)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest incrementale della sezione «Aggiornamenti (v2026-12-03, minor G6 risolti)»
- **sources**: `raw/2026-12-03-logo-linee-guida-e-integrazione.md` §Aggiornamenti (v2026-12-03, minor G6 risolti)
- **pagine wiki aggiornate**: `concepts/logo-linee-guida-soli-v1.md` (sezione Aggiornamenti: small alla taglia nativa, sfondi Fantasy 3,63 / 3,11 / 4,17, LogoLoader con reduced motion, tabelle a 375 px), `gaps.md` (nota in GAP-019), `sources/logo-linee-guida-integrazione.md`
- **gap**: nessuna variazione di stato (GAP-019 gia' CHIUSO); restano i controlli manuali dell'autore
- **note**: esiti dichiarati dalla fonte, non rieseguiti. Nessuna modifica fuori da `wiki/`. Se attivo `wiki_search`, reindex consigliato.

---
date: 2026-12-03
type: session-close
session_label: session-2026-12-03-18-2d7c587f
operator: soli92
outcome: completed
artifact: raw/sessions/session-2026-12-03-18-2d7c587f.md
context: Marchio «Soli» v1: protocollo logo F0-G6, integrazione nel DS, release 4.1.0
---

## [2026-12-03 19:00] ingest | raw/sessions/session-2026-12-03-18-2d7c587f.md (session-close, marchio «Soli» v1)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest del documento di fine sessione del 2026-12-03
- **sources**: `raw/sessions/session-2026-12-03-18-2d7c587f.md`
- **pagine wiki create**: `sessions/index.md` (indice sessioni con una voce per sessione e insight operativi)
- **pagine wiki aggiornate**: `index.md` (nuova sezione Sessioni)
- **gap**: nessuna variazione (GAP-019 chiuso e GAP-023 risolto gia' registrati in `gaps.md`; non riscritti)
- **note**: decisioni e gap non duplicati, solo rimandi a DA-008, DA-009, `concepts/logo-linee-guida-soli-v1.md`, `syntheses/logo-indice.md`, `gaps.md`. Gli insight (storie generate da `scripts/ui-story-data.mjs`, Release che pubblica Storybook) non hanno una pagina adatta in wiki: annotati solo in `sessions/index.md`. Contenuti dichiarati dalla fonte, non verificati. Nessuna modifica fuori da `wiki/`.

## [2026-12-11] upgrade | factory 2.50 → 2.51

- **entry_type**: upgrade
- **trigger**: richiesta del maintainer (coordinata dalla sessione del master): aggiornare solids alla v2.51.0
- **sources**: `tools/factory-upgrade-apply.py --apply` dal master (tag `v2.51.0` 0e386b87; checkout del master a ba4ccf1c, che aggiunge solo il fix di `repo-align`); delta `meta-prompts/v2-51/factory-bootstrap.md`; backup `.factory-upgrade-backup/2.50-to-2.51-20261211-1147/` (ignorato)
- **files touched**: COPY 246 (plancia React: `visual/web/` e bundle `visual/static/dist/`, moduli di `visual/` con nomi inglesi, `visual/NAMES.md`, `visual/contract-keys.md`; `tools/private_wiki/`, check `check-plancia-bundle`, `check_visual_english`, `check-private-wiki`, `tools/visual/check_contract_keys.py` e test; `.env.voice-local.example`), STALE 56 sostituiti dal master (mai toccati dalla factory), REPLACE `PATTERN.md`, `PATTERN-governance.md`, `PATTERN-capabilities.md`; `factory.config.yaml` (`pattern_version` 2.51, blocco `private_wiki` spento); `.gitignore` (`.env.voice-local` e `!visual/static/dist/`, perche' la regola `dist` di soli-ds ignorava il bundle committato della plancia); rimossi 226 file della plancia vecchia e di `tools/a11y/` che il master ha tolto in 2.51 (tutti identici al blob di `v2.50.0`, nessuno modificato dalla factory, nessun riferimento da file propri)
- **note**: CONFLICT 0, ENTRAMBI 0. Nessun codice proprio legge le chiavi italiane dell'API della plancia o importa `visual.<modulo italiano>` (grep). Le SUNSET della factory non sono toccate. Indice: i file di `code_quality/reports/_adhoc/` restano tracciati (decisione del maintainer). Verifiche: config letta da yaml (2.51, private_wiki false); `check-kanban-integrity.py --strict` 0 ERROR; `run-deterministic.py --strict` 52 ERROR / 88 WARNING identici a origin/main prima dell'upgrade (4bm modelli fuori registro, 4ar SUNSET v2.46, link rotti in wiki/runbooks); `check_contract_keys` 0 missing; `check_visual_english` 0 finding; `check-plancia-bundle` bundle = sorgente; test wiki privata e bundle 117 passati; `voice/tests` 9 rossi preesistenti (manca `deliverables/_template-smaf/`), identici su origin/main. Hook della barriera (`install_factory_hooks.py`) non installati dal worktree: passo manuale nel checkout principale. Il CHANGELOG npm (release-please) non e' toccato.

## [2026-12-11] ingest | raw/2026-12-11-componente-chat.md (componente Chat)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest della specifica del nuovo componente `Chat` (branch `feat/chat`, PR #5)
- **sources**: `raw/2026-12-11-componente-chat.md`
- **pagine wiki create**: `concepts/chat-component.md` (draft), `sources/componente-chat.md` (draft)
- **pagine wiki aggiornate**: `concepts/component-inventory.md` (nota di aggiornamento 2026-12-11), `index.md` (voci concept e source), `gaps.md` (GAP-027)
- **gap**: GAP-027 APERTO (non verificati: altri temi, screen reader reali, prestazioni con molte migliaia di righe)
- **note**: esiti di build, test e controllo del tema scuro dichiarati dalla fonte, non rieseguiti. `src/`, `registry/`, `scripts/` non letti. Nessuna modifica a `raw/`. Se attivo `wiki_search`, reindex consigliato.

## [2026-12-11] promote | concepts/chat-component.md draft → review

- **entry_type**: promote
- **trigger**: richiesta del maintainer (2026-12-11): comando `/promote wiki/concepts/chat-component.md review`
- **files touched**: `wiki/concepts/chat-component.md`: `status: draft` → `review`, `updated: 2026-12-11` (invariato, stessa data); corpo non modificato
- **note**: transizione legale (draft → review). Nessun cambio di `approved_at:`. Gap GAP-027 non modificato.

## [2026-12-11 12:49] promote | concepts/chat-component.md review → approved

- **entry_type**: promote
- **trigger**: richiesta del maintainer (2026-12-11): comando `/promote wiki/concepts/chat-component.md approved`
- **files touched**: `wiki/concepts/chat-component.md`: `status: review` → `approved`, `updated: 2026-12-11` (invariato, stessa data), aggiunto `approved_at: 2026-12-11T12:49:51+01:00`; corpo non modificato
- **note**: transizione legale (review → approved). Pagina riletta dalla sessione principale contro `src/components/ui/chat.tsx`: contenuti corretti; un'imprecisione minore non bloccante nella sezione Accessibilità (`motion-reduce` dichiarato «disattiva lampeggio e animazioni di movimento», nel codice lo spinner delle tool call è solo rallentato). Corpo non corretto (proprietà di wiki-keeper). Gap GAP-027 non modificato.

## [2026-12-11] correct | «`motion-reduce` disattiva lampeggio e animazioni di movimento» → «`motion-reduce` toglie il lampeggio del caret e la pulsazione dell'indicatore live, porta i puntini di `ChatThinking` da rimbalzo a pulsazione di opacità e rallenta lo spinner delle tool call in esecuzione (un giro ogni 3 s) senza fermarlo»

- **entry_type**: correct
- **autorevole**: [[chat-component]] (modo: aggiornamenti)
- **ripetizioni**: nessuna
- **storiche preservate**: 0
- **fonte**: src/components/ui/chat.tsx
- **token**: 43fd06b9f9dc17b6

## [2026-12-11 12:52] promote | concepts/chat-component.md approved → approved (riconferma)

- **entry_type**: promote
- **trigger**: richiesta del maintainer (2026-12-11): riconferma di `/promote wiki/concepts/chat-component.md approved` dopo la correzione `correct` 2026-12-11 (token 43fd06b9f9dc17b6) sullo spinner con `motion-reduce`; check 4bq «approvazione non corrente» (EP-127)
- **files touched**: `wiki/concepts/chat-component.md`: `approved_at: 2026-12-11T12:49:51+01:00` → `2026-12-11T12:52:08+01:00`; `updated: 2026-12-11` (invariato, stessa data); `status: approved` invariato; corpo non modificato
- **note**: riconferma dopo la correzione della sezione `## Aggiornamenti (v2026-12-11)`, riletta dalla sessione principale contro `src/components/ui/chat.tsx`. Gap GAP-027 non modificato.

---
date: 2026-12-11
type: session-close
session_label: session-2026-12-11-12-0af5013c
operator: soli92
outcome: completed
artifact: raw/sessions/session-2026-12-11-12-0af5013c.md
context: Componente Chat (chat bot e console agentica), wiki approved, release 4.2.0
---

## [2026-12-11 13:49] ingest | raw/sessions/session-2026-12-11-12-0af5013c.md (session-close, componente Chat)

- **entry_type**: ingest
- **trigger**: richiesta del maintainer: ingest del documento di fine sessione del 2026-12-11 (`wiki_ingest_policy: on-request`)
- **sources**: `raw/sessions/session-2026-12-11-12-0af5013c.md`
- **pagine wiki create**: nessuna
- **pagine wiki aggiornate**: `sessions/index.md` (voce della sessione 2026-12-11), `index.md` (riga sezione Sessioni)
- **gap**: nessuna variazione (GAP-027 gia' registrato in `gaps.md`; non riscritto)
- **note**: decisioni e gap non duplicati, solo rimandi a `concepts/chat-component.md` (approved, non modificata), `sources/componente-chat.md`, `gaps.md`. Gli insight (flex-col/textarea, classi `sd-type-*`, `Children.count`, orchestrator senza Bash, `/wiki-correct` su approved, cache `npm view`, playwright) non hanno una pagina adatta in wiki: annotati solo in `sessions/index.md`. Contenuti dichiarati dalla fonte, non verificati. Nessuna modifica fuori da `wiki/`.

## [2026-12-31] upgrade | factory 2.51 → 2.52
`tools/factory-upgrade-apply.py` del master (tag `v2.52.0`). Nessuna capability nuova accesa.
