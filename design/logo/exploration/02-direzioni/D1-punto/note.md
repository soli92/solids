---
title: F2 · D1 «Punto» — note degli schizzi
fase: F2 (esplorazione, NON master)
brief: design/logo/brief.md (G1 approvato)
direzione: exploration/direzioni.md §3 D1
autore: agente IA (prompt integrale in prompt.md), revisione G2 a un revisore separato
created: 2026-12-03
---

# D1 «Punto» — note

Ogni concetto parte dai tracciati reali di un font OFL (harfbuzz con kerning, `_lib.py`) e modifica **solo il
punto della «i»**. Nel monogramma il punto si sposta o si annida, ma resta lo stesso oggetto. Le misure
dell'accento derivano da misure del font: spessore dell'asta W, altezza x, altezza delle maiuscole,
contropunzone della «o». Rigenerazione: `venv/bin/python -I _gen.py && venv/bin/python -I _sheet.py`.
Il foglio di confronto è in `sheet.html` / `sheet.png` (bianco e nero; wordmark a 120 e 24 px, mark a 240/48/32/16 px).

Caratteri usati: Inter (01, 07), DM Sans (02), IBM Plex Sans (03, 06), Archivo (04), Manrope (05).
Grafie: soli (01, 02, 05, 06, 07), Soli (03), SOLİ (04).

## Concetti

