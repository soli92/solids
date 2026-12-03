---
title: Candidato A — D5-05 «Crasi», correzioni ottiche
fase: F3 (protocollo F3.4)
stato: base di costruzione, NON master definitivo (brief §E)
created: 2026-12-03
---

# Correzioni ottiche — candidato A

Valori della base di costruzione generata da `_build.py`. Le fonti non danno valori normativi
(`wiki/concepts/logo-costruzione-geometrica-vettoriale.md` §2): ogni valore è un punto di partenza dichiarato,
da confermare a occhio dall'autore. 1 u = 1/24 del lato del monogramma = 10 unità di disegno.

## 1. Overshoot dei tondi

| Forma | Valore | % dell'altezza | Motivo |
|---|---|---|---|
| S, sopra e sotto | 0,3 u | 1,7 % di H (18 u) | dentro la fascia 1-3 %; uguale a DM Sans 900 (12/700). La S ha i terminali piatti a sinistra in basso e a destra in alto, che danno già un appoggio piatto: non serve di più |
| o, sopra e sotto | 0,3 u | 2,3 % dell'altezza x (13 u) | stesso valore assoluto della S, così le due curve basse si allineano nel wordmark; in percentuale è più alto perché la o è più piccola e del tutto tonda |
| punto della i | cima a 18,6 u, come la cima della l | — | il tondo del punto arriva alla quota della l piatta: a occhio è appena sotto, come deve essere per un tondo accanto a un'asta piatta |
| varianti small | 0 | — | a 16-32 px l'overshoot è sotto mezzo pixel e sporcherebbe la riga di bordo: le small stanno sulle righe intere |

## 2. Orizzontali e verticali

| Parte | Valore | Motivo |
|---|---|---|
| Fianchi (verticali) di S e o | 4 u | riferimento |
| Archi (orizzontali) di S e o | 3,4 u = **85 %** | la fonte indica ~90 % per i caratteri geometrici; scendo a 85 % perché la S ha anche la spina piena da 4 u di nero al centro della sua altezza: con archi al 90 % la S appariva più pesante in orizzontale che in verticale |
| Spina | 5 u in perpendicolare, di cui 4 u di nero | il taglio toglie 1 u: il nero della spina torna uguale ai fianchi |
| Small | Th = Tv (3/3, 4/4, 5/5 px) | a queste taglie l'85 % non è un pixel intero; gli archi pari ai fianchi evitano che si assottiglino nel raster |

## 3. Giunzioni assottigliate

Le masse si accumulano dove la spina entra nei fianchi (in alto a sinistra e in basso a destra).

- La spina non si attacca ai fianchi con la sua larghezza piena: i flessi N4 e N11 stanno al centro, e le
  curve verso gli estremi interni N5 e N12 stringono la giunzione. Il nero nelle giunzioni resta fra 4 e 5 u.
- Le **pareti ai lati del taglio** si assottigliano in modo simmetrico verso le estremità del taglio
  (da 2 u al centro a 1,25 u). Fanno da trappola d'inchiostro al contrario: il taglio entra dove la massa è
  maggiore e la alleggerisce.
- La **piega** è a spigolo vivo, senza raccordo: è l'unico spigolo del segno, ed è l'accento.
- Small: nessun assottigliamento oltre al taglio; a 16 px qualunque riduzione chiuderebbe le controforme.

Da rivedere a mano: le estremità del taglio (1,25 u) sono il punto in cui un tipografo stringerebbe ancora
di un 5-10 % le giunzioni; qui non l'ho fatto per non scendere sotto la larghezza del taglio.

## 4. Centratura ottica del monogramma

- Monogramma: S centrata in modo **matematico** nel quadrato 24 u (margini 5 / 5 in orizzontale e 2,7 / 2,7
  in verticale, overshoot compresi). Lo spostamento ottico `OPT_DX` in `_build.py` è **0**.
- Motivo: la S è simmetrica rispetto al centro (rotazione di 180°), quindi il suo baricentro coincide con il
  centro geometrico. Il taglio toglie nero a destra, ma l'area tolta (circa 11 u² su circa 150 u²) sposta il
  baricentro di meno di 0,1 u: sotto la risoluzione delle varianti small. Ho provato −0,1 u: nel foglio non si
  vede differenza.
- App icon: stessa regola, S 420 × 558 px al centro del 1024 (margini 302 / 302 / 233 / 233 px). Sta dentro
  il quadrato sicuro del 61 % (bordo a 200 px) e dentro il cerchio di raggio 40 %: il punto più lontano dal
  centro è a 281 px contro 410 px (`lint.txt`).
- Wordmark: la S e la o stanno sulla stessa linea di base con lo stesso overshoot; la l e il punto della i
  arrivano a 18,6 u.
- Lockup: centri verticali di monogramma e S del wordmark allineati a metà di H. Da verificare a occhio in
  F4: con le maiuscole il centro ottico è spesso appena sopra quello geometrico.
- Small: S centrata sui pixel interi (16: x 2-14 su 16; 24: x 3-21, y 1-23; 32: x 4-28, y 2-30).
