---
id: index
type: index
title: SoliDS — Design System Wiki
status: approved
created: 2026-06-15
updated: 2026-12-03
sources: [raw/2026-11-26-material-design-novita-2026.md, "raw/2026-12-03-logo-*.md (12 report)", README.md, AGENTS.md, src/tokens/, AI_LOG.md, docs/foundations/, docs/principles.mdx, docs/roadmap.mdx, docs/registry-model-1.md, docs/shadcn-integration.md]
---

# SoliDS Wiki

Design system personale @soli92/solids — token semantici (light/dark), shadcn/ui compat, Storybook su GitHub Pages.

## Concepts

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Design System Overview](concepts/design-system-overview.md) | stable | Scopo, architettura, consumer |
| [Token Architecture](concepts/token-architecture.md) | stable | Base/semantici/temi, naming, CSS output |
| [Component Inventory](concepts/component-inventory.md) | stable | 56 componenti categorizati |
| [Design Principles](concepts/design-principles.md) | draft | 6 principi fondanti (Token-first, SSOT, A11y, ecc.) |
| [Icon System](concepts/icon-system.md) | draft | SolidsIcon wrapper, glyphs, tematiche, bridge @/lib/icons |
| [Brand Assets](concepts/brand-assets.md) | draft | soli-icons, soli-category-icons, workspace-icons normalizzati; aggiornamento 2026-12-03: audit del logo (ricalchi, viewBox, manifest, nessuna variante theme-aware) |
| [Struttura docs/ e pipeline factory](concepts/docs-structure.md) | draft | Anatomy docs/, foundations MDX, docs/raw/ pipeline |
| [Development History](concepts/development-history.md) | draft | 5 fasi sviluppo AI-assisted, decisioni architetturali, commit notevoli |
| [Registry Model 1](concepts/registry-model-1.md) | draft | Flusso consumer, namespace @solids, blocchi shadcn, workflow manutentori |
| [Shadcn Integration](concepts/shadcn-integration.md) | draft | Setup rapido, temi, token CSS, mapping shadcn vars |
| [Roadmap](concepts/roadmap.md) | draft | Stato attuale completato, prossimi step, visione |
| [Material 3 Expressive sul modello shadcn (EP-007)](concepts/m3-expressive-shadcn.md) | draft | Componenti M3 Expressive con API shadcn invariate: ruoli colore `--sd-color-role-*` su 12 temi, state layer, focus 3px, nuovi Fab/SplitButton/Toolbar/NavigationBar/NavigationRail/LoadingIndicator; rilascio 4.0.0 in attesa; GAP-016 chiuso, GAP-017 aperto |
| [Material 3 Expressive (2026)](concepts/material-3-expressive-2026.md) | draft | Riferimento esterno: breakpoint, spaziatura 8dp, densita', motion a molle, shape, typography; stato in soli-ds: 2.1.0 additivo + 3.0.0 default M3 (EP-002) + 3.1.0 typescale/scaffold/overlay (EP-003) + 3.2.0 language height/scaffold completo (EP-004) + 3.3.0 interlinee ufficiali, scaffold React, difetti plancia (EP-005) + 3.4.0 spessori bordo e focus 3px (EP-006); GAP-006..015 chiusi |

| [Componente Chat](concepts/chat-component.md) | draft | `Chat` (2026-12-11): varianti default/console, parti `Chat*` e hook, auto-scroll, streaming, composer, a11y, verifiche e limiti; GAP-027 aperto |

