---
id: gaps
type: gaps
title: Wiki Gaps
status: current
created: 2026-07-17
updated: 2026-07-17
---

# Wiki Gaps

Gap aperti nella knowledge base wiki — segnalati dall'analisi del repository (2026-07-17).

Formato entry: `GAP-NNN | YYYY-MM-DD | fonte | descrizione | priorita' | stato`

Per chiudere un gap: aggiungere `**Risolto:** <data> — <note>` alla entry corrispondente.

---

## GAP-001 — design_&_architecture/ fuori dalla wiki tree

**Data**: 2026-07-17
**Fonte**: analisi-repository-2026-07-17 §3.5 FINDING MODERATO #4
**Priorita'**: P2 (Importante)

4 documenti referenziati da `wiki/index.md` si trovano fuori dalla wiki tree in `design_&_architecture/`:

- `a11y-token-audit.md`
- `ep019-critic-report-solids.md`
- `theme-spec-brutalist.md`
- `token-naming-convention.md`

Problema: il wiki-lint non li scansiona; il wiki-keeper non li aggiorna automaticamente; i path relativi `../design_&_architecture/` in `wiki/index.md` sono fragili (si rompono se wiki/ viene riorganizzata).

**Azione raccomandata**: spostare i 4 file in `wiki/design/` o `wiki/concepts/` e aggiornare i link in `wiki/index.md`.

**Stato**: APERTO

---

## GAP-002 — AI_LOG.md non ingested

**Data**: 2026-07-17
**Fonte**: analisi-repository-2026-07-17 §3.6 FINDING MODERATO #5
**Priorita'**: P2 (Importante)

`AI_LOG.md` (root del repo) contiene storico prezioso attualmente non accessibile via wiki:

- 58 commit 2026-02-16 → 2026-04-08
- Decisioni architetturali per fase (token, registry, brand assets, ecc.)
- Integrazione soli-prof (webhook HMAC, re-ingest selettivo)
- Pattern e lezioni apprese

**Azione raccomandata**: copiare `AI_LOG.md` in `docs/raw/ai-log-<data>.txt` ed eseguire ingest con wiki-keeper.

**Stato**: CHIUSO

**Risolto:** 2026-07-17 — `AI_LOG.md` ingested direttamente. Creata `wiki/concepts/development-history.md` con 5 fasi di sviluppo, decisioni architetturali per fase, problemi tecnici risolti (con hash commit), pattern ricorrenti, debiti tecnici noti, integrazione soli-prof. Il file e' stato letto dalla root del repo senza copia in `docs/raw/`.

---

## GAP-003 — AGENTS.md root outdated (pre-factory)

**Data**: 2026-07-17
**Fonte**: analisi-repository-2026-07-17 §3.4 FINDING MAGGIORE #3
**Priorita'**: P3 (Mantenibilita')

`AGENTS.md` root (aggiornato 2026-04-29) e' precedente alla factory scaffold (2026-07-17). Non contiene riferimenti a:

- Pattern factory v2.33
- Adapter `.claude/` e `.cursor/`
- Wiki in `wiki/` root (slash commands `/run`, `/query`, `/lint`, ecc.)
- Flusso wiki-keeper per ingest di `docs/raw/`

In topologia knowledge-only, `CLAUDE.md` e' il punto di ingresso principale — `AGENTS.md` root dovrebbe almeno rimandare a `CLAUDE.md`.

**Azione raccomandata**: aggiungere sezione "Factory / Agent Context" all'`AGENTS.md` root con rimando a `CLAUDE.md` e `wiki/`.

**Stato**: APERTO

---

## GAP-004 — docs MDX non ingested direttamente nella wiki

**Data**: 2026-07-17
**Fonte**: analisi-repository-2026-07-17 §3.7 FINDING MODERATO #6
**Priorita'**: P4 (Nice to have)

`docs/principles.mdx` e `docs/roadmap.mdx` (e tutti i file in `docs/foundations/`) contengono conoscenza strutturata di produzione non ingested direttamente nella wiki factory. La wiki ha pagine derivate da analisi secondaria ma non dal MDX originale.

Conoscenza mancante (non ancora in wiki):
- Tipografia: font stack (Inter, DM Sans, JetBrains Mono), scale tipografica, token `--sd-font-*`
- Spacing: scala `--sd-spacing-*` con valori esatti
- Radius: scala `--sd-radius-*` con valori esatti
- Colori: dettaglio palette semantica light/dark con coppie di valori
- Motion: token `easing.standard`, `easing.emphasized`, `duration.*`

**Azione raccomandata**: ingestare `docs/principles.mdx`, `docs/roadmap.mdx` e selettivamente i file `docs/foundations/*.mdx` piu' rilevanti come raw sources.

**Stato**: CHIUSO

**Risolto:** 2026-07-17 — Ingested tutti i file MDX richiesti:
- `docs/principles.mdx` → integrato in `wiki/concepts/design-principles.md` (testo autoritativo diretto)
- `docs/roadmap.mdx` → `wiki/concepts/roadmap.md` (nuovo)
- `docs/foundations/typography.mdx` → `wiki/concepts/foundations/typography.md` (font stack per tutti i 12 temi)
- `docs/foundations/spacing.mdx` → `wiki/concepts/foundations/spacing.md` (scala numerica con valori px)
- `docs/foundations/colors.mdx` → `wiki/concepts/foundations/colors.md` (catalogo token semantico completo)
- `docs/foundations/radius.mdx` → `wiki/concepts/foundations/radius.md` (token e valori per tema)
- `docs/foundations/tokens.mdx` → `wiki/concepts/foundations/tokens.md` (pipeline CSS, token motion MD3)
- `docs/foundations/themes.mdx` → `wiki/concepts/foundations/themes.md` (token chiave per tutti i 12 temi)
- `docs/foundations/accessibility-and-motion.mdx` → `wiki/concepts/foundations/accessibility-and-motion.md`
- `docs/foundations/icons.mdx` → integrato in `wiki/concepts/icon-system.md`

---

## GAP-005 — docs/registry-model-1.md e docs/shadcn-integration.md non ingested

**Data**: 2026-07-17
**Fonte**: analisi-repository-2026-07-17 §3.9 FINDING MINORE #8
**Priorita'**: P4 (Nice to have)

