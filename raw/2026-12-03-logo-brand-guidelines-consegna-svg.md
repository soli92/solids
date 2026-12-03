---
title: Linee guida d'uso del logo e consegna tecnica SVG/React — analisi di brand guideline reali e standard W3C
source: GitHub Brand (logo), Atlassian Design (foundations/logos + componente Logo), IBM Design Language 8-bar + IBM Logo Guidelines for Strategic Partners v1.2, Shopify brand assets, Vercel Geist brands, Figma brand guidelines, Mozilla Trademark Guidelines + Protocol logo, Rust trademark policy, Linux Foundation trademark usage, CNCF artwork, simple-icons CONTRIBUTING, W3C WCAG 2.2 Understanding 1.4.3/1.4.5/1.4.11, W3C WAI Images Tutorial, SVG 2 spec, MDN (viewBox, role img, currentColor), SVGO docs (preset-default, migrazione v4, removeViewBox), SVGR options, articolo Scott O'Hara
date: 2026-12-03
type: research-report
---

# Linee guida d'uso del logo e consegna tecnica SVG/React — analisi di brand guideline reali e standard W3C

## Sintesi

1. **Le linee guida reali hanno quasi tutte la stessa struttura**: versioni del logo (lockup completo / simbolo da solo), varianti colore, area di rispetto, sfondi, usi scorretti, download e note legali sul marchio. La **dimensione minima** è la sezione più spesso assente o non numerica: tra le pagine lette solo Shopify (80 px / 28 mm di larghezza) [28] e Atlassian (lockup con strapline ≥ 280 px di larghezza) [2] danno un numero. GitHub [1], Vercel [30], IBM [6] e Figma [29] non lo danno.
2. **L'area di rispetto si misura con una parte del logo stesso, non con un valore assoluto**: IBM = altezza del logo ("I" di IBM) [6][7]; Shopify = altezza della x del wordmark (mezza "S" per il solo simbolo) [28]; Atlassian = la "A" maiuscola del wordmark [2]; Vercel = altezza del simbolo [30]. GitHub mostra uno schema senza numeri [1].
3. **Le varianti colore convergono su un set minimo**: brand (colori pieni), positivo nero, negativo bianco. Atlassian le chiama `brand` / `neutral` / `inverse` e le espone come prop `appearance` del componente [2][3][4]. Vercel e Next.js danno **solo nero e bianco** [30]. GitHub: bianco, nero, "in pochi casi" grigio o verde [1].
4. **Positivo e negativo possono essere disegni diversi, non solo colori diversi**: nel logo IBM 8-bar la versione negativa ha barre bianche più sottili e punte del contrografismo più arrotondate per compensare l'irradiazione ottica [6][7]. Ne segue un limite di `currentColor` (inferenza): se il logo richiede una correzione ottica, un solo SVG ricolorato non basta per il tema scuro.
5. **La lista dei "don'ts" è ampiamente condivisa**: non deformare, non ruotare, non ricolorare fuori palette, niente ombre, gradienti o contorni, niente sfondi complessi o con contrasto basso, niente contenitori, non ricomporre gli elementi [1][2][6][28][30].
6. **I progetti open source separano la licenza del codice da quella del marchio**: per Mozilla la licenza open source "does not give permission to use Mozilla's trademarks" [9]. Rust pubblica i loghi in CC-BY ma applica comunque la policy del marchio [31]. CNCF rimanda alla policy della Linux Foundation [33][32]. In genere è ammesso l'uso "nominativo" o veritiero (dire che un prodotto è compatibile, linkare); non sono ammessi la modifica, l'uso nel proprio nome di prodotto o di dominio e il merchandising [9][29][30][32].
7. **WCAG: i loghi sono esenti dal contrasto, ma con due limiti**. 1.4.3 dice testualmente: "Text that is part of a logo or brand name has no contrast requirement" [13]. 1.4.11 esenta i loghi tramite l'eccezione "essential" [14]. 1.4.5 considera essenziali i logotipi [15]. **I limiti**: (a) se il logo è un componente UI (link, controllo) l'Understanding *incoraggia* una variante a contrasto sufficiente; (b) un contrasto basso scelto dall'autore, e non imposto dal brand (es. logo sbiadito fino all'hover), **non** è esente [13][14].
8. **Il testo alternativo è il nome, non la descrizione**: "There's no need to mention that it is a logo" [17]. Un logo dentro un link diventa un'immagine funzionale e l'alt descrive la destinazione ("W3C home") [18]. Atlassian: alt "Atlassian", oppure "Atlassian" + nome del prodotto [2]. Il componente Atlassian ha la prop `label` con valore predefinito `"Atlassian"` [4].
9. **SVG: il viewBox va mantenuto**. Dalla v4 SVGO ha tolto `removeViewBox` e `removeTitle` dal `preset-default`, "to preserve scalability" e "to preserve accessibility" [20]. La documentazione del plugin avverte che togliere il viewBox impedisce di ridimensionare l'SVG [21]. SVGR offre `icon` (larghezza e altezza in `1em`), `dimensions: false`, `titleProp`, `replaceAttrValues` (per esempio colore → `currentColor`), `svgProps` (`role=img`) [26].
10. **Accessibilità dell'SVG inline**: `role="img"` più un nome accessibile (`aria-label` oppure `<title>`) [23][36]. Se decorativo, `aria-hidden="true"` [36]. Dentro un link il nome va sul link e l'SVG è nascosto [36]. Lo standard SVG 2 impone che il testo di `<title>` arrivi alle API di accessibilità [25].

