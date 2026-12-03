---
title: Consegna del marchio «Soli» v1 — sistema congelato (F5)
fase: F5 → F6 (protocollo .claude/skills/logo-creation-protocol.md)
segno: B V3 «Spina», master design/logo/master/B-d1-04/rifinito/ (non modificato)
colore: Verderame (decisions.md, F5)
created: 2026-12-03
---

# Consegna del marchio «Soli»

Tutto in questa cartella è generato da `_build.py` dai master, senza ridisegno: si separa il punto in un `<path>`
proprio, si trasla, si scala in modo uniforme e (solo V8) si aggiunge «DS» da Inter. Le small V5 sono quelle del
master, invariate. **Nessuna correzione ottica** è stata applicata all'inverse: è una ricolorazione (vedi «Da
verificare»).

```
<venv>/bin/python -I design/logo/consegna/_build.py     # rigenera SVG, PNG, favicon, contrasti.md, lint.txt, sheet
```
Servono Chromium headless (`SOLI_CHROME`), Inter variabile 4.001 OFL (`SOLI_INTER_TTF`, solo per V8) e `npx`
(`SOLI_NODE_BIN`, per SVGO 4.1.0 `preset-default`). Senza `npx` gli SVG escono non ottimizzati e lo script lo dice.

Documenti: `misure.md` (u, area di rispetto, minimi, gerarchia d'uso), `contrasti.md` (T9, generato),
`lint.txt` (controlli S1-S9 e raster), `sheet.html` / `sheet.png` (matrice completa).

## Colori dei file

| Versione | Corpo | Punto | Sfondi |
|---|---|---|---|
| brand (nessun suffisso) | `fill="currentColor"` (impostare `color: #0B0F14`) | `var(--soli-brand, #0B8673)` | solo chiari: `#FFFFFF`, `#FAFBFC`, `#F6F9FF`, `#F0F2F5` |
| `-inverse` | `#fff` | `var(--soli-brand-on-dark, #2E9A86)` | solo scuri: `#111317`, `#0C0E12`, `#161922`, `#1E2430`, `#0B0F14`, `#000000` |
| `-mono` | un solo path `currentColor` | — | chiari con `color: #0B0F14`, scuri con `color: #fff`; su colori solo dove supera 3:1 (`contrasti.md`) |

In un `<img>` `currentColor` vale nero: per il colore esatto `#0B0F14` usare l'SVG inline o i PNG.

## SVG

| File | Variante | Uso |
|---|---|---|
| `logo.svg`, `logo-mono.svg`, `logo-inverse.svg` | V1 lockup orizzontale (segno 2× + wordmark). Punto della i neutro | forma primaria: README, sito, testate |
| `logo-vertical.svg`, `-mono`, `-inverse` | V2 lockup verticale (segno 1,6×) | slot quadrati, social, og:image |
| `logo-wordmark.svg`, `-mono`, `-inverse` | V3 wordmark «Soli»; nel brand il punto della i è Verderame | dove il segno è già nella vista, firme |
| `logo-mark.svg`, `-mono`, `-inverse` | V4 monogramma Ṡ, viewBox quadrato stretto 763 | avatar, badge, testate compatte, ≥ 40 px |
| `logo-mark-16.svg`, `-24`, `-32` (+ `-mono`, `-inverse`) | V5 small sulla griglia dei pixel | 16-39 px, alla taglia esatta o a multipli interi |
| `logo-mark-maskable.svg` | V7 maskable 1024: fondo `#0B0F14`, S bianca, punto on-dark, inchiostro entro il 37% del lato dal centro | sorgente di `icon-maskable-512.png`, avatar circolari |
| `logo-product-ds.svg`, `-mono`, `-inverse` | V8 lockup di prodotto: V1 + «DS» Inter SemiBold (opsz 32), maiuscole = x del wordmark (10,5 u), luce 5 u | Storybook e pacchetto SoliDS |

Al posto di un unico `logo-mark-small.svg` ci sono tre taglie (16, 24, 32), perché il master ne ha tre, ciascuna
sulla propria griglia di pixel.

Requisiti S1-S9 verificati in `lint.txt`: viewBox senza width/height, monogrammi quadrati, mono = un path
`currentColor`, niente `<text>`, stroke, mask, clipPath, transform, `<g>`; SVGO 4.1.0. Accessibilità (F6): chi
incorpora il file aggiunge `role="img"` e `aria-label="Soli"` (o `alt="Soli"`), senza la parola «logo».

## PNG (`png/`)

Sfondo trasparente, corpo `#0B0F14` (brand e mono) o bianco (inverse).

| File | Lato |
|---|---|
| `logo{,-mono,-inverse}.png`, `logo-vertical…`, `logo-wordmark…`, `logo-product-ds…` | 2048 px di larghezza |
| `logo-mark{,-mono,-inverse}.png`, `logo-mark-maskable.png` | 1024 × 1024 |
| `_check-icon-svg-dark.png` | solo controllo: `icon.svg` resa a 32 px con tema scuro (usata dal foglio) |

## Favicon (`favicon/`)

| File | Contenuto | Note |
|---|---|---|
| `favicon.ico` | livelli 16 e 32 (PNG), dalle small 16 e 32; S `#0B0F14`, punto `#0B8673` | fallback; non conosce il tema: sulle tab scure il corpo va a 1,24:1 (`contrasti.md`) |
| `icon.svg` | small 16 con `@media (prefers-color-scheme: dark)`: chiaro S `#0B0F14` + punto `#0B8673`, scuro S `#FFFFFF` + punto `#2E9A86` | verificato in Chromium con i due temi (`lint.txt`). Non passata da SVGO (lo `<style>` serve) |
| `apple-touch-icon.png` | 180, fondo `#0B0F14`, segno alto 140 px, posizione ottica del master | |
| `icon-192.png`, `icon-512.png` | stessa composizione dell'apple-touch | `purpose: any` |
| `icon-maskable-512.png` | da `logo-mark-maskable.svg`, segno nel cerchio di raggio 40% | file separato, `purpose: maskable` |
| `site.webmanifest` | esempio con taglie reali; `theme_color #0B8673`, `background_color #0B0F14` (uguale al fondo delle icone) | percorsi relativi alla cartella |

HTML d'esempio:
```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
```

## Da verificare (non fatto qui)

- G5 chiede anche l'**ADR** di adozione v1.0.0 (raw → wiki-keeper): non scritto.
- Favicon in un **browser vero**, tab chiara e scura, schermo 1× e 2× (G6/T10): qui solo un render headless.
- **Inverse**: nessuna correzione d'irradiazione. Sul foglio a 16-40 px la S bianca non appare più pesante, ma va
  guardata su uno schermo reale; se serve, l'inverse diventa un disegno separato (S6).
- `var()` nell'attributo `fill`: verificato in Chromium (`<img>` e inline, colore del punto nei PNG); Safari e
  Firefox non provati.
- V8: peso di Inter (600) e luce di 5 u scelti a occhio [I]. Il marchio non ricade nella licenza MIT; Inter è OFL 1.1
  (i tracciati di «DS» vengono da Inter 4.001).
- Area di rispetto e minimi di lockup e wordmark sono in parte [I] (`misure.md`). Le riserve di G3 restano aperte
  (B-M1 distinzione a 16 px, F4 non fatta, GAP-018 anteriorità).
