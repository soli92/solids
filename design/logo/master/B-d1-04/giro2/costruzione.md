---
title: Master B (D1-04 Ṡ) — giro 2, costruzione
fase: F3 (costruzione del master), secondo giro
protocollo: .claude/skills/logo-creation-protocol.md §F3
brief: design/logo/brief.md (§C struttura e personalità, §E uso di IA)
revisione di partenza: design/logo/tests/g3-prerevisione.md (finding B1-B8, §7)
giro precedente: design/logo/master/B-d1-04/ (non modificato)
stato: base di costruzione — NON è il master definitivo
created: 2026-12-03
---

# Master B, giro 2 — costruzione

> **Base di costruzione, non master.** L'ha generata un agente IA con `_build.py`, da nodi definiti nello script.
> Il master lo rifinisce a mano l'autore (brief §E.1). La valutazione comparativa del §4 è un giudizio dell'agente
> sul foglio, **non** un test con persone: la verifica G3 la fa un revisore separato e il test di lettura si fa in F4.

## 0. Sintesi

| | |
|---|---|
| Varianti della S | **V1 «Asse»**, **V2 «45°»**, **V3 «Spina»** |
| Proposta | **V3 «Spina»**: la spina è spessa quanto il diametro del punto, i terminali sono piatti e aperti |
| Grafia proposta | **«Soli»** (S maiuscola, «oli» minuscolo). «SOLİ» rivisto resta come prova: è meno freddo del giro 1 ma si legge ancora «SOLi» |
| Correzioni del giro 1 | becchi eliminati (angolo minimo 90° in V1 e V3), small 16 con punto tondo di 4 px sull'asse intero x = 8, app icon con coordinate dichiarate nel verso dell'SVG |
| «S generica» (B1) | **risolto a 48-96 px, in parte a 16-32 px** (§4) |

File (tutti in questa cartella):

| Variante | File |
|---|---|
| V3 «Spina» (proposta) | `v3-spina-wordmark.svg` (Soli), `v3-spina-wordmark-SOLI.svg` (prova SOLİ), `v3-spina-mark.svg`, `v3-spina-mark-small-16.svg`, `v3-spina-mark-small-24.svg`, `v3-spina-mark-small-32.svg`, `v3-spina-appicon-1024.svg`, `v3-spina-lockup.svg` |
| V1 «Asse» | `v1-asse-wordmark.svg`, `v1-asse-mark.svg`, `v1-asse-mark-small-16.svg` |
| V2 «45°» | `v2-45-wordmark.svg`, `v2-45-mark.svg`, `v2-45-mark-small-16.svg` |
| Strumenti | `_build.py`, `_sheet.py`, `lint.txt`, `sheet.html`, `sheet.png`, `prompt.md` |

## 1. Unità e misure comuni (in u; u = 40 unità = 1/24 del monogramma, come al giro 1)

| Misura | Giro 2 | Giro 1 | Ragione del cambiamento |
|---|---|---|---|
| Maiuscole H | 14 u (560) | 14 u | invariata |
| Overshoot dei tondi | ±0.25 u (10) | ±0.25 u | invariato |
| Asta dritta V | **2.75 u (110)**, V/H 0.196 | 3 u, 0.214 | B2: meno «blocco da banca» (S1). La pre-revisione suggeriva 0.19 |
| Verticali curvi (o, O, pance della S in V1/V2) | 2.9 u (116); o minuscola 2.8 u (112) | 3.15 u | +5% su V, come al giro 1 |
| Orizzontali curvi | 2.5 u (100); o minuscola 2.35 u (94) | 2.7 u | 86% dei verticali curvi |
| Braccio della L | 2.45 u (98) | 2.7 u | 89% di V |
| Altezza x | **10.5 u (420)** | — | nuova (grafia Soli). 0.75 di H; Archivo 700: 0.77 |
| Ascendente della l | **15.5 u (620)** = sommità nominale del punto della i | — | la l supera le maiuscole di 1.5 u: l e I/i non si confondono (M2, M6) |
| Punto, diametro | **3.5 u (140)**, disegnato 3.65 u (146) | 4 u (4.2 disegnato) | 1.27 V invece di 1.33 V: resta l'unico elemento fuori misura, ma pesa meno su «SOLi» e su C8 (palla/sole) |
| Luce lettera → punto | **1.5 u (60)** | 2 u | il punto della i chiude sull'ascendente (15.5 u). La stessa luce vale sopra la S del monogramma |

