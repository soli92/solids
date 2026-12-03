---
id: source-logo-brand-guidelines-consegna-svg
type: source
title: "Sorgente — Linee guida d'uso del logo e consegna tecnica SVG/React"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-brand-guidelines-consegna-svg.md"
---

# Sorgente — Linee guida d'uso del logo e consegna tecnica SVG/React

Report di ricerca (2026-12-03) su brand guideline reali (GitHub, Atlassian, IBM 8-bar, Shopify, Vercel, Figma, Mozilla, Rust, Linux Foundation, CNCF, simple-icons), WCAG 2.2 Understanding 1.4.3/1.4.5/1.4.11, WAI Images, SVG 2, MDN, SVGO, SVGR, Scott O'Hara. File raw: `raw/2026-12-03-logo-brand-guidelines-consegna-svg.md`.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Fonti e metodo]

## Cosa dice, in breve

- Struttura ricorrente delle linee guida: versioni, varianti colore, area di rispetto, sfondi, usi scorretti, download, note legali. **La dimensione minima è la sezione più spesso assente o non numerica**: solo Shopify (80 px / 28 mm) e Atlassian (lockup con strapline ≥ 280 px).[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §1. Anatomia di una pagina "linee guida logo": analisi comparativa]
- Area di rispetto misurata con una parte del logo (IBM: altezza; Shopify: x del wordmark; Atlassian: «A»; Vercel: altezza simbolo).[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Sintesi]
- Positivo e negativo possono essere **disegni diversi** (IBM 8-bar): limite di `currentColor` [inferenza del report].[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §1.3 Varianti colore e sfondi]
- Politiche marchio open source: licenza del codice ≠ permesso d'uso del marchio (Mozilla, Rust, Linux Foundation).[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §2. Politiche sul marchio nei progetti open source]
- WCAG: loghi esenti dal contrasto (1.4.3, 1.4.11, 1.4.5) con due limiti; alt = nome, non descrizione.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §3. WCAG e loghi: testo ufficiale verificato]
- SVG: `viewBox` sempre presente; SVGO v4 non toglie più `removeViewBox`/`removeTitle`; `role="img"` + nome accessibile; SVGR con `dimensions:false`, `replaceAttrValues`.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §4. Consegna tecnica: SVG pulito]
- Specifiche proposte: indice della pagina linee guida (11 voci), requisiti SVG S1-S9, componente React R1-R9.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Indicazioni operative per un protocollo di creazione logo]

## Cosa è stato ingerito

Tutto in [[logo-linee-guida-consegna-svg-react]]; marchio e licenza del logo anche in [[logo-tutela-marchio-licenze]].

## Limiti dichiarati dalla sorgente

- Gli Understanding WCAG **non sono normativi** («encourages», «should consider»).[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]
- Pagine non raggiunte: `ibm.com/design/language/logos/` (404), IBM Developer (login), Polaris brand (redirect), brand.mozilla.com (solo indice), Brand Book di Figma. **Nessuna pagina ufficiale di linee guida del logo di React trovata né letta.**[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]
- Pagine Atlassian e IBM lette in parte con WebFetch e completate da HTML scaricato; le immagini con le clearance «ideali» Atlassian non sono leggibili come testo. Markup interno di Primer Octicons non verificato. Articolo O'Hara del 2019 con osservazioni sui browser superate.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]
- IBM: due formulazioni della clear space (coincidenti); il PDF partner è v1.2 «work-in-progress».[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]
- La citazione del colore automatico per tema (Vercel) vale per file scaricati; il caso del componente renderizzato è inferenza.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]

## Pagine correlate

[[logo-indice]], [[logo-linee-guida-consegna-svg-react]], [[logo-audit-logo-attuale]], `wiki/gaps.md` (GAP-025).
