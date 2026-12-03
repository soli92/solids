---
id: brand-assets
type: concept
title: "SoliDS — Brand Assets"
status: draft
created: 2026-07-17
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
  - "docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati"
  - "docs/raw/analisi-repository-2026-07-17.txt §2.4 Consumer integration"
---

# SoliDS — Brand Assets

Documentazione della struttura `docs/brand-assets/` — asset centralizzati per il brand soli92 e i workspace projects.[^src: docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati]

## Struttura

```
docs/brand-assets/
├── soli-icons/                    — Brand icon pack principale (16 file)
├── soli-category-icons/           — Icone branding Storybook (11 file + webmanifest)
├── workspace-icons/               — Raw per-project (originali, 5 progetti)
└── workspace-icons-normalized/    — Normalizzati per distribuzione npm (18 file)
```

## soli-icons/ — Brand icon pack principale

16 file con varianti sistematiche:[^src: docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati]

| Dimensione di variazione | Valori |
|--------------------------|--------|
| Formato output | JPG, PNG, SVG, WebP |
| Aspect ratio | 1×1, 4×3 |
| Contenuto | symbol-only, with-text |
| Colorazione | gold, mono |

Include versioni **theme-aware** (`soli-icon-*-theme`) che si adattano al `data-theme` attivo via token CSS. Esportate come componenti React da `@soli92/solids/icons`.

## soli-category-icons/ — Branding Storybook

11 file per il branding del sito Storybook pubblicato su GitHub Pages. 5 categorie, ciascuna disponibile in SVG + PNG:[^src: docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati]

| Categoria | Uso |
|-----------|-----|
| `app-icon` | Icona applicazione principale |
| `apple-touch` | Icona iOS home screen |
| `favicon` | Favicon browser |
| `logo` | Logo completo |
| `symbol` | Solo simbolo |

Include `webmanifest` per la PWA del Storybook.

## workspace-icons/ — Raw per-project

Raccolta cross-repo degli icon pack originali, organizzati per progetto:[^src: docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati]

| Progetto | N. file | Asset inclusi |
|----------|---------|---------------|
| `Koollector/` | 10 | App-icon, favicon, android-icon-bg/fg/mono, splash, react-logo variants |
| `bachelor-party-claudiano/` | 3 | App-icon SVG, apple-touch PNG, favicon-32 PNG |
| `pippify/` | 2 | Logo SVG (frontend/public + frontend/src) |
| `soli-agent/` | 1 | Favicon SVG |
| `soli-dm-fe/` | 4 | d20-icon SVG, apple-touch PNG, icon-192/512 PNG (PWA) |
| `soli-dome/` | 2 | icon-192/512 SVG (PWA) |

`workspace-icons/manifest.json` — elenco completo dei file raw con metadati.

## workspace-icons-normalized/ — Per distribuzione npm

18 file con prefisso uniforme `soli-icon-*`, rinominati dal formato raw per distribuzione coerente.[^src: docs/raw/analisi-repository-2026-07-17.txt §1.3 docs/brand-assets/ — Asset centralizzati]

| File indice | Ruolo |
|-------------|-------|
| `manifest.json` | Lookup file → categoria per i consumer |
| `index.json` | Indice rapido per categoria |

Questa directory e' ciò che viene effettivamente distribuito via npm ai consumer del package. I consumer possono importare con TypeScript autocomplete via:

```typescript
import { ... } from "@soli92/solids/brand-assets/workspace-icons-normalized"
```

## Consumer tipici[^src: docs/raw/analisi-repository-2026-07-17.txt §2.4 Consumer integration]

| Consumer | Asset usati | Note |
|----------|-------------|------|
| `soli-dome` | icon-192/512 SVG (PWA) | App con service worker |
| `soli-dm-fe` | PNG 192/512 (PWA) + d20-icon SVG | App DM, icone specifiche |
| `soli-agent` | favicon SVG | Solo favicon |
| `Koollector` | Full Android/iOS set | App mobile Expo |
| `bachelor-party-claudiano` | App-icon + apple-touch + favicon | Web app |
| `pippify` | Logo SVG | Solo logo |

## Integrazione con soli-prof (RAG)

