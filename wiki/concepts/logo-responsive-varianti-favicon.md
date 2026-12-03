---
id: logo-responsive-varianti-favicon
type: concept
title: "Logo — responsive, varianti e piccole dimensioni (set favicon e manifest)"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-responsive-piccole-dimensioni.md"
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
  - "raw/2026-12-03-logo-processo-wheeler-airey.md"
  - "raw/2026-12-03-logo-paul-rand-maestri.md"
---

# Logo — responsive, varianti e piccole dimensioni

**[F]** = dalla fonte; **[I]** = inferenza del report. Fonte: [[logo-responsive-piccole-dimensioni]]. Vincoli di piattaforma: [[logo-vincoli-piattaforme]]. Indice: [[logo-indice]].

## 1. Principio

Un logo responsive è un **sistema di varianti**, non un file ridimensionato; elementi tolti uno alla volta (tagline, wordmark, dettagli) fino a un nucleo minimo (D di Disney, swoosh Nike). Fonti commerciali o blog (Clay, Dribbble/Unfold, Webdesignerdepot, JustCreative, Smashing, Kottke): principi convergenti ma **non standard**; sito originale responsivelogos.co.uk non letto.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §1. Il logo responsive come sistema di varianti]

Tecniche di riduzione (JustCreative): riempire contorni, appiattire gradienti, ispessire tratti sottili, togliere il wordmark se il marchio è distintivo, impilare in verticale.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §1. Il logo responsive come sistema di varianti]

## 2. Cause di fallimento e rimedi a piccola taglia

Linee sottili (ispessire o convertire in campiture); contropunzoni piccoli (allargare); testo (Microsoft lo sconsiglia nelle icone: per un marchio personale il monogramma è l'eccezione, **[I]**); troppe forme («as few shapes with as few corners as possible», max due metafore); gradienti e opacità. 16 px non è 32 px ridotto (GoWin, bassa autorevolezza).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §2. Semplificazione progressiva per taglie: cosa sparisce e come rimediare] Per il contrasto, la regola Microsoft per le app icon: almeno metà dell'icona ≥ 3.0:1 su tema chiaro e scuro (applicarla al logo SoliDS è **[I]**).

## 3. Varianti da produrre (proposta del report)

| # | Variante | Uso | Origine |
|---|---|---|---|
| V1 | Lockup orizzontale | header Storybook, README | [F] |
| V2 | Lockup verticale (stacked) | quadrati, social, og:image | [F] |
| V3 | Simbolo da solo | header compatti, avatar | [F] |
| V4 | Monogramma / micro-mark ridisegnato, non ridotto | favicon 16/32 | [F]; monogramma per marchio personale **[I]** |
| V5 | Monocromo positivo e negativo | stampa, `purpose: monochrome` | [F] |
| V6 | Dark mode | `prefers-color-scheme`, Storybook dark | [F] |
| V7 | Maskable | icona PWA Android | [F] |

[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §A. Varianti del sistema logo da produrre]

## 4. Test da superare (T1-T11)

T1 favicon 16/32 al 100%; T2 app icon 48/64/128 in quadrato e arrotondato; T3 avatar 40/80/160 in maschera circolare e quadrata su fondo chiaro e scuro; T4 monocromo pieno; T5 squint test 80-160 px; T6 blur test 32/64/128; T7 grande formato; T8 safe zone maskable; T9 contrasto chiaro/scuro; T10 output reale nel browser (tab chiara e scura); T11 allineamento ai pixel della 16/32. **T1-T7 vengono dal Lab di Cursa (autore e data ignoti): è l'unica fonte con parametri numerici.** T9, T10, T11: inferenza o pratica da blog.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §C. Test da superare (gate del protocollo)] Metodo dettagliato dei test: [[logo-valutazione-e-test]].

## 5. Dimensione minima e area di rispetto

- Metodo (Cursa): la taglia più piccola che passa i test più un margine; minimo più alto per il lockup; soglia «micro-mark» sotto 40-64 px, sotto la quale si passa alla variante semplificata. Fonte con solo segnaposto, senza valori.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §4. Dimensione minima e area di rispetto]
- Valori esterni **non normativi**: 24 px (Dribbble/Unfold), 16 px / 6 mm (Meta, verificata); W3C 60/45 px e Oxford 30% **non verificati in pagina**. Per SoliDS il valore va misurato, non copiato **[I]**.
- Area di rispetto con unità *u* interna al logo: 2u attorno, 1u simbolo-wordmark (Cursa); ¼ della larghezza (Meta).
- Altri riferimenti nel tema: Airey «circa un pollice (2,5 cm) senza perdere dettagli» e cita la favicon; Rand «exceedingly small sizes».[^src: raw/2026-12-03-logo-processo-wheeler-airey.md §5.1 Gli elementi del design iconico][^src: raw/2026-12-03-logo-paul-rand-maestri.md §1. Paul Rand: "Logos, Flags, and Escutcheons" (1991)] Le soglie delle brand guideline reali sono in [[logo-linee-guida-consegna-svg-react]] (Shopify 80 px di larghezza, Atlassian lockup ≥ 280 px). Gli ordini di grandezza divergono perché riguardano oggetti diversi (simbolo, lockup, favicon): non sono in contraddizione, ma neppure intercambiabili.

