---
title: F2 — D4 Modulo, note sugli schizzi
fase: F2 (esplorazione, non master — brief §E)
direzione: D4 — Modulo (`../../direzioni.md` §3)
autore: agente IA (schizzi SVG), da rivedere a mano
created: 2026-12-03
---

# D4 — Modulo: note

**Costruzione comune.** Ogni lettera è una linea d'asse ortogonale con **uno spessore** `t` e **un raggio
d'asse** `r` per tutti gli angoli. Il generatore (`_gen.py`) converte lo spessore in contorni pieni (offset
analitico: segmenti paralleli e archi concentrici, raggio esterno `r + t/2`, interno `r − t/2`, 0 se
negativo). Gli SVG contengono **solo forme piene**, nessuno stroke. I pezzi di una lettera (asta e punto,
asta e barre della I) si sovrappongono come contorni con lo stesso verso: con `fill-rule="nonzero"` la
sovrapposizione è un'unione. Per il master (F3) vanno uniti in un solo tracciato a mano.

Altezza x di riferimento `H = 100` in tutti i concetti. Gli angoli della «s» si chiamano c1 (alto-sinistra),
c2 (medio-sinistra), c3 (medio-destra), c4 (basso-destra). Proporzioni misurate sui caratteri del
campionario a wght 800 (asta/altezza x: DM Sans 0,27, Archivo 0,31, Inter 0,31; ascendente/altezza x ≈ 1,37):
il modulo resta nella fascia «heavy» 0,20-0,26, non monoline.

Ogni concetto: `d4-NN-wordmark.svg` + `d4-NN-mark.svg` (viewBox quadrato, margine 6/100). Foglio di
confronto: `sheet.html` → `sheet.png` (wordmark 120/24 px, monogramma 240/48/32/16 px, bianco e nero).

## Concetti

| # | Cosa è | Modulo | Perché risponde al brief | Rischi (cliché · letture errate · 16 px) |
|---|---|---|---|---|
| **01** Raggio pieno, un gomito vivo | «soli» geometrico tondo (o circolare, s a semicerchi); l'unico angolo vivo è il gomito c2 della s | u = 4 · t = 6u = 24 (0,24 H) · r = 20 (pieno) · o con overshoot 2 · riferimento DM Sans | solido per peso, preciso per raggio unico; l'accento è il punto in cui la s «gira» | C13/S2 (tondo geometrico è il più vicino a Project Soli e al lettering di moda) · M4 «5» alta (il gomito vivo + barra superiore piatta) · a 16 px la s è una macchia «5» |
| **02** Compatto pesante, appoggio vivo | «soli» stretto e nero; ogni angolo ha esterno tondo e interno vivo, tranne c4 della s, vivo anche fuori: la s «poggia» su uno spigolo | u = 13 · t = 2u = 26 (0,26 H) · r d'asse = u (interno 0, esterno 2u) · larghezze s 62 / o 66 · riferimento Archivo | il più «solido»: blocco, base piatta; l'accento è l'appoggio (mappa: «base piatta, costruito per durare») | S1 lieve (grottesco condensato da poster/sport) · M1 «solid» con spaziatura chiusa · a 16 px tiene come massa, la s resta s grazie a c1 tondo |
| **03** Ortogonale, un raggio d'inizio | tutto ad angolo vivo (o quadrata), l'unica curva è c1 della s: l'attacco della firma | u = 11 · t = 2u = 22 (0,22 H) · r = 0 ovunque; accento r = 19,5 (pieno) · terminali accorciati di 6 · riferimento IBM Plex | inverso di 01: «tutto in ordine tranne una cosa»; la curva è la mano dentro la griglia | C5/C4 (squadrato = pixel, terminale, «tech») · M4 «s0li» (o quadrata = zero) e «5» · a 16 px la o diventa □ |
| **04** Soli: la S consegna la parola | «Soli» con S maiuscola alta 1,36 H; raggio medio uniforme; l'unico angolo vivo è c3 della S, dove la S passa a «oli» | u = 8 · t = 3u = 24 · r d'asse = 2u = 16 (interno 4, esterno 28) · S larga 92 · riferimento Inter | lega l'accento alla crasi (S + oli) senza separare le lettere (D3 resta distinta: nessuna rottura); grafia «Soli» testata | C13 (grafia «Soli» identica a Project Soli: il peso e lo spigolo devono bastare a separarli) · lettura «Soli» = nome comune · a 16 px la S tiene meglio delle s minuscole (più alta) |
| **05** SOLI: la squadra | «SOLI» maiuscolo: S e O a raggio pieno, la I con barre (M6), l'unico angolo vivo è quello della L | u = 11 · t = 2u = 22 · r pieno 19,5 / O 40,5 · L larga 70, I barre 66 · riferimento IBM Plex (I con grazie) | la L è letteralmente l'angolo: precisione come squadra; monogramma = modulo 2×2 SO/LI | S1 (maiuscolo geometrico = corporate) · M6 «SOIL» mitigata dalle barre della I · **monogramma fallisce 16 px** (quattro lettere in 16 px) e si avvicina a C7 (blocco quadrato) |
| **06** Tutto tondo, un taglio finale | «soli» con terminali a calotta tonda ovunque (s, l, i, punto tondo); l'unico terminale tagliato netto è la fine della s | u = 11 · t = 2u = 22 · r d'asse = u (interno 0, esterno 2u) · calotte r = u · riferimento Manrope | accento come «punto fermo» della firma; variante «viceversa» del brief (tutto tondo, un vivo) | **C13 più vicino** (terminali tondi = linea gestuale) e S2 (lettering tondo) · il taglio si perde sotto 32 px · a 16 px la s tiene |
| **07** Una misura sola, un terminale tondo | «soli» dove tratto = contropunzone = spazio = u; terminali tagliati; l'unico terminale tondo è l'attacco della s | u = 20 · t = u · H = 5u · ascendente 7u · r d'asse u/2 (interno 0, esterno u) · riferimento Archivo | il più «preciso»: una sola misura per tutto (griglia stretta); l'accento è l'inizio della firma | M1 «solid»/M3 per ritmo a barre regolare · aspetto da carattere display condensato (poco proprio) · a 16 px tiene bene, l'accento sparisce |

