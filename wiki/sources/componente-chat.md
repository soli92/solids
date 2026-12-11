---
id: source-componente-chat
type: source
title: "Sorgente — Componente Chat (11/12/2026)"
status: draft
created: 2026-12-11
updated: 2026-12-11
sources:
  - "raw/2026-12-11-componente-chat.md"
---

# Sorgente — Componente Chat

Specifica (`type: component-spec`, 2026-12-11) del componente `Chat` ricavata da `src/components/ui/chat.tsx` e dalla story `src/stories/ui/chat.stories.tsx` (branch `feat/chat`, PR #5, commit 78b3df6). File raw: `raw/2026-12-11-componente-chat.md`.

## Cosa dice, in breve

- Richiesta dell'autore: componente chat completo, stile chat bot, snello e veloce, usabile anche per console che seguono attivita' agentiche.[^src: raw/2026-12-11-componente-chat.md §Richiesta]
- Due varianti (`default`, `console`) con una sola API; parti composabili e tre hook.[^src: raw/2026-12-11-componente-chat.md §Varianti]
- Auto-scroll con `ResizeObserver`, streaming con `aria-busy`, composer con invio/stop e IME.[^src: raw/2026-12-11-componente-chat.md §Comportamenti]
- Verifiche fatte e non fatte dichiarate esplicitamente.[^src: raw/2026-12-11-componente-chat.md §Verifica fatta il 2026-12-11]

## Cosa e' stato ingerito

Tutto, in [[chat-component]]; inventario aggiornato in [[component-inventory]]; lacune di verifica in `wiki/gaps.md` (GAP-027).

## Limiti

- Esiti di build, test Playwright e controllo del tema scuro sono dichiarati dalla fonte, non rieseguiti.
- `src/`, `registry/` e `scripts/` non sono stati letti in questo ingest: i nomi di file, prop e parti sono quelli del raw.
- La PR #5 risultava non unita al 2026-12-11.

## Pagine correlate

[[chat-component]], [[component-inventory]], [[registry-model-1]].
