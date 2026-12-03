---
title: Revisione G3 formale — master rifiniti A2-piega e B V3 «Spina»
fase: F3, gate G3 (formale, verifica tecnica)
revisore: ux-ui-reviewer (agente separato, non ha prodotto gli artefatti)
date: 2026-12-03
oggetto: design/logo/master/A-d5-05/rifinito/ e design/logo/master/B-d1-04/rifinito/ (rifinitura delegata ad agenti, brief v1.3)
prove: design/logo/tests/g3/ (pagine HTML, PNG, script in g3/script/, lint del revisore in g3/lint-revisore.txt)
precedenti: tests/g3-prerevisione.md (§7 elenco correzioni), tests/g2-revisione.md, decisions.md
---

# Revisione G3 formale — A2-piega e B V3 «Spina» (master rifiniti)

## 0. Metodo e limiti

- Ho renderizzato gli SVG io, in Chromium headless (`chrome-headless-shell`, DPR 1, DPR 2 solo per la tab). Per i pixel ho letto i raster (canvas, canale alfa), non gli screenshot a occhio.
- **Non ho usato i `lint.txt` come prova.** Ho riletto i tracciati con un parser mio (`g3/script/lint.py`): path, contorni chiusi, versi, coordinate intere, estremi senza nodo, flessi dentro una cubica, maniglie nulle e oblique, angoli agli spigoli, intersezioni tra contorni, elementi vietati. I numeri coincidono con i `lint.txt` salvo due scarti trascurabili (§3, lint) e il T11, dove la mia soglia dei pixel grigi è più larga (alfa 10-245 su tutti i pixel non vuoti).
- **T1**: 4 distrattori per candidato, a 16 e 32 px, fondo chiaro e scuro, **in ordine casuale** (due sequenze, seed 11 e 29; il candidato è finito in posizione 4/3 e 3/5 per A, 4/3 e 3/4 per B). Distrattori A: S Helvetica Bold, S DM Sans 900, S Georgia Bold, «$» Helvetica Bold. Distrattori B: S Helvetica Bold + punto, S Arial Bold + punto, S Futura Bold + punto, S Georgia Bold. **Correzione rispetto alla pre-revisione**: i distrattori sono ora ridimensionati alla stessa altezza del glifo del candidato (la prima prova, con font più piccoli, rendeva il candidato riconoscibile solo per peso e ingombro: l'ho scartata). In più ho misurato la **somiglianza in pixel** (IoU pesata sull'alfa) fra candidato e distrattori e fra distrattori. È un indicatore mio, non una soglia del protocollo.
- Il giudizio di riconoscibilità è mio, **non un test con persone**. Non è un test cieco: so quale è il candidato. Per questo ho aggiunto l'IoU.
- **T5/T6**: blur CSS (T5 raggio 4% del lato a 80/120/160 px; T6 lato/16 e lato/8 a 32/64/128 px). Le soglie sono mie (le fonti non le fissano).
- **T10**: simulata con una striscia di tab (attiva, non attiva, non attiva spenta), chiara e scura, DPR 1 (small 16) e DPR 2 (small 32). Non è un browser con favicon vera.
- T9 (contrasto) escluso, è di F5. I giudizi sono su un nero.
- Il giudizio di Rand è inferenziale [I]. Cliché e letture errate sono un giudizio mio, da confermare con persone in F4.

## 1. Esiti dei test

Legenda: **passa** · **limite** (supera, ma con un margine che è una riserva) · **non supera**.

### Candidato A — A2-piega rifinito

