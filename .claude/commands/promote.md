---
description: Promuove una pagina wiki (draft → review → approved). Invoca orchestrator.
argument-hint: "<path-pagina> [<new-status>]"
---

Argomenti: `<path-pagina> [<new-status>]`.

Esempi:
- `/promote wiki/concepts/event-sourcing.md` → next state dal corrente
- `/promote wiki/concepts/event-sourcing.md approved` → target esplicito

Invoca l'agente `orchestrator` via `Agent` (è l'unico autorizzato a editare `status:` frontmatter di pagine wiki — vedi PATTERN.md §10 + orchestrator agent prompt).

L'orchestrator:
1. Legge la pagina target.
2. Calcola transizione legale: `draft → review → approved`, mai salti. Su una pagina gia' `approved`, `/promote <path> approved` e' una **riconferma** dopo una rilettura dichiarata (check 4bq, EP-127): aggiorna solo `approved_at:` e `updated:` (skill `promote-status` §Riconferma).
3. Edita **solo** `status:` e `updated:` nel frontmatter YAML (a `approved` anche `approved_at:`, ISO 8601 con fuso: EP-127, check 4bq). Mai il corpo.
4. Append a `wiki/log.md` la riga di promotion.

Se la transizione è illegale → orchestrator rifiuta e suggerisce il passo intermedio. Niente auto-fix.
