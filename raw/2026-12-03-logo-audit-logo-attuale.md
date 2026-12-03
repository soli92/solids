---
title: Audit tecnico del logo attuale soli / SoliDS (stato al 03/12/2026)
source: ispezione diretta dei file in docs/brand-assets/ e dei punti d'uso nel repo (Storybook, build, story), render di prova a 16 e 32 px
date: 2026-12-03
type: research-report
---

# Audit tecnico del logo attuale soli / SoliDS (stato al 03/12/2026)

## Sintesi

- Il logo attuale è il marchio personale dell'autore ("soli"), usato anche come logo di SoliDS. L'autore lo giudica
  insoddisfacente e probabilmente non corretto tecnicamente: questo audit verifica la seconda parte con dati.
- **Tutti i 13 SVG** in `docs/brand-assets/soli-icons/` (8) e `docs/brand-assets/soli-category-icons/` (5) sono
  **ricalchi automatici da bitmap** (firma tipo potrace), non vettoriali costruiti.
- **Nessun file ha proporzioni quadrate esatte** e le varianti "4x3" non sono 4:3.
- **Colore fissato nel file** (`#000000` o `#a77b00`): nessuna variante segue il tema.
- **Illeggibile a 16 px**, appena leggibile a 32 px: non esiste una variante semplificata per le taglie piccole.
- Il web manifest dello Storybook dichiara taglie che non corrispondono ai PNG reali.

## 1. Composizione del segno

Elementi presenti nel logo completo (`soli-icon-logo`): quadrato esterno, rombo ruotato di 45°, diagonali interne,
ruota dentata (ingranaggio) al centro, lettera "S" in un cerchio al centro dell'ingranaggio, tracce da circuito
stampato con nodi circolari, scritta "Soli" sotto il simbolo. Sono 7 componenti visive sovrapposte, con linee sottili.

Varianti esistenti: symbol-only / with-text, colori gold (`#a77b00`) e mono (`#000000`), formati SVG/PNG/JPG/WebP,
"1x1" e "4x3".

## 2. Qualità del vettoriale

| Verifica | Esito | Evidenza |
|---|---|---|
| Vettoriale costruito (geometria vera) | **No** | Tutti i 13 SVG hanno `version="1.0"`, DOCTYPE SVG 2001, `transform="translate(0,H) scale(0.1,-0.1)"` e coordinate relative irregolari: struttura tipica dell'output di potrace (ricalco di una bitmap) |
| Unità | Non adatte al web | `width`/`height` in `pt` (es. `229.000000pt`) |
| viewBox quadrato | **No** | logo 229×240, favicon 220×210, symbol 219×211, app-icon 223×240, apple-touch 221×249 |
| Varianti "4x3" davvero 4:3 | **No** | `4x3-symbol-only-gold` 229×214, `4x3-with-text-mono` 229×240 |
| Colore ereditabile (`currentColor` / token) | **No** | `fill="#000000"` o `fill="#a77b00"` fisso nel gruppo |
| Numero di tracciati | Pochi ma enormi | 1-13 `<path>` per file, ognuno con centinaia di segmenti ricalcati |
| Accessibilità SVG | Assente | Nessun `<title>`, nessun `role="img"` |

Conseguenze: cerchi e quadrati non sono geometricamente esatti, gli spessori variano lungo i tratti, gli angoli
sono arrotondati dal ricalco, e qualunque modifica (spessore, colore per tema, semplificazione) richiede di
ridisegnare il segno da zero.

## 3. Leggibilità alle piccole dimensioni

Prova eseguita il 03/12/2026: il PNG del favicon (220×210) ridotto a 16×16 e 32×32 px e poi ingrandito per l'ispezione.

- **16 px**: il segno diventa una macchia grigia a forma di stella; la "S" non si distingue; le linee sottili
  (quadrato, rombo, tracce) si fondono in un grigio uniforme.