## 1. Anatomia di una pagina "linee guida logo": analisi comparativa

### 1.1 Tabella comparativa

| Sistema | Versioni del logo | Area di rispetto | Dimensione minima | Varianti colore | Sfondi | Download | Fonte |
|---|---|---|---|---|---|---|---|
| **GitHub** | Invertocat (pittogramma, logo primario); lockup Invertocat + wordmark; lockup di prodotto | Schema "clear space guide" senza valore numerico | Non indicata | Bianco, nero, "in few cases grey or green"; "When in doubt, use the highest contrast option" | Alto contrasto, niente sfondi complessi | ZIP "Download the logo files" (formati non elencati) | [1] |
| **Atlassian** | Logo, logomark (tile), wordmark, strapline, logo di attribuzione | Minima: "Use the capital "A" of the Atlassian wordmark"; per i logo app: altezza e larghezza del wordmark; distinta tra clearance "ideale" e "minima" | Lockup con strapline: "don't scale the logo below 280px wide" | Brand, inverse, neutral | No sfondi complessi; "Don't use unapproved color combinations" | ZIP per prodotto (varianti colore e layout) | [2] |
| **Atlassian (componente)** | `AtlassianLogo` (lockup), `AtlassianIcon` (solo icona) | — | `size`: xxsmall 16, xsmall 20, small 24, medium 32 (default), large 40, xlarge 48 px | `appearance`: `brand` / `neutral` / `inverse`; `iconColor`/`textColor` deprecate perché "not compatible with design tokens" | — | npm `@atlaskit/logo` | [3][4] |
| **IBM 8-bar** | Un solo logo, positivo e negativo (disegni diversi) | "a distance equal to its height"; nel PDF partner: "X" = altezza della "I" di "IBM"; logo del partner a non meno di 3× la clear space | Non indicata nelle pagine lette | Nero, bianco, blu (Blue 60 positivo; Blue 50 negativo solo su nero); solo famiglie blu e grigio | Regola dei "cinque step" di distanza in palette tra primo piano e sfondo | Richiesta logo con IBM ID | [6][7] |
| **Shopify** | Logo primario (bag + wordmark), Shopping Bag da sola | Altezza della x del wordmark; bag da sola: metà della "S" | "80 pixels or 28 millimeters wide" | Full-color (la "S" resta sempre bianca), invertito bianco, monotono nero e bianco | Invertito su sfondi scuri o complessi; evitare sfondi a pattern o con contrasto basso | ZIP: tutto, primari, monotono, bag | [28] |
| **Vercel / Next.js** | Logotipo e simbolo | "defined by the height of the Vercel symbol" | Non indicata | Solo nero (sfondi chiari) e bianco (sfondi scuri); scegliere la variante per lo sfondo di destinazione "independently of your browser theme" | — | SVG e PNG per asset (es. simbolo Next.js 1024×1024) | [30] |
| **Figma** | (nel Brand Book, non letto) | Non nella pagina | Non nella pagina | Non nella pagina | — | Logo + Brand Book (file Community / PDF) | [29] |
| **Mozilla** | Logo in Protocol come `div` con image replacement, taglie xs–xl | Policy: "adequate spacing" (senza numeri) | Non letta (pagina brand.mozilla.com non raggiunta) | Classi per prodotto, non per colore | — | brand.mozilla.com (solo indice) | [9][10][12] |
| **CNCF** | Orizzontale, stacked, icona (quadrata, senza nome) | — | — | Colore, nero, bianco (≥ 18 versioni per logo) | — | PNG e SVG nel repo | [33] |