SoliDS e' in `CORPUS_REPOS` di soli-prof. Un push su `main` notifica re-ingest via webhook `push` → `https://soli-prof.vercel.app/api/webhooks/github` (HMAC). Gli asset brand sono inclusi nell'indicizzazione.

## Pagine correlate

- [[icon-system]] — sistema icone SolidsIcon + tematiche (diverso dagli asset brand)
- [[design-system-overview]] — panoramica distribuzione e consumer
- [[docs-structure]] — struttura docs/ e ruolo di brand-assets/ nel repo

## Aggiornamenti (v2026-12-03)

Audit tecnico del logo attuale, [[sources/logo-audit-logo-attuale]] (ispezione diretta dei file e dei punti d'uso nel repo, 03/12/2026). Le sezioni sopra restano come scritte il 2026-07-17; questi punti le correggono o le precisano.

- **Gli SVG sono ricalchi da bitmap.** Tutti i 13 SVG di `soli-icons/` (8) e `soli-category-icons/` (5) hanno `version="1.0"`, DOCTYPE SVG 2001, `transform="translate(0,H) scale(0.1,-0.1)"` e coordinate relative irregolari (firma tipo potrace); 1-13 `<path>` per file con centinaia di segmenti; `width`/`height` in `pt`; nessun `<title>` né `role="img"`. Non sono un master vettoriale costruito.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale]
- **I `viewBox` non sono quadrati** e le varianti «4x3» non sono 4:3: logo 229×240, favicon 220×210, symbol 219×211, app-icon 223×240, apple-touch 221×249; `4x3-symbol-only-gold` 229×214, `4x3-with-text-mono` 229×240. Le etichette «1x1» e «4x3» della tabella Aspect ratio qui sopra non corrispondono quindi alle proporzioni reali.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale]
- **Il colore è fissato nel file** (`#000000` o `#a77b00`); nessuna variante segue il tema.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale]
- **Correzione dell'affermazione sulle versioni «theme-aware»**: la frase «Include versioni **theme-aware** (`soli-icon-*-theme`) … Esportate come componenti React da `@soli92/solids/icons`», nella sezione `soli-icons/`, **non è corretta**. Nei file SVG di `docs/brand-assets/soli-icons/` nessun nome contiene `theme`. `src/icons/glyphs-themed.tsx` esporta icone per i temi (Fantasy, Cyberpunk, Party), **non** versioni del logo: il logo non ha oggi alcuna variante theme-aware. Per le icone tematiche vedi [[icon-system]].[^src: raw/2026-12-03-logo-audit-logo-attuale.md §5. Incoerenze del web manifest]
- **Il web manifest di Storybook** (`soli-storybook.webmanifest`) dichiara taglie che non corrispondono ai PNG: favicon `32x32` (reale 220×210), app-icon `120x120` (reale 223×240), apple-touch `120x120` (reale 221×249); mancano le icone 192 e 512 e un'icona `maskable`; `theme_color` `#2563EB` (blu), estraneo al colore del marchio (`#a77b00`, oro).[^src: raw/2026-12-03-logo-audit-logo-attuale.md §5. Incoerenze del web manifest]
- **Leggibilità**: a 16 px il segno diventa una macchia grigia, a 32 px la «S» si intuisce appena; il favicon è lo stesso disegno completo (7 componenti visive sovrapposte) ridotto, senza variante semplificata.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §3. Leggibilità alle piccole dimensioni]
- **Punti d'uso nel repo**: `.storybook/manager.ts:35` (`brandImage`), `.storybook/manager-head.html`, `.storybook/preview-head.html`, il webmanifest, `src/stories/ui/logo-loader.stories.tsx:3-5`, `scripts/build.mjs:241-246` (copia di `soli-icons/` e `soli-category-icons/` in `dist/brand-assets/`).[^src: raw/2026-12-03-logo-audit-logo-attuale.md §4. Punti d'uso nel repo]
- **Da salvare per il rifacimento**: nome «soli» e iniziale S (possibile monogramma), oro `#a77b00` (da verificare contro token e contrasto), struttura delle varianti da rifare con dimensioni corrette.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §7. Cosa salvare per il rifacimento]
- **Limite**: il giudizio che «ingranaggio + circuito + lettera iniziale» sia iconografia comune nel settore tech è opinione dell'autore dell'audit, da verificare con ricerca di anteriorità (GAP-018); le prove a 16/32 px sono ispezione visiva.

