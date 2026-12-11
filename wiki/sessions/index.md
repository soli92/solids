---
id: sessions-index
type: index
title: Sessioni — indice dei session-close
status: draft
created: 2026-12-03
updated: 2026-12-11
sources:
  - "raw/sessions/session-2026-12-03-18-2d7c587f.md"
  - "raw/sessions/session-2026-12-11-12-0af5013c.md"
---

# Sessioni

Indice dei documenti di fine sessione (`/session-close`, protocollo `.claude/skills/session-close-protocol.md`) presenti in `raw/sessions/`. Una riga per sessione: il contenuto resta nel raw, qui si linkano le pagine wiki che registrano gia' decisioni e gap (nessuna duplicazione).

| Data | Operatore | Esito | Contesto | Raw | Pagine wiki collegate |
|------|-----------|-------|----------|-----|-----------------------|
| 2026-12-03 | soli92 | completed (auto-derivato) | Marchio «Soli» v1: protocollo logo F0-G6, integrazione nel DS, release 4.1.0 | `raw/sessions/session-2026-12-03-18-2d7c587f.md` | [[da-008-marchio-personale-soli-tre-forme]], [[da-009-adozione-marchio-soli-v1]], [[logo-linee-guida-soli-v1]], [[logo-indice]], [[gaps]] |
| 2026-12-11 | soli92 | completed (auto-derivato) | Componente Chat (chat bot e console agentica), wiki approved, release 4.2.0 | `raw/sessions/session-2026-12-11-12-0af5013c.md` | [[chat-component]], [[componente-chat]], [[gaps]] |

[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Sommario]
[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Sommario]

## session-2026-12-03-18-2d7c587f

Sessione 09:01-18:41 UTC (factory 2.50). Il marchio «Soli» sostituisce il logo di SoliDS; PR #3 e #4 mergiate su main, rilascio @soli92/solids 4.1.0 (commit 82b1e52) con deploy di Storybook su GitHub Pages.[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Sommario]

- **Decisioni**: registrate in [[da-009-adozione-marchio-soli-v1]] (segno Ṡ «Spina», colore Verderame, consegna compatibile, F4 saltata con rischio accettato) e [[da-008-marchio-personale-soli-tre-forme]]. Sul tema Fantasy e sulle varianti `IconSoli*Gold` che seguono il tema: [[logo-linee-guida-soli-v1]].[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Decisioni prese]
- **Gap**: GAP-019 chiuso (G6) e GAP-023 risolto (grafia «Soli») il 2026-12-03; la sessione elenca ancora aperti GAP-018, GAP-020, GAP-021, GAP-022, GAP-024, GAP-025 e GAP-026 (parzialmente risolto, licenza del marchio aperta). Stato canonico in [[gaps]].[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Gap aperti]
- **Task**: EP-001 e US-001 chiuse (TSK-001..007 done, commit 4e865d2).[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Task avanzati]
- **Artefatti**: `design/logo/`, componenti `Logo`/`LogoMark`/`LogoWordmark`, `docs/brand-assets/soli-logo/`, token `--sd-color-soli-*` e `--sd-color-logo-*` (base, semantic, 12 temi), pagina Storybook «Linee guida logo», report a11y e visual G6 in `code_quality/reports/`.[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Artefatti toccati]

### Insight operativi della sessione

Non esiste una pagina wiki dedicata a Storybook o al workflow di rilascio dove annotarli, quindi restano qui (dichiarati dalla sessione, non verificati dal keeper):

- Le storie UI sono generate da `scripts/ui-story-data.mjs`: modifiche dirette ai `.stories.tsx` vengono sovrascritte da `registry:sync` / `ui:stories`.
- Il workflow Release pubblica anche Storybook su GitHub Pages; `storybook-pages.yml` serve solo per deploy manuali.
- La capability a11y e' spenta in `factory.config.yaml`: l'agente a11y-specialist si ferma; lo scan G6 e' stato fatto direttamente con axe-core.
- Controlli manuali residui: favicon in browser reale, conferma della nota di licenza del marchio (proposta nella 4.1.0), README su GitHub/npm, avatar GitHub/npm.
- Contrasto della pagina docs: link #029cfd e colori Prism del tema docs di Storybook sotto 4,5:1, problema comune a tutte le pagine MDX del DS.[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Insight]

## session-2026-12-11-12-0af5013c

Sessione 11:15-12:37 UTC (factory 2.51). Nuovo componente `Chat` (varianti default e console) per chat bot e console in ascolto di attivita' agentiche; PR #5 mergiata su main (merge 7954f79), rilascio @soli92/solids 4.2.0 (commit 4f0933b) con Storybook su GitHub Pages, branch `feat/chat` cancellato.[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Sommario]

- **Decisioni**: registrate in [[chat-component]] (approved; un file composabile con due varianti, prop `from`, tool call con `<details>`, nessun parser markdown, etichette di default in inglese) e nella source [[componente-chat]]. La correzione su `motion-reduce` e le promozioni draft → review → approved (con riconferma) sono in `log.md`. La modifica a `src/` e `registry/` e' stata fatta su richiesta esplicita dell'autore, nonostante la nota di CLAUDE.md.[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Decisioni prese]
- **Gap**: nessun gap nuovo oltre a GAP-027 (altri temi, screen reader reali, prestazioni con molte migliaia di righe; P3, aperto). Stato canonico in [[gaps]].[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Gap aperti]
- **Task**: nessun task avanzato.[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Task avanzati]
- **Artefatti**: `src/components/ui/chat.tsx`, story `src/stories/ui/chat.stories.tsx` generate da `scripts/ui-story-data.mjs`, registry shadcn (`registry/solids/chat/chat.tsx`, `registry.json`, `registry/r/`), `raw/2026-12-11-componente-chat.md`, pagine wiki `concepts/chat-component.md` e `sources/componente-chat.md`.[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Artefatti toccati]

### Insight operativi della sessione (2026-12-11)

Nessuna pagina wiki adatta (dichiarati dalla sessione, non verificati dal keeper):

- In un contenitore flex-col, `flex-1` annulla l'altezza calcolata di una textarea autoresize: in colonna usare `w-full`.
- Le classi `sd-type-*` di `utilities.css` non sono in un layer: vincono sulle utility Tailwind e non vanno usate nelle varianti arbitrarie.
- `React.Children.count` conta anche false/null: per i figli reali usare `React.Children.toArray(children).length`.
- L'agente orchestrator non ha Bash: per `approved_at` (EP-127) l'ora di sistema va passata nel prompt.
- `/wiki-correct` su una pagina approved aggiunge `## Aggiornamenti (vYYYY-MM-DD)` senza riscrivere il corpo e richiede riconferma `/promote approved` per il check 4bq.
- Dopo il workflow Release, `npm view` mostra la nuova versione solo dopo alcuni minuti (cache del registro).
- Il repo non ha playwright tra le dipendenze: le prove interattive hanno usato playwright-core di un altro repo locale.[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Insight]
