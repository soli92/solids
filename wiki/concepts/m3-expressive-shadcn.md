---
id: m3-expressive-shadcn
type: concept
title: "Material 3 Expressive sul modello shadcn (EP-007)"
status: draft
created: 2026-12-02
updated: 2026-12-02
sources:
  - "management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §Storie"
  - "design/m3-expressive/implementation-brief.md §Fondamenta già pronte (non modificarle)"
  - "design/m3-expressive/spec.md"
  - "code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md §F-01..F-15"
  - "code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §Nuovi finding"
  - "scripts/m3-roles.mjs"
  - "src/tokens/base.json §state"
---

# Material 3 Expressive sul modello shadcn (EP-007)

Epic EP-007 (2026-12-02, in corso, rilascio **4.0.0** in attesa del maintainer): dopo i token (EP-002..EP-006, vedi [[material-3-expressive-2026]]) l'M3 Expressive arriva **nei componenti**. Principio: nomi e API shadcn invariati, valori e comportamenti M3 ([[da-005-m3-expressive-sul-modello-shadcn]]). Cambi di default: [[da-006-rilascio-4-0-0-cambi-di-default]]. Vincolo di contrasto: [[da-007-aa-su-12-temi]].

## Percorso

1. Review UX/UI statica (iter 1): verdict **conditional**, F-01..F-15 (8 major).[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md §F-01..F-15]
2. Proposta del designer: `design/m3-expressive/spec.md` e tavola `solids-m3-expressive.html`; regole in `implementation-brief.md`.
3. Implementazione in sei storie (US-011..US-016) su `src/components/ui`.
4. Review iter 2 su Storybook (render reale): verdict **conditional**; dei 15 finding 10 risolti, 4 parziali, 1 punto di forza; nuovi N-01..N-13 (1 major, 8 minor, 4 info).[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §Nuovi finding]
5. Correzioni dell'iter 2 nella stessa sessione (vedi [[gaps]] GAP-016); residui in GAP-017.

## Storie

| US | Perimetro | Finding |
|---|---|---|
| US-011 | Fondamenta: ruoli colore, rimappatura shadcn, bridge Tailwind, state layer | F-03, F-05, F-06, F-11, F-12, F-13 |
| US-012 | Pulsanti e azioni (+ FAB, split button, toolbar) | F-01, F-02, F-04, F-07, F-08, F-10, F-14 |
| US-013 | Controlli form | F-01, F-02, F-04, F-05, F-06, F-14 |
| US-014 | Overlay | F-09, F-11 |
| US-015 | Navigazione e superfici (+ navigation bar/rail) | F-03, F-08, F-10 |
| US-016 | Progress e loading indicator | F-08, F-09 |

[^src: management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §Storie]

## Ruoli colore M3

`scripts/m3-roles.mjs` scrive il blocco `color.role` in `semantic.json` e in ognuno dei 12 `themes/*.json` (token `--sd-color-role-*`): primary/secondary/tertiary/error con `on-*` e `*-container`, `surface`, `surface-dim/bright`, `surface-container-lowest..highest`, `on-surface`, `on-surface-variant`, `outline`, `outline-variant`, `inverse-*`, `scrim`, `shadow`.[^src: scripts/m3-roles.mjs §ROLE_KEYS]

- **light/dark**: valori espliciti dalla spec, seed `#2563EB`, palette tonali approssimate in OKLCH.
- **Temi nominati**: derivati dai token legacy del tema, poi ogni coppia testo e' spinta fino ad AA (4.5:1) e `outline` a 3:1 su ogni surface-container.
- Idempotente; `--check` riporta senza scrivere ed esce con 1 in caso di errore. `scripts/tokens-sanity.mjs` richiama `checkRoles` su semantic e 12 temi.[^src: scripts/tokens-sanity.mjs §checkRoles]
- `src/css/shadcn.css` rimappa le variabili shadcn (`--input` su outline, `--muted-foreground` su on-surface-variant, `--border` su outline-variant, `--card`/`--popover` sui surface-container); nomi invariati.

