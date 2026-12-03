---
id: sessions-index
type: index
title: Sessioni — indice dei session-close
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/sessions/session-2026-12-03-18-2d7c587f.md"
---

# Sessioni

Indice dei documenti di fine sessione (`/session-close`, protocollo `.claude/skills/session-close-protocol.md`) presenti in `raw/sessions/`. Una riga per sessione: il contenuto resta nel raw, qui si linkano le pagine wiki che registrano gia' decisioni e gap (nessuna duplicazione).

| Data | Operatore | Esito | Contesto | Raw | Pagine wiki collegate |
|------|-----------|-------|----------|-----|-----------------------|
| 2026-12-03 | soli92 | completed (auto-derivato) | Marchio «Soli» v1: protocollo logo F0-G6, integrazione nel DS, release 4.1.0 | `raw/sessions/session-2026-12-03-18-2d7c587f.md` | [[da-008-marchio-personale-soli-tre-forme]], [[da-009-adozione-marchio-soli-v1]], [[logo-linee-guida-soli-v1]], [[logo-indice]], [[gaps]] |

[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Sommario]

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
