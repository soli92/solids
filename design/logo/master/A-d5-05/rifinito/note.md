---
title: A2-piega — rifinitura F3 (note)
fase: F3 → G3 formale
candidato: A (D5-05 «Crasi»), variante A2-piega
base: ../giro2/A2-piega/ (giro2/_build.py)
istruzioni: ../../RIFINITURA.md §2 A2-piega, §4, §5
created: 2026-12-03
---

# A2-piega rifinito: cosa è cambiato e perché

> **Rifinitura fatta da un agente** (brief v1.3 §E.1: l'autore ha delegato la rifinitura dei master), non a mano
> nodo per nodo. Il contributo umano sta nelle istruzioni (RIFINITURA.md) e nell'approvazione a G4. Qui non
> c'è un'autovalutazione da gate: il giudizio G3 lo dà un revisore separato.

Tutto si rigenera con `<venv>/bin/python -I -B rifinito/_build.py`. Lo stesso script con `--cerca` rifà la
ricerca delle maniglie: oggi restituisce gli stessi valori scritti nel file (`GEO`, `HANDLES`). Esito del lint
in `lint.txt`, confronto in `sheet.png`. Misure in *u* = 1/24 del lato del monogramma (master: 1 u = 10).

## File

| File | Contenuto |
|---|---|
| `mark.svg` | monogramma 24 u (viewBox 240) |
| `mark-small-16.svg` / `-24` / `-32` | small ridisegnate sulla griglia dei pixel |
| `wordmark.svg` | «Soli», per altezze > 24 px |
| `wordmark-small.svg` | «Soli», per altezze ≤ 24 px (nuovo) |
| `appicon-1024.svg` | quadrato a vivo, S in negativo |
| `appicon-48.svg` | app icon piccola, da usare a 48 px e sotto (nuova) |
| `lockup.svg`, `lockup-verticale.svg` | tessera + wordmark |

## 1. Flessi della spina (N3b→N4, N4→N5, N10→N11, N11→N12)

**Cambiato.** Ora il flesso cade esattamente sui nodi N4 e N11. Da entrambi i lati del nodo la curvatura è
zero, e nessuna delle 12 cubiche cambia segno di curvatura al suo interno (lint: 0; giro 2: 4).

**Perché non a 3:4.** Il flesso cade sul nodo solo se la maniglia «lontana» (quella dell'estremo) sta sulla
tangente del flesso. Con estremi a maniglia verticale, quella maniglia deve essere il punto in cui la tangente
incrocia la verticale dell'estremo, e quel punto deve stare *davanti* all'estremo. Per il bordo alto della
spina, la retta a 3:4 per N4 incrocia x = 14 u a 6,25 u, cioè **sotto** N3b (6,5 u). Nessuna maniglia verticale
che sale da N3b la raggiunge. Quindi «allineare la maniglia alla tangente 3:4» non si può fare con questi
estremi. Togliere N4 e N11 lascia il flesso dentro una cubica unica, e il lint lo vieta.
Vincolo generale: pendenza < (yN5 − yN3b)/10 u ≈ 0,65-0,72. Perché le maniglie non siano degeneri serve circa
≤ 0,45.

**Scelta: pendenza 2:5 (21,8°) sul flesso.** I bordi della spina sono paralleli, con spessore perpendicolare
3,99 u (= fianchi, 4 u). Il vettore intero (5, 2) mette N4, N11 e le loro maniglie su punti interi esatti, senza
arrotondare. La spina *si vede* ancora diagonale, perché la pendenza bassa vale solo nel punto di flesso. È lo
stesso schema delle S grottesche nere (DM Sans 900 ha circa 0,38 sul flesso). Contropartita: la spina è un poco
più distesa del giro 2. Lo si vede nel foglio §2 accanto alla S generica.

Nodi spostati: N4 (9,5 ; 10,1), N11 (6,5 ; 7,0), N5 da 13,0 a **13,5** u, N12 da 4,8 a **4,6** u. Servono
per avere maniglie reali in N5 e N12 (1,2 u e 1,0 u). Ho confrontato cinque candidati sul pettine (pendenze 2:5,
1:3, 3:8; N5 da 13,3 a 13,7). Ho scelto quello con le controforme meno a cuneo.

## 2. Spalla sopra il taglio (N3b→N4)

**Cambiato.** Il massimo di curvatura non sta più sul nodo N3b (era la causa del «labbro»): ora sta a t = 0,28
dentro la cubica. In N3b |κ| vale 0,21 /u, il massimo 0,56 /u. La curvatura in N3b continua quella dell'arco
sotto il taglio (in N3a): la differenza è 0,005 /u. Il contorno destro si legge come un solo arco interrotto dal
taglio. Maniglia di N3b: 1,8 u, verticale.

## 3. Salti di curvatura (N12 e gli altri)

**Cambiato.** Le maniglie delle controforme vengono da una ricerca a passi interi (`cerca()`). La ricerca
minimizza tre cose: i salti di curvatura alle giunzioni lisce, la variazione di curvatura lungo le cubiche e la
curvatura massima dei fondi delle controforme (fondi tondi, non a cuneo). Gli archi esterni sono rimasti alle
tensioni 0,58 del giro 2, che non erano stati segnalati.

Salti in 1/u: **N12 0,006** (giro 2: 0,27), N10 0,003, N5 0,046, N13 0,084, N6 0,091 (il massimo), N2 e N9
0,009. Il residuo in N6 e N13 dipende dall'arrotondamento delle maniglie corte all'intero; a 200 px non si vede.

## 4. Piega ed estremo cieco del taglio

**Scelta: piega a mitra con spigolo vivo, estremo cieco perpendicolare al tratto.**
- *Perché perpendicolare e non verticale:* il concetto è un taglio **a spessore costante** con una sola piega,
  cioè una striscia piegata una volta. Un estremo perpendicolare mantiene k = 1,5 u fino alla fine e chiude la
  striscia come un nastro tagliato dritto. Un estremo verticale trasformerebbe la fine in un parallelogramma, con
  un lato più lungo dell'altro: un dettaglio in più senza ragione. Nelle small il taglio resta comunque fatto
  di soli lati orizzontali e verticali (§5).
- *Spigoli esatti:* il tratto è a 3:4, vettore (−4, 3), e k = 15 = 3·5. Quindi la normale vale (9, 12) e tutti
  i vertici sono interi **senza arrotondamenti**. Nel giro 2 gli spigoli a mitra erano arrotondati all'intero, e
  angoli e larghezza non erano più esatti. Vertici: piega interna (12,2 ; 5,0), piega esterna (12,7 ; 6,5),
  estremo cieco (11,0 ; 5,9)-(11,9 ; 7,1). Tratto: 1,5 u sul bordo interno, 1,0 u su quello esterno.
- Il tratto resta a 3:4 anche se il flesso della spina ora è a 2:5. Nel punto della piega il bordo della spalla
  sale più ripido del flesso, e il 3:4 tiene pareti uguali ai due lati: **sopra 1,30 u, sotto 1,35 u** (giro 2:
  1,50 / 1,27). La piega è a 1,3 u dal bordo destro: più a destra la parete sopra scende sotto 1,2 u, più a
  sinistra quella sotto scende sotto 1,2 u.

## 5. Small 16 / 24 / 32

- **16 px, disegnata a pixel, 0 % di pixel grigi.** Correzioni sul giro 2:
  - le righe in alto e in basso sono larghe 8 px, non 6. Le due «punte» strette al centro, in alto e in basso,
    facevano da asta del «$»;
  - il taglio è largo 3 px (prima 2), alto 2 px, con una parete di 2 px verso la controforma. Sopra lo chiude la
    fine della spina, sotto l'arco basso: si legge come una fessura, non come un intaglio;
  - la spina scende a gradini fino al fianco destro.

  A 16 px la piega non ci sta (servirebbe un collo di 1 px): resta solo la tacca orizzontale, come nel giro 2.
- **24 e 32 px:** la S rifinita in scala, con nodi e maniglie al pixel. Dopo l'arrotondamento la spina è
  ricontrollata (`fix_spine_small`): maniglie di N4 e N11 collineari, nessun flesso dentro le cubiche (lint
  OK). Il taglio è fatto di soli rettangoli su righe e colonne intere: una tacca alta 2 px più un gradino da
  1 px in alto a sinistra (la piega). Pixel grigi: 28 % a 24 px, 23 % a 32 px (giro 2: 30 / 24 %). Sono solo
  i bordi curvi: nel taglio non ci sono fili grigi.
- «$»: nel foglio §2 e §3 nessuna delle tre small ha un'asta verticale che sporge sopra o sotto. Da
  confermare col test di lettura (F4): non è una mia valutazione da gate.

## 6. Lockup

**Scelta: tessera + wordmark** (`lockup.svg`, `lockup-verticale.svg`). La tessera è il monogramma in negativo
dentro un quadrato di 24 u, cioè la stessa forma dell'app icon.

Perché:
- il brief (DA-008) vuole «monogramma + wordmark», quindi il wordmark da solo non basta come lockup;
- la S doppia di «S Soli» dava fastidio perché erano **due S uguali, nere, una accanto all'altra**: si legge
  «SSoli». Nella tessera la prima S è in negativo e chiusa in un quadrato. Si legge come un simbolo («icona +
  nome»), non come una lettera ripetuta. La S resta la stessa (il simbolo del lockup **è** il monogramma);
- è anche la forma che l'utente vede nell'app icon e nel favicon, quindi un segno in meno da imparare.

Misure: tessera 24 u, centrata sull'altezza delle maiuscole del wordmark (da −3 a 21 u); spazio orizzontale
6,4 u (circa metà della o); verticale: spazio 5,6 u, tessera centrata sul wordmark.

Alternativa quando la tessera è troppo (testo corrente, firme): **il wordmark da solo**. Non ho prodotto un
terzo file: sarebbe `wordmark.svg`.

## 7. Wordmark piccolo e app icon piccola

- **`wordmark-small.svg`** (altezze ≤ 24 px): taglio da 2 u invece di 1,5, sempre con il bordo alto a metà
  dell'altezza x (estremo della o). Vale **2,12 px a 20 px** (richiesto ≥ 1,5) e 1,69 px a 16 px. La tacca
  nella o è profonda 2 u, con una parete di 2 u verso la controforma: resta una tacca cieca e non diventa la
  barra di una «e». Le luci sono +0,4 u (1,8 · 2,9 · 3,7 u). Pareti del taglio nella S: 1,13 / 1,14 u. Usa
  1 u = 30 unità, così anche k/3 (spostamento della mitra) è intero.
  Per confronto, il master a 20 px ha un taglio di 1,59 px.
- **`appicon-48.svg`** (a 48 px e sotto): `mark-small-32` in negativo **al pixel**, spostata di 8 px. S nella
  zona sicura 61 % (22 × 28 px ≤ 29,3), dentro il cerchio 40 % (17,8 ≤ 19,2 px), taglio 2 px netto.
  `appicon-1024` resta per le taglie grandi: a 48 px darebbe un taglio di 2,1 px ma sfocato.

## 8. Wordmark «Soli»: luci e tracciati

- **Nessun tracciato di font.** S, o, l, i sono costruite sull'unità u in `_build.py`:
  - la o con quattro archi a tensione 0,58 (esterno) e 0,56 (interno), fianchi 4 u e archi 3,4 u;
  - la l e il fusto della i sono rettangoli da 4 u;
  - il punto della i è un cerchio da 4,4 u.

  DM Sans 900 compare solo nel foglio, come riferimento per «$» e per la S generica. Non serviva ridisegnare
  niente: nemmeno nel giro 2 c'erano tracciati derivati dal font.
- **Luci rifinite** (foglio §5, capovolto e sfocato): S|o 1,4 (uguale) · o|l **2,5** (era 2,2) · l|i **3,3**
  (era 2,6). Nel giro 2, sfocato, «li» faceva una macchia più scura di «ol», e lo si vedeva anche capovolto. Le
  aree bianche medie nella fascia dell'altezza x sono passate da 34 / 26 a 37 / 33 unità per o|l e l|i. Ora
  sono quasi uguali. S|o resta a 1,4: la S ha già molto bianco nell'occhio aperto, e il taglio attraversa lo
  spazio e lo lega alla o.

## Difetti residui e cose da guardare a G3

1. **La spina è più distesa del giro 2** (2:5 sul flesso invece di 3:4). È la conseguenza geometrica del punto 1.
   Va verificato se avvicina la S a una grottesca generica (rischio B1/Rand: distintività). Il foglio §2 la
   mette accanto alla S di DM Sans 900.
2. Salti di curvatura residui in N6 (0,091 /u) e N13 (0,084 /u), dovuti all'arrotondamento all'intero di
   maniglie corte.
3. A 16 px la piega non c'è, solo la tacca; a 24-32 px è un gradino da 1 px.
4. Lettura «$» e «S barrata»: geometria corretta, lettura da verificare con persone (F4).
5. Lockup a tessera: è una decisione nuova, da far confermare all'autore (G4).
6. Grafia «Soli» e rischio C13 (Google Project Soli): invariati, si verificano in F4.
