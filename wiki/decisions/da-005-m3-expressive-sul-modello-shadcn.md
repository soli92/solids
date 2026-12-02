---
id: da-005-m3-expressive-sul-modello-shadcn
type: decision
title: "DA-005 — Material 3 Expressive sul modello shadcn (fork di src/components/ui)"
status: accepted
created: 2026-12-02
updated: 2026-12-02
sources:
  - "management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §EP-007 — Material 3 Expressive sul modello shadcn"
  - "design/m3-expressive/implementation-brief.md §Principio"
  - "code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md §F-03"
context: EP-007
---

# DA-005 — Material 3 Expressive sul modello shadcn

## Contesto

La review UX/UI statica del 2026-12-02 (verdict conditional, 15 finding F-01..F-15) ha mostrato che il livello token e' allineato a M3 (F-15, punto di forza), mentre i componenti no: ruoli colore assenti (F-03), nessuno state layer (F-04), anello di focus aggirato (F-01), bordi dei controlli sotto 3:1 (F-05), forme non Expressive (F-07).[^src: code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md §F-01..F-15] La review lasciava aperta la domanda se i ruoli M3 e le palette dei 12 temi fossero difetti o scelte (OQ-1).

## Decisione

Decisione del maintainer (2026-12-02): applicare direttive e stile M3 Expressive **mantenendo il modello shadcn**.[^src: management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §EP-007 — Material 3 Expressive sul modello shadcn]

- Nomi delle variabili shadcn (`--background`, `--primary`, ...) e API `cva`/props dei componenti **retrocompatibili**; cambiano i **valori** e i comportamenti (M3).
- Le aggiunte (varianti, size, props, componenti) sono ammesse; le rimozioni no.[^src: design/m3-expressive/implementation-brief.md §Principio]
- I ruoli M3 si aggiungono come token `--sd-color-role-*` e come variabili shadcn aggiuntive; `shadcn.css` rimappa le variabili shadcn sui ruoli.
- `src/components/ui` diventa di fatto un **fork di shadcn**: `npx shadcn add` sovrascriverebbe i componenti (vedi [[shadcn-integration]], [[registry-model-1]]).
- **F-03 e F-12 sono difetti**, non scelte: i ruoli colore devono esistere in tutti i 12 temi.

## Conseguenze

- Un consumer che usa `<Button variant="outline">` o `buttonVariants({ variant: "ghost" })` non cambia codice; cambia l'aspetto.
- Il registro e i componenti non vanno risincronizzati da upstream shadcn senza una revisione manuale del diff.
- Rilascio e cambi di default: vedi [[da-006-rilascio-4-0-0-cambi-di-default]]. Vincolo di contrasto: [[da-007-aa-su-12-temi]].
- Implementazione e stato: [[m3-expressive-shadcn]].
