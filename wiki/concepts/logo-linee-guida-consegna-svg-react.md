---
id: logo-linee-guida-consegna-svg-react
type: concept
title: "Logo — linee guida d'uso, consegna SVG/React e accessibilità (WCAG)"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-brand-guidelines-consegna-svg.md"
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
  - "raw/2026-12-03-logo-processo-wheeler-airey.md"
---

# Logo — linee guida d'uso, consegna SVG/React e accessibilità

**[F]** = dalla fonte; **[I]** = inferenza del report. Fonte: [[logo-brand-guidelines-consegna-svg]]. Indice: [[logo-indice]].

## 1. Anatomia di una pagina «linee guida logo»

Brand guideline reali lette: GitHub, Atlassian, IBM 8-bar (+ PDF partner v1.2), Shopify, Vercel/Next.js, Figma (Brand Book non letto), Mozilla, CNCF. Struttura ricorrente: versioni, varianti colore, area di rispetto, sfondi, usi scorretti, download, note legali.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §1.1 Tabella comparativa]

| Elemento | Evidenza |
|---|---|
| **Dimensione minima** | sezione più spesso assente o non numerica: solo Shopify (80 px / 28 mm di larghezza) e Atlassian (lockup con strapline ≥ 280 px); GitHub, Vercel, IBM, Figma non la danno |
| **Area di rispetto** | misurata con una parte del logo: IBM = altezza, Shopify = x del wordmark (mezza «S» per il simbolo), Atlassian = «A» maiuscola, Vercel = altezza del simbolo |
| **Varianti colore** | set minimo brand / nero / bianco; Atlassian `brand`/`neutral`/`inverse`; Vercel e Next.js solo nero e bianco |
| **Lockup vs simbolo** | lockup predefinito; simbolo da solo in contesti già chiari o spazio ridotto |
| **Contenitore** | forma fissa, non annidare in contenitori aggiuntivi (Atlassian, IBM) |

[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Sintesi]

**Usi scorretti consolidati**: non deformare, non ruotare, non ricolorare fuori palette, niente ombre/gradienti/contorni, niente sfondi complessi o a basso contrasto, niente contenitori, non ricomporre gli elementi, niente testo nella clear space.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §1.4 Usi scorretti ("don'ts"): elenco consolidato]

**Positivo e negativo come disegni distinti**: IBM 8-bar, nel negativo barre bianche più sottili e punte più arrotondate per compensare l'irradiazione ottica. Conseguenza [I]: se il logo richiede correzione ottica, un solo SVG ricolorato non basta per il tema scuro.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §1.3 Varianti colore e sfondi]

## 2. Indice proposto per la pagina «Linee guida logo» di SoliDS (11 voci, [I])

1 versioni; 2 costruzione; 3 area di rispetto (unità del viewBox e px per taglia); 4 dimensione minima (separata per lockup e simbolo; valore da prove 16/20/24 px); 5 varianti colore (`brand`/`neutral`/`inverse`); 6 sfondi ammessi (matrice variante × token; contrasto interno ≥ 3:1 anche se WCAG esenta il logo); 7 usi scorretti; 8 accessibilità; 9 uso nel codice; 10 download (SVG master e mono + PNG; ZIP per variante); 11 marchio e licenza.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §A. Indice proposto per la pagina "Linee guida logo" (wiki + Storybook)]

## 3. Marchio e licenza (open source)

Mozilla: la licenza open source «does not give permission to use Mozilla's trademarks»; Rust: loghi in CC-BY **e** policy del marchio sovrapposta; Linux Foundation/CNCF: uso nominativo/veritiero ammesso, modifica, uso nel nome di prodotto o dominio e merchandising no; attribuzione testuale (® o TM). **[I]** Una libreria MIT su npm deve dichiarare a parte se il logo ricade nella licenza del codice; due modelli documentati: codice libero + marchio riservato (Mozilla/LF) oppure logo in CC-BY + policy (Rust).[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §2. Politiche sul marchio nei progetti open source] Aspetti legali: [[logo-tutela-marchio-licenze]].

## 4. WCAG e loghi (testo ufficiale verificato)