Due documenti tecnici di valore non ingested nella wiki:

- `docs/registry-model-1.md` — architettura registry Model 1: struttura blocchi, `registryDependencies`, naming convention
- `docs/shadcn-integration.md` — guida completa integrazione shadcn/ui: theming, token bridge, `shadcn.css`

**Azione raccomandata**: ingestare come raw sources in una sessione successiva.

**Stato**: CHIUSO

**Risolto:** 2026-07-17 — Entrambi i documenti ingested direttamente:
- `docs/registry-model-1.md` → `wiki/concepts/registry-model-1.md` (flusso consumer, namespace @solids, blocchi CLI, workflow manutentori)
- `docs/shadcn-integration.md` → `wiki/concepts/shadcn-integration.md` (setup rapido, 12 temi, token CSS, mapping shadcn vars, utility sd-*)

---

## GAP-006 — Motion: durata + easing vs molle M3 Expressive

**Data**: 2026-11-26
**Fonte**: raw/2026-11-26-material-design-novita-2026.md §9 (osservazione, non verificata a fondo)
**Priorita'**: P2 (Importante)

I token motion di soli-ds (`--sd-easing-standard`, `--sd-easing-emphasized-*`, `--sd-duration-*`), dichiarati «allineati a M3», seguono il sistema **durata + easing**. M3 Expressive lo ha sostituito con il motion a molle (schemi expressive/standard, token `spring.{fast|default|slow}.{spatial|effects}`). L'allineamento dichiarato si riferisce al sistema precedente. Vedi [[material-3-expressive-2026]] §4.

**Azione raccomandata**: confronto mirato prima di qualunque modifica; decidere se mantenere durata+easing (riformulando «allineato a M3») o introdurre un'equivalenza a molle sul web. Il refactor del codice non e' ancora fatto (altra sessione).

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — 3.0.0 (EP-002 / US-003): `.sd-transition`, `.sd-transition-fast`, `.sd-transition-emphasized` (= molle slow) e `.sd-link` usano le molle M3 (`--sd-motion-spring-*`): spatial su transform, effects su colore/ombra/opacita'. In `base.css`, con reduced motion, una `transition-timing-function` unica (`--sd-motion-spring-fast-effects-easing`) evita che il colore erediti la curva spatial con overshoot (difetto trovato in Chromium, presente anche in 2.1.0 su `.sd-motion*`). `--sd-duration-*` e `--sd-easing-*` restano come fallback. In 2.x erano durata + easing. Migrazione: README §Migrazione 2.x → 3.0 (`data-motion="standard"` per meno rimbalzo).[^src: src/css/utilities.css §Transition (M3 Expressive springs, since 3.0.0)][^src: src/css/base.css §prefers-reduced-motion: reduce][^src: README.md §Migrazione 2.x → 3.0] Fuori da questa chiusura: GAP-010, GAP-011.

**Storico — aggiornamento 2026-11-26 (US-002, 2.1.0)** — aggiunti i 12 token ufficiali molla→cubic-bezier (`base.motion.expressive/standard`), gli alias `--sd-motion-spring-<fast|default|slow>-<spatial|effects>-<easing|duration>` (schema expressive di default, `[data-motion="standard"]` per lo standard), le utility `.sd-motion*` e `ease-sd-*` in Tailwind v4; `--sd-duration-*`, `--sd-easing-*`, `.sd-transition*` invariati.[^src: src/tokens/base.json §motion] **Resta aperta**, come decisione del maintainer (breaking, major 3.0.0): portare i default `.sd-transition*` sulle molle.[^src: management/kanban/EP-002-allineamento-m3-expressive/US-002-token-m3-additivi/US-002.md §Decisioni aperte (maintainer)]

---

## GAP-007 — Radius: scala 8/12/16/20px vs scala raggi M3

**Data**: 2026-11-26
**Fonte**: raw/2026-11-26-material-design-novita-2026.md §9
**Priorita'**: P3 (Mantenibilita')

I passi semantici sm→xl di light/dark (8/12/16/20px) sono dichiarati «in linea con Material Design 3». La scala M3 attuale e' large 20dp, extra-large 32dp, extra-extra-large 48dp, piu' `full` (non piu' 50 %). Da riallineare solo se si vuole restare «in linea con M3». Vedi [[material-3-expressive-2026]] §5.

**Azione raccomandata**: confronto token-per-token con la scala M3; decisione umana se riallineare o dichiarare lo scarto.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — 3.0.0 (EP-002 / US-003): `--sd-radius-2xl` / `--sd-radius-3xl` = 28/32px in `base.json`, light/dark e `semantic.json`; nei temi nominati = corner M3 `extra-large` / `extra-large-increased` del tema. In 2.x erano 20/24px in tutti i temi. Migrazione: README §Migrazione 2.x → 3.0.[^src: src/tokens/base.json §radius][^src: src/tokens/themes/light.json §radius][^src: README.md §Migrazione 2.x → 3.0]

**Storico — aggiornamento 2026-11-26 (US-002, 2.1.0)** — aggiunta la scala `--sd-corner-*` a 10 gradi con valori M3 esatti su light/dark (0/4/8/12/16/20/28/32/48/full), declinata per tema; `--sd-radius-*` invariati.[^src: src/tokens/semantic.json §corner] **Resta aperta**, come decisione del maintainer (breaking, major 3.0.0): `--sd-radius-2xl` / `--sd-radius-3xl` da 20/24px a 28/32px.[^src: management/kanban/EP-002-allineamento-m3-expressive/US-002-token-m3-additivi/US-002.md §Decisioni aperte (maintainer)]

---

## GAP-008 — Spaziatura: scala `--sd-space-*` vs scala 8dp `spaceXXX` e target 48

**Data**: 2026-11-26
**Fonte**: raw/2026-11-26-material-design-novita-2026.md §9 (spaziatura «da confrontare»); target 48dp da §2.4
**Priorita'**: P3 (Mantenibilita')

M3 ha una scala lineare a 8dp (`space100 = 8dp`, token `spaceXXX` da space0 a space900) e la convenzione padding/gap/margin + posizione (padding e gap prima dei margin). soli-ds ha `--sd-space-0..64` con base 4px e alias xs..3xl, senza una convenzione equivalente documentata. In piu' il target minimo M3 e' 48×48 contro `--sd-layout-touch-target-min = 44px` (osservazione aggiuntiva, non nella sezione 9 della sorgente). Nota: i token `spaceXXX` esistono solo su Compose. Vedi [[material-3-expressive-2026]] §2-§3.