Classi Tailwind: `bg-surface-container*`, `text-on-surface(-variant)`, `border-outline`, `bg-inverse`, `bg-scrim/32`, `bg-primary-container`, `bg-tertiary*`, `bg-destructive-container`.[^src: design/m3-expressive/implementation-brief.md §Fondamenta già pronte (non modificarle)]

## Token e utility di interazione

- Blocco `state` in `base.json`: hover 0.08, focus 0.1, pressed 0.1, dragged 0.16, disabled-content 0.38, disabled-container 0.12.[^src: src/tokens/base.json §state]
- Utility in `src/css/tailwind.css`: `state-layer` (via `::before`), `focus-ring` / `focus-ring-inset` (3px, offset 2px), `state-disabled` / `state-disabled-content`, `touch-target` (area 48x48 via `::after`), `motion-m3` (effects per colore/opacita', spatial fast per forma/dimensione), `rounded-corner-none..full`.[^src: design/m3-expressive/implementation-brief.md §Fondamenta già pronte (non modificarle)]
- Regole d'uso: niente `outline-hidden`/`ring-1|2`, niente `disabled:opacity-50`, niente `duration-*`/`ease-*` cablati negli overlay, scrim `bg-scrim/32`, forma come stato su pressed e selezionato.[^src: design/m3-expressive/implementation-brief.md §Regole M3 da applicare]
- Hook `src/hooks/use-web-animation.ts` (`usePrefersReducedMotion`, `useWebAnimation`, `arcKeyframes`, `ARC_LENGTH`).[^src: src/hooks/use-web-animation.ts §export]

## Componenti

- **Aggiornati** (stessi nomi e `data-slot`): button, button-group, toggle, toggle-group, input/textarea/select, checkbox, radio-group, switch, slider, input-otp, input-group, field, dialog/alert-dialog/sheet/drawer, popover/hover-card/tooltip, menu, command, sonner/toast, tabs, navigation-menu, sidebar, card, badge, alert, accordion, table, progress, spinner.
- **Nuovi**: `Fab` (`fab.tsx`, extended con `label`), `SplitButton`/`SplitButtonAction`/`SplitButtonTrigger`, `Toolbar`/`ToolbarButton`/`ToolbarSeparator`, `NavigationBar`/`NavigationBarItem`, `NavigationRail`/`NavigationRailItem`, `LoadingIndicator`.[^src: src/components/ui/fab.tsx §export][^src: src/components/ui/navigation-rail.tsx §export]
- **Button**: size xs/sm 32, default 40, lg 56, xl 96, 2xl 136 (piu' le `icon*` shadcn); prop `shape` `round`|`square`; il raggio vive in `--btn-r` e fa morph su pressed e selezionato.[^src: src/components/ui/button.tsx §buttonVariants]
- Story manuali in `src/stories/m3/` (`actions`, `form`, `navigation-surfaces`, `overlays`, `progress`), titolo `SoliDS/M3/<Gruppo>`.

## Esito dell'iterazione 2 e correzioni

Corretti: N-01 (primary/error AA nei temi fantasy, captain-america, vegeta, inuyasha), N-02 (story Toast con Provider+Viewport), N-03 (Storybook monta il Toaster DS), N-04 (input-group: classi `has-[]` costruite con template string non generate da Tailwind, rese letterali; ripristina focus/invalid del gruppo), N-05 (Drawer `autoFocus`), N-07 (aria-label su `CommandInput` e thumb dello slider), N-08 (radio in errore resta rosso da selezionato), N-09 (icone alert nella story), N-11 (demo toggle), N-13 (file input stilizzato). Parziali: N-06 (touch-target su tab segmented, trigger menubar, azioni snackbar; input `sm` 40 resta denso), N-12 (solo testo della story). Non corretti per scelta: N-10, F-12 residuo (palette OKLCH, non HCT), F-13 residuo (`--sd-corner-*` accanto a `--radius-*`), entrambi tracciati in [[gaps]] GAP-017. Dettaglio e domande aperte: [[gaps]] GAP-016 e GAP-017.

## Pagine correlate

[[material-3-expressive-2026]] · [[foundations/colors]] · [[foundations/accessibility-and-motion]] · [[foundations/tokens]] · [[component-inventory]] · [[shadcn-integration]] · [[foundations/themes]]
