---
id: da-006-rilascio-4-0-0-cambi-di-default
type: decision
title: "DA-006 — Rilascio major 4.0.0 per i cambi di default di EP-007"
status: accepted
created: 2026-12-02
updated: 2026-12-02
sources:
  - "management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §Rischi e note"
  - "src/components/ui/button.tsx §buttonVariants"
context: EP-007
---

# DA-006 — Rilascio major 4.0.0

## Contesto

EP-007 ([[da-005-m3-expressive-sul-modello-shadcn]]) mantiene i nomi e le API, ma cambia **default visivi e dimensionali**. L'epic annotava che i cambi visivi senza cambio di API richiedevano una decisione sul tipo di rilascio (minor o major).[^src: management/kanban/EP-007-m3-expressive-shadcn/EP-007.md §Rischi e note]

## Decisione

Decisione del maintainer (2026-12-02): rilascio **major, 4.0.0**. Cambi di default che lo motivano:

| Componente | Cambio |
|---|---|
| `Input`, `Textarea`, `SelectTrigger` | alti 56; `size="sm"` = 40. **`size` ora e' la variante**, non l'attributo HTML `size` |
| `Button` | `sm`/`xs` 32, default 40, `lg` 56; nuove `xl` 96 e `2xl` 136; nuova prop `shape` `round`\|`square`[^src: src/components/ui/button.tsx §buttonVariants] |
| Header di `Dialog` e `Sheet` | allineati a sinistra |
| `AlertDialogCancel` | diventa un text button |
| Sidebar (stato a icone) | `5rem` |
| `Spinner` | ridisegnato |
| `Drawer` | `autoFocus` di default (N-05) |

## Conseguenze

- Chi passava `size` HTML a Input/Textarea/Select deve migrare (il nome ora seleziona la variante di altezza).
- La migrazione 3.x → 4.0 e' documentata nella pagina Storybook `docs/migration-4.0.mdx` e nella sezione «Migrazione 3.x → 4.0» del `README.md` (come per 2.x → 3.0); redatta il 2026-12-02 (GAP-017, voce 8).[^src: docs/migration-4.0.mdx]
- Il rilascio npm resta in attesa del maintainer, come per 3.1.0..3.4.0 (vedi [[material-3-expressive-2026]]).
- Stato: [[m3-expressive-shadcn]].
