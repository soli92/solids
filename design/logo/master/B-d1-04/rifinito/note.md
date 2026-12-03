---
title: Master B V3 «Spina» — rifinitura (F3)
fase: F3, rifinitura dei master
protocollo: .claude/skills/logo-creation-protocol.md §F3
brief: design/logo/brief.md v1.3 (§E.1: rifinitura delegata ad agenti)
istruzioni: design/logo/master/RIFINITURA.md §2 «B V3», §4, §5
base: design/logo/master/B-d1-04/giro2/ (v3-spina-*), non modificata
created: 2026-12-03
---

# Master B V3 «Spina», rifinito

Rifinitura fatta da un agente, su istruzioni scritte (brief v1.3, §E.1). Non c'è stato un passaggio a mano nodo per
nodo. Il giudizio G3 lo dà un revisore separato: qui ci sono le scelte, i motivi e le misure, non una valutazione.

Si rigenera tutto con `_build.py`: SVG, `lint.txt` e `sheet.html`. Poi si fa lo screenshot di `sheet.png`
(1600 × 4700) con il comando scritto in testa allo script. Misure in u = 40 unità = 1/24 del monogramma.

## 1. La S: più solida, pance più spesse (priorità)

| | giro 2 | rifinito |
|---|---|---|
| Pance: verticale al fianco / orizzontale in sommità | 110 / 96 (2.75 / 2.4 u) | **122 / 108 (3.05 / 2.7 u)** |
| Spina (sulla perpendicolare per il centro) | 147 | **135.5** (= punto disegnato 136) |
| Spina / pancia orizzontale | 1.53 | **1.25** |
| Scatola | 460 × 580 | 468 × 580 |
| «Colore»: spessore medio 2·area/perimetro, S / o | 101.4 / 104.5 (la S più chiara) | **107.5 / 104.5** |

- **Perché.** Nel giro 2 la S era più chiara di «oli» e il contrasto centro pesante / pance sottili la faceva
  sembrare calligrafica, cioè il contrario di *Solido*. Ho ispessito le pance di 12 unità e scelto il punto più
  piccolo (§4). Così la spina resta più pesante delle pance (+25%: il tratto proprio resta) senza fare contrasto da
  pennino. Nel wordmark la S ora ha lo stesso colore di «oli» (foglio §4, 10-80 px). La misura 2A/P la dà un filo più
  scura della o (+3%), che è la compensazione normale per una lettera con diagonale.
- **Distinguibilità da Helvetica/Arial Bold + punto** (foglio §2, a 16 / 32 / 48 px, anche mescolati). Restano le tre
  differenze: bocche aperte, terminali tagliati in verticale (Helvetica: chiusi e orizzontali), spina più pesante delle
  pance (in Helvetica è più leggera). A 16 px la S rifinita è più aperta e più leggera della S Helvetica, che a quella
  taglia è un blocco chiuso. A 48 px i terminali verticali e la sommità che scende la separano. Distinguere non vuol
  dire riconoscere: il test mescolato con persone resta a F4.

## 2. Continuità fra spina e pance (niente «pancia» al centro)

- Il bordo della spina era **una cubica con il flesso al suo interno**. Ora è la stessa curva **spezzata nel flesso**:
  il nodo Io sta nel flesso, le maniglie sono sulla tangente con un vettore intero (11,−4). Nel flesso esatto la
  curvatura vale 0, quindi una maniglia arrotondata cadeva dal lato sbagliato. La direzione è ruotata di 3° e la
  maniglia verticale in Lo è allungata di 12 unità: le due cubiche restano convesse (lint: 0 flessi).
- **Profilo di spessore sulla normale** (`lint.txt`): pancia 102-110 → raccordo → spina 135-142, poi costante. Nessun
  minimo prima del centro e nessun massimo isolato al centro: il peso cresce una volta sola e resta.
- **Pettine di curvatura** (foglio §5, verde). Maniglie messe a punto perché la curvatura sia continua nei nodi lisci:
  T 3.57/3.53, R −75.6/−75.0, fondo interno −4.41/−4.44 (×10⁻³). Resta un salto in Lo, il fianco sinistro (5.8 / 12):
  la tangente nel flesso lascia poco spazio sotto Lo. A 200 px non si vede uno spigolo, ma è il punto da guardare.

## 3. Terminali e sommità

- **Sommità non piatta.** La sommità ora **scende di 34 unità (0.85 u) verso il taglio**, invece di finire nel suo
  punto più alto come un braccio. L'estremo alto è un nodo a parte (T, x 5.5 u). Le tangenti ai terminali sono (−2, 1),
  cioè 26.6°.
- **Bocca: chiusa di circa 0.3 u.** Il taglio passa da x 8.35 u (72.6% della larghezza) a 8.8 u (75.2%). Prove nel
  foglio §3: bocca del giro 2, 0.3 u e 0.5 u. Con 0.5 u la S si avvicina alla S chiusa grottesca (meno
  distinguibile). Con la bocca del giro 2 la sommità aperta richiamava la testa di un «5». Con 0.3 u e la sommità
  che scende, accanto al «5» si legge una curva continua e non una bandiera orizzontale con un'asta.
- Il taglio resta verticale (nessun becco). Angoli: 116.6° fuori, **63.4° dentro**. È il più stretto del segno: sopra il
  limite di 60°, ma vicino.

## 4. Punto: 3.25 u (prove a 3.25 / 3.5 / 3.75 nel foglio §3)