**Azione raccomandata**: confronto con le sezioni 2 della sorgente; valutare tabella di corrispondenza e convenzione padding/gap/margin.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-002 / US-002: aggiunti `--sd-measurement-space0..space900` (18 token, valori M3); la scala `--sd-space-*` e' invariata.[^src: src/tokens/base.json §measurement] Target (2.1.0): `--sd-layout-touch-target-material` 48px e `.sd-touch-target-material` come opt-in, default 44px.[^src: management/kanban/EP-002-allineamento-m3-expressive/US-002-token-m3-additivi/US-002.md §Decisioni aperte (maintainer)] **Target: default 48px dalla 3.0.0** (EP-002 / US-003): `--sd-layout-touch-target-min` = 48px e `.sd-min-touch-target` 48×48; in 2.x era 44px. Migrazione: README §Migrazione 2.x → 3.0 (`:root { --sd-layout-touch-target-min: 44px; }` per tornare indietro).[^src: src/tokens/base.json §layout][^src: src/css/utilities.css §Touch target (Material 3: 48×48)][^src: README.md §Migrazione 2.x → 3.0]

---

## GAP-009 — Breakpoint: 600/840/1200/1600dp da confrontare

**Data**: 2026-11-26
**Fonte**: raw/2026-11-26-material-design-novita-2026.md §9 + §1.3
**Priorita'**: P3 (Mantenibilita')

M3 definisce cinque breakpoint (compact <600, medium 600–839, expanded 840–1199, large 1200–1599, extra-large >=1600dp) con pannelli consigliati. La wiki di soli-ds **non documenta breakpoint**: lo stato dei breakpoint nel codice e' da verificare. Vedi [[material-3-expressive-2026]] §1.

**Azione raccomandata**: verificare nel codice (Tailwind preset / token layout) i breakpoint effettivi e confrontarli con M3.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-002 / US-002 (TSK-008..013): token `--sd-breakpoint-{compact,medium,expanded,large,extra-large}` = 0/600/840/1200/1600px e varianti Tailwind v4 `medium:` `expanded:` `large:` `extra-large:`; `sm..2xl` invariati; preset Tailwind v3 non toccato (legacy). Verificato da `tokens-sanity` e compilazione Tailwind v4.[^src: src/tokens/base.json §breakpoint][^src: src/css/tailwind.css §M3 breakpoints]

---

## GAP-010 — Typography emphasized M3 e layout scaffold non coperti

**Data**: 2026-11-26
**Fonte**: raw/2026-11-26-material-design-novita-2026.md §4, §1.2, §8; escluso dal perimetro di EP-002
**Priorita'**: P3 (Mantenibilita')

Il refactor 3.0.0 non copre: (a) la scala tipografica M3 a 30 stili (15 baseline + 15 **emphasized**) e l'adattamento all'altezza della scrittura; (b) il **layout scaffold** (bars, rails, panes, pannelli fixed/flexible, drag handle) come componenti. Sono stati aggiunti solo i token dei breakpoint. Vedi [[material-3-expressive-2026]] §1 e §6.

**Azione raccomandata**: decidere se la scala emphasized e lo scaffold entrano nel perimetro di soli-ds (nuova storia di EP-002 o epica separata).

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-003 (US-004, US-005), rilascio 3.1.0. (a) Scala tipografica: `--sd-typescale-<stile>-{font,size,line-height,tracking,weight}` e `--sd-typescale-emphasized-<stile>-*` (15 + 15 stili) con utility `.sd-type-<stile>[-emphasized]`; valori da `TypeScaleTokens.kt` di Compose Material 3 (m3.material.io carica i token da un servizio non leggibile), rem = sp/16.[^src: src/tokens/base.json §typescale][^src: src/css/utilities.css §Type scale M3 (15 baseline + 15 emphasized)] (b) Scaffold come **primitive CSS** (non componente React): `.sd-scaffold`, `.sd-pane*`, `.sd-hide-below-*` / `.sd-hide-from-*`.[^src: src/css/utilities.css §Layout scaffold M3 (bars → rails → panes)] Residui in GAP-012. Vedi [[foundations/layout-scaffold]] e [[foundations/typography]].

---

## GAP-011 — Overlay Tailwind (animate-in/out) ancora su `--sd-easing-ease-out`

**Data**: 2026-11-26
**Fonte**: coordinatore 2026-11-26 (3.0.0)
**Priorita'**: P3 (Mantenibilita')

Gli overlay in `src/css/tailwind.css` (`animate-in` / `animate-out`) usano ancora `--sd-easing-ease-out` e non sono stati migrati alle molle M3, mentre `.sd-transition*` e `.sd-link` lo sono dalla 3.0.0 (vedi GAP-006).

**Azione raccomandata**: valutare la migrazione a `ease-sd-*` / `--sd-motion-spring-*`, tenendo conto dell'overshoot su overlay.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-003 (US-006), rilascio 3.1.0 (minor: cambio visibile, non di API). `animate-in` → molla spatial fast 350ms; `animate-out` → effects fast 150ms; accordion/collapsible → spatial dello schema standard 350ms. Le classi `duration-*` ed `ease-*` del componente restano prioritarie. Con reduced motion `base.css` forza `--tw-ease` senza overshoot.[^src: src/css/tailwind.css §Overlay motion (M3 springs)][^src: src/css/base.css §prefers-reduced-motion: reduce]

---

## GAP-012 — Residui M3: language height e scaffold avanzato

**Data**: 2026-11-26
**Fonte**: EP-003 (US-004, US-005), coordinatore 2026-11-26
**Priorita'**: P4 (Nice to have)

Fuori dal perimetro di EP-003 / 3.1.0: (a) l'adattamento dell'interlinea alla **language height** M3 (small/medium/large/extra large) non e' gestito; (b) lo scaffold non copre **drag handle**, pannelli **floating/docked** (*levitate*) e **reflow**. Vedi [[material-3-expressive-2026]] §1.4, §6.