### 1.2 Versioni del logo e quando usarle
- **Lockup completo come predefinito, simbolo da solo solo in contesto già chiaro.** GitHub: "The standalone invertocat may be used in GitHub-owned environments or where the brand is already clearly established" [1]. Atlassian: usare i logomark da soli "only… when the context is very clear and where possible pair with descriptive text" e quando non c'è spazio per la clearance [2]. Shopify: bag da sola se il wordmark sarebbe illeggibile, il brand è già riconosciuto o lo spazio è molto ridotto [28]. Vercel: "Use the full logo or logotype when space allows"; il simbolo serve per spazi ridotti o griglie [30].
- **Forma del contenitore fissa.** Atlassian: il logomark ha un raggio predefinito da non alterare e non va mai annidato in contenitori aggiuntivi [2]. IBM: "Don't contain the logo in a shape" [6].
- **Allineamento.** Atlassian: allineare al centro verticale del logomark quando il testo è più basso del contenitore [2]. IBM: il logo si aggancia alla cap height dei logotipi affiancati [6].

### 1.3 Varianti colore e sfondi
- Atlassian: tre opzioni, "Brand, inverse and neutral" [2]. Nel componente, `appearance` va impostata sempre, altrimenti i colori ereditano dal genitore e producono combinazioni errate [3].
- IBM: positivo Black o Blue 60 su sfondi da chiari a grigio medio; negativo White da grigio medio a nero; Blue 50 negativo "on a Black background only" [7]. Sfondi: "Always use a minimum of five "steps" away between the foreground and background color" [6].
- GitHub: "Like text, the logo should be legible and pass accessibility requirements in all settings" [1]. Qui il brand si impone un contrasto più severo di quanto chieda WCAG (vedi §3).
- **Positivo e negativo come disegni distinti**: IBM, "The black stripes have been drawn thicker than the white stripes"; nel negativo "the white stripes are thinner"; punte del contrografismo "sharp" nel positivo e "more blunt" nel negativo [6]. Nel PDF partner: "Never change the Reversed—White 8-bar logo color to Black" [7].

### 1.4 Usi scorretti ("don'ts"): elenco consolidato
| Divieto | GitHub [1] | Atlassian [2] | IBM [6][7] | Shopify [28] | Vercel [30] |
|---|---|---|---|---|---|
| Deformare, stirare, comprimere | sì | — | sì | sì | "Preserve… proportions" |
| Ruotare | — | — | (direzione delle barre) | sì | — |
| Ricolorare fuori palette / combinazioni non approvate | sì | sì | sì | — | "Preserve… colors" |
| Ombre, gradienti, effetti | sì | ombra | ombra, gradiente | sì | — |
| Contorno (outline) | — | sì | sì | — | — |
| Sfondi complessi o con contrasto basso | sì | sì | sì | sì | — |
| Ricomporre o riorganizzare gli elementi | sì | non decostruire | spaziatura e lettere | non creare versioni proprie | "Do not modify" |
| Aggiungere tagline o testo nella clear space | combinare con parole | — | sì | — | — |
| Contenitori o forme attorno | — | sì | sì | — | — |
| Usare la versione vecchia del logo | — | — | — | sì | — |

### 1.5 Note legali, attribuzione e marchio
- **Attribuzione testuale**: Mozilla "[Mozilla trademark] is a trademark of Mozilla.org in the US and other countries" [9]; Vercel richiede una frase di attribuzione a fondo pagina o nel footer [30]; IBM "is a trademark or registered trademark of IBM Corp." [7]; Linux Foundation: ® alla prima occorrenza per i marchi registrati, TM per quelli non registrati [32].
- **Prominenza**: il marchio altrui non va mostrato più in evidenza del proprio (Mozilla [9], Vercel [30], Figma [29]). IBM chiede che il proprio logo sia più piccolo di quello del partner [7].
- **Uso grammaticale**: i wordmark si usano come aggettivi, non come nomi o verbi, né al plurale o al possessivo (Mozilla [9], Figma [29], Linux Foundation [32]).