## 6. Allineamento ai pixel

Microsoft (autorevole): griglia 48×48, angoli arrotondati 2 px esterni / 1 px interni a 48×48; Windows minimo 16, 24, 32, 48, 256. Hinting manuale da blog (GoWin), **da trattare come pratica comune**. Nessuna fonte autorevole sull'hinting delle favicon.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §5. Allineamento ai pixel (hinting) per le taglie piccole]

## 7. Set favicon e manifest (stato 2026)

| File | Taglia | Note |
|---|---|---|
| `favicon.ico` | 32×32 (+16×16 se serve) | layer 16 solo se il 32 si riduce male |
| `icon.svg` | `sizes="any"` | dark mode via `@media (prefers-color-scheme: dark)` |
| `apple-touch-icon.png` | 180×180, logo 140×140, sfondo pieno | |
| `icon-192.png`, `icon-512.png` | 192, 512 | manifest; Chromium richiede almeno queste |
| `icon-mask.png` | 512×512, logo ≤ 409×409, opaco | `purpose: maskable`, **file separato** |
| icona monochrome | `any` o 512, solo alpha | `purpose: monochrome` (opportunità **[I]**) |

[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §6.1 Il set di Evil Martians (riferimento di settore)]

- Maskable: safe zone circolare raggio 40% del lato (W3C WD 2026-12-01, **«not stable»**); web.dev: 10% esterno ritagliabile; Evil Martians: logo 409/512 ≈ 80%. Le tre descrizioni sono compatibili.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]
- **`any maskable`**: web.dev «add manifest» lo suggerisce, web.dev «maskable icon» lo sconsiglia (il padding rimpicciolisce il contenuto `any`); scelta prudente: file separati.
- Supporto SVG favicon: 92,55% (caniuse, 2026-12-03; Safari 26+); il dato 72% di Evil Martians è superato. L'ICO resta fallback.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §6.4 Supporto SVG favicon]
- `rel="shortcut icon"` non valido; `apple-touch-icon` valore non standard; il link al manifest serve solo per le PWA.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §6.2 Standard e documentazione (MDN, W3C)]
- **[I]** Storybook su GitHub Pages e README npm non sono PWA: minimo indispensabile `favicon.ico` + `icon.svg` + `apple-touch-icon.png`; 192/512/maskable solo con un manifest.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §B. File tecnici web da produrre]
- Dark mode dentro l'`icon.svg` (favicon) e variante scelta dal contesto nei file esportati (vedi [[logo-linee-guida-consegna-svg-react]], avvertimento Vercel).

## 8. Stato attuale di SoliDS rispetto al set

Il manifest di Storybook dichiara taglie sbagliate (32x32 vs 220×210; 120x120 vs 223×240 e 221×249), manca 192/512 e `maskable`, `theme_color` `#2563EB` estraneo all'oro `#a77b00`; il favicon è il simbolo completo ridotto e illeggibile a 16 px.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §5. Incoerenze del web manifest] Vedi [[logo-audit-logo-attuale]], [[brand-assets]].

## Pagine correlate

[[logo-indice]], [[logo-vincoli-piattaforme]], [[logo-costruzione-geometrica-vettoriale]], [[logo-valutazione-e-test]].