**Azione raccomandata**: valutare solo su richiesta di un consumer; il drag handle richiederebbe JS (non nel perimetro CSS-first).

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-004 (US-007, TSK-021), rilascio **3.2.0** (in attesa del maintainer). (a) Language height: le utility `.sd-type-*` calcolano `line-height` come `calc(token × --sd-language-height)`, con categoria da `:lang()` o `data-language-height`; moltiplicatori 1 / 1.07 / 1.3 / 2.[^src: src/tokens/base.json §language-height][^src: src/css/utilities.css §Language height (M3)] (b) Drag handle: modulo `@soli92/solids/scaffold` con `attachPaneResize`.[^src: src/scaffold/pane-resize.ts §attachPaneResize] Levitate: `.sd-pane-floating`, `.sd-pane-docked`, `.sd-pane-adaptive`. Reflow: `.sd-panes-reflow-*`.[^src: src/css/utilities.css §Levitate: floating and docked panes] Evidenza (Chromium, `test:scaffold`, `tokens-sanity`): US-007 §AC.[^src: management/kanban/EP-004-residui-m3/US-007-scaffold-completo/US-007.md §AC1-AC4] Residui in GAP-013. Vedi [[foundations/layout-scaffold]], [[foundations/typography]].

---

## GAP-013 — Residui M3 dopo 3.2.0: token language height e componente scaffold

**Data**: 2026-11-26
**Fonte**: EP-004 (US-007), coordinatore 2026-11-26
**Priorita'**: P4 (Nice to have)

(a) I **token M3 per categoria di language height** non sono leggibili: si usano i moltiplicatori percentuali pubblicati da M3 (1 / 1.07 / 1.3 / 2), non i valori di riga per stile. (b) Lo scaffold non ha un **componente React**: restano le primitive CSS, il modulo `attachPaneResize` e, per React, il componente `Resizable` esistente. Inoltre `medium` e' **opt-in** (M3 lo consiglia come default) per non cambiare le pagine latine: le lingue non elencate restano a 1.

**Azione raccomandata**: rivalutare se M3 pubblica i token per categoria; componente React solo su richiesta di un consumer.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-005 (US-008), rilascio **3.3.0** (in attesa del maintainer). (a) I valori ufficiali **erano leggibili** nel database token che `m3.material.io` carica (`_dsm/data/dsdb-m3/2026-11-19…/TYPOGRAPHY.*.json`, token `md.ref.typeface.<stile>.line-height` con contesto `language.height`): le interlinee esatte per 15 stili × 4 categorie sono ora i token `--sd-typescale-language-<cat>-<stile>`; le utility leggono `--_sd-lh-<stile>`. Gli approssimati (es. body-small medium 17 invece di 18, display-large extra-large 128 invece di 120) sono sostituiti. I vecchi `--sd-language-height-*` restano come **deprecati**.[^src: src/tokens/base.json §typescale-language][^src: src/tokens/base.json §language-height][^src: management/kanban/EP-005-gap013-e-difetti-plancia/US-008-language-height-e-scaffold-react/US-008.md §AC1, AC4] (b) Componenti React nel registry: `Scaffold`, `ScaffoldBar`, `ScaffoldRail`, `ScaffoldPanes`, `Pane`, `PaneHandle` (`scaffold.tsx` in solids-ui; `pane-resize` spedito con solids-utils come `lib/pane-resize`).[^src: src/components/ui/scaffold.tsx §export][^src: management/kanban/EP-005-gap013-e-difetti-plancia/US-008-language-height-e-scaffold-react/US-008.md §AC3] Nota: `medium` resta opt-in (M3 lo consiglia come default). Vedi [[foundations/typography]], [[foundations/layout-scaffold]].

---

## GAP-014 — Difetti dalla plancia: LICENSE vuoto, contrasto dei colori intent e border-strong, reflow

**Data**: 2026-11-26
**Fonte**: sessione della plancia del master (TSK-1258), adozione di soli-ds 3.1.0; EP-005 / US-009
**Priorita'**: P2 (Importante)

Quattro difetti, registrati gia' chiusi (convenzione: i difetti trovati e corretti nello stesso rilascio entrano come gap chiuso, come nei «Findings gia' risolti»):

1. `LICENSE` era vuoto (0 byte) dal primo commit.
2. I colori `--sd-color-intent-*` usati come **testo** erano sotto AA in vari temi. Misure prima: light success 2.94, warning 2.84, danger 4.31; captain-america info 2.82; fantasy warning 3.48; zoro, vegeta, 90s-party danger < 4.5.
3. `--sd-color-border-strong` sotto 3:1 (WCAG 1.4.11): light 2.26, dark 2.06, captain-america 2.18.
4. Reflow: in colonna il pannello ridimensionabile aveva `flex-basis: 360px` (altezza fissa 360px); difetto gia' presente in 3.2.0, trovato in Chromium a 400px.

**Stato**: CHIUSO

**Risolto:** 2026-11-26 — EP-005 (US-009), rilascio **3.3.0**: (1) `LICENSE` con testo MIT, 2026, titolare `soli92`; (2) nuovi `--sd-color-intent-{success,warning,danger,info}-text` >= 4.5:1 su canvas/surface/elevated in ogni tema, 7:1 dove la tinta lo consente (light e dark tutti a 7:1); (3) `border-strong` >= 3:1: light 3.14, dark 3.11, captain-america 3.11; (4) in colonna i pannelli ridimensionabili perdono la base fissa. Misure prima/dopo e coperture (`tokens-sanity`, Chromium): US-009. Vedi [[foundations/colors]], [[foundations/layout-scaffold]].[^src: management/kanban/EP-005-gap013-e-difetti-plancia/US-009-difetti-dalla-plancia/US-009.md §AC1-AC4]

---

## GAP-015 — Token di spessore del bordo e dell'anello di focus mancanti

**Data**: 2026-11-26
**Fonte**: richiesta della sessione plancia del master; EP-006 / US-010
**Priorita'**: P3 (Mantenibilita')

Mancava un token per lo spessore del bordo: la plancia usava `--sd-measurement-space25/50` come spessori. Gli spessori di bordo e dell'anello di focus erano scritti a mano nel CSS (focus a 2px). Registrato gia' chiuso, come GAP-014 (richiesta dalla plancia, risolta nello stesso rilascio).

**Stato**: CHIUSO