| # | Cosa è | Perché risponde al brief | Rischi (cliché · letture errate · 16 px) |
|---|---|---|---|
| **01** | Inter 700 «soli»; il punto è un **quadrato di lato W** sull'asse dell'asta, unico angolo vivo fra forme tonde. Mark: «s» + quadrato alla quota del punto, a filo del bordo destro della s. | L'opposizione tondo/quadrato è l'accento più sobrio possibile: preciso (misura = asta) e un solo dettaglio. | Cliché: vicino a C11 nel mark (primitiva accanto a una lettera neutra), in Inter il segno è poco proprietario. Lettura: «s'» o «s·» nel mark. 16 px: il quadrato regge (2 px), ma si legge come un punto qualsiasi: la differenza tondo/quadrato sparisce. |
| **02** | DM Sans 700 «soli»; punto tondo **spostato in avanti di una W** (scarto misurato, verso la lettura). Mark: s con il punto sporto in avanti sopra il terminale. | È il «curioso» letterale della mappa delle parole: tutto in asse tranne una cosa. | Lettura: «solı'» (apostrofo), «soll» a 16-24 px perché la i resta senza punto sulla verticale (M5). Al primo giro (W/2) sembrava un errore del font; con W sembra voluto ma la «i» si indebolisce. 16 px: il mark tiene, il wordmark no. |
| **03** | IBM Plex 600 «Soli»; punto quadrato di lato W con il **lato alto sulla linea delle maiuscole**: la «i» finisce dove comincia la «S». Mark: «S» + quadrato a filo della linea delle maiuscole. | Lega l'iniziale (Simone) al punto della i di «oli» con un allineamento esatto, non con una forma in più: preciso e personale. La «l» di Plex con la coda separa bene l e i (M2). | Il punto è molto vicino all'asta (luce ≈ 0.25 W): a 24 px si fonde e si legge «Soll» (M5). Il mark «S▪» richiama un segno di nota o di marchio registrato. 16 px: la S tiene, il quadrato diventa un pixel. |
| **04** | Archivo 750 «SOLİ»; la **I maiuscola tiene il punto** (tondo, diametro W, luce W/2). Mark: **Ṡ**, la S che porta il punto al centro, simmetrica. | Il dettaglio personale «sopravvive al maiuscolo»: stabile (mark simmetrico, centrato) con un solo accento. Risolve M6 (SOIL/SOLL): la I con il punto non si confonde con la L. | Lettura «SOLi» a caratteri misti: il punto fa sembrare la I minuscola (va verificato se è un difetto o il carattere del segno). «Ṡ» esiste come lettera (irlandese antico, traslitterazioni): poco distintivo come forma di per sé, il valore sta nel sistema con il wordmark. Vicino alla lettera singola debole del brief §C. 16 px: il migliore della direzione, punto e S restano separati. |
| **05** | Manrope 800 «soli»; il **terminale alto della «s» si stacca e diventa un punto** (taglio verticale, punto di diametro W, luce W/2), uguale al punto della i. Mark: la sola s con il terminale-punto. | La parola si apre e si chiude con lo stesso punto: S e «oli» legati dalla stessa forma (crasi). Il mark è il più proprietario: una «s» che nessun font ha, costruita con un solo gesto. | **Due punti nel wordmark** (rischio T3, «l'accento è uno solo?»); il punto dentro la s richiama la giunzione S·oli di D3 (sovrapposizione fra direzioni). Lettura «s:oli», «ṡoli» a 24 px. Rischio di leggere il mark come «faccina» o pac-man. 16 px: la s regge, il punto si attacca visivamente al dorso. |
| **06** | IBM Plex 600 «soli»; punto a **rombo** (quadrato a 45°, diagonale 1.3 W). Mark: «s» + rombo. | Forma simmetrica, quindi stabile, ma unica nel set delle lettere: accento netto. La coda della «l» di Plex aiuta M2. | Il rombo richiama «scintilla/AI sparkle» e segni di gioco (quadri): rischio di lettura descrittiva. A 16-24 px il rombo diventa un punto qualsiasi, e quindi il concetto si perde dove serve. |
| **07** | Inter 800 «soli»; il punto è **grande quanto il contropunzone della «o»** (il vuoto della o diventa pieno sulla i). Mark: «s» + punto grande. | Regola precisa e curiosa insieme: il punto «pesa», un solo dettaglio fuori scala. Il mark è il più leggibile a 16 px dopo 04. | Il punto grande può leggersi come palla o sole (C8 lontano ma presente, aggravato dal nome «soli»). C11 nel mark (cerchio accanto a una lettera). Lettura «soli°». 16 px: buona. |

**Nota trasversale.** 01, 02, 03, 06 e 07 condividono lo schema del mark «lettera + punto in alto a destra»: il
mark cambia solo per la forma del punto. È il limite strutturale di D1. Solo 04 (punto centrato) e 05 (punto
dentro la lettera) escono dallo schema.

## Scarti

| Idea scartata | Motivazione (bisogno) |
|---|---|
| Punto della i **annidato nell'occhiello della s** senza modificare la s (05, primo giro) | Il mark deve leggersi come una s con un punto. Il vuoto disponibile nell'occhiello (raggio massimo ≈ 0.4 W, misurato con polylabel) costringeva a un punto troppo piccolo o a una collisione: a 48 px si vedeva una s deformata. |
| **Barra alta** (la i come «l» tagliata, punto esteso fino all'ascendente) (08, primo giro) | Serve una differenza visibile dal punto quadrato. In DM Sans (e Manrope) l'ascendente della l coincide quasi con la cima del punto, quindi la barra veniva un quadrato: duplicava 01. Nei font con ascendente alto, i e l avrebbero altezza uguale e si leggerebbe «soll» (M5). |
| **Quadrato ruotato di 12°** (06, primo giro) | Il punto non deve leggersi come un diacritico. La rotazione piccola si leggeva come accento acuto («solí»), cioè come un'altra lettera. |
| **Scarto del punto di W/2** (02, primo giro) | L'accento deve sembrare voluto. Mezza asta sembrava un errore di kerning del font. |
| **Luce fra s e punto nel mark = luce asta-punto** (01, 03, 06, 07, primo giro) | Il mark deve stare insieme come un unico segno anche a 16 px. Con la luce il punto galleggiava staccato dalla s. Passato a luce orizzontale 0. |
| **Punto spostato a terra come punto fermo** («soli.») | La «i» deve restare leggibile come i (M5) e l'accento deve essere uno solo (T3). Senza punto la i diventa «ı»; con il punto in più gli accenti diventano due. |
| **Semicerchio** come punto (base piatta sull'asta) | Il segno non deve evocare il sole (C8, C15). Un semicerchio sopra una linea è un'alba. |
| **Punto ad anello** (piccola «o» sulla i) | L'accento deve reggere a 16 px e non deve stare sulla «o» (C10). L'anello si chiude in un punto pieno sotto i 32 px e ripete la o. |
| **Triangolo** come punto | Il marchio deve essere non descrittivo. Il triangolo si legge come freccia, play o cursore (C4). |
| **Punto fra la l e la i** | Ogni asta deve avere un'identità chiara (M2, M5). Un punto ambiguo fa sembrare puntate la l o tutte e due. |
| **Space Grotesk** come carattere di partenza | Il segno deve evitare il look «startup di moda» (S2). I dettagli caratteriali del font competono con l'accento. |

## I 2 concetti più forti della direzione

1. **D1-04 «SOLİ» / Ṡ.** È l'unico concetto in cui il mark è **simmetrico** (stabile) e il punto resta staccato e
   leggibile a 16 px. La ragione è chiara: il dettaglio personale resiste anche al maiuscolo. Risolve anche il
   rischio SOIL/SOLL del maiuscolo. Punto debole onesto: Ṡ esiste già come lettera accentata, quindi la
   distintività va costruita nel disegno (proporzione e posizione del punto, S ridisegnata in F3). Inoltre
   «SOLİ» può leggersi a caratteri misti.
2. **D1-05 terminale-punto.** È il mark **più proprietario**: una «s» che non viene da nessun font, e il punto
   nasce dal taglio della lettera invece di esserle accostato (evita C11). Ha anche la ragione concettuale più
   forte (la parola si apre e si chiude con lo stesso punto). Punto debole onesto: nel wordmark i punti sono
   due, e il revisore deve decidere se sono un accento ripetuto o due accenti (T3). Inoltre si sovrappone a D3
   (giunzione S·oli). A 16 px il terminale-punto si attacca al dorso e va ridisegnato per la taglia piccola.

Riserva: **D1-07** (punto = contropunzone della o) ha la migliore leggibilità piccola dopo 04, ma il punto grande
avvicina la lettura «palla/sole» e il mark ricade nello schema «lettera + primitiva» (C11).
