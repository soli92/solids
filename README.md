<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand-assets/soli-logo/logo-product-ds-inverse.svg">
  <img alt="SoliDS" src="docs/brand-assets/soli-logo/logo-product-ds.svg" height="64">
</picture>

# SoliDS

**SoliDS** è il design system personale di [soli92](https://github.com/soli92) —
una fondamenta **agnostica** basata su **design tokens** e **CSS variables**,
pronta all'uso con qualsiasi framework web e compatibile con **shadcn/ui**.

Contesto operativo per assistenti AI: **[`AGENTS.md`](./AGENTS.md)**. SoliDS è indicizzato nella **knowledge base** [Soli Prof](https://github.com/soli92/soli-prof) (RAG); un push su `main` può notificare **re-ingest** tramite [webhook](https://soli-prof.vercel.app/api/webhooks/github) lato Soli Prof (nessuna configurazione aggiuntiva in questo repository). Dettagli: **`AGENTS.md`** (Integrazione Soli Prof).

**Storybook** (documentazione interattiva + esempi UI) è pubblicato su **[GitHub Pages](https://soli92.github.io/solids/)** dopo ogni release su npm. Per la prima volta sul repo: *Settings → Pages → Build and deployment: GitHub Actions*.

---

## Documentazione

| Dove | Contenuto |
|------|-----------|
| **[Storybook (online)](https://soli92.github.io/solids/)** | Foundations (token, colori, spacing, tipografia, radius, temi, **Accessibility and Motion**), *Getting Started*, *Design Principles*, *Roadmap*, story UI (es. Button) |
| **Questo repo, `docs/*.mdx`** | Stesse pagine narrative servite da Storybook in locale (`npm run storybook`) |
| **[`docs/shadcn-integration.md`](./docs/shadcn-integration.md)** | Integrazione completa Tailwind + shadcn/ui + temi |
| **[`docs/registry-model-1.md`](./docs/registry-model-1.md)** | Registry `@solids`, `registry/r/`, CLI `shadcn add` |

In sviluppo, dopo `npm install`: `npm run storybook` avvia la documentazione su `localhost` (prima viene rigenerato `dist/`; il CSS Tailwind v4 di anteprima è compilato da Vite con `@tailwindcss/vite`).

### Node e npm

- **Node.js 22+** consigliato (file **`.nvmrc`**, workflow CI su GitHub Actions).
- **`.npmrc`** in repo: `registry=https://registry.npmjs.org/` e `tag=latest` per evitare dist-tag globali non compatibili con il registry pubblico.

---

## Cosa include

| Layer | File | Descrizione |
|-------|------|-------------|
| 🎨 Tokens | `dist/tokens/tokens.json` | Palette completa, spacing, tipografia, shadow, radius, easing, z-index |
| 🔤 Variables | `dist/css/variables.css` | CSS vars `--sd-*` per tema light (default) |
| 🌗 Themes | `dist/css/themes.css` | Override **dark**, **fantasy**, **cyberpunk**, **90s-party**, **steampunk**, temi **personaggio** (`ichigo`, `vegeta`, `zoro`, `captain-america`, `sasuke`, `inuyasha`) + `prefers-color-scheme: dark` quando `data-theme` non è impostato |
| 🔗 shadcn | `dist/css/shadcn.css` | Mapping variabili shadcn/ui → token SoliDS |
| 🧱 Base | `dist/css/base.css` | Reset, body, `scroll-padding` / `scroll-behavior` (rispetto `prefers-reduced-motion`), focus-visible, `text-rendering`, box-sizing |
| 🛠️ Utilities | `dist/css/utilities.css` | Classi `sd-*` (flex, spacing, colori, badge, card, **`.sd-min-touch-target`** (48px), **`.sd-link`**, leading da token, **`.sd-transition*`** e **`.sd-motion*`** sulle molle M3, **`.sd-corner-*`**) |
| 📦 Index | `dist/css/index.css` | Entrypoint unico che importa tutto nell'ordine corretto |
| 🪪 Brand assets | `dist/brand-assets/**` | Marchio Soli v1 (`soli-logo/`: SVG, PNG, favicon set) + set deprecati `soli-icons`, `soli-category-icons` + raccolta workspace raw/normalized con index typed |

---

## Installazione

```bash
npm install @soli92/solids
```

---

## Quick Start

### Con Tailwind + shadcn/ui (Next.js, Vite…)

**Tailwind CSS v4 (consigliato)** — ingresso CSS-first: token, colori shadcn, sidebar, radius, shadow, font e variante `dark:` (tutti i `data-theme` scuri) in un solo import.

```css
/* globals.css */
@import "tailwindcss";
@import "@soli92/solids/css/tailwind.css";
@import "tw-animate-css";
```

```bash
npm install tailwindcss @tailwindcss/postcss tw-animate-css   # oppure @tailwindcss/vite
```

`css/tailwind.css` include già `index.css`: non importarlo a parte. Dettagli e note di migrazione: [docs/shadcn-integration.md](./docs/shadcn-integration.md).

**Tailwind CSS v3 (legacy)** — il **preset** resta pubblicato (`@soli92/solids/tailwind-preset`) per i progetti esistenti, senza nuove funzionalità:

```css
/* globals.css */
@import "@soli92/solids/css/index.css";

@tailwind base;
@tailwind components;
@tailwind utilities;
```

```js
// tailwind.config.js
module.exports = {
  presets: [require("@soli92/solids/tailwind-preset")],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
};
```

Serve anche `tailwindcss-animate` (solo v3):

```bash
npm install tailwindcss-animate
```

Poi inizializza shadcn e aggiungi i componenti: **tutto il kit** con `npx shadcn@latest add @solids/solids-ui` oppure un componente alla volta con `npx shadcn@latest add @solids/solids-<componente>` (es. `@solids/solids-chat`), che porta con sé i componenti, gli hook e i pacchetti npm che usa. I componenti usano le variabili `--background`, `--primary`, ecc., già mappate da SoliDS. Esempio `components.json`: [templates/components.json.example](./templates/components.json.example).

➡️ Guida completa: [docs/shadcn-integration.md](./docs/shadcn-integration.md)

### Senza framework

```html
<link rel="stylesheet" href="node_modules/@soli92/solids/dist/css/index.css" />
```

### App consumer (Next.js, Vite, CRA, …)

Usa **`@soli92/solids@^1.12.0`** su npm. Per i token **`--sd-font-*`** (Inter, DM Sans, JetBrains Mono e famiglie dei temi fantasy / cyberpunk / 90s-party / personaggio) carica in **`<head>`** le stesse **Google Fonts** definite in **`.storybook/preview-head.html`** (due link `fonts.googleapis.com`), così eviti fallback di sistema rispetto a Storybook.

---

## Esportazioni disponibili

```js
import tokens from "@soli92/solids/tokens";           // tokens.json
import "@soli92/solids/css/index.css";                // tutto
import "@soli92/solids/css/variables.css";            // solo vars
import "@soli92/solids/css/themes.css";               // override temi + OS dark
import "@soli92/solids/css/shadcn.css";               // solo shadcn layer
import "@soli92/solids/css/base.css";                 // solo base
import "@soli92/solids/css/utilities.css";            // solo utilities
import { IconHome, IconSearch } from "@soli92/solids/icons"; // icone SoliDS
import workspaceIconsIndex from "@soli92/solids/brand-assets/workspace-icons-normalized"; // index typed
```

Tailwind v4: `@import "@soli92/solids/css/tailwind.css"`. Preset Tailwind v3 (legacy): `require("@soli92/solids/tailwind-preset")` nel `tailwind.config`.

### Marchio Soli

Componenti React (tracciati inline, colori dai token `--sd-color-logo-*`, nome accessibile «Soli»):

```tsx
import { Logo, LogoMark, LogoWordmark } from "@soli92/solids/icons";

<Logo />                     // lockup orizzontale (forma primaria)
<Logo variant="vertical" />  // lockup verticale
<LogoWordmark size="xl" />   // wordmark
<LogoMark size="sm" />       // monogramma Ṡ; sotto 40 px usa le small 16/24/32
<Logo appearance="inverse" /> // "brand" (default, segue il tema) | "neutral" (currentColor) | "inverse"
```

Asset statici (`dist/brand-assets/soli-logo/`):

```js
import logoSvg from "@soli92/solids/brand-assets/soli-logo/logo.svg";          // + logo-mono, logo-inverse
import logoMarkSvg from "@soli92/solids/brand-assets/soli-logo/logo-mark.svg"; // + logo-wordmark, logo-vertical
import logoPng from "@soli92/solids/brand-assets/soli-logo/png/logo.png";
// favicon set: soli-logo/favicon/{favicon.ico,icon.svg,apple-touch-icon.png,icon-192.png,icon-512.png,icon-maskable-512.png,site.webmanifest}
```

Regole d'uso (area di rispetto, minimi, sfondi ammessi, usi scorretti, licenza): Storybook, **Foundations / Linee guida logo**.
Il marchio «Soli» non ricade nella licenza MIT del codice.

**Deprecati** (stesso nome, disegno nuovo; rimossi in una futura major):

| Deprecato | Usa invece |
|---|---|
| `IconSoli4x3WithText*` | `<Logo />` |
| `IconSoli1x1WithText*` | `<Logo variant="vertical" />` |
| `IconSoli*SymbolOnly*` | `<LogoMark />` |
| `brand-assets/soli-icons/soli-icon-*`, `brand-assets/soli-category-icons/soli-icon-{logo,symbol}.*` | `brand-assets/soli-logo/logo*.svg`, `png/` |
| `brand-assets/soli-category-icons/soli-icon-{favicon,apple-touch,app-icon}.*` | `brand-assets/soli-logo/favicon/` |

Loader:

```tsx
import { LogoLoader, LogoLoaderOverlay } from "@/components/ui/logo-loader";
```

- `LogoLoader`: default monogramma Soli (`<LogoMark>`, `appearance` configurabile) + supporto `src` custom svg/png
- `LogoLoaderOverlay`: overlay fullscreen con monogramma `inverse`, `message`, `blur`, animazione e dimensione configurabili

---

## Token Reference

### Colori (palette base)
`gray` · `blue` · `green` · `amber` · `red` · `violet` — ogni colore ha steps `50→900`.

### Token semantici (`--sd-color-*`)

**Testo**
- `--sd-color-text-primary` / `secondary` / `tertiary` / `disabled` / `inverse` / `link` / `link-hover`

**Background**
- `--sd-color-bg-canvas` / `surface` / `elevated` / `overlay` / `hover` / `active` / `disabled`

**Border**
- `--sd-color-border-default` / `muted` / `strong` / `focus` / `disabled`

**Intent**
- `--sd-color-intent-success` / `warning` / `danger` / `info` (+ `-bg` e `-border` per ognuno)

**Componenti**
- `--sd-color-primary-default` / `hover` / `active` / `subtle` / `foreground`
- `--sd-color-secondary-*` / `muted-*` / `accent-*` / `destructive-*`

### Spacing (`--sd-space-*`)
`xs` `sm` `md` `lg` `xl` `2xl` `3xl`

### Radius (`--sd-radius-*`)
`none` `sm` `md` `lg` `xl` `full`

### Tipografia
- `--sd-font-size-xs` → `6xl`
- `--sd-font-weight-light` → `extrabold`
- `--sd-font-body` / `--sd-font-heading` / `--sd-font-mono` (default: **Inter** / **DM Sans** / **JetBrains Mono**; temi nominati possono sovrascrivere)
- `--sd-font-leading-none` … `loose` (interlinea da token)

### Shadow (`--sd-shadow-*`)
`sm` `md` `lg` `xl`

### Layout e motion (UX / a11y)
- `--sd-layout-touch-target-min` — **48px** dalla 3.0.0 (Material 3; sopra WCAG 2.5.8 e i 44pt delle Apple HIG; vedi doc *Accessibility and Motion*)
- `--sd-motion-spring-<fast|default|slow>-<spatial|effects>-<easing|duration>` — molle **M3 Expressive** come curve web; schema expressive di default, `data-motion="standard"` per lo schema standard. Le usano `.sd-transition*`, `.sd-link` e `.sd-motion*`
- `--sd-duration-*` / `--sd-easing-*` — sistema M3 precedente, ancora disponibile come fallback
- `--sd-measurement-space0…space900` (spaziatura M3 a 8dp), `--sd-breakpoint-*` (600/840/1200/1600), `--sd-corner-*` (scala M3 a 10 gradi, per tema)

- `--sd-typescale-<stile>-*` e `.sd-type-<stile>[-emphasized]` — scala tipografica M3 (15 + 15 stili, 3.1.0)
- `.sd-scaffold`, `.sd-pane*`, `.sd-hide-below-*` / `.sd-hide-from-*` — layout scaffold M3 come primitive CSS (3.1.0; doc *Layout scaffold*)
- `@soli92/solids/scaffold` — `attachPaneResize()` per il drag handle dei pannelli; `.sd-pane-floating` / `-docked` / `-adaptive`, `.sd-panes-reflow-*`, language height via `lang` (3.2.0)
- `--sd-border-width-{none,thin,medium,thick}` (0/1/2/3px) e `--sd-focus-indicator-{thickness,outer-offset}` (3px/2px, M3): spessori di bordo e anello di focus (3.4.0; l'anello passa da 2 a 3px)

### Migrazione 3.x → 4.0

La 4.0.0 applica Material 3 Expressive ai componenti, mantenendo il modello shadcn. Nomi di variabili, varianti e props restano invariati e nessuna variante viene rimossa. Cambiano i default visivi. Guida completa: [`docs/migration-4.0.mdx`](./docs/migration-4.0.mdx) (in Storybook: **Migrazione 3.x → 4.0**).

| Cambia | Prima (3.x) | Dalla 4.0.0 | Per tornare al comportamento di prima |
|---|---|---|---|
| `Button` taglie e forma | `default` 36px, `lg` 40px, `rounded-md` | `default` 40px, `lg` 56px, a pillola (`shape="round"`), area di tocco 48px | `className="h-9 px-4 rounded-md"`, o le taglie in `buttonVariants` del tuo `button.tsx` |
| `Input` / `SelectTrigger` / `InputGroup` | 36px | 56px (`size="sm"`: 40px), varianti `outlined` / `filled` | `size="sm"` (o `className="h-9"`); l'attributo HTML `size` non è più una prop |
| `Tabs` default | contenitore a pillola | tab bar M3 (`variant="primary"`) | `<TabsList variant="segmented">` |
| `Card` | bordo + `bg-card` + ombra | `variant="outlined"`, senza ombra | `variant="elevated"` |
| `Badge` `default` | primary pieno | primary container | `className="bg-primary text-primary-foreground"` |
| `AlertDialogCancel` | `outline` | text button (`ghost`) | `className={buttonVariants({ variant: "outline" })}` |
| Sidebar compressa | 3rem | 5rem (navigation rail) | `--sidebar-width-icon: 3rem` su `SidebarProvider` |
| `Drawer` | focus non spostato | `autoFocus` a `true` | `autoFocus={false}` |
| `--secondary` | secondary pieno | secondary container (tonale); il pieno è `--secondary-solid` | `:root, [data-theme] { --secondary: var(--sd-color-secondary-default); --secondary-foreground: var(--sd-color-secondary-foreground); }` |
| `--input` / `--border` / `--ring` | `border-default` / `border-default` / `border-focus` | `outline` / `outline-variant` / `primary` del tema | override in `:root, [data-theme]` dopo il CSS di SoliDS (abbassare `--input` può far scendere il bordo dei campi sotto 3:1) |

I componenti del registry sono un fork di shadcn: `npx shadcn@latest add @solids/solids-<componente>` sovrascrive il file locale con la versione 4.0. Gli hook sono ora file a parte, in `@/hooks/...`. Componenti nuovi: `fab`, `split-button`, `toolbar`, `navigation-bar`, `navigation-rail`, `loading-indicator`. Token nuovi: `color.role.*` (`--sd-color-role-*`) e `base.state.*` (`--sd-state-*`). Nessun token della 3.x è stato rinominato o rimosso.

### Migrazione 2.x → 3.0

La 3.0.0 porta tre default a Material 3 Expressive. Nessun token cambia nome.

| Cambia | Prima (2.x) | Dalla 3.0.0 | Per tornare al comportamento di prima |
|---|---|---|---|
| `--sd-radius-2xl` / `--sd-radius-3xl` | 20px / 24px in tutti i temi | corner M3 extra-large / extra-large-increased del tema (28/32px su light/dark) | `:root, [data-theme] { --sd-radius-2xl: 20px; --sd-radius-3xl: 24px; }` (dopo il CSS di SoliDS: ora ogni tema definisce i propri valori) |
| `--sd-layout-touch-target-min` (e `.sd-min-touch-target`) | 44px | 48px | `:root { --sd-layout-touch-target-min: 44px; }` |
| `.sd-transition`, `-fast`, `-emphasized`, `.sd-link` | durata + easing (`--sd-duration-*`, `--sd-easing-*`) | molle M3 (spatial su transform, effects su colore/opacità/ombra) | `data-motion="standard"` per meno rimbalzo, oppure transizioni proprie con i token `--sd-duration-*`/`--sd-easing-*` |

Con `prefers-reduced-motion: reduce` tutte le transizioni rimaste usano una sola curva, senza overshoot.

### Documentazione accessibilità

In Storybook e in `docs/foundations/accessibility-and-motion.mdx`: riferimenti a **WCAG 2.2**, **Material Design 3** (motion, typography), **Apple HIG**, e uso delle utility sopra.

### Z-index (`--sd-z-*`)
`dropdown` `sticky` `overlay` `modal` `toast` `tooltip`

---

## Temi (light, dark, fantasy, cyberpunk, 90s-party, steampunk, personaggio)

Temi globali tramite `data-theme` su `<html>`. Stessi token semantici (`--sd-*`), valori diversi per colore, font, raggio e ombre. I default **light** / **dark** sono orientati a superfici tonali, raggi più generosi e ombre a livelli in stile **Material Design 3**, mantenendo il blu **primary** tipico di shadcn.

```html
<html data-theme="light">      <!-- esplicito (spesso coincide con default :root) -->
<html data-theme="dark">
<html data-theme="fantasy">    <!-- pergamena / serif / Cinzel negli heading -->
<html data-theme="cyberpunk">  <!-- neon; il preset Tailwind tratta anche questo come "dark" per le utility dark: -->
<html data-theme="90s-party"> <!-- rave / magenta-teal-lime; stesso trattamento dark: del preset Tailwind -->
<html data-theme="steampunk"> <!-- ottone/rame, serif vittoriano; dark: come cyberpunk -->
<html data-theme="ichigo"> <!-- ispirazione palette Bleach; dark: -->
<html data-theme="vegeta"> <!-- ispirazione Dragon Ball; dark: -->
<html data-theme="zoro"> <!-- ispirazione One Piece; dark: -->
<html data-theme="captain-america"> <!-- blu notte + rosso; dark: -->
<html data-theme="sasuke"> <!-- ispirazione Naruto; dark: -->
<html data-theme="inuyasha"> <!-- ispirazione Inuyasha; dark: -->
```

Se **`data-theme` non è impostato**, `prefers-color-scheme: dark` applica i token **dark** (come `data-theme="dark"`). **Fantasy**, **cyberpunk**, **90s-party**, **steampunk** e i temi **personaggio** vanno scelti esplicitamente.

Con **next-themes**, usa `attribute="data-theme"` e, se vuoi tutti i temi nel selettore, estendi i temi oltre `light`/`dark` (vedi `docs/shadcn-integration.md`).

```tsx
<ThemeProvider attribute="data-theme" defaultTheme="system" enableSystem>
```

---

## Utility Classes (`sd-*`)

```html
<!-- Layout -->
<div class="sd-flex sd-items-center sd-gap-md sd-p-lg">

<!-- Tipografia -->
<h1 class="sd-text-3xl sd-font-bold sd-text-primary">Titolo</h1>
<p class="sd-text-base sd-text-secondary">Sottotitolo</p>

<!-- Card -->
<div class="sd-card">...</div>

<!-- Badge -->
<span class="sd-badge sd-badge-success">Attivo</span>
<span class="sd-badge sd-badge-danger">Errore</span>

<!-- Container -->
<main class="sd-container">...</main>
```

---

## Sviluppo

```bash
# Installa dipendenze
npm install

# Build (genera dist/)
npm run build

# Test: build + verifiche token (`scripts/tokens-sanity.mjs`) + Storybook static
npm test
# Solo verifiche token (dopo build manuale)
npm run test:tokens

# Storybook (build token + Tailwind preview, poi dev server)
npm run storybook

# Release (semantic-release — solo da CI; aggiorna CHANGELOG, versione npm, GitHub release)
npm run release

# Registry shadcn (sync src → registry/solids + JSON in registry/r)
npm run registry:build
```

Per Storybook, il CSS Tailwind v4 è compilato al volo dal plugin `@tailwindcss/vite` a partire da `.storybook/preview.css` (che importa `dist/css/tailwind.css`: lancia prima `npm run build`).

### Release, versioning e changelog

Su push a **`main`**, il workflow GitHub **Release** esegue **semantic-release**: analizza i commit (**Conventional Commits**, es. `feat:`, `fix:`), aggiorna **`CHANGELOG.md`** (plugin `@semantic-release/changelog`), bump di versione su npm, tag Git e **GitHub Release** con note generate. Non lanciare `npm run release` in locale salvo esigenze di debug: è pensato per CI (token `NPM_TOKEN`, `GITHUB_TOKEN`).

---

## Framework UI (progetti personali + shadcn)

SoliDS resta **agnostico**: i componenti UI vivono nelle tue app (modello shadcn: codice in repo, non solo in `node_modules`). Il flusso consigliato:

1. **Token e CSS** — `@soli92/solids` (`index.css` + opzionale solo layer).
2. **Tailwind** — v4: `@import "@soli92/solids/css/tailwind.css"` + `tw-animate-css`; v3 (legacy): `presets: [require("@soli92/solids/tailwind-preset")]` + `tailwindcss-animate`.
3. **shadcn/ui** — `npx shadcn@latest init` e `add` per ogni blocco (Radix + CVA + le tue classi).
4. **Tema** — `data-theme` / `next-themes` come in [docs/shadcn-integration.md](./docs/shadcn-integration.md).

In questo repository, **Storybook** include un esempio **Button** in stile shadcn in `src/components/ui/button.tsx` (solo sorgente di riferimento: **non** è incluso nell’artifact npm `dist/`; nei progetti veri aggiungi i componenti con la CLI shadcn).

Il **registry shadcn** per il modello 1 è in `registry/` (sorgenti) e `registry/r/` (JSON generati). Guida operativa: [docs/registry-model-1.md](./docs/registry-model-1.md).

---

## Struttura

```
src/
├── tokens/
│   ├── base.json           # Palette, spacing, tipografia, shadow, easing, z-index
│   ├── semantic.json       # Token semantici (testo, bg, border, intent, componenti)
│   └── themes/             # light, dark, fantasy, cyberpunk, 90s-party, steampunk + temi personaggio (*.json)
├── tailwind/
│   └── preset.cjs          # Preset Tailwind (shadcn + token SD)
├── components/ui/          # Esempio shadcn in Storybook
├── css/
│   ├── shadcn.css          # Compatibility layer shadcn/ui
│   ├── base.css            # Reset + global styles
│   └── utilities.css       # Classi utility sd-*
scripts/
├── build.mjs               # Build script → genera dist/
├── tokens-sanity.mjs       # Verifiche post-build su tokens.json + variables.css (`npm run test:tokens`)
└── sync-registry.mjs       # Copia src → registry/solids (per shadcn build)
registry/
│   └── solids/             # Sorgenti registry (sync da src/)
registry.json               # Indice item shadcn (root repo)
registry/r/                 # JSON pubblicati (`npm run registry:build`)
docs/
├── index.mdx               # Intro (Storybook)
├── getting-started.mdx
├── principles.mdx
├── roadmap.mdx
├── foundations/            # Colori, spacing, typography, radius, themes, tokens, accessibility-and-motion
├── shadcn-integration.md   # Guida integrazione completa (markdown)
└── registry-model-1.md     # Modello shadcn in repo + @solids
```

---

## Dove viene usato

Esempi di progetti che consumano **`@soli92/solids`** (preset Tailwind + CSS): portale **[soli-dome](https://github.com/soli92/soli-dome)**, app **[soli-agent](https://github.com/soli92/soli-agent)**. Lo **Storybook** pubblicato è linkato anche da soli-dome (categoria Design).

---

## License

MIT © [soli92](https://github.com/soli92)