**Risolto:** 2026-11-27 — EP-006 (US-010), rilascio **3.4.0** (in attesa del maintainer). Nuovi `--sd-border-width-{none,thin,medium,thick}` = 0/1/2/3px (M3: outline 1/2/3dp per taglia, DSDB `md.comp.button.*.outlined.outline.width`), `--sd-focus-indicator-thickness` 3px e `--sd-focus-indicator-outer-offset` 2px (M3 `md.sys.state.focus-indicator`), utility `.sd-border-w-{thin,medium,thick}`; il CSS esistente non ha piu' spessori scritti a mano. **Unico cambio visibile**: anello di focus 2px → 3px (decisione del maintainer del 2026-11-27) e anello interno della maniglia dello scaffold 2→3px; verificato in Chromium contro il pacchetto 3.3.0. Vedi [[foundations/tokens]], [[foundations/accessibility-and-motion]].[^src: src/tokens/base.json §border-width][^src: src/tokens/base.json §focus-indicator][^src: management/kanban/EP-006-spessore-bordo/US-010-border-width/US-010.md §AC1-AC4]

---

## GAP-016 — Componenti non allineati ai ruoli, stati e forme M3 Expressive (finding F-01..F-15, N-01..N-13)

**Data**: 2026-12-02
**Fonte**: review UX/UI statica del 2026-12-02 12:24 (F-01..F-15, conditional) e review iter 2 su Storybook del 14:32 (N-01..N-13, conditional); EP-007 / US-011..US-016
**Priorita'**: P1 (Critico: 9 major tra F e N-01)

Il livello token era allineato a M3 (F-15), i componenti no: anello di focus aggirato (F-01), target < 48dp (F-02), ruoli colore assenti (F-03), nessuno state layer (F-04), bordi dei controlli 1.22:1 / 1.57:1 (F-05), contrasto di muted-foreground (F-06), forme dei pulsanti (F-07), componenti Expressive mancanti (F-08), molle non consumate (F-09), typescale non usata (F-10), scrim/elevazione/tooltip (F-11), palette e dynamic color (F-12), scale duplicate (F-13), disabled uniforme (F-14). L'iter 2 ha aggiunto N-01 (major: primary sotto AA in 4 temi) e 12 finding minori/info. Registrato gia' chiuso per la parte corretta, come GAP-014/015; i residui sono in GAP-017.

**Stato**: CHIUSO

**Risolto:** 2026-12-02 — EP-007, rilascio **4.0.0** (in attesa del maintainer). Dopo l'iter 2: F-01, F-03, F-04, F-05, F-06, F-07, F-08, F-09, F-10, F-14 risolti; F-11 chiuso con la correzione di N-03 (snackbar DS); F-02 resta parziale (vedi N-06 sotto e GAP-017). Corretti N-01 (primary/error >= 4.5:1 su ogni surface-container nei 12 temi, coppie in `TEXT_PAIRS`; [[da-007-aa-su-12-temi]]), N-02, N-03, N-04, N-05, N-07, N-08, N-09, N-11, N-13; N-06 parziale (`touch-target` su tab segmented, trigger menubar, azioni snackbar; input `sm` 40 resta denso); N-12 solo come testo della story. Decisioni: [[da-005-m3-expressive-sul-modello-shadcn]] (F-03 e F-12 sono difetti, non scelte), [[da-006-rilascio-4-0-0-cambi-di-default]]. Implementazione: [[m3-expressive-shadcn]].[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §Stato dei finding iter 1][^src: management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §Storie]

---

## GAP-017 — Residui EP-007: densita' desktop, scope Expressive, shape scale dei temi, low-vision, palette HCT, reduced motion

**Data**: 2026-12-02
**Fonte**: review iter 2 (OQ-2..OQ-5, N-06, N-10, N-12, F-12, F-13); EP-007
**Priorita'**: P3 (Mantenibilita')