| Test | Esito | Evidenza |
|---|---|---|
| T1 favicon 16/32 tra 4 distrattori | **limite** | A 16 px il segno si distingue da tutti e quattro (`t1-A-chiaro-s29-x5.png`, `t1-A-affiancati-x10.png`), ma per la ragione sbagliata: la tacca diventa una **sbarra orizzontale** e si legge «S barrata» (M8). A 32 px la silhouette è quasi quella delle S grottesche: la differenza è una tacca di 2-3 px in basso a destra. **IoU con il candidato: S Helvetica 0,81 e S DM Sans 900 0,81 a 32 px (0,70 e 0,72 a 16 px), contro una media di 0,54 fra i distrattori.** Il candidato è più simile a una S di font di quanto le S di font lo siano fra loro. |
| T2 app icon 48/64/128, quadrato e arrotondato | **passa** | Nessun dettaglio tagliato (`t2-A.png`). Dal tracciato: S x 302-722, y 233-791, centro del riquadro (512; 512), dentro la zona sicura 200-824, distanza massima dal centro 281 px. A 48 px si usa `appicon-48.svg`: S x 13-35, y 10-38, taglio 2 px netto. A 64 px (`appicon-1024`) la tacca è 2-3 px e a 128 si legge come un dente sul bordo. |
| T3 avatar 40/80/160, cerchio e quadrato, chiaro e scuro | **passa** | Forma intatta in tutte le combinazioni (`t3-A.png`). A 40 e 80 px la tacca è rumore. |
| T4 monocromo pieno | **passa** | Un solo `<path fill="currentColor">` per file, comandi solo `M L C Z`, nessun stroke, gruppo, trasformazione, testo, filtro, maschera, gradiente. |
| T5 squint 80-160 px | **passa** | Sagoma S compatta e riconoscibile (`t56-A.png`). La tacca sparisce, ma la forma regge. |
| T6 blur 32/64/128 | **limite** | A lato/16 passa a tutte le taglie. A lato/8 diventa una macchia con un nucleo grigio: a 64 e 128 px l'impronta S è ancora intuibile, a 32 px è una macchia. La tacca non compare mai. |
| T7 grande formato | **passa** | A 1000 px (`t7-A.png`, `t7-A-taglio.png`) contorni puliti: nessuna gobba nella spalla destra, nessuna goccia pizzicata nelle controforme. Salti di curvatura sui nodi lisci, da me misurati: massimo **0,091 /u** (N6), poi 0,084 (N13), 0,046 (N5), il resto ≤ 0,009. Coincide con `lint.txt`. Flessi esattamente sui nodi N4 e N11 (κ = 0 da entrambi i lati). |
| T8 safe zone maskable | **passa** | Distanza massima dal centro 281 px (≤ 410, cerchio 40%). `appicon-48`: 14,2 px ≤ 19,2. |
| T10 tab chiara e scura | **passa** | Leggibile in tutte le tab (`t10-A-dpr1.png`, `-dpr2.png`). A DPR 1 si legge «S con barra»; a DPR 2 una S pesante con un dente. |
| T11 pixel 16/32 | **passa** | 16 px: **0% di pixel grigi**, tutto allineato alla griglia (`t11-A-x14.png`). 24 px: 35%, 32 px: 28% (miei conteggi; `note.md` dichiara 28/23%): sono i bordi curvi, nel taglio non ci sono fili grigi. Ma: a 24 px la tacca è un gradino a 1 px che, nel raster, lascia un pixel isolato (`t11-A-x14.png`, secondo riquadro, a destra). |
| Lint vettoriale | **passa** | Tutti i 10 SVG: path 1, contorni chiusi, versi coerenti (esterni antiorari, interni orari), coordinate intere, nessuno stroke. Estremi senza nodo 0, maniglie nulle 0, segmenti nulli 0, segmento più corto 1,0 u (il gradino della piega), intersezioni fra contorni 0. Maniglie oblique solo sulla spina (21,8°, intenzionali). Micro-segmento e maniglie oblique sul bordo destro della pre-revisione: **eliminati**. Scarto con il lint dell'autore: in `mark-small-24.svg` la cubica (21,15)→(15,11) ha un cambio di segno di κ a t ≈ 0,9 (da −0,6 a +0,008 /px): entità trascurabile (freccia ≪ 0,1 px), ma `lint.txt` dice 0. |

### Candidato B — V3 «Spina» rifinito