- 1.4.3: «Text that is part of a logo or brand name has no contrast requirement». 1.4.11: loghi esenti tramite l'eccezione «essential». 1.4.5: i logotipi sono considerati essenziali.
- **Limiti**: se il logo è un componente UI (link, controllo) l'Understanding *incoraggia* una variante a contrasto sufficiente; un contrasto basso scelto dall'autore (non imposto dal brand, es. logo sbiadito fino all'hover) **non** è esente.
- Gli Understanding **non sono normativi**.
- I brand maturi si danno vincoli più severi dello standard (GitHub: «pass accessibility requirements in all settings»; IBM: almeno cinque «step» tra primo piano e sfondo). **[I]** Per SoliDS adottare una regola interna (≥ 3:1) pur con l'esenzione. Nota di coerenza: lo stesso 3.0:1 compare come regola Microsoft per le app icon in [[logo-responsive-varianti-favicon]] (fonte diversa, stessa soglia).

[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §3. WCAG e loghi: testo ufficiale verificato]

**Testo alternativo**: è il nome, non la descrizione («There's no need to mention that it is a logo»); logo non linkato `alt="<nome>"`; unico contenuto di un link: alt = destinazione (`W3C home`); accanto a testo di link visibile: `alt=""`; Atlassian: `"Atlassian"` o + nome del prodotto.

## 5. Consegna tecnica SVG (requisiti S1-S9 proposti)

| # | Requisito | Origine |
|---|---|---|
| S1 | `viewBox` sempre presente; niente `width`/`height` in pt/px sul master | F (SVGO v4, `removeViewBox`) |
| S2 | simbolo in viewBox quadrato (es. `0 0 24 24`), centrato, tocca almeno due lati | F (simple-icons, CNCF) |
| S3 | lockup con viewBox proprio; clear space non nel viewBox | I |
| S4 | mono: nessun `fill` cablato, `fill="currentColor"` | F (niente fill) + I |
| S5 | brand: `var(--solids-logo-…, #hex)` con fallback | I |
| S6 | negativo con correzione ottica = disegno `inverse` separato | F (IBM) + I |
| S7 | SVGO v4 `preset-default`, precisione ~3 decimali, niente metadati editor | F |
| S8 | niente `<text>`: wordmark in tracciati | I |
| S9 | `logo.svg`, `logo-mark.svg`, `logo-mono.svg`, `logo-inverse.svg` + PNG | F (matrice) + I (nomi) |

[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §B. Specifica di consegna SVG]

Accessibilità dell'SVG inline: `role="img"` + nome accessibile (`aria-label` o `<title>`); decorativo `aria-hidden="true"` e `focusable="false"`; dentro un link il nome va sul link; SVG 2 impone che il `<title>` arrivi alle API di accessibilità; `<title>` per primo resta scelta prudente **[I]**.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §4.4 Accessibilità dell'SVG inline]

## 6. Componente React (R1-R9 proposti)

`<Logo>` (lockup) e `<LogoMark>`; `appearance: 'brand' | 'neutral' | 'inverse'` legata ai token (Atlassian ha deprecato `iconColor`/`textColor` perché «not compatible with design tokens»); `size` su scala nominale (Atlassian 16-48 px) allineata ai componenti icona SoliDS; `label` con default `"SoliDS"` come `role="img"` + `aria-label`; `decorative`/`label=""` → `aria-hidden`; nome sul link se linkato; `forwardRef`, spread props, `className`; generazione con SVGR (`dimensions:false`, `replaceAttrValues`, `svgProps role=img`, `typescript`); storie per variante × tema × taglia più una storia «Don'ts». Il tema non cambia automaticamente la variante nei **file esportati** (Vercel: scegliere la variante per lo sfondo di destinazione «independently of your browser theme»); nel **componente** la variante segue i token del tema attivo: distinzione = inferenza del report. Atlassian: «in prodotto usare il componente invece dei file».[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §C. Specifica del componente React]

Conflitto tecnico tra report: `icon.svg` della favicon usa `prefers-color-scheme` ([[logo-responsive-varianti-favicon]]), l'avvertimento Vercel sconsiglia l'automatismo per i file scaricati o incorporati altrove: coesistono perché riguardano superfici diverse (favicon del proprio sito vs asset esportato), distinzione non esplicitata dai report.

## 7. Stato attuale

Gli SVG attuali violano S1 (viewBox non quadrati, `width`/`height` in `pt`), S4 (fill cablato), il requisito di accessibilità (nessun `<title>`/`role="img"`) e S8 (non verificato se il testo è tracciato: sono ricalchi).[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale] `scripts/build.mjs:241-246` copia le cartelle intere in `dist/brand-assets/`. Vedi [[brand-assets]], [[icon-system]].

## 8. Fase 6 del processo (touchpoint)

Linee guida d'uso (area di rispetto, dimensioni minime, usi vietati), lancio prima interno poi esterno, asset verificati in tutti i touchpoint: vedi [[logo-processo-design]].[^src: raw/2026-12-03-logo-processo-wheeler-airey.md §Fase 6 — Touchpoint e gestione degli asset (Wheeler fasi 4-5; Airey "Implementation")]

## Non coperto

Nessuna pagina ufficiale di linee guida del logo di React; markup di Primer Octicons non verificato; Brand Book Figma non letto.[^src: raw/2026-12-03-logo-brand-guidelines-consegna-svg.md §Contraddizioni e limiti]

## Pagine correlate

[[logo-indice]], [[logo-responsive-varianti-favicon]], [[logo-costruzione-geometrica-vettoriale]], [[logo-tutela-marchio-licenze]], [[icon-system]].