Diametro disegnato 136 (3.4 u); la spina si ricalcola dal punto (`solve_ksp`) e misura 135.5. Scelgo **3.25 u**:
- con 3.5 e 3.75 la spina torna a essere 1.35-1.45 volte le pance, cioè di nuovo il contrasto calligrafico (§1);
- sulla i il punto è 1.24 volte l'asta (giro 2: 1.33): resta l'unico elemento fuori misura ma pesa meno (meno «palla»,
  C8);
- l'ascendente della l scende a 15.25 u: è ancora 1.25 u sopra le maiuscole, quindi l, I e i restano distinte.

## 5. Small 16 / 24 / 32 (pixel per pixel, coordinate intere)

| | S (l × a, posizione) | spina | punto | luce | note |
|---|---|---|---|---|---|
| 16 | 10 × 10, x 3-13, y 0-10 (dal basso) | 2.8 px | 4 px tondo, x 6-10 | 1 px | **il punto non tocca il bordo alto** (1 px d'aria); la S poggia sul bordo basso |
| 24 | 14 × 15, x 5-19, y 2-17 | 4.0 px | 4 px | 2 px | spina = punto |
| 32 | 18 × 20, x 7-25, y 3-23 | 4.7 px | 4 px | 2 px | punto 4 (giro 2: 6), più vicino alla proporzione del master (4.5 px) |

- Le small hanno una costruzione ridotta (`S_small`). I terminali sono piatti, perché la discesa della sommità (0.85 u)
  è meno di un pixel. La spina è **una sola curva convessa** dal fianco a un angolo K, dove la controforma finisce contro
  l'interno della pancia (116.6°). Con controforme di 1-2 px un estremo arrotondato a coordinate intere non ci sta senza
  flessi dentro una cubica.
- I valori li ho cercati confrontando il raster (8 × 8 campioni per pixel) con la master ridotta. Ho tenuto solo le
  soluzioni a lint pulito, poi le ho verificate a ×8 nel foglio §2.
- A 16 px la regola spina = punto non si tiene (2.8 contro 4): con una spina più spessa le controforme si chiudono.
  Per staccare il punto dal bordo alto la S poggia sul bordo basso. Va visto in una tab vera.

## 6. Wordmark «Soli»: luci e o

- **Luci** S–o / o–l / l–i: **44 / 62 / 80** (giro 2: 52 / 66 / 84; prima prova 46 / 64 / 92). Le ho viste capovolte e
  sfocate a 200 px e a 16 px (foglio §4). Con l–i a 84-92 la coppia di aste dritte faceva un buco, e la S, ora più
  scura, regge una luce più stretta verso la o. La misura del bianco medio nella fascia x (`lint.txt`) dà 141 / 99 / 80.
  La S–o resta la più ampia per la bocca aperta della S: è un bianco interno alla S, non fra le lettere.
- **o più stretta**: 428 × 440 (giro 2: 444 × 440). Il ritmo è più vicino a quello delle aste e la o non sembra gonfia
  accanto alla S più pesante.

## 7. App icon

È ricostruita **dai parametri scalati** (0.66×), non dai nodi scalati. La spina si rispezza nel flesso alla nuova
scala, con una correzione automatica di poche unità se l'arrotondamento creasse un flesso. Il segno scende di 14 px:
centro della scatola a y 509 (giro 2: 496.5). Margini nella zona sicura 61%: alto 57, basso 63, lati 158. Distanza
massima dal centro 255, sotto il cerchio di 409.6. Il tratto minimo è sopra 1/24 del lato.

## 8. Lockup: due punti a due scale

- **Scelta: segno a 2×** (`lockup.svg`), centrato in verticale sul corpo del wordmark (base → sommità della l), luce
  5 u. A 1.5× i due punti hanno quasi la stessa misura e sembrano un errore di ripetizione. A 2× il segno è chiaramente
  un simbolo e il punto della i un dettaglio della scritta.
- **Lockup verticale** (`lockup-verticale.svg`): segno a 1.6× sopra il wordmark, luce 4 u.
- **Alternativa**: il wordmark da solo, che ha un solo punto (foglio §3). Da preferire dove il segno compare già nella
  stessa vista (favicon accanto alla testata).

## 9. Font

Nessun tracciato viene da un font. `_build.py` non apre file di font: fontTools serve solo a leggere i segmenti di
skia-pathops. Gli SVG non contengono testo né riferimenti a font (verifica in `lint.txt`). Archivo è stato solo un
riferimento visivo di proporzione. I distrattori Helvetica/Arial sono testo di sistema solo in `sheet.html`.

## 10. Lint

Tutti gli 8 SVG sono **OK** (`lint.txt`). Ogni file ha un solo `<path fill="currentColor">`, senza
stroke/mask/clipPath/transform/g/width/height. I tracciati sono chiusi e i versi coerenti. Le coordinate sono intere.
Non ci sono estremi senza nodo, flessi dentro una cubica o maniglie nulle. L'angolo minimo è 63.4° (master, wordmark,
lockup, app icon) e 90° nelle small.

## 11. Difetti residui

1. Salto di curvatura in Lo, il fianco sinistro alto (rapporto 1:2, §2).
2. Angolo interno del terminale 63.4°: rispetta la regola ma è vicino al limite.
3. Small 16: spina 2.8 px contro punto 4 e S appoggiata al bordo basso (§5). Small 32: spina 4.7 contro punto 4.
4. Distinguibilità a 16 px: è migliorata dalla bocca aperta, ma va misurata con persone (F4).
5. C13 (Project Soli) e anteriorità restano a F4.