| Test | Esito | Evidenza |
|---|---|---|
| T1 favicon 16/32 tra 4 distrattori | **passa**, con margine corto a 16 px | Ordine casuale, distrattori alla stessa altezza (`t1-B-chiaro-s29-x5.png`, `t1-B-scuro-s11-x5.png`, `t1-B-affiancati-x10.png`). A 32 px il candidato si distingue senza esitazione: terminali tagliati in verticale, spina più pesante, sommità sottile, non somiglia a nessuna delle quattro. A 16 px lo distingue ancora la forma più angolare e pesante della S, ma tra Helvetica, Arial e Futura + punto la differenza è di dettaglio. **IoU con i distrattori: 0,56-0,67 a 32 px, 0,62-0,65 a 16 px, contro una media di 0,64-0,67 fra i distrattori.** Il candidato sta dentro la nuvola delle «S + punto», ma non è più vicino a nessun distrattore di quanto i distrattori lo siano fra loro. Non è il problema B1 della pre-revisione (S indistinguibile da Helvetica + punto), ma non è ancora un tratto forte. |
| T2 app icon 48/64/128 | **passa** | `t2-B.png`. Bbox x 358-667, y 257-761, centro (512,5; 509), margini 57 alto / 63 basso / 158 lati nella zona sicura 61%, distanza massima 255 ≤ 410. **La discrepanza della pre-revisione (segno 21 px troppo in alto) è risolta.** |
| T3 avatar 40/80/160 | **passa** | Forma intatta in cerchio e quadrato, fondo chiaro e scuro (`t3-B.png`). A 40 px il punto è piccolo ma staccato. |
| T4 monocromo pieno | **passa** | Come A: un path per file, solo `M L C Z`, nessun effetto. |
| T5 squint | **passa** | Sagoma S + punto riconoscibile a 80/120/160 px (`t56-B.png`). |
| T6 blur | **limite** | A lato/16 regge, il punto resta separato. A lato/8 il punto si fonde con la S e resta una macchia obliqua, più stretta e più fragile di quella di A: a 64 e 128 px non si legge più una S. |
| T7 grande formato | **passa** | A 1000 px (`t7-B.png`) curve pulite, nessuna gobba. Terminali: angolo 116,6° fuori e **63,4° dentro** (pre-revisione 22° e 130°): non è più un becco aguzzo, resta il più stretto del segno. Salto di curvatura al fianco sinistro (nodo (246,452) e speculare): **0,247 /u** (κ −0,0058 → −0,0120; da 1 a 2), dichiarato in `note.md`; a 1000 px non si vede uno spigolo. Gli altri nodi lisci ≤ 0,03 /u. Il flesso del bordo della spina cade sul nodo (466,613): κ −0,0120 → +0,0001, nessun flesso dentro la cubica (un cambio di segno di 0,0001 a t ≈ 0,98 è un residuo di arrotondamento). |
| T8 safe zone maskable | **passa** | 255 ≤ 410. |
| T10 tab chiara e scura | **passa** | Si legge «ṡ» in tutte le tab, anche nella tab non attiva (`t10-B-dpr1.png`, `-dpr2.png`). A DPR 1 la S pesa meno del testo accanto. |
| T11 pixel 16/32 | **passa** | Pixel grigi 41% (16), 36% (24), 31% (32): sono le diagonali e le curve della S, inevitabili. Terminali, punto (quadrato smussato 4×4 a 16 px) e sbarre piatte cadono sui pixel interi (`t11-B-x14.png`). A 16 px la S è 10×10 px, centrata (x 3-13), il punto non tocca il bordo alto. |
| Lint vettoriale | **passa** | 8 SVG: path 1, contorni chiusi, versi coerenti, coordinate intere, nessuno stroke, estremi senza nodo 0, **maniglie nulle 0** (la riserva B6 è risolta), segmento più corto 2,4 u. Angolo minimo 63,4° nel master e nel wordmark, 90° nelle small. `lint.txt` ora esiste (B8 risolta). |

### Wordmark e lockup (prove `wm-A-x4.png`, `wm-B-x4.png`, `lockup-confronto.png`, `m9-A-wordmark.png`)