## 2. Politiche sul marchio nei progetti open source

| Progetto | Codice vs marchio | Uso consentito senza permesso | Vietato o soggetto a permesso | Fonte |
|---|---|---|---|---|
| Mozilla | La licenza open source "does not give permission to use Mozilla's trademarks" | Riferirsi in modo veritiero a prodotti non modificati; dire "basato su" o "compatibile con" (a parole, non con loghi) dichiarando di non essere affiliati | Modificare, abbreviare o combinare i marchi; usarli nel proprio nome o dominio; merchandising; "All other uses… require our prior written permission" | [9] |
| Rust | Loghi in CC-BY (riuso e modifica ammessi), ma la policy del marchio si applica comunque | "written in / compatible with Rust"; crate `cargo-foobar`; eventi gratuiti; merchandising non venduto anche modificato | Apparire ufficiali o affiliati; vendere merchandising; distribuire Rust o Cargo modificati con quel nome; i nomi RustConf, RustCamp e RustCon | [31] |
| Linux Foundation (e CNCF) | — | "fair use of word marks to make true factual statements" | Alterare i marchi; variazioni di colore; logo su materiale di marketing senza permesso scritto; usarli nel nome di prodotto o di dominio | [32][33] |
| GitHub | — | Linkare a GitHub, pulsante social, indicare un'integrazione | Usare il logo come proprio; "No adaptation or use of any kind… without the express written permission" | [1] |
| Figma | — | Uso informativo; compatibilità con la formula "for" ("Tom's plugin for Figma design") | Modificare i marchi o integrarne parti nei propri | [29] |

**Rilevanza per SoliDS (inferenza)**: una libreria MIT su npm deve dichiarare a parte se il logo SoliDS ricade nella licenza del codice. Il modello Mozilla e Linux Foundation (codice libero, marchio riservato) e il modello Rust (logo in CC-BY con policy del marchio sovrapposta) sono le due opzioni documentate.

## 3. WCAG e loghi: testo ufficiale verificato

| Criterio | Testo ufficiale sui loghi | Limiti dell'esenzione | Fonte |
|---|---|---|---|
| **1.4.3 Contrast (Minimum)** AA | Eccezione "Logotypes": "Text that is part of a logo or brand name has no contrast requirement." | L'Understanding: se loghi o logotipi "act as user interface components" si *incoraggia* (senza obbligo) una variante più contrastata o un controllo equivalente. Un logo a contrasto basso per scelta dell'autore e non per obbligo di brand non è esente. Altro testo di brand non è esente. | [13] |
| **1.4.11 Non-text Contrast** AA | "Logos are exempted from contrast requirements, under the assumption that they must comply with stricter color choices mandated by corporate identity or brand guidelines." (via l'eccezione "essential") | "If logos normally have sufficient contrast but are presented with an insufficient contrast as an author choice, then that particular low contrast presentation is not "essential"". Se il logo è un componente UI, gli altri aspetti del criterio restano validi. | [14] |
| **1.4.5 Images of Text** AA | Nota: "Logotypes (text that is part of a logo or brand name) are considered essential." | — | [15] |
| **WAI Images Tutorial** | "Images used as logos are exempt… there are no minimum color contrast and text size requirements" | Un logo dentro un link "would become a functional image" | [17] |

**Testo alternativo** (dalla fonte):
- Logo non linkato: alt = nome dell'organizzazione ("Web Accessibility Initiative"), senza la parola "logo" [17].
- Logo come unico contenuto di un link: alt = destinazione, `alt="W3C home"` [18].
- Logo accanto a un testo di link visibile: `alt=""` [18].
- Atlassian: "Atlassian" oppure "Atlassian" + nome dell'app o della proprietà [2].
- Mozilla Protocol: testo accessibile del prodotto se il logo è significativo, elemento vuoto se decorativo [12].

## 4. Consegna tecnica: SVG pulito

### 4.1 viewBox e dimensioni
- Il viewBox definisce lo spazio di coordinate (`min-x min-y width height`) che viene mappato sul viewport [22]. Per gli `<svg>` più esterni, `width` e `height` danno la dimensione intrinseca, e un valore calcolato `auto` equivale al 100% [25].
- SVGO `removeViewBox`: "This plugin prevents SVGs from scaling", e gli SVG "may clip" e "will not fill their parent container" [21]. In SVGO v4 è stato tolto dal preset "to preserve scalability" [20].
- simple-icons (raccolta open source di loghi in SVG): viewBox `0 0 24 24`, un solo `<path>`, niente `width`/`height`/`fill`/`stroke`, `<title>` col nome del brand, icona centrata che tocca almeno due lati, minificata su una riga, precisione di 3 decimali [35]. Il colore del brand sta fuori dall'SVG, nel JSON, in esadecimale maiuscolo senza `#` [35].
- CNCF distingue una versione "icon" quadrata da quelle orizzontale e stacked [33].

### 4.2 SVGO
- `preset-default` contiene 33 plugin. Tra questi c'è `removeDesc` (l'ultimo), mentre `removeViewBox` e `removeTitle` non ci sono più [19][20].
- Dalla v4 `removeTitle` non è più nel preset "to preserve accessibility" [20].
- Avvertenza: "If you aren't using SVGO directly, like through SVGR, the default plugins may differ" [19].