1. **OQ-2**: app bar, FAB menu, carousel fuori scope (la proposta del designer li esclude; F-08 e' risolto solo rispetto allo scope proposto).
2. **OQ-3 / N-06**: policy di densita' desktop (-2 su `(hover:hover) and (pointer:fine)`): finche' non decisa, `Input` `size="sm"` (40) e input-group `sm` restano densi, sotto 48dp senza estensione dell'area di tocco.
3. **OQ-4 / N-12**: i temi nominati ridefiniscono la shape scale `--sd-corner-*` (es. dialog cyberpunk 11px invece di 28); decisione aperta se sia ammesso. La story riporta solo il testo corretto.
4. **OQ-5**: validazione low-vision dello stato evidenziato (state layer 8% + ring) rispetto al selezionato (container) nei menu.
5. **F-12 residuo** (F-12 parziale): le palette tonali dei ruoli M3 sono approssimate in OKLCH (`scripts/m3-roles.mjs`), non calcolate con l'algoritmo HCT di Material; nessun dynamic color da seed e nessun contrast level (fuori scope; valutare `material-color-utilities`). Decisione del 2026-12-02: tracciato qui.[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §F-12]
6. **F-13 residuo** (F-13 parziale): la scala `--sd-corner-*` (`rounded-corner-*`) convive con `--radius-*` / `rounded-sm|md|lg`, derivati da `--radius` in `src/css/tailwind.css` e tenuti per compatibilita' shadcn. Decisione del 2026-12-02: tracciato qui.[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §F-13]
7. **N-10**: i loader (loading indicator, progress indeterminato) continuano a girare, piu' lenti, con `prefers-reduced-motion: reduce`; policy gia' documentata in `base.css`, non corretto per scelta.
8. ~~Redazione della guida di migrazione 3.x → 4.0~~ (vedi [[da-006-rilascio-4-0-0-cambi-di-default]]). **Risolto:** 2026-12-02 — scritta la pagina Storybook `docs/migration-4.0.mdx` ("Migrazione 3.x → 4.0": default cambiati per componente con ricette per riavere il comportamento 3.x, tabella variabili `shadcn.css` vecchie/nuove, utility Tailwind v4 e preset v3, nuovi token `color.role` e `base.state`, avvertenza sul fork del registry, checklist) e la sezione `### Migrazione 3.x → 4.0` del `README.md` (tabella riassuntiva e link alla guida). In `.storybook/main.ts` e' abilitato `remark-gfm` (devDependency 4.0.1) nell'addon docs: prima le tabelle Markdown in `docs/**/*.mdx`, pagine Foundations comprese, apparivano come testo grezzo.[^src: docs/migration-4.0.mdx][^src: README.md §Migrazione 3.x → 4.0]

**Azione raccomandata**: decisioni del maintainer su 2-4; verifica con utenti per 4.

**Stato**: APERTO

---

## GAP-018 — Ricerca di anteriorità su «soli» / «SoliDS» non eseguita

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-tutela-marchio.md` §Contraddizioni e limiti; `raw/2026-12-03-logo-audit-logo-attuale.md` §6
**Priorita'**: P2 (Importante)

Nessuna ricerca reale è stata eseguita: le interfacce di TMview, eSearch plus, WIPO Global Brand Database, banca dati UIBM non sono accessibili in modo automatico. È il primo passo operativo, **da fare a mano**, prima di investire nel nuovo segno. Include la ricerca per immagine sul logo attuale e sulle varianti. Distintività dell'attuale «ingranaggio + circuito + lettera iniziale» = opinione dell'autore dell'audit, non verificata. Collegati: costi UIBM (bollo 48 € UIBM vs 42 € MIMIT, discordanti), rinnovo EUIPO e Fondo PMI non verificati, ricerca per classi/Vienna nella banca dati UIBM non confermata, versione corrente del CPI da controllare su Normattiva. Vedi [[logo-tutela-marchio-licenze]].

**Azione raccomandata**: eseguire la ricerca (classi 9 e 42 di Nizza 13ª ed., codici Vienna suggeriti da eSearch plus, ricerca per immagine) e archiviarne il log in `raw/`; consulente se rischio medio/alto.

**Stato**: APERTO

---

## GAP-019 — Rifacimento del logo: asset attuali non conformi

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-audit-logo-attuale.md` §2, §3, §5; [[brand-assets]] (Aggiornamenti v2026-12-03)
**Priorita'**: P2 (Importante)

Gli SVG sono ricalchi da bitmap, i `viewBox` non sono quadrati, il colore è cablato, manca la variante piccola (illeggibile a 16 px), il manifest di Storybook dichiara taglie errate e non ha 192/512/`maskable`, `theme_color` estraneo al marchio, nessuna variante theme-aware. La correzione dell'affermazione sulle versioni «theme-aware» è già in `brand-assets` (la wiki era in errore); il **rifacimento degli asset** non è fatto. Il protocollo di creazione del logo è il passo successivo (non in wiki).

**Azione raccomandata**: definire il protocollo (conoscenza di riferimento in [[logo-indice]]) e rifare il master vettoriale e il set di varianti.

**Risolto: 2026-12-03** — gli asset sono sostituiti nel pacchetto, in Storybook e nei componenti (marchio «Soli» v1, commit a82ac96), con verifiche automatiche passate (`build`, `test:tokens`, `test:scaffold`, `registry:build`, `build-storybook`; axe 0 violazioni sulle storie del marchio; visual oracle conditional con i due major corretti). Decisione: [[da-009-adozione-marchio-soli-v1]]; regole e integrazione: [[logo-linee-guida-soli-v1]].[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]

**Controlli manuali residui** (a carico dell'autore, non bloccano la chiusura): favicon in un browser reale (tab chiara e scura, 1× e 2×, Safari e Firefox); README su GitHub e npm dopo il merge; avatar GitHub e npm; conferma della nota di licenza del marchio (GAP-026). Minor aperti: `LogoMark` a 20 px e 33-39 px con resa sfocata; tabelle della pagina docs a 375 px; sfondo Fantasy `#F0E6D2` da aggiungere agli sfondi ammessi.

**Aggiornamento (v2026-12-03, minor G6)** — Superato: i tre minor elencati sopra come aperti e il minor su `LogoLoader` e `prefers-reduced-motion` sono risolti: small alla taglia nativa sotto 40 px (nessun fattore non intero), sfondi Fantasy `#F0E6D2` 3,63:1, `#E4D5BC` 3,11:1 e `#FAF6EE` 4,17:1 ammessi, tabelle della pagina docs scorrevoli a 375 px, `LogoLoader` fermo con reduced motion. Restano solo i controlli manuali dell'autore.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]

**Stato**: CHIUSO (2026-12-03)

---

## GAP-020 — Fonti primarie sul logo non lette

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-chermayeff-geismar-haviv.md`, `raw/2026-12-03-logo-paul-rand-maestri.md`, `raw/2026-12-03-logo-processo-wheeler-airey.md`, `raw/2026-12-03-logo-ricerca-accademica-valutazione.md` (sezioni «Contraddizioni e limiti»)
**Priorita'**: P3 (Mantenibilita')

Non letti: *Identify* (2011) e *Identity* (2018) di CGH (solo schede; Simon & Schuster .ca 403, Standards Manual 429); *Designing Brand Identity* di Wheeler (letti solo indice 6ª ed. e one-page process; mancano il contenuto del brand brief, le definizioni degli ideali, il capitolo «presentation»); capitoli 7, 8, 10, 11 di *Logo Design Love* 3ª ed. (mind mapping, presentazione, numero di concept, revisioni, 31 consigli: usati indici e 2ª ed.); *Design, Form, and Chaos* di Rand; *The World as Design* di Aicher; fonti primarie di Saul Bass; Graphic Artists Guild Handbook; full text di Henderson & Cote 1998, Henderson et al. 2003, van Grinsven & Das 2016, Luffarelli 2019, Lindgaard 2006, Henderson, Giese & Cote 2004 (solo abstract o secondaria). Pagina AIGA medaglia 403, 99% Invisible (timeout), Fast Company (403).

**Azione raccomandata**: leggere i testi con maggiore impatto sul protocollo (Wheeler: brand brief; Airey cap. 7/8; Henderson & Cote full text).

**Stato**: APERTO

---

## GAP-021 — Citazioni dei report da riverificare sull'originale

**Data**: 2026-12-03
**Fonte**: tutti i 12 report `raw/2026-12-03-logo-*.md` (§Fonti e metodo e §Contraddizioni e limiti)
**Priorita'**: P3 (Mantenibilita')

Gran parte delle pagine è stata letta con WebFetch (testo filtrato da un modello di riepilogo): le citazioni «testuali» vanno ricontrollate prima di un uso pubblico. Verbatim solo per Rand, Vignelli, estratti PDF di Airey/AIGA, Google Fonts Knowledge (sorgenti GitHub). **Esplicitamente non verificate nei report**: frasi di Bass («symbolize and summarize», ideale al limite dell'astrazione, vita media 34 anni, Annyas 2011); «launch pad, not rocket ship» (nessuna fonte); citazione di Bierut su MIT 2011 (snippet Gizmodo, Fast Company 403); frase di Scher su Citi (più versioni) e compenso 1,5 milioni; motivazione funzionale delle strisce IBM; frase di Rand su Smashing («distinctive, memorable, clear») diversa dal testo AIGA; Khoi Vinh 2017 (SSL); Brownlee/Fast Company su Apple e sezione aurea (403); date di Chase e Mobil; valori W3C (60/45 px) e Oxford (30%); valori m1 di ombra/finitura; «Durability» vs «Longevity» di Wheeler; recap AIGA Raleigh (snippet).

**Azione raccomandata**: riverificare solo le citazioni che il protocollo o una pubblicazione useranno alla lettera.

**Stato**: APERTO

---

## GAP-022 — Specifiche di piattaforma e di costruzione non verificate

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-linee-guida-piattaforme.md`, `raw/2026-12-03-logo-responsive-piccole-dimensioni.md`, `raw/2026-12-03-logo-costruzione-geometria-ottica.md` (§Contraddizioni e limiti)
**Priorita'**: P3 (Mantenibilita')

Material 2 e Material 3 (icone di prodotto e di sistema) non letti (pagine JavaScript): keyline da Material 1, «non più mantenuto». Apple HIG non pubblica raggio degli angoli né griglia interna: sono nei template di Design Resources, non scaricati. Nomenclatura Apple non allineata (clear/tinted vs Mono vs «monochrome glass»). Specifiche in evoluzione (HIG fino al 28/10/2026; Icon Composer richiede macOS Tahoe 26.4; W3C Web App Manifest è un Working Draft del 2026-12-01 «not stable»). Nessuna fonte autorevole sull'hinting delle favicon. Soglie numeriche (overshoot, dimensione minima, spessore minimo, modulo di costruzione, zona sicura ≈ 61%) **non sono normative**: vanno misurate su SoliDS.

**Azione raccomandata**: scaricare i template Apple e leggere le pagine Material 3 con un browser reale prima di fissare master e keyline.

**Stato**: APERTO

---

## GAP-023 — Carattere di partenza del logotipo e grafia «Soli» / «soli»

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-logotipo-tipografia.md` §6, §9, §Indicazioni operative; [[foundations/typography]]
**Priorita'**: P3 (Mantenibilita')

Il report tipografia consiglia di partire da un carattere del design system o in rapporto di «distinction and harmony» con esso, ma **non individua quale**. La wiki documenta lo stack dei temi (Inter, DM Sans, JetBrains Mono; Cinzel nel tema fantasy) in [[foundations/typography]]; la licenza di ciascun font, il fatto che sia o no adatto a un logotipo e la distinzione di «l» / «i» / «1» non sono verificati. La grafia («Soli» nel logo attuale, «soli» come nome del pacchetto `@soli92/solids`) è una decisione di brand non risolta dalle fonti.

**Azione raccomandata**: decisione del maintainer su carattere di partenza e grafia; poi archiviare la licenza del font scelto.

**Stato**: RISOLTO (2026-12-03)

**Risolto (2026-12-03)**: l'autore ha deciso la grafia **«Soli»** (maiuscola iniziale; monogramma «S»; il nome tecnico del pacchetto `@soli92/solids` resta minuscolo). Carattere di partenza: nei master le lettere sono ridisegnate su un'unità propria (u = 1/24 del monogramma); DM Sans (A) e Archivo (B), entrambi OFL, sono solo riferimento di proporzione. La conferma che nessun tracciato di font resti nei master si fa al G3 formale. Rischio accettato: omonimia con Google Project Soli (C13), da verificare in F4. Vedi [[da-008-marchio-personale-soli-tre-forme]].[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)]

---

## GAP-024 — Evidenza accademica parziale e non applicabile a un wordmark

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-ricerca-accademica-valutazione.md` §Contraddizioni e limiti
**Priorita'**: P3 (Mantenibilita')