| | A «Soli» | B «Soli» |
|---|---|---|
| 48 e 32 px | **passa**: si legge «Soli», ma il taglio fra S e o forma un **trattino** | **passa**: pulito |
| 24-20 px | **passa** con `wordmark-small.svg` (taglio 2 u: 2,12 px a 20 px, 1,69 px a 16 px, misurato dai tracciati): la o con tacca non diventa «e» né «θ». Con `wordmark.svg` il filo è più sottile ma ancora leggibile | **passa**: legge «Soli» senza ambiguità; L–I a 20 px non fonde (luce 2 u) |
| 16 px | **limite**: leggibile con il master piccolo | **passa** |
| lockup | **non passa il controllo di cliché**: tessera quadrata con la S in negativo, vedi §3 (C7) | **limite**: la S compare due volte (segno a 2× + S del wordmark) e il punto due volte (segno + i), vedi §3 |

## 2. Verifica delle correzioni della pre-revisione (§7)

**A**

| # | Correzione chiesta | Stato | Nota |
|---|---|---|---|
| A1 | decidere il taglio (S barrata, lastre) | **parziale** | Le «lastre» (C12) sono sparite: ora una massa unica con la tacca. Il taglio non attraversa più la S, ma M8 resta a 16 px (sbarra, T1/T10) e M9 nel wordmark (trattino). |
| A2 | bilanciare spalle e controforme | **risolto** | T7 pulito; salti ≤ 0,091 /u. |
| A3 | micro-segmento, maniglie oblique al bordo | **risolto** | Nessun segmento < 1 u; maniglie oblique solo sul flesso. |
| A4 | master piccolo del wordmark e app icon ≤ 48 | **risolto** | `wordmark-small.svg` e `appicon-48.svg` consegnati e verificati. |
| A5 | taglio sulla griglia a 16 px | **risolto** nel metodo (0% grigi), **ma** la lettura è «S barrata» |
| A6 | lockup senza S doppia | **sostituito con una nuova regressione** | La tessera risolve «SSoli» ma è C7 (lettera in un quadrato). |
| nuova | **regressione da rifinitura** | **la S è diventata generica** | Spina a 2:5 sul flesso: la `note.md` §1 lo dichiara e lo giustifica con DM Sans 900 («lo stesso schema delle S grottesche nere»). IoU 0,81 con DM Sans 900 e Helvetica Bold a 32 px (§1, T1). A grande formato è una S nera molto pesante con una tacca sul fianco destro, che non si legge come un gesto voluto: sembra un difetto. |

**B**

| # | Correzione chiesta | Stato | Nota |
|---|---|---|---|
| B1 | dare alla S un tratto proprio | **migliorato, non chiuso** | Terminali verticali, spina più pesante delle pance (135,5 contro 108-122), sommità che scende. A 32 px distinta, a 16 px marginale (T1). |
| B2 | tono «SOLİ» (S1) | **risolto** | Grafia «Soli» (GAP-023 chiuso). |
| B3 | terminali a becco | **risolto** | Da 22° a 63,4°. |
| B4 | small 16: S più larga, punto su asse intero | **risolto** | S 10×10 centrata, punto quadrato smussato, centrato su asse intero. |
| B5 | app icon ricentrata, numeri coerenti | **risolto** | Centro 509 (prima 491); margini 57/63/158/157. |
| B6-B8 | maniglie nulle, luce L–I, `lint.txt` | **risolti** | |
| nuova | regressione da rifinitura | **nessuna di rilievo** | La S è più solida e pulita (richiesta del brief v1.3: Solido) e non è peggiorata verso la grottesca generica. Vedi §3 per due punti aperti. |

## 3. Cliché, letture errate, coerenza

### Cliché e letture errate sulla forma rifinita