Conoscenza di riferimento per il rifacimento: [[logo-indice]]. Lacuna aperta: GAP-019.

### Decisione di ambito e contrasto dell'oro (2026-12-03)

[[da-008-marchio-personale-soli-tre-forme]]: il logo è il marchio personale «soli», in tre forme. Contrasto misurato dell'oro attuale `#a77b00` (formula WCAG): 3,83:1 su `#ffffff`, 5,01:1 su `#0b0f14`, 5,48:1 su `#000000`.[^src: raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato] Su bianco è sotto 4,5:1: precisa il «da verificare contro token e contrasto» del punto «Da salvare».

### Grafia del marchio (2026-12-03, successivo)

Il marchio si scrive «Soli» (monogramma «S»); il nome tecnico del pacchetto `@soli92/solids` resta minuscolo. Dove sopra compare «soli» come nome del marchio, vale la grafia «Soli». Gli asset attuali non sono stati rifatti (GAP-019).[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)]

## Aggiornamenti (v2026-12-03, marchio v1.0.0)

Adottato il marchio «Soli» v1.0.0: [[da-009-adozione-marchio-soli-v1]], [[sources/logo-adozione-marchio-v1]]. Le sezioni sopra descrivono gli asset attuali (oro, potrace), che vengono sostituiti in F6.

- **Marchio**: segno Ṡ «Spina» (S con punto della «i» sopra), forme: lockup orizzontale e verticale, wordmark, monogramma, small 16/24/32, monocromo, maskable, lockup di prodotto.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]
- **Token colore**: `--soli-brand: #0B8673` (sfondi chiari), `--soli-brand-on-dark: #2E9A86` (sfondi scuri), neutral `#0B0F14`, inverse `#FFFFFF`; sostituiscono l'oro `#a77b00`. Contrasti: brand ≥ 4,01:1 su 4 sfondi chiari, inverse ≥ 4,50:1 su 6 scuri.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]
- **Misure**: u = 1/24 del monogramma; rispetto 10/7/4 u (scelte, non misurate); altezze minime 50 px (lockup orizz.), 65 px (vert.), 20 px (wordmark), 40 px (monogramma), 16 px (small).[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]
- **File**: master in `design/logo/master/B-d1-04/rifinito/`, sistema in `design/logo/consegna/` (`misure.md`, `contrasti.md`). Nel pacchetto: nomi `logo*.svg` e `<Logo>`, `<LogoMark>`, `<LogoWordmark>`; `soli-icon-*` e `IconSoli*` restano con il disegno nuovo, deprecati.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]
- **Rischio noto**: `favicon.ico` su tab scura 1,24:1.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Rischi accettati dall'autore]
- GAP-019 resta aperto fino a G6. *Superato: vedi la sezione successiva.*

## Aggiornamenti (v2026-12-03, integrazione F6 e chiusura GAP-019)

GAP-019 e' **CHIUSO** (2026-12-03): il rifacimento e' integrato nel pacchetto (commit a82ac96). Le sezioni precedenti sugli asset oro/potrace descrivono lo stato storico. Regole d'uso: [[logo-linee-guida-soli-v1]]; fonte: [[sources/logo-linee-guida-integrazione]].

- Asset canonici in `docs/brand-assets/soli-logo/` (25 SVG, PNG, favicon set), copiati in `dist/brand-assets/soli-logo/`; token `--sd-color-soli-brand`, `--sd-color-soli-brand-on-dark`, `--sd-color-soli-ink`.
- I 12 `IconSoli*` e i file `soli-icon-*` restano con il disegno nuovo, deprecati; i `IconSoli*Gold` seguono il tema.
- Storybook: favicon, manifest e `brandImage` nuovi (corretto il bug di `brandImage` fuori da `create()`); `LogoLoader` usa `<LogoMark>`.
- Controlli manuali residui: favicon in browser reale, README dopo il merge, avatar GitHub e npm, conferma della licenza del marchio.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Integrazione nel pacchetto (F6, commit a82ac96)]