Sintesi di Henderson & Cote e di altri studi poggiano su abstract o su review secondaria; due sintesi incompatibili di Henderson et al. 2003 nella stessa review; complessità ed esposizione con risultati divergenti (Miceli vs van Grinsven & Das 2016); le linee guida di Henderson & Cote riguardano soprattutto segni grafici, non wordmark; validità esterna limitata (loghi fittizi, studenti); le prime impressioni a 50 ms sono su siti web; soglie dei test da vendor e discordanti; **nessuno studio sperimentale con risultati sulle identità variabili** (solo proposta di Labayru et al. 2025). Conflitti con altri report (descrittività, sezione aurea) elencati in [[logo-indice]] §5.

**Azione raccomandata**: trattare la rubrica come indicazione direzionale; leggere i full text se un criterio diventa vincolante.

**Stato**: APERTO

---

## GAP-025 — Tutela: IA, marchio di fatto, EULA dei font, policy del marchio per i fork

**Data**: 2026-12-03
**Fonte**: `raw/2026-12-03-logo-tutela-marchio.md` §8, §Indicazioni operative; `raw/2026-12-03-logo-logotipo-tipografia.md` §10; `raw/2026-12-03-logo-brand-guidelines-consegna-svg.md` §2
**Priorita'**: P2 (Importante)

Non coperti da fonti ufficiali lette: registrabilità **come marchio** di un logo generato con IA (le fonti trattano il diritto d'autore); dettagli del marchio di fatto (art. 2571 c.c., giurisprudenza, onere della prova); EULA di font commerciali in generale (letti solo Klim e FAQ MyFonts; Adobe Fonts da estratti di ricerca con pagina 403); testo EUTMR artt. 7-8; questionario del Consiglio UE e studio EUIPO su IA (non letti); interazione tra licenza open source della libreria (MIT) e policy d'uso del marchio per i fork; scelta del modello (Mozilla/Linux Foundation vs Rust CC-BY + policy). I report non sono consulenza legale.

**Azione raccomandata**: consulente in proprietà industriale prima del deposito e per la policy del marchio; leggere l'EULA del font scelto.

**Stato**: APERTO

---

## GAP-026 — Decisioni di progetto sul logo che le fonti non risolvono

**Data**: 2026-12-03
**Fonte**: merge dei 12 report, [[logo-indice]] §5 (conflitti C1-C17)
**Priorita'**: P3 (Mantenibilita')

