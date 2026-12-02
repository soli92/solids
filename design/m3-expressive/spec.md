# SoliDS M3 Expressive: spec di design

Deliverable `ui-designer` (standalone), 2026-12-02. Tavola: `design/m3-expressive/solids-m3-expressive.html`. Brief: review `code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md` (verdict conditional). Da passare a `/ux-ui-review` (nessuna auto-valutazione in questo documento).

## Rationale

- Il livello token SoliDS e' gia' M3 (F-15); il divario e' nei componenti e nei ruoli colore. La proposta aggiunge, non sostituisce: nessun token `--sd-*` esistente viene rimosso.
- Riconoscibilita' SoliDS: seed blu brand `#2563EB` (hue OKLCH ~263), DM Sans per display/headline/title-large e Inter per il resto (come `typescale` in `base.json`), nomi `--sd-*`, corner scale `--sd-corner-*`, molle `--sd-motion-expressive-*`.
- Evoluzione Expressive: forma come stato (round/square e morph), size XS-XL, state layer, componenti nuovi, molle spatial/effects su ogni transizione.
- Accessibilita' by design: focus 3px/offset 2px ovunque, target 48dp, contorni controlli >= 3:1, testo >= 4.5:1, disabled esente WCAG ma coerente 38/12, selezione non solo colore (spunta, pillola, forma), reduced motion senza overshoot.

## Assunzioni (domande aperte della review non risolte)

- OQ-1: si adottano i color roles M3 come strato **accanto** ai token semantici esistenti (`--sd-color-*` nuovi; `color.text/bg/border/primary...` restano come alias). Palette tonali generate da 3 seed: blu brand `#2563EB`, violetto DS (`violet` di base.json) per il terziario, rosso `#DC2626` per error; neutral/neutral-variant con chroma 0.008/0.016 sulla hue del brand. Tonalita' calcolate per luminanza CIE L* (equivalente al tono HCT) in OKLCH con gamut clipping: **approssimazione**, non l'algoritmo HCT/material-color-utilities.
- Il primary chiaro usa il tono 40 (`#1C55D0`), piu' scuro del brand `#2563EB` (tono ~45) per avere 6.4:1 con on-primary; in scuro tono 80. Il brand resta ancora visiva (seed), non ruolo.
- OQ-2: componenti Expressive web-plausibili in scope: FAB (40/56/96), extended FAB, split button, floating toolbar, navigation bar e rail, loading indicator, progress wavy. Fuori: FAB menu, app bar large/flexible, carousel, button group standard con overflow.
- OQ-3: i componenti `src/components/ui` dovranno consumare i token (strategia fix, non decisa qui). Questa tavola presuppone che lo facciano.
- OQ-4: density 0 su touch, -2 (= -8dp) su `(hover:hover) and (pointer:fine)` solo per size S (40->32), M (56->48) e text field (56->48). XS (32) e' fisso. L'area di tocco/click resta >= 48dp via pseudo-elemento. Toggle manuale nella tavola (auto / 0 / -2).
- OQ-5: nessun render nel brief del reviewer; questa tavola e' verificabile in browser, non sostituisce Storybook.
- Pressed morph: round -> corner "square" della size ridotto (es. M: 16 -> 12); square -> raggio ridotto. Selezionato: round -> square. Le regole esatte della spec M3 per ogni size non sono state verificate su fonte primaria: da confermare.
- Motion: si usano le cubic-bezier gia' nei token (conversione ufficiale molla -> web), non `linear()`. Il loading indicator usa 4 forme `clip-path` con 24 punti (cerchio, squircle, fiore 8 lobi, cookie 5 lobi) e rotazione: approssimazione delle forme M3 (polygon morph reali richiederebbero path interpolati).

## Mapping token proposti (colore)

Nuovi, in `semantic.json` / themes `light.json` e `dark.json` (altri 10 temi: rigenerabili da seed, F-12). Valori calcolati dalla tavola.