### 4.3 Colore: currentColor e temi
- `currentColor` "represents the value of an element's color property" [24]. Un logo monocromatico con `fill="currentColor"` eredita il colore del testo (inferenza applicativa: nella pagina MDN letta non c'è un esempio SVG).
- simple-icons toglie ogni `fill`, quindi l'SVG eredita il nero di default, e tiene il colore brand come dato separato [35].
- Atlassian ha deprecato `iconColor`/`textColor` a favore di `appearance`, perché i colori liberi sono "not compatible with design tokens" [4]. È un precedente diretto per esporre varianti con nome legate ai token invece di colori arbitrari.
- Vercel: scegliere la variante per lo sfondo di destinazione, "independently of your browser theme" [30]. È un avvertimento contro l'automatismo `prefers-color-scheme` quando il logo va esportato o incorporato altrove.

### 4.4 Accessibilità dell'SVG inline
- MDN: su un SVG inline impostare `role="img"` e un'etichetta, così i lettori di schermo lo trattano come un'unica entità. Esempio: `<svg role="img" aria-label="Description of your SVG image">` [23]. Ai discendenti di `role="img"` si applica `presentation` [23].
- O'Hara (2019): due pattern, `<svg role="img" focusable="false"><title>Accessible Name</title>…` oppure `aria-label`. Se decorativo: `aria-hidden="true" focusable="false"`. Dentro un link: nome sul link (`aria-label` o testo visibile) e SVG `aria-hidden="true"`. Il `<title>` produce anche un tooltip nativo [36].
- SVG 2: gli user agent "must make the text content of selected 'title' and 'desc' elements available to platform accessibility APIs". Più `<title>` fratelli devono essere in lingue diverse [25]. Lo standard non obbliga il `<title>` a essere il primo figlio, ma avverte che gli user agent SVG 1.1 potrebbero non riconoscerlo altrimenti [25].

### 4.5 Logo come componente React
- **Atlassian `@atlaskit/logo`** [3][4]: componenti separati per lockup (`AtlassianLogo`) e icona (`AtlassianIcon`); `size` con scala nominale 16–48 px; `appearance` brand, neutral o inverse; `label` (default `"Atlassian"`, "Accessible text to be used for screen readers"); `testId`. Linea guida: in prodotto usare il componente invece dei file scaricati [2].
- **Primer Octicons**: `<MarkGithubIcon size={16} />`. Il logo GitHub è distribuito come icona nel set di icone [34] (markup interno non verificato).
- **Mozilla Protocol**: approccio CSS, con `div` in image replacement e classi di taglia e di prodotto [12]. È un approccio alternativo e non basato su SVG inline.
- **SVGR** (per generare i componenti) [26]: `icon` (larghezza e altezza 1em), `dimensions: false` (toglie larghezza e altezza fisse), `titleProp`/`descProp`, `replaceAttrValues` (es. `#000=currentColor`), `svgProps` (es. `role=img`), `expandProps`, `ref`, `typescript`, `svgoConfig`.

## Indicazioni operative per un protocollo di creazione logo

Legenda: **[F]** = dalla fonte (con riferimento); **[I]** = inferenza per SoliDS, da validare.

### A. Indice proposto per la pagina "Linee guida logo" (wiki + Storybook)
1. **Il logo e le sue versioni**: lockup completo (predefinito), simbolo (contesti già chiari o spazio ridotto), eventuale wordmark. Quando usare quale versione [F: 1, 2, 28, 30].
2. **Costruzione**: griglia e viewBox; nota sulle correzioni ottiche tra positivo e negativo, se presenti [F: 6].
3. **Area di rispetto**: definita da una parte del logo (es. altezza del simbolo o x-height), con distinzione tra "ideale" e "minima" [F: 2, 6, 28, 30]. Valore in unità del viewBox e in px a ogni taglia del componente [I].
4. **Dimensione minima**: in px per lo schermo (e mm per la stampa, se serve), separata per lockup e simbolo [F: 28 come modello; 2]. Valore da derivare con prove di leggibilità a 16/20/24 px [I].
5. **Varianti colore**: `brand` / `neutral` (mono che segue il testo) / `inverse` [F: 2, 3]; nero e bianco puri come minimo [F: 30, 1, 33].
6. **Sfondi ammessi**: matrice variante × token di sfondo (chiaro/scuro); regola di contrasto interna, per esempio ≥ 3:1 anche se WCAG esenta il logo [I, ispirata a F: 1 "pass accessibility requirements" e F: 6 "five steps"].
7. **Usi scorretti**: griglia visiva con almeno deformazione, rotazione, ricolorazione, ombre o gradienti, contorno, sfondo complesso, contenitore aggiunto, elementi ricomposti, testo nella clear space [F: §1.4].
8. **Accessibilità**: alt e nome accessibile ("SoliDS", senza "logo"); casi linkato e decorativo; nota sull'esenzione WCAG e sui suoi limiti [F: 13, 14, 17, 18].
9. **Uso nel codice**: componente React, props, esempi; "in prodotto usa il componente, non i file" [F: 2].
10. **Download**: SVG (master e mono) + PNG ad alta risoluzione; ZIP per variante [F: 1, 28, 30, 33].
11. **Marchio e licenza**: separazione dichiarata tra licenza del codice e uso del marchio; usi ammessi (nominativo, "built with SoliDS"), usi vietati, frase di attribuzione [F: 9, 31, 32]; scelta del modello per SoliDS [I].

### B. Specifica di consegna SVG
| # | Requisito | Origine |
|---|---|---|
| S1 | `viewBox` sempre presente; nessun `width`/`height` in pt o px sul master | F [20][21]; I (master) |
| S2 | Simbolo in viewBox quadrato (es. `0 0 24 24` o `0 0 32 32`), centrato, che tocca almeno due lati | F [33][35] |
| S3 | Lockup orizzontale e stacked con viewBox proprio; clear space **non** inclusa nel viewBox (la gestisce il layout) | I |
| S4 | Variante mono: nessun `fill` cablato, `fill="currentColor"` sulla radice o sui path | F [35] (niente fill); I (currentColor) |
| S5 | Variante brand: colori come `var(--solids-logo-…, #hex)` con fallback esadecimale per l'uso fuori libreria | I |
| S6 | Se il negativo richiede correzione ottica, consegnare un disegno `inverse` separato invece di ricolorare | F [6][7]; I (applicazione) |
| S7 | SVGO v4 `preset-default` (che già preserva viewBox e title); precisione circa 3 decimali; niente metadati dell'editor | F [19][20][35] |
| S8 | Niente testo vivo (`<text>`): wordmark convertito in tracciati | I (coerente con S10 di simple-icons "single path") |
| S9 | File: `logo.svg`, `logo-mark.svg`, `logo-mono.svg`, `logo-inverse.svg` + PNG di export | F [33] (matrice versione × colore); I (nomi) |

### C. Specifica del componente React
| # | Requisito | Origine |
|---|---|---|
| R1 | Due componenti: `<Logo>` (lockup) e `<LogoMark>` (simbolo) | F [3] |
| R2 | `appearance: 'brand' \| 'neutral' \| 'inverse'`, legata ai token CSS e non a colori liberi | F [3][4] |
| R3 | `size` su scala nominale (es. 16/20/24/32/40/48) allineata ai componenti icona SoliDS; controllo della dimensione minima in dev | F [3] (scala); I |
| R4 | `label` con default `"SoliDS"`, reso come `role="img"` + `aria-label` (o `<title>` + `aria-labelledby`) | F [4][23][36] |
| R5 | `decorative` / `label=""` → `aria-hidden="true"` e `focusable="false"` | F [36] |
| R6 | Dentro un link: nome sul link ("SoliDS home"), SVG nascosto | F [18][36] |
| R7 | `forwardRef`, spread delle props sull'`<svg>`, `className`; generazione con SVGR (`dimensions:false`, `replaceAttrValues`, `svgProps role=img`, `typescript`) | F [26] |
| R8 | Storybook: storie per variante × tema chiaro/scuro × taglia, più una storia "Don'ts" documentale | I |
| R9 | Il tema non cambia automaticamente la variante nei file esportati; nel componente la variante segue i token del tema attivo | F [30] (avvertimento); I |

## Contraddizioni e limiti

- **Esenzione WCAG e prassi dei brand.** WCAG esenta i loghi dal contrasto [13][14], ma GitHub chiede che il logo "pass accessibility requirements in all settings" [1] e IBM impone la regola dei "cinque step" [6]. I brand maturi si danno un vincolo più severo dello standard. Per SoliDS conviene adottare la regola interna (inferenza).
- **"Incoraggia", non "richiede".** Per i loghi che fanno da componenti UI, l'Understanding usa "encourages" e "should consider" [13][14]. Gli Understanding non sono normativi: è un'indicazione, non un obbligo di conformità.
- **IBM: clear space in due formulazioni.** La pagina IDL dice "a distance equal to its height" [6]; il PDF partner dice "X = altezza della I di IBM" [7]. Coincidono, perché la "I" occupa tutta l'altezza del logo, ma la seconda formulazione è più operativa. Il PDF è un documento v1.2 "work-in-progress" per partner, non per uso interno.
- **currentColor e correzione ottica.** `currentColor` rende banale il tema scuro, ma IBM mostra che un logo di qualità può avere bisogno di un disegno negativo distinto [6]. Le due esigenze sono in tensione.
- **Automatismo del tema.** Vercel sconsiglia di scegliere la variante in base al tema del browser [30]. Vale per i file scaricati, non necessariamente per un componente renderizzato nel contesto: è un'inferenza, da distinguere.
- **Dimensione minima raramente numerica.** Solo 2 fonti su 7 brand guideline danno un valore [2][28]; quello di Atlassian riguarda solo il lockup con strapline.
- **Fonti datate o parziali.** L'articolo di O'Hara è del 2019, e le osservazioni sui browser (IE11, Edge pre-Chromium) sono superate. Le pagine Atlassian e IBM sono state lette in parte con WebFetch (troncate) e completate scaricando l'HTML ed estraendo il testo. Le immagini con i valori di clearance "ideale" di Atlassian non sono leggibili come testo.
- **Pagine non raggiunte**: `ibm.com/design/language/logos/` (404); IBM Developer brand logo (richiede login); Shopify Polaris brand (redirect a shopify.dev/docs/api/polaris, non seguito, sostituito con shopify.com/brand-assets); il logo su brand.mozilla.com (raggiunto solo l'indice); il Brand Book di Figma (non letto). **React**: non ho trovato né letto una pagina ufficiale di linee guida sul logo di React; il tema non è coperto.
- **SVG 2 e `<title>` come primo figlio**: lo standard non lo impone, ma raccomanda cautela per gli user agent 1.1 [25]. Mettere `<title>` per primo resta la scelta prudente (inferenza).
- **Primer Octicons**: non ho verificato il markup interno (`fill`, `aria-*`) del componente `MarkGithubIcon` [34].

## Fonti e metodo

Metodo: WebFetch sulle pagine indicate e su quelle trovate con WebSearch. Per le pagine troncate (Atlassian, IBM, GitHub) ho scaricato l'HTML con curl ed estratto il testo localmente; il PDF IBM l'ho estratto con `pdftotext`. I valori numerici riportati sono solo quelli letti nel testo delle pagine. Data di accesso per tutte le fonti: 2026-12-03.

1. https://brand.github.com/foundations/logo (redirect da https://github.com/logos) — brand guideline — letta sì
2. https://atlassian.design/foundations/logos — brand guideline DS — letta sì (WebFetch troncato + estrazione HTML)
3. https://atlassian.design/components/logo/examples — documentazione componente — letta sì
4. https://atlassian.design/components/logo/code — API componente — letta sì
5. https://www.ibm.com/design/language/logos/ — brand guideline — letta no (404)
6. https://www.ibm.com/design/language/ibm-logos/8-bar/ — brand guideline — letta sì (estrazione HTML)
7. https://www.ibm.com/design/language/files/IBM_logo_guidelines_strategic_partners_v_1_2.pdf — PDF linee guida partner v1.2 — letta sì (pdftotext)
8. https://www.ibm.com/brand/experience-guides/developer/brand/logo/ — brand guideline — letta no (login)
9. https://www.mozilla.org/en-US/foundation/trademarks/policy/ — policy del marchio — letta sì
10. https://brand.mozilla.com/all-brands — indice brand — letta sì (solo indice, senza regole)
11. https://www.mozilla.org/en-US/styleguide/identity/mozilla/branding/ — style guide — letta no (redirect a brand.mozilla.com)
12. https://protocol.mozilla.org/components/detail/logo — componente DS — letta sì
13. https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html — standard W3C (Understanding) — letta sì
14. https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html — standard W3C (Understanding) — letta sì
15. https://www.w3.org/WAI/WCAG22/Understanding/images-of-text.html — standard W3C (Understanding) — letta sì
16. https://www.w3.org/WAI/tutorials/images/ — tutorial W3C WAI — letta sì
17. https://www.w3.org/WAI/tutorials/images/textual/ — tutorial W3C WAI — letta sì
18. https://www.w3.org/WAI/tutorials/images/functional/ — tutorial W3C WAI — letta sì
19. https://svgo.dev/docs/preset-default/ — documentazione tool — letta sì
20. https://svgo.dev/docs/migrations/migration-from-v3-to-v4/ — documentazione tool — letta sì
21. https://svgo.dev/docs/plugins/removeViewBox/ — documentazione tool — letta sì
22. https://developer.mozilla.org/en-US/docs/Web/SVG/Attribute/viewBox — reference MDN — letta sì
23. https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role — reference MDN — letta sì
24. https://developer.mozilla.org/en-US/docs/Web/CSS/color_value#currentcolor_keyword — reference MDN — letta sì (parziale)
25. https://www.w3.org/TR/SVG2/struct.html — specifica W3C SVG 2 — letta sì (§5.1.4, §5.7)
26. https://react-svgr.com/docs/options/ — documentazione tool — letta sì
27. https://polaris-react.shopify.com/design/brand — DS — letta no (redirect a shopify.dev/docs/api/polaris)
28. https://www.shopify.com/brand-assets — brand guideline — letta sì
29. https://www.figma.com/using-the-figma-brand/ — brand e marchio — letta sì (Brand Book non letto)
30. https://vercel.com/geist/brands — brand guideline (Vercel/Next.js) — letta sì
31. https://rustfoundation.org/policy/rust-trademark-policy/ — policy del marchio OSS — letta sì
32. https://www.linuxfoundation.org/legal/trademark-usage — policy del marchio OSS — letta sì
33. https://github.com/cncf/artwork/blob/main/README.md — repository artwork OSS — letta sì
34. https://primer.style/octicons/icon/mark-github-16/ — icona e componente DS — letta sì (parziale, senza markup SVG)
35. https://github.com/simple-icons/simple-icons/blob/develop/CONTRIBUTING.md — convenzioni SVG per loghi OSS — letta sì
36. https://www.scottohara.me/blog/2019/05/22/contextual-images-svgs-and-a11y.html — articolo tecnico (2019) — letta sì
37. WebSearch "IBM Design Language logo 8-bar clear space minimum size" e "brand.mozilla.com Mozilla logo clear space minimum size" — ricerca — solo snippet, non usati come fonte di valori