| Rischio | A | B |
|---|---|---|
| M8 «$» / S barrata | **presente a 16 px** (sbarra nella tab a DPR 1, `t10-A-dpr1.png`; `t1-A-affiancati-x10.png`). A ≥ 64 px la tacca è un dente, non una barra. | assente |
| M9 «S-oli» | **presente** nel wordmark da ~100 a ~200 px: la tacca nella S e quella nella o, alla stessa altezza e a 1,4 u di distanza, si fondono in un trattino (`m9-A-wordmark.png`, `lockup-confronto.png`) | — |
| C7 lettera in un quadrato | **presente nel lockup**: tessera quadrata con la S in negativo (la `note.md` §6 la sceglie e la giustifica come «è la forma dell'app icon», ma C7 la elenca esplicitamente come cliché) | assente |
| C12 S a lastre / SolidJS | **risolto** (massa unica) | — |
| C11 primitiva separata accanto a un sans neutro | — | **attenuato**: la S ha un disegno proprio, ma il punto è rimasto una primitiva (cerchio) e il wordmark, da solo, è un geometrico quasi neutro. La personalità sta tutta nel punto del monogramma. |
| C8 sole stilizzato | assente | il punto grande sopra una S può evocare una figura o un sole in piccolo: rischio basso, da P4 in F4 |
| C13 (Google Project Soli) | grafia «Soli», nome identico: invariato | invariato |
| S1 corporate freddo | non presente: la S nera pesante è «solida», ma anche muta | **attenuato** rispetto a «SOLİ». Il geometrico sans in minuscolo è più morbido. |
| M4 «5oli» / «Z» | — | a 16 px la S con terminali piatti e angolari ha qualcosa di «5» o «Z»: **da verificare in F4**, non lo considero un fallimento. |
| T3 più di un accento | la tacca è un solo accento | monogramma: un punto; lockup: due punti (vedi sotto) |

### Coerenza fra le tre forme e con il brief

**A.**
- Monogramma = S del wordmark (stesse costruzioni, stesso taglio): coerente. Il taglio del monogramma non prosegue nella o come nel wordmark, e nelle small è ridotto a una tacca fatta di soli rettangoli: la piega (la idea) a 16 px non c'è, c'è la tacca.
- Il lockup non è più solo wordmark più S, ma tessera più wordmark: introduce un elemento (il quadrato) che non esiste né nel monogramma né nel wordmark.
- Brief: *Solido* sì. *Preciso* sì (geometria esatta, vettoriale pulito). *Accento personale/curioso*: a grande formato il taglio sembra un difetto di stampa più che un gesto; a 16 px una barra. Non è il segno «non descrittivo» che il brief chiede: la crasi è un'idea che non si legge nel disegno.

**B.**
- Monogramma = S + punto del wordmark: coerente per le funzioni di costruzione (`glyph_S`, `dot`). Le small hanno una S a una sola curva convessa con terminali piatti, più angolare della S del master: stesso schema ma lettura diversa. Va tenuto in nota, non è un difetto.
- Il wordmark da solo non ha il punto sulla S: l'unico punto è quello della i. Il lockup aggiunge il monogramma a 2×: la S e il punto si ripetono.
- Brief: *Solido* sì (pance 3,05/2,7 u, S più scura della o). *Preciso* sì. *Accento personale/curioso*: il punto, che regge. *Non corporate freddo, non startup di moda*: ok.

### Nessun tracciato di font

- Tutti gli SVG di A (10) e di B (8): un solo `<path>`, nessun `<text>`, `font-family`, `<tspan>`, `<use>`, `<image>` (grep e parser).
- `_build.py` di B non apre file di font. `_build.py` di A ha `glyph_d()` che apre `DMSans.ttf`, ma solo per il foglio di confronto (`sheet.html`): **nessun tracciato di font nei master**. Resta il fatto, già detto, che la forma della S di A è stata calibrata sulla pendenza di DM Sans 900.

## 4. Griglia dei 7 criteri di Rand (1-3)

Punteggio inferenziale [I], sulla forma rifinita, in nero.

| Criterio | A | B |
|---|---|---|
| Distintività | **2, al limite dell'1.** A 32 px la silhouette coincide al 81% con la S di DM Sans 900 e di Helvetica Bold. Il segno distintivo è una tacca di 1-2 px (che a 16 px diventa una barra e a grande formato sembra un difetto). | **2.** Terminali verticali e spina pesante danno una S propria a 32 px; a 16 px la differenza è di dettaglio. Il punto è comune. |
| Visibilità (distanza, piccolo) | **3.** Silhouette compatta, regge T5, T6 a lato/16, tab. | **3.** Silhouette pulita; a lato/8 il punto si fonde (riserva T6). |
| Usabilità (un colore, ogni taglia, ogni fondo) | **2.** Funziona in monocromo e a tutte le taglie solo con tre master per taglia (monogramma, wordmark piccolo, app icon 48), e il lockup richiede un quadrato. | **3.** Un master per forma, tutto monocromo, nessun elemento extra. |
| Memorabilità | **2.** «Una S nera pesante con una tacca» si descrive, ma si confonde con qualunque S nera pesante. | **2.** «S con un punto sopra» si descrive, ma può confondersi con altre S puntate. |
| Universalità | **2.** M8 (S barrata) a 16 px, M9 (trattino S-oli), il «$» come lettura vicina. | **2.** Ṡ è una lettera esistente; la figura (punto + corpo) ha letture diverse, da confermare in F4. |
| Durabilità | **2.** Dipende da un intaglio che nasce come gesto tecnico e può invecchiare come difetto. | **3.** Grottesca con punto, nessun effetto. |
| Atemporalità | **2.** | **2.** Il punto sopra la lettera ha un sapore da marchio tech 2010-2020. |

Nessun criterio a 1 per A né per B. **A ha la distintività al limite dell'1: se in F4 la P3 (riconoscimento a scelta forzata con distrattori generici) dà falso riconoscimento alto, scende a 1.**

## 5. Finding per gravità

### Gravi

**A-G1 — La S è diventata una grottesca generica, il segno sta in una tacca (A, `mark.svg`, `mark-small-32.svg`).**
- Criterio: Rand distintività; il rischio B1 della pre-revisione era di B, qui è passato ad A per effetto della rifinitura (spina 2:5).
- Evidenza: IoU 0,81 con S DM Sans 900 e S Helvetica Bold a 32 px (0,70-0,72 a 16 px); `t1-A-affiancati-x10.png`; `t7-A.png`.
- Correzione: non basta rifinire. O la tacca diventa il segno (più grande, più profonda, visibile a 32 px: ora è 2-3 px su 28), o la S torna a una spina più ripida (3:4 come nel giro 2, e allora si perde la simmetria con le pance: scelta di disegno, non di nodo). Da decidere con P3 in F4.

**A-G2 — Il lockup usa una tessera quadrata con la S in negativo (C7) (A, `lockup.svg`, `lockup-verticale.svg`).**
- Criterio: cliché C7, nella lista del brief; Rand distintività.
- Correzione: tornare al lockup senza tessera (monogramma e wordmark, S ripetuta) o al wordmark solo, e documentare la scelta. L'argomento della `note.md` («è la forma dell'app icon») non vale: C7 è un cliché del brief, e l'app icon è una variante d'uso, non il marchio.