| Token | Chiaro | Scuro |
|---|---|---|
| `--sd-color-primary` | `#1C55D0` | `#AAC7FF` |
| `--sd-color-on-primary` | `#FFFFFF` | `#002486` |
| `--sd-color-primary-container` | `#D4E3FF` | `#0239B4` |
| `--sd-color-on-primary-container` | `#001258` | `#D4E3FF` |
| `--sd-color-secondary` | `#535F76` | `#B9C7E1` |
| `--sd-color-on-secondary` | `#FFFFFF` | `#263045` |
| `--sd-color-secondary-container` | `#D5E3FE` | `#3B475D` |
| `--sd-color-on-secondary-container` | `#121B2E` | `#D5E3FE` |
| `--sd-color-tertiary` | `#6650A4` | `#CABEFF` |
| `--sd-color-on-tertiary` | `#FFFFFF` | `#391F6F` |
| `--sd-color-tertiary-container` | `#E4DFFF` | `#4F3789` |
| `--sd-color-on-tertiary-container` | `#260256` | `#E4DFFF` |
| `--sd-color-error` | `#BD1017` | `#FEB4AB` |
| `--sd-color-on-error` | `#FFFFFF` | `#690004` |
| `--sd-color-error-container` | `#FEDAD5` | `#92060D` |
| `--sd-color-on-error-container` | `#420001` | `#FEDAD5` |
| `--sd-color-surface` | `#F6F9FF` | `#111317` |
| `--sd-color-surface-dim` | `#D7DADF` | `#111317` |
| `--sd-color-surface-bright` | `#F6F9FF` | `#37393D` |
| `--sd-color-surface-container-lowest` | `#FFFFFF` | `#0C0E12` |
| `--sd-color-surface-container-low` | `#F1F4F9` | `#1A1C1F` |
| `--sd-color-surface-container` | `#EBEEF3` | `#1E2023` |
| `--sd-color-surface-container-high` | `#E5E8EE` | `#282A2E` |
| `--sd-color-surface-container-highest` | `#E0E3E8` | `#333539` |
| `--sd-color-on-surface` | `#1A1C1F` | `#E0E3E8` |
| `--sd-color-on-surface-variant` | `#424750` | `#C1C7D1` |
| `--sd-color-outline` | `#727781` | `#8C919B` |
| `--sd-color-outline-variant` | `#C1C7D1` | `#424750` |
| `--sd-color-inverse-surface` | `#2E3035` | `#E0E3E8` |
| `--sd-color-inverse-on-surface` | `#EEF1F6` | `#2E3035` |
| `--sd-color-inverse-primary` | `#AAC7FF` | `#1C55D0` |
| `--sd-color-scrim` | `#000000` | `#000000` |
| `--sd-color-shadow` | `#000000` | `#000000` |

Alias di compatibilita' proposti (nessuna rimozione): `color.bg.canvas` = `surface`; `color.bg.surface` = `surface-container`; `color.bg.elevated` = `surface-container-high`; `color.border.default` = `outline-variant` (solo decorativo); **`--input`/bordo controlli = `outline`** (F-05); `color.text.primary` = `on-surface`; `color.text.secondary`/`muted-foreground` = `on-surface-variant` (F-06); `color.bg.overlay` = `scrim` al 32%; `color.border.focus` = `primary`.

Altri token proposti: `--sd-state-hover: .08`, `--sd-state-focus: .10`, `--sd-state-pressed: .10`, `--sd-state-dragged: .16`, `--sd-disabled-content: 38%`, `--sd-disabled-container: 12%`, elevazioni `--sd-elevation-1..3` (ombre M3 a due strati), `--sd-density` (0 / -8px).

Rapporti di contrasto principali (calcolati WCAG): on-primary/primary 6.44 (chiaro) 7.72 (scuro); on-surface-variant sul peggiore surface-container 7.26 / 7.23; outline su surface 4.26 / 5.88; su surface-container-highest 3.49 / 3.88; outline-variant 1.61 / 1.99 (decorativo, mai per controlli). Elenco completo nella tavola.

## Mapping finding -> soluzione (sezioni della tavola)

| Finding | Soluzione | Sezione |
|---|---|---|
| F-01 focus | anello 3px offset 2px su ogni componente, mai `outline-hidden` | State layer, tutti i componenti |
| F-02 target 48dp | pseudo-elemento che estende l'area, wrapper 48x48 per checkbox/switch, slider 48 | Pulsanti, Controlli |
| F-03 ruoli | tabella ruoli completa chiaro/scuro | Colore |
| F-04 state layer | overlay 8/10/10/16 in currentColor | State layer |
| F-05 bordo form | `outline` >= 3:1 | Campi, Controlli |
| F-06 muted | `on-surface-variant` >= 4.5:1 su ogni container | Colore (prima/dopo) |
| F-07 forma pulsanti | XS-XL, round/square, morph, toggle, connected group | Forma, Pulsanti |
| F-08 mancanti | FAB, extended, split, toolbar, nav bar/rail, loading, wavy | FAB e toolbar, Navigazione, Progress |
| F-09 molle | spatial/effects dai token su ogni transizione, reduced motion | Motion |
| F-10 type | 15 stili + emphasized, label-large sui pulsanti | Tipografia |
| F-11 scrim/elevazione/tooltip | scrim 32%, container tonali, tooltip inverse/rich | Card e elevazione, Dialog |
| F-12 tonal palettes | palette 0-100 da seed | Colore |
| F-13 scale duplicate | una sola scala corner e durate fast/default/slow | Forma, Motion |
| F-14 disabled/selezione | 38/12, spunta e pillola | State layer, Navigazione, Controlli |
| F-15 | nessun token rimosso | Introduzione |

## Fuori scope / limiti

- Nessuna modifica a `src/` o `registry/`; la tavola e' solo proposta visiva e di token.
- Dynamic color a runtime, contrast levels (standard/medium/high) e generazione degli altri 10 temi: non progettati.
- Snackbar, chip, tabs, list, search bar, date/time picker, menu completi, bottom/side sheet: non coperti.
- Tavola non testata con screen reader reali; `role="switch"` su checkbox, roving tabindex non implementato su toolbar (tutti i pulsanti in tab order).
- Il font si carica da Google Fonts (DM Sans, Inter); offline cade su system sans.
- Handoff: il TPM puo' allegare il path di questo deliverable come `ui_design_spec:` ai TSK FE (single-writer TPM).