## Correzioni fatte (giri di revisione sul foglio)

1. **Giro 1** (prima resa): in 01 l'accento era c1 vivo → la s si leggeva «5» a ogni taglia (M4). Accento
   spostato su c2. Spaziature allargate in 01-03 (l e i troppo vicine, rischio M3/M5).
2. **Giro 1**: il primo 06 («Tessere», s e o spezzate in pezzi con giunti di 5) è scartato, vedi sotto.
   Sostituito da «Tutto tondo, un taglio finale».
3. **Giro 1**: il primo 07 aveva come accento c1 a raggio 1u contro u/2: invisibile già a 120 px. Sostituito
   dal terminale tondo.
4. **Giro 2** (prova a 16/24 px a 1×): monogrammi troppo piccoli nel quadrato (margine 14 → la s era alta
   ~12 px a 16 px). Margine ridotto a 6. In 01 e 03 terminali della s accorciati (6-8) per allontanare la «5».

## Scarti

| Scarto | Motivazione (bisogno) |
|---|---|
| 01 con c1 vivo («spalla viva») | bisogno: leggibilità (M4). Spigolo in alto-sinistra + barra piatta = cifra «5» a ogni taglia |
| «Tessere» (pezzi separati da giunti) | bisogno: identità di direzione. I giunti leggono come stencil (è D5, non D4); la «l» spezzata all'altezza x si leggeva «soii» (M5); a 16 px i giunti spariscono, quindi l'idea non arriva dove conta |
| 07 con c1 a raggio 1u | bisogno: un accento percepibile. Differenza di raggio troppo piccola per essere vista |
| Accento sulla «o» (un angolo vivo della o tonda) | bisogno: distintività. È C10 (accento sulla «o», Mobil) e isola la o come lettera-in-forma (C7) — non disegnato |
| s con dorso diagonale (tipo «z» specchiata) | bisogno: leggibilità. In costruzione ortogonale non si legge «s» (M7); non disegnato oltre la prova a matita |
| Monogramma «li» o «sl» | bisogno: confini fra direzioni. «li» è D2; il brief per D4 chiede la s col modulo |

## Rischio trasversale della direzione

La **s a polilinea con raggi** (l'unica s possibile con un solo spessore e un solo raggio) è sempre vicina
alla cifra **«5»** (M4), soprattutto quando l'angolo vivo cade in alto a sinistra o la s è stretta. Tiene
meglio quando c1 è tondo e la s è più alta (04). Va verificato nel test di misreading di G2 prima di
investire in questa direzione. Il secondo rischio è C13: più il modulo è tondo e leggero, più ci si avvicina
a Project Soli; per questo tutti i concetti stanno a t ≥ 0,20 H.

## I 2 concetti più forti della direzione

1. **D4-04 — Soli: la S consegna la parola.** È l'unico in cui l'accento ha una ragione legata al nome:
   lo spigolo cade dove la S passa a «oli», cioè sulla crasi, senza spezzare la parola. La S maiuscola, più
   alta, è il monogramma più leggibile della serie a 16-32 px e il meno «5». Debolezza onesta: la grafia
   «Soli» è la stessa di Project Soli (C13); la separazione deve venire dal peso e dallo spigolo, ed è da
   provare in P3.
2. **D4-02 — Compatto pesante, appoggio vivo.** È il più «solido» e il più proprio come segno: esterno tondo,
   interno vivo, un solo spigolo pieno su cui la s poggia. Tiene come massa a 16 px e non somiglia ai tondi
   geometrici di moda. Debolezza onesta: il condensato pesante può leggersi sportivo o da poster, e con
   spaziatura stretta «soli» rischia «solid» (M1).

Onestamente, la direzione nel suo insieme produce segni **corretti ma poco memorabili**: il modulo
garantisce solidità e precisione, ma l'accento (un angolo) è sottile e sparisce sotto i 32 px, quindi a
favicon il monogramma è «una s pesante» e poco più. Se D4 passa G2, conviene combinarlo con un'idea di
monogramma più forte di un'altra direzione (D3 o D6) e usare il modulo come grammatica del wordmark.