Le fonti divergono o tacciono su: simbolo vs wordmark vs monogramma per SoliDS; astratto vs figurativo; descrittività del segno; numero di proposte e schizzi al decisore; valori numerici di dimensione minima, overshoot e zona sicura; variante per tema (`currentColor` vs disegno `inverse`); regola di contrasto interna; scelta del modello di marchio/licenza. I report propongono inferenze [I] (es. logo FISSO, flessibilità nel sistema) che sono proposte da validare, non decisioni.

**Azione raccomandata**: decisioni del maintainer nel protocollo di creazione del logo; registrarle come ADR in `wiki/decisions/`.

**Risolto in parte (2026-12-03)**: [[da-008-marchio-personale-soli-tre-forme]] decide **ambito** (marchio personale «soli», sempre e ovunque, distintivo) e **struttura** (wordmark, lockup simbolo + wordmark, monogramma: «tutte e tre»), cioe' la voce «simbolo vs wordmark vs monogramma» (C3 chiuso per SoliDS). L'interpretazione «simbolo = monogramma» e' inferenza da confermare. Fonte: `raw/2026-12-03-logo-decisioni-brand.md`. La grafia «soli»/«Soli» resta aperta in GAP-023.

**Aggiornamento (2026-12-03)**: la grafia e' stata decisa («Soli») e GAP-023 e' RISOLTO; vedi la chiusura sopra.[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)]

**Ancora aperte** in questo gap: astratto vs figurativo; descrittivita' del segno (C1); numero di proposte e schizzi al decisore; valori numerici di dimensione minima, overshoot e zona sicura; variante per tema (`currentColor` vs disegno `inverse`); regola di contrasto interna (dato misurato dell'oro `#a77b00` ora in DA-008); scelta del modello di marchio/licenza. Il protocollo `.claude/skills/logo-creation-protocol.md` (draft) le assegna alle sue fasi.

**Stato**: PARZIALMENTE RISOLTO (APERTO per le voci elencate sopra)

**Aggiornamento (2026-12-03, adozione marchio v1.0.0)**: [[da-009-adozione-marchio-soli-v1]] fornisce i valori per **dimensione minima** (50/65/20/40/16 px), **overshoot** e **zona sicura** (area di rispetto 10/7/4 u; aree scelte, non misurate), da `design/logo/consegna/misure.md` e `master/B-d1-04/rifinito/note.md`; la regola di contrasto interna ≥ 3:1 e' applicata. Restano aperti: **modello di licenza del marchio** (il logo non ricade nella MIT) e **variante per tema**, piu' le voci astratto/figurativo, C1 e numero di proposte non toccate dalla fonte.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Conseguenze]

**Nota GAP-018 (2026-12-03)**: resta APERTO; l'autore ha accettato il rischio di anteriorita' non verificata su nome e segno (da fare prima di registrare o usare commercialmente). Omonimo noto: Google Project Soli.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Rischi accettati dall'autore]

**Nota GAP-019 (2026-12-03)**: resta APERTO fino a G6, dopo la verifica nei touchpoint.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Conseguenze] *Superata: GAP-019 e' CHIUSO il 2026-12-03 (G6), vedi sopra.*

**Aggiornamento (2026-12-03, linee guida e integrazione F6)**: [[logo-linee-guida-soli-v1]] documenta la **variante per tema** come regola applicata: brand (corpo `#0B0F14`, punto `#0B8673`) sui chiari, inverse (corpo `#FFFFFF`, punto `#2E9A86`) sugli scuri, mono bianco su Zoro; `scripts/tokens-sanity.mjs` verifica il contrasto ≥ 3:1 in tutti i temi. Quella voce puo' considerarsi decisa in pratica (conferma formale del maintainer da registrare). Resta **APERTO il modello di licenza del marchio**: il raw propone marchio riservato dell'autore, uso senza modifiche per riferirsi ai progetti Soli, fuori dalla MIT, e chiede conferma. Restano aperte anche le voci astratto/figurativo, C1 e numero di proposte.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Marchio e licenza (proposta, da confermare)]

---

## GAP-027 — Componente Chat: verifiche non eseguite

**Data**: 2026-12-11
**Fonte**: `raw/2026-12-11-componente-chat.md` §Verifica fatta il 2026-12-11
**Priorita'**: P3 (Mantenibilita')

La verifica del componente [[chat-component]] dichiara come **non verificati**: altri temi oltre light e dark (SoliDS ne ha 12), screen reader reali (la semantica `role="log"`, `aria-live`, `aria-busy` e' implementata ma non provata con tecnologie assistive) e prestazioni con molte migliaia di righe (la fonte consiglia comunque di limitare o virtualizzare i log oltre qualche migliaio).[^src: raw/2026-12-11-componente-chat.md §Verifica fatta il 2026-12-11]

**Azione raccomandata**: controllo a schermo di `SoliDS/UI/Chat` sugli altri temi (contrasto, DA-007); prova con almeno uno screen reader; misura con un log di decine di migliaia di righe nella story `ConsoleAgentica`.

**Stato**: APERTO

---

## Findings gia' risolti (per riferimento storico)

### FINDING #1 — docs/wiki/ ghost schema con alwaysApply:true [RISOLTO]

**Data**: 2026-07-17
**Risolto**: 2026-07-17 — `docs/wiki/` eliminata integralmente (commit 87818cc o sessione contestuale). La Cursor rule `alwaysApply: true` che iniettava lo schema incompatibile e' rimossa.

### FINDING #2 — factory.config.yaml: description stale + content_share incompleto [RISOLTO]

**Data**: 2026-07-17
**Risolto**: 2026-07-17 — `factory.config.yaml` aggiornato: description → "SoliDS — Design system React (@soli92/solids)"; `source_repo_slug: "solids"`; `source_repo: "soli92/solids"`.