Il monogramma resta **un estratto del wordmark**: S del wordmark + il punto della i, stesso diametro (146), stessa
luce (60) sopra la lettera. Nel codice, `mark_raw()` usa `S_master()` e `dot()` del wordmark.

## 2. Le tre S

Tutte e tre restano **simmetriche per rotazione di 180°** (la stabilità del giro 1) e hanno un solo contorno. Il tratto
proprio è uno solo per variante, e ognuno ha una ragione legata al brief.

### V1 «Asse» — il terminale si ferma sull'asse del punto

- **Costruzione** (`S_flat`, `e = 0`): il terminale alto è tagliato in verticale **sull'asse della S**, che è l'asse
  del punto, nel punto in cui la curva è orizzontale (l'estremo alto). Il terminale basso, per rotazione, cade sullo
  stesso asse. Scatola 12 × 14.5 u, spina 2.95 u. 8 nodi.
- **Ragione**: *preciso*: tutto il segno sta su un asse (punto, due terminali, centro di rotazione). *Crasi*: la S si
  ferma esattamente sotto il punto, cioè «passa» alla i.
- **16 px**: la più diversa dal distrattore (bocche aperte fino all'asse).
- **Perché non la propongo**: a 16-48 px la S si legge come «ʂ» o come un «¿» rovesciato, e il gancio aperto è un gesto
  forte quanto il punto. È proprio il secondo accento in competizione che il brief esclude (T3). Rischio M4 («5»)
  nel wordmark: la sommità piatta che finisce a metà ricorda la testa di un 5.

### V2 «45°» — terminali tagliati lungo la normale

- **Costruzione** (`S_cut45`): pance su ellissi concentriche; il terminale finisce a 40° sulla pancia e il taglio
  segue la normale alla curva, quindi il contorno lo incontra quasi ad angolo retto (78.5° dopo l'arrotondamento dei
  nodi). Spina 2.65 u. A 16 px il taglio è a 45° esatti (un pixel per riga), unico obliquo nitido sulla griglia.
- **Ragione**: *preciso*: un solo angolo per i due tagli; nessun becco.
- **Perché non la propongo**: da 24 px in su è una grottesca con terminali obliqui, cioè la stessa famiglia della S
  Helvetica (C11). Non risolve B1. Resta nel foglio come controllo: mostra che cambiare solo il taglio non basta.

### V3 «Spina» — la spina pesa quanto il punto (proposta)

- **Costruzione** (`S_flat`, `e = 104`): spina di **3.68 u (147)**, misurata dallo script sulla perpendicolare per il
  centro di rotazione, uguale al **diametro disegnato del punto (3.65 u, 146)**. Le pance sono più leggere del giro 1
  (verticali 2.75 u, orizzontali 2.4 u) perché il peso si raccoglie al centro. Terminali tagliati in verticale dove la
  curva è orizzontale (angolo 90°, niente becco), a x = 8.35 u: il 73% della larghezza, bocca aperta. 8 nodi.
- **Ragione**:
  - *Solido*: il peso del segno sta al centro, sull'asse di rotazione, dove la S «poggia». È il contrario della S
    grottesca, che ha la spina più sottile delle pance.
  - *Il punto*: il punto dà la misura alla lettera. Lo stesso diametro torna due volte, una piena (il punto) e una
    dentro il tratto (la spina): il segno è costruito sul punto, invece di avere un punto aggiunto. Nel foglio, §4, il
    cerchio tratteggiato del punto è posato sul centro della spina.
  - *Un solo accento*: il tratto proprio è una distribuzione di peso, non un elemento separato. Non ha colore né forma
    propria, quindi non compete con il punto; a 16 px si vede appena.
  - *Contro il freddo*: bocche aperte e terminali piatti tengono la S lontana dalla S chiusa «da banca».

| Misura V3 (master) | Valore |
|---|---|
| Scatola | 11.5 × 14.5 u (460 × 580, overshoot compreso) |
| Estremo sinistro esterno della pancia alta (`yb`) | 10.1 u (404) dalla base dell'overshoot |
| Estremo sinistro interno (`ybi`) | 10.9 u (436) |
| Terminale | taglio verticale a x = 334 (8.35 u), lungo 2.4 u |
| Maniglie (unità) | sommità 230, fianco 96, spina 170 / 60, interno 30, fondo interno 150 |

## 3. Wordmark: le due prove

### «Soli» (grafia proposta)

| Lettera | Misura | Ragione |
|---|---|---|
| S | la S della variante, 14 u + overshoot | è la lettera da cui nasce il monogramma |
| o | ovale 11.1 × 11 u (444 × 440), tratti 2.8 / 2.35 u, maniglie 0.58 / 0.565 | quasi tonda: calore senza «lettering gonfio» (S2) |
| l | asta 2.75 × 15.5 u | più alta delle maiuscole: si distingue da I e da i |
| i | asta 2.75 × 10.5 u + punto 3.65 u, sommità del punto = ascendente | **lo stesso punto del monogramma** |
| Luci | S–o 1.3 u (52), o–l 1.65 u (66), l–i 2.1 u (84) | due aste vicine chiedono più luce; il bianco a destra della S aperta ne chiede meno |

Larghezza 33.15 u (1326; 1344 con lo sporto del punto oltre l'asta). Un solo punto nel wordmark.

### «SOLİ» rivisto (prova)

Peso 2.75 u (V/H 0.196), O 13.6 × 14.5 u, L 8 u, spaziatura aperta S–O 2.3 u, O–L 3 u, L–I 2.3 u (giro 1:
1.8 / 2.6 / 1.5), punto 3.5 u con luce 1.5 u. Larghezza 43.45 u (giro 1: 43.3 u). Rispetto al giro 1 è più leggero e più arioso.

### Verifica «SOLi» e M1-M8 (giudizio sul foglio, §3, a S alta 10/12/16/32 px)

| # | «Soli» V3 | «SOLİ» rivisto |
|---|---|---|
| «SOLi» | non applicabile: la i è minuscola per scelta | **resta**: a 10-16 px la İ puntata si legge «i». Ridurre ancora il punto lo trasforma in un accento e indebolisce il monogramma |
| M1 solid | basso: nessuna asta in più dopo la i; resta il contesto «SoliDS» | basso |
| M2 soil | basso: la l è 5 u più alta della i e la i ha il punto | basso |
| M3 sol i | basso: l–i 2.1 u, la parola regge unita a 10 px | basso |
| M4 5oli | **basso-medio**: la sommità piatta della S aperta può ricordare la testa di un 5 a 10 px; in V1 il rischio è più alto | come a sinistra |
| M5 soll | basso: il punto è staccato anche a 10 px | — |
| M6 SOLL/SOIL | non applicabile | mitigato dal punto, come al giro 1 |
| M7 sali/soh | nessuno: niente corsivo | nessuno |
| M8 $ | nessuno: nessuna asta attraversa la S. La spina pesante è dentro il tratto, non una barra | nessuno |

Rischio da tenere: **C13** (Google Project Soli). Con la grafia «Soli» il nome coincide anche nella forma maiuscola +
minuscole. La distanza la fa la S (non geometrica, spina pesante), ma va verificata in F4, nella ricerca di anteriorità.

## 4. Valutazione comparativa (giudizio dell'agente su `sheet.png`, non un test)

| | 16 px | 24-32 px | 48-96 px | Leggibile come S | Un solo accento |
|---|---|---|---|---|---|
| giro 1 | ≈ Helvetica + punto | ≈ Helvetica + punto | grottesca + punto | sì | sì |
| V1 Asse | **molto diversa** | molto diversa | molto diversa | **debole** («ʂ», «¿») | **no**: il gancio compete col punto |
| V2 45° | diversa solo nel taglio | ≈ Helvetica | grottesca obliqua | sì | sì |
| V3 Spina | diversa per le bocche aperte e piatte; la spina pesante si vede poco | diversa (bocche, spina) | **chiaramente propria** | sì | sì |

**Il problema «S generica» (B1) è risolto in parte.** A 48-96 px V3 non è più una grottesca: spina pesante e
terminali piatti aperti la separano dalla S Helvetica e Arial. A 16 px la differenza sta tutta nelle bocche aperte con
terminali piatti, contro i terminali chiusi e ricurvi di Helvetica: si vede nel raster ×8 e al 100%, ma è sottile.
Va misurato con il test mescolato contro la S Helvetica/Arial + punto (la riga distrattore è nel foglio). Se a 16 px il
test fallisce, la leva di riserva è V1, che è la più distinta ma va rivista per la leggibilità.

## 5. Correzioni dei finding del giro 1

| Finding | Correzione | Verifica |
|---|---|---|
| **B3** becchi a 22° in (686,383) e (274,751) | In V1 e V3 il taglio verticale cade dove il tratto è orizzontale, quindi l'angolo è **90° per costruzione**. In V2 il taglio segue la normale (78.5°) | `lint.txt`, colonna «angolo minimo agli spigoli» |
| **B4** small 16: punto ottagonale, mezzo pixel fuori centro, S piccola | S più larga (10 × 10 px, x 3-13, prima 9 px), punto **tondo** di 4 px (4 nodi sugli estremi, maniglie intere, x 6-10), asse comune **x = 8**, su una colonna intera. Luce 1 px | `*-mark-small-16.svg`; foglio §2, raster ×8 |
| **B5** app icon y 248-818 dichiarato, y 206-776 nel file | Non era un errore di posizione: il giro 1 riportava le coordinate con l'asse y in su, l'SVG ha l'asse y in giù. Ora lo script stampa la scatola **nel verso dell'SVG** (`svg_box` in `lint.txt`). La scala passa da 0.70 a 0.66 per allargare il margine alto | §7 |
| **B6** maniglie a lunghezza zero | nessuna maniglia nulla nelle small di V3 (V1 16: tolta quella che faceva una punta) | `_build.py`, tabelle `SMALL_*` |
| **B7** L–I a 20 px | nel SOLİ rivisto L–I passa a 2.3 u; nella grafia Soli il problema non c'è | foglio §3 |
| **B8** manca `lint.txt` | aggiunto | `lint.txt` |

## 6. Small di V3 (ridisegnate, coordinate intere, nodi e maniglie compresi)

| Taglia | S (l × a), posizione | Pance (vert. / orizz.) | Spina | Punto | Luce | Asse |
|---|---|---|---|---|---|---|
| 16 | 10 × 10 px, x 3-13, y 1-11 | 3 / 2 px | 2.7 px | 4 px tondo, y 12-16 | 1 px | x = 8 |
| 24 | 14 × 15 px, x 5-19, y 2-17 | 3 / 3 px | 4.0 px | 4 px tondo, y 19-23 | 2 px | x = 12 |
| 32 | 18 × 20 px, x 7-25, y 2-22 | 4 / 3 px | 5.9 px | 6 px tondo (maniglia 2), y 24-30 | 2 px | x = 16 |

- A 24 e 32 px la regola «spina = punto» tiene (4.0 / 4 e 5.9 / 6 px). A 16 px no: la spina si ferma a 2.7 px contro un
  punto di 4. Con `ksp = 5` la curva si autointersecava, con 4 px piena chiuderebbe i contropunzoni. Il punto resta a 4 px
  perché sotto i 4 px non si disegna tondo con nodi interi.
- A 16 px il punto tocca il bordo alto del quadrato (y 12-16). Era la sola via per avere S di 10 px, luce di 1 px e punto
  tondo su un asse intero. Va guardato in una tab vera: se il punto sembra tagliato, la S scende a 9 px di altezza.

## 7. App icon, avatar e lockup (V3)

`v3-spina-appicon-1024.svg`: fondo pieno con il segno in negativo, un solo tracciato. Segno = monogramma a **0.66 ×**
(giro 1: 0.70). Coordinate **SVG (y verso il basso)**:

- scatola del segno x 360-664, y 241-752; zona sicura 61% da 199.7 a 824.3. Margini: alto 41 px, basso 72, lati 160;
- centro verticale della scatola a y 496.5, cioè 15.5 px sopra il centro geometrico. È voluto: il segno eredita la
  posizione ottica del monogramma (a metà fra centro della scatola e baricentro, come al giro 1). Il punto è leggero e
  la S pesa in basso;
- distanza massima dal centro 271 px, contro il cerchio maskable di 409.6: dentro;
- tratto minimo: braccia 0.66 × 96 = 63 px, contro il minimo di 1/24 del lato (43 px).

Avatar circolare provato a 40 e 80 px, nel foglio, con l'icona piena.

`v3-spina-lockup.svg`: segno a 1.5 ×, luce 6 u. Il corpo della S del segno e la S del wordmark condividono la linea
mediana (7 u), come al giro 1. Il lockup mostra **due punti** (segno e i). Sono lo stesso oggetto a due scale, ma la
pre-revisione lo segnava come T3 al limite: vedi §9.

## 8. Differenze dal giro 1

| Aspetto | Giro 1 | Giro 2 (V3) |
|---|---|---|
| S | grottesca simmetrica, terminali verticali a becco, spina 2.98 u (più sottile dei fianchi) | spina 3.68 u = punto, pance più leggere, terminali piatti a 90°, bocca aperta |
| Peso | V/H 0.214 | V/H 0.196 |
| Grafia | SOLİ | **Soli** (SOLİ rivisto come prova) |
| Punto | 4 u, luce 2 u | 3.5 u, luce 1.5 u; sommità del punto = ascendente della l |
| Small 16 | S 9 px, punto ottagonale 3 px, asse a 7.5 | S 10 px, punto tondo 4 px, asse a 8 |
| App icon | 0.70 ×, scatola dichiarata in y-su | 0.66 ×, scatola dichiarata in coordinate SVG |
| Controlli | nel foglio | anche `lint.txt`, con angolo minimo agli spigoli |

## 9. Rischi residui

1. **Distintività a 16 px (B1)**: risolta solo in parte (§4). Serve il test mescolato contro S Helvetica/Arial + punto.
2. **La spina pesante come stile**: il contrasto rovesciato (centro più pesante delle pance) può leggersi come
   «calligrafico» o di moda (S2). Lo giudica l'autore a 96-200 px.
3. **«Soli» e C13** (Project Soli): stesso nome, stessa grafia maiuscola + minuscole. Da verificare in F4.
4. **M4 «5oli»** a 10 px: basso-medio, dalla sommità piatta.
5. **«SOLi»** nel SOLİ rivisto: resta. È un argomento per la grafia Soli, che decide l'autore (GAP-023).
6. **Due punti nel lockup**: stesso oggetto a due scale; se disturba, provare il lockup con il segno più grande del
   wordmark (2 ×) o il wordmark da solo.
7. **Small 16 col punto sul bordo** (§6).
8. Lettura «s accentata» a 16 px: invariata rispetto al giro 1, ed era accettata in G2.

## 10. Cosa rivede l'autore a mano

1. **Spina di V3**: le maniglie 170 / 60 danno 147 unità al centro. Controllare con il pettine di curvatura la
   continuità con le pance (G1 per costruzione, G2 a occhio) e che il peso non sembri una «pancia» nel mezzo.
2. **Terminali di V3**: taglio verticale a 8.35 u. Decidere se la bocca resta così aperta o si chiude di 0.25-0.5 u
   (meno «5», più chiusa e più vicina alla grottesca).
3. **Sommità di V3** (maniglia 230 dal terminale): è lunga e piatta. Verificare che non sembri un braccio dritto.
4. **Diametro del punto**: 3.5 u. Provare 3.25 e 3.75 u, tenendo spina = punto (lo script ricalcola la spina solo se si
   cercano di nuovo `ksp` e `kspi`).
5. **Luci del wordmark Soli** (1.3 / 1.65 / 2.1 u): rivederle capovolte e sfocate, a 16 e 200 px.
6. **o minuscola**: maniglie 0.58 / 0.565. Valutare se stringerla un poco per avvicinarla al ritmo delle aste.
7. **Small 16/24/32**: rivedere pixel per pixel su un monitor 1×; a 16 px il punto sul bordo alto.
8. **App icon**: dopo la rifinitura della S, ricontrollare i nodi scalati a 0.66 × e il margine alto (41 px).
9. **Grafia (GAP-023)**: la proposta è «Soli»; la decisione è dell'autore.
10. Se F4 boccia V3 a 16 px: riprendere V1 «Asse» chiudendo un poco i terminali oltre l'asse (perde la regola
    dell'asse, guadagna leggibilità).
