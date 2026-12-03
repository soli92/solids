---
name: scrivi-wiki-page
description: Template e regole per scrivere una pagina della wiki llm-style (karpathy).
---
# Procedura per scrivere una pagina `wiki/`

Riferimenti: `citation-rules` (citazioni e wikilink), `wiki-gap-protocol`
(informazione assente).

## Path (karpathy-style)

- Source: `wiki/sources/<kebab-slug>.md` (uno per documento raw ingerito)
- Concept: `wiki/concepts/<kebab-slug>.md` (concetto di dominio)
- Entity: `wiki/entities/<kebab-slug>.md` (persona / organizzazione / prodotto)
- Synthesis: `wiki/syntheses/<kebab-question>.md` (risposta cross-source consolidata)
- Runbook: `wiki/runbooks/<kebab-slug>.md` (playbook operativo)
- Incident: `wiki/incidents/YYYY-MM-DD-<kebab-slug>.md` (post-mortem)

## Frontmatter minimo

```yaml
---
type: source | concept | entity | synthesis | runbook | incident | gap
sources: ["raw/YYYY-MM-DD-<slug>.pdf", ...]   # vuoto per syntheses puramente derivate
status: draft | review | approved
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags: [...]
---
```

**Esenzione `type: gap` / `wiki/gaps.md`**: il registro dei gap e' append-only e non ha fonti
proprie (ogni riga cita il suo contesto). Per `wiki/gaps.md` il frontmatter minimo e'
`type`, `status`, `created`, `updated`: `sources` e `tags` non sono richiesti e la loro
assenza non e' un finding (vedi `lint-checks-citation` §missing-frontmatter-field).

## Struttura corpo

```markdown
# <Titolo>
> <Tesi centrale in una riga>

## Contesto
<Perché esiste questa pagina> [^src: raw/<data>-<nome>.txt §<sez>]

## Dettaglio
<Contenuto principale con citazioni>

## Figure e Diagrammi
[FIG-NN](../../raw/images/<data>-<nome>-fig-NN.md) — <didascalia>

## Concetti correlati
[[<concetto-correlato>]]

## Pagine collegate
[[<altra-pagina>]]

## Storie collegate
<!-- Sezione gestita dal product-manager — non modificare se sei wiki-keeper -->
```

## Regole stilistiche

- Citazioni e wikilink: vedi `citation-rules` (forma, soglia 20 parole, cascade).
- Informazione assente nei `raw/` → apri un gap (vedi `wiki-gap-protocol`),
  non inventare.
- Update di pagina già `review`: aggiungi `## Aggiornamenti (vYYYY-MM-DD)`,
  non sovrascrivere.
- No emoji nel contenuto wiki.
- No timestamp in prosa (vivono nel frontmatter).