### Sources

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Material Design — novita' 26/11/2026](sources/material-design-novita-2026-11-26.md) | draft | Report su M3 Expressive e direttive 2026 (`raw/2026-11-26-material-design-novita-2026.md`) |
| [Logo — audit del logo attuale](sources/logo-audit-logo-attuale.md) | draft | Audit tecnico del logo soli/SoliDS (SVG ricalcati, viewBox, manifest) |
| [Logo — Chermayeff & Geismar & Haviv](sources/logo-chermayeff-geismar-haviv.md) | draft | Criteri, wordmark vs simbolo, processo, presentazione (interviste primarie) |
| [Logo — Paul Rand e i maestri](sources/logo-paul-rand-maestri.md) | draft | Rand, Vignelli (primarie); Bass, Aicher (secondarie) |
| [Logo — processo Wheeler e Airey](sources/logo-processo-wheeler-airey.md) | draft | Fasi, brief, presentazione, AIGA |
| [Logo — Bierut e Pentagram](sources/logo-bierut-pentagram-sistemi.md) | draft | Logo come sistema, fisso vs flessibile |
| [Logo — costruzione e correzioni ottiche](sources/logo-costruzione-geometria-ottica.md) | draft | Griglie, overshoot, vettoriale pulito |
| [Logo — responsive e piccole dimensioni](sources/logo-responsive-piccole-dimensioni.md) | draft | Varianti, test di scala, favicon, manifest |
| [Logo — linee guida di piattaforma](sources/logo-linee-guida-piattaforme.md) | draft | Apple HIG, Android adattive, Google Play, Material |
| [Logo — tutela del marchio](sources/logo-tutela-marchio.md) | draft | Anteriorità, classi, costi, font OFL, IA (Italia/UE; non consulenza legale) |
| [Logo — logotipo e tipografia](sources/logo-logotipo-tipografia.md) | draft | Wordmark, kerning, lockup, licenze font |
| [Logo — ricerca accademica e valutazione](sources/logo-ricerca-accademica-valutazione.md) | draft | Henderson & Cote e altri, test eseguibili |
| [Logo — brand guideline e consegna SVG](sources/logo-brand-guidelines-consegna-svg.md) | draft | Guideline reali, WCAG, SVGO/SVGR, policy marchio |
| [Logo — decisioni di brand](sources/logo-decisioni-brand.md) | draft | Decisioni D1 (ambito) e D2 (struttura) dell'autore, protocollo adottato, contrasto dell'oro |
| [Logo — adozione del marchio v1](sources/logo-adozione-marchio-v1.md) | draft | Chiusura F0-F5: segno Ṡ, colore Verderame, misure, consegna, rischi accettati |
| [Logo — linee guida e integrazione F6](sources/logo-linee-guida-integrazione.md) | draft | Linee guida del marchio v1, integrazione nel pacchetto, verifiche G6, GAP-019 chiuso |
| [Componente Chat](sources/componente-chat.md) | draft | Specifica del componente `Chat` (`raw/2026-12-11-componente-chat.md`, PR #5) |

### Logo (tema, 2026-12-03)

Punto d'ingresso: [Logo SoliDS — indice e indicazioni operative](syntheses/logo-indice.md) (synthesis, draft). Conflitti tra report in §5; lacune GAP-018..GAP-026 (GAP-019 chiuso il 2026-12-03).

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Criteri di un buon logo](concepts/logo-criteri-buon-logo.md) | draft | Rand, CGH, Vignelli, Airey, Henderson & Cote: convergenze e contraddizioni |
| [Processo di design del logo](concepts/logo-processo-design.md) | draft | Fasi, gate, brief, presentazione, revisioni |
| [Costruzione geometrica e vettoriale](concepts/logo-costruzione-geometrica-vettoriale.md) | draft | Griglie, correzioni ottiche, vettoriale pulito |
| [Responsive, varianti e favicon](concepts/logo-responsive-varianti-favicon.md) | draft | Varianti V1-V7, test T1-T11, set favicon/manifest |
| [Vincoli di piattaforma](concepts/logo-vincoli-piattaforme.md) | draft | Apple, Android, Google Play, Material |
| [Logotipo e tipografia](concepts/logo-logotipo-tipografia.md) | draft | Wordmark, kerning/tracking, lockup, licenze font |
| [Logo come sistema: fisso vs flessibile](concepts/logo-sistema-fisso-vs-flessibile.md) | draft | MIT, Mastercard, Public Theater; regole proposte |
| [Linee guida d'uso, SVG/React, WCAG](concepts/logo-linee-guida-consegna-svg-react.md) | draft | Anatomia delle guideline, requisiti S1-S9 e R1-R9 |
| [Valutazione e test del logo](concepts/logo-valutazione-e-test.md) | draft | Rubrica a 8 criteri, 7 test eseguibili da una persona |
| [Tutela del marchio e licenze](concepts/logo-tutela-marchio-licenze.md) | draft | Anteriorità, costi, font OFL, IA (non consulenza legale) |
| [Linee guida logo — marchio «Soli» v1](concepts/logo-linee-guida-soli-v1.md) | draft | Versioni, costruzione, rispetto, minimi, colori, usi scorretti, a11y, codice, licenza (proposta) |

### Concepts — Foundations

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Typography](concepts/foundations/typography.md) | draft | Font stack per tema, token --sd-font-*, scale dimensioni e pesi |
| [Spacing](concepts/foundations/spacing.md) | draft | Scala numerica --sd-space-*, alias semantici, regole fondamentali |
| [Colors](concepts/foundations/colors.md) | draft | Catalogo token colore semantico (text, bg, border, intent, icon) |
| [Layout scaffold (M3)](concepts/foundations/layout-scaffold.md) | draft | Primitive CSS `.sd-scaffold`, `.sd-pane*`, visibilita' per breakpoint (3.1.0); drag handle, levitate, reflow (3.2.0); componenti React (3.3.0) |
| [Border Radius](concepts/foundations/radius.md) | draft | Token --sd-radius-*, valori per tema, utility CSS |
| [Tokens (pipeline)](concepts/foundations/tokens.md) | draft | Struttura JSON pubblicato, pipeline CSS, token motion (easing/duration) |
| [Themes](concepts/foundations/themes.md) | draft | 12 temi, token chiave per tema, attivazione data-theme |
| [Accessibility and Motion](concepts/foundations/accessibility-and-motion.md) | draft | WCAG 2.2, MD3, Apple HIG, token touch-target, utility motion |

