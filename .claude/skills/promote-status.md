---
name: promote-status
description: Procedura canonica per la transizione di status delle pagine wiki (draft → review → approved). Eccezione di scrittura su wiki/, riservata all'orchestrator.
---
# Operazione `/promote` (canonica)

Riferimenti: `wiki-log-entry` (template `promote`), `PATTERN.md §3` (operazione
canonica) e `§10` (eccezione di scrittura su wiki/).

## Chi può eseguirla

**Solo l'orchestrator.** È l'unica eccezione strutturata in cui un agente
diverso da `wiki-keeper` modifica il frontmatter di una pagina wiki/. La
modifica è **meccanica** e ristretta a `status:` e `updated:`, più `approved_at:` quando il
target è `approved` (EP-127).

## Trigger

L'umano invoca `/promote <path> [<new-status>]` come slash command.

## Transizioni legali

```
draft → review → approved
```

- Mai salti (no `draft → approved`).
- Mai retrocessione senza passare per `deprecated`.
- `approved → deprecated` legale (decisione esplicita di deprecazione).
- `deprecated → archived` legale (pagina fuori uso permanente).

Se l'umano non specifica `<new-status>`, applica la transizione successiva
naturale (`draft → review` o `review → approved`).

**Riconferma** (`approved → approved`, EP-127): `/promote <path> approved` su una pagina già
`approved`, dopo che il maintainer (o chi ha ricevuto da lui la rilettura) l'ha riletta perché il
check 4bq la segnalava «approvazione non corrente». Aggiorna solo `approved_at:` (ora) e `updated:`
(oggi); il log dice `approved → approved (riconferma)`. Senza una rilettura dichiarata non si fa:
rinfrescare la data serve a dire che il contenuto attuale è stato letto, non a spegnere il WARNING.

## Procedura

1. **Read** della pagina target.
2. Estrai `status:` corrente dal frontmatter YAML.
3. Calcola target legale (vedi tabella sopra). Se illegale → **STOP**: rifiuta
   in chat, suggerisci il passo intermedio.
4. **Edit meccanico**: cambia **solo** i campi `status:` e `updated:`
   (= oggi, YYYY-MM-DD) nel frontmatter YAML. **Mai toccare il corpo della
   pagina.** Mai toccare altri campi (`type`, `sources`, `tags`, `created`).
   Se il target è `approved`, scrivi anche `approved_at:` con data e ora ISO 8601 con fuso
   (`2026-12-02T15:04:00+01:00`), aggiungendolo o sostituendolo. È la data da cui il check 4bq
   giudica se l'approvazione copre ancora il contenuto: una pagina `approved` con `updated:` o
   una sezione `## Aggiornamenti (vYYYY-MM-DD)` successivi a quel giorno è «approvazione non
   corrente» (WARNING, la pagina resta `approved`; decide il maintainer).
5. Append a `wiki/log.md` secondo `wiki-log-entry` (template `promote`):
   ```
   [YYYY-MM-DD HH:MM] promote — <path> <old-status> → <new-status> — files touched: 1
   ```
   Per la riconferma: `... promote — <path> approved → approved (riconferma) — files touched: 1`.

## Refusal cases

- Path non esiste → rifiuta, suggerisci `Glob` per verificare.
- `status:` corrente non trovato nel frontmatter → rifiuta, indica all'umano di
  contattare `wiki-keeper`.
- Transizione illegale → rifiuta, mostra il passo intermedio richiesto.
- Pagina è un `log.md`, `gaps.md`, `index.md` o file in `query/`/`lint/`:
  rifiuta, queste pagine non hanno ciclo di status.

## Anti-pattern (vietati)

| Anti-pattern | Correzione |
|---|---|
| Modificare il corpo della pagina "per coerenza" | Vietato. Solo `status:`, `updated:` e, a `approved`, `approved_at:`. |
| Promuovere a `approved` senza `approved_at:` | Vietato. Senza data il check 4bq non può dire se l'approvazione è corrente. |
| Saltare `review` (`draft → approved` diretto) | Vietato. Richiede 2 invocazioni separate. |
| Promuovere senza loggare in `wiki/log.md` | Vietato. Log obbligatorio. |
| Promuovere pagine in `wiki/query/` o `wiki/lint/` | Vietato. Non hanno status. |
