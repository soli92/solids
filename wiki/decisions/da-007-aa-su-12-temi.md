---
id: da-007-aa-su-12-temi
type: decision
title: "DA-007 — Contrasto AA richiesto su tutti i 12 temi"
status: accepted
created: 2026-12-02
updated: 2026-12-02
sources:
  - "code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §N-01"
  - "code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §Domande aperte"
  - "scripts/m3-roles.mjs §TEXT_PAIRS"
context: EP-007
---

# DA-007 — AA su tutti i 12 temi

## Contesto

La review di iterazione 2 (render reale su Storybook) ha trovato **N-01 (major)**: il testo `primary` (bottoni outline/ghost/link/elevated, tab selezionata, trigger menubar) non raggiungeva 4.5:1 in quattro temi nominati: fantasy 4.11, captain-america 3.70, vegeta 3.42, inuyasha 3.04. Il controllo `m3-roles --check` riportava OK perche' `TEXT_PAIRS` non conteneva le coppie primary-su-surface.[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2.md §N-01] La review chiedeva (OQ-1) se AA valesse per tutti i temi o solo light/dark.

## Decisione

Decisione del maintainer: **AA su tutti i 12 temi**. `primary` ed `error` devono essere >= 4.5:1 su ogni `surface-container-*`. Le coppie `[primary, surface-*]` e `[error, surface-*]` sono state aggiunte a `TEXT_PAIRS`, cosi' `--check` e `tokens-sanity` le verificano.[^src: scripts/m3-roles.mjs §TEXT_PAIRS]

## Conseguenze

- Corretto N-01 nei temi fantasy, captain-america, vegeta, inuyasha (rigenerazione dei ruoli con nudge AA).
- Un nuovo tema non passa `tokens-sanity` se primary/error non raggiungono 4.5:1 sulle superfici.
- Il contrasto di `outline` resta >= 3:1 (non-text) sulle superfici.
- Il vincolo vale per il testo; non per i contenitori decorativi. Collegato a [[a11y-token-audit]] e [[foundations/colors]].
- Stato: [[m3-expressive-shadcn]].