### Medi

**A-M1 — M8 e M9: la tacca si legge come barra a 16 px e come trattino nel wordmark (A, `mark-small-16.svg`, `wordmark.svg`).**
- Evidenza: `t10-A-dpr1.png`, `t1-A-affiancati-x10.png`, `m9-A-wordmark.png`.
- Correzione: nelle small togliere la barra orizzontale lunga (la `note.md` §5 sa che la piega a 16 px non c'è: o si rinuncia alla tacca a 16 px, o la si porta al bordo come un dente). Nel wordmark, allontanare le tacche S e o o accorciare quella della o (M9 vuole che il taglio non si legga come punteggiatura). Test con persone in F4 per M8/M9.

**B-M1 — La distinzione dalla S + punto di font è corta a 16 px (B, `mark-small-16.svg`).**
- Criterio: Rand distintività, T1.
- Evidenza: `t1-B-affiancati-x10.png`, IoU 0,62-0,65.
- Correzione: è sul bordo; verifica con P3 in F4. Se il falso riconoscimento è alto, la leva è nei terminali piatti e nella spina (non nel punto).

**B-M2 — Lockup con S e punto ripetuti (B, `lockup.svg`).**
- Criterio: T3 della lista del brief (più di un accento).
- Correzione: scelta già dichiarata in `note.md` §8: il wordmark da solo ha un punto. Va confermata o scartata dall'autore a G4; non va in produzione senza.

**B-M3 — Salto di curvatura 0,247 /u al fianco sinistro (B, `mark.svg`, nodo (246,452) e speculare (714,640); `wordmark.svg`, nodi (0,239), (468,427)).**
- Criterio: continuità G2. Dichiarato in `note.md` §2.
- Correzione: non visibile a 1000 px; da guardare con il pettine di curvatura in una verifica a mano.

### Minori

- **A-m1** — Pixel isolato nella tacca di `mark-small-24.svg` (`t11-A-x14.png`).
- **A-m2** — Cambio di segno di κ di entità trascurabile in `mark-small-24.svg`, che `lint.txt` non vede (§1, lint).
- **A-m3** — Il conteggio dei pixel grigi dichiarato (28/23%) non coincide con il mio (35/28%): soglie diverse.
- **B-m1** — T6 a lato/8: il punto sparisce, la silhouette diventa una macchia obliqua. Soglia mia.
- **B-m2** — Small 16: spina 2,8 px contro punto 4 px (dichiarato).
- **B-m3** — Possibile lettura «5»/«Z» a 16 px: da verificare in F4.

## 6. Esito G3

| Candidato | Esito | Motivo |
|---|---|---|
| **A — A2-piega rifinito** | **passa con riserve** | Tutti i test tecnici sono superati o al limite (T1 e T6 al limite) e nessun criterio di Rand è a 1, ma tre riserve pesano come condizioni: A-G1 (S generica), A-G2 (tessera = C7) e A-M1 (M8/M9). Non c'è una correzione di nodo che le chiuda: sono scelte di disegno e di lockup. |
| **B — V3 «Spina» rifinito** | **passa con riserve** | Tutti i test tecnici sono superati (T6 al limite) e nessun criterio di Rand è a 1. Le regressioni della pre-revisione sono chiuse: S più propria e solida, terminali a 63,4°, small a 16 px, app icon ricentrata, `lint.txt`, grafia. Riserve: distinzione dalla S + punto a 16 px (B-M1), lockup con due punti (B-M2). |

**Ordine di robustezza, a parità di G3:** B regge meglio a ogni taglia, ha un solo master per forma, nessun cliché del brief nuovo e nessuna regressione da rifinitura. A ha l'idea più propria sulla carta (la crasi), ma nella forma rifinita non si legge: a ≥ 64 px la tacca sembra un difetto, a 16 px una barra, a 32 px non c'è.

## 7. Cosa portare in F4

**Per entrambi**
1. P3 (riconoscimento a scelta forzata) con i distrattori usati qui (S Helvetica, DM Sans, Georgia, Futura, «$», S + punto): è il test che decide A-G1 e B-M1. Misurare il **falso riconoscimento**.
2. P1/P2/P4 con ≥ 5 persone. Per A in particolare M8 (barrata) e M9 (S-oli), per B in particolare M4 («5»/«Z») e C8 (sole/figura).
3. Anteriorità del segno su monogramma, wordmark e lockup (TMview, eSearch plus, WIPO); C13 (Google Project Soli) per la grafia «Soli».
4. Una prova in un **browser reale** con favicon vera (T10 qui è simulata) e su schermo 1×.

**Per A (condizioni prima di G4)**
5. Decidere la sorte della tessera (A-G2) e la lettura della tacca (A-G1, A-M1) prima di rifare le prove con persone, altrimenti si misurano forme che verranno cambiate.
6. Rifare T1 e T11 sulle small dopo ogni cambio di tacca.

**Per B**
7. Confermare con l'autore lockup con segno a 2× oppure wordmark solo (B-M2).
8. Guardare a mano il fianco sinistro (B-M3) e la S di `mark-small-16.svg` nel favicon vero.

**Prove e dati**: pagine, PNG e script in `design/logo/tests/g3/`; lint del revisore in `design/logo/tests/g3/lint-revisore.txt`. T9 (contrasto) resta in F5.