- **32 px**: la "S" centrale si intuisce; ingranaggio e cornici si impastano; i nodi del circuito spariscono.

Il favicon attuale è lo **stesso disegno completo** del simbolo, solo ridotto: non esiste una variante favicon
semplificata.

## 4. Punti d'uso nel repo

| Punto d'uso | File | Asset |
|---|---|---|
| Logo nella barra di Storybook | `.storybook/manager.ts:35` (`brandImage`) | `soli-icon-logo.svg` |
| Favicon e apple-touch di Storybook | `.storybook/manager-head.html`, `.storybook/preview-head.html` | `soli-icon-favicon.svg/.png`, `soli-icon-apple-touch.png` |
| Web manifest di Storybook | `docs/brand-assets/soli-category-icons/soli-storybook.webmanifest` | favicon, app-icon, apple-touch |
| Story del logo loader | `src/stories/ui/logo-loader.stories.tsx:3-5` | `soli-icon-logo.png/.svg`, `soli-icon-symbol.svg` |
| Copia nel pacchetto npm | `scripts/build.mjs:241-246` | intere cartelle `soli-icons/` e `soli-category-icons/` in `dist/brand-assets/` |

## 5. Incoerenze del web manifest

`soli-storybook.webmanifest` dichiara:

| Icona | `sizes` dichiarato | Dimensione reale del PNG |
|---|---|---|
| `soli-icon-favicon.png` | 32x32 | 220×210 |
| `soli-icon-app-icon.png` | 120x120 | 223×240 |
| `soli-icon-apple-touch.png` | 120x120 | 221×249 |

Mancano le icone 192 e 512 e un'icona `maskable`. Il `theme_color` è `#2563EB` (blu), estraneo al colore del marchio
(`#a77b00`, oro).

Inoltre la pagina wiki `brand-assets` afferma che esistono versioni **theme-aware** (`soli-icon-*-theme`); nei file
SVG di `docs/brand-assets/soli-icons/` non ne risultano (nessun nome di file contiene `theme`). In `src/icons/`
`glyphs-themed.tsx` esporta icone per i temi (Fantasy, Cyberpunk, Party), **non** versioni del logo: il logo non ha
oggi alcuna variante theme-aware. L'affermazione della pagina `brand-assets` va corretta.

## 6. Valutazione rispetto ai criteri professionali (anticipazione)

Rimandi ai report di ricerca dello stesso giorno (`raw/2026-12-03-logo-*.md`):

- **Semplicità**: 7 componenti visive; il segno non regge la riduzione (sezione 3).
- **Distintività**: ingranaggio + circuito + lettera iniziale è un'iconografia comune nel settore tecnologico
  (giudizio dell'autore dell'audit, da verificare con una ricerca di anteriorità — vedi il report sulla tutela del marchio).
- **Riproducibilità**: un ricalco da bitmap non è una fonte master; serve un nuovo master vettoriale costruito.

## 7. Cosa salvare per il rifacimento

- Il **nome "soli"** e l'iniziale **S** come possibile base del monogramma.
- Il **colore oro** `#a77b00` come possibile colore di marchio (da verificare contro i token del design system e il
  contrasto su sfondo chiaro e scuro).
- La **struttura delle varianti** già prevista (simbolo, logo con testo, favicon, app-icon, apple-touch, mono/colore),
  da rifare con dimensioni corrette.

## Fonti e metodo

1. Ispezione diretta dei file `docs/brand-assets/soli-icons/*.svg` e `docs/brand-assets/soli-category-icons/*` (head
   dei file, attributi `viewBox` e `fill`, conteggio dei `<path>`), 03/12/2026.
2. Dimensioni dei PNG con `sips -g pixelWidth -g pixelHeight`, 03/12/2026.
3. Render di prova a 16 e 32 px con `sips -z`, ispezione visiva, 03/12/2026.
4. Ricerca dei punti d'uso con `grep` su `.storybook/`, `src/`, `scripts/`, 03/12/2026.