## Entities

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [soli-frames](entities/soli-frames.md) | stable | Piattaforma hosting artefatti HTML (EP-048 §32) |
| [Chermayeff & Geismar & Haviv](entities/chermayeff-geismar-haviv.md) | draft | Studio di identity design (tema logo) |
| [Paul Rand](entities/paul-rand.md) | draft | Designer di identità (tema logo) |
| [Pentagram](entities/pentagram.md) | draft | Studio di design, Bierut e Scher (tema logo) |
| [EUIPO](entities/euipo.md) | draft | Ufficio UE per i marchi (tema logo; non consulenza legale) |

## Runbooks

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Content Share Setup](runbooks/content-share-setup.md) | current | Setup capability `/share` + PAT + secret (EP-048) |

## Decisions (ADR)

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [DA-001 — Icon source of truth](decisions/da-001-icon-source-of-truth.md) | accepted | Conservare `glyphs-themed.tsx` vs segnaposto in `glyphs.tsx` |
| [DA-002 — Icons bridge pattern](decisions/da-002-icons-bridge-pattern.md) | accepted | Bridge `src/lib/icons/index.ts` per compatibilita' registry shadcn |
| [DA-003 — .gitignore root-anchored](decisions/da-003-gitignore-root-anchored.md) | accepted | Pattern `/solids/` con slash iniziale per non ignorare `registry/solids/` |
| [DA-004 — .claude/worktrees/ gitignored](decisions/da-004-claude-worktrees-gitignored.md) | accepted | Checkout isolati Claude Code esclusi dal tracking git |
| [DA-005 — M3 Expressive sul modello shadcn](decisions/da-005-m3-expressive-sul-modello-shadcn.md) | accepted | Nomi/API shadcn invariati, valori M3; `src/components/ui` e' un fork di shadcn (EP-007) |
| [DA-006 — Rilascio 4.0.0](decisions/da-006-rilascio-4-0-0-cambi-di-default.md) | accepted | Major per i cambi di default (Input 56, Button, header dialog, sidebar, Spinner, Drawer) |
| [DA-007 — AA su 12 temi](decisions/da-007-aa-su-12-temi.md) | accepted | primary/error >= 4.5:1 su ogni surface-container in tutti i temi (N-01) |
| [DA-008 — Marchio personale «soli» in tre forme](decisions/da-008-marchio-personale-soli-tre-forme.md) | accepted | Logo = marchio personale, ovunque, distintivo; wordmark + lockup + monogramma (interpretazione D2 da confermare) |
| [DA-009 — Adozione del marchio «Soli» v1.0.0](decisions/da-009-adozione-marchio-soli-v1.md) | accepted | Segno Ṡ «Spina», colore Verderame, misure, consegna compatibile; rischi accettati (F4 saltata, anteriorita' non verificata) |

## Incidents

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Bonifica 2026-07-17](incidents/bonifica-2026-07-17.md) | closed | Icone duplicate, import path rotto, git corrotto, adapter Claude Code assente |

## Artefatti design

| Artefatto | Stato | Descrizione |
|-----------|-------|-------------|
| [Token Naming Convention](design/token-naming-convention.md) | stable | Standard R.N1..R.N4 |
| [A11y Token Audit](design/a11y-token-audit.md) | stable | WCAG AA coppie colore |
| [EP-019 Critic Report](design/ep019-critic-report-solids.md) | done | Critic run C v2.21.0 |
| [Theme Spec: Brutalist](design/theme-spec-brutalist.md) | draft | Spec tema brutalist |

## Sessioni

| Pagina | Stato | Descrizione |
|--------|-------|-------------|
| [Indice sessioni](sessions/index.md) | draft | Session-close: 2026-12-03 marchio «Soli» v1 (F0-G6, integrazione DS, release 4.1.0)[^src: raw/sessions/session-2026-12-03-18-2d7c587f.md §Sommario]; 2026-12-11 componente Chat (release 4.2.0)[^src: raw/sessions/session-2026-12-11-12-0af5013c.md §Sommario] |
