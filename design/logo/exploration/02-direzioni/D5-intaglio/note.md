---
title: D5 — Intaglio, note sugli schizzi F2
fase: F2
direzione: D5 Intaglio (direzioni.md §3)
stato: esplorazione, non master (brief §E)
created: 2026-12-03
---

# D5 — Intaglio: note

8 concetti (16 SVG + 4 varianti small del monogramma: 01, 04, 05, 07). Solo nero, `fill="currentColor"`,
viewBox senza width/height. Foglio: `sheet.html` → `sheet.png`.

**Come sono fatti.** `_gen.py` parte dai tracciati reali dei font OFL (HarfBuzz, kerning del font) e
sottrae gli intagli con operazioni booleane (skia-pathops). Ogni file è già **un solo path**, senza
mask o clipPath. È comunque un output IA: il master di F3 si ridisegna a mano, nodo per nodo. `_sheet.py`
compone il foglio. Gli intagli sono misurati in frazioni dell'altezza x (xh), quindi confrontabili fra font.

**Giri di correzione.**
1. Primo render: il taglio di spina della s (01) era troppo lungo e intaccava i terminali (sembrava la s
   barrata del dollaro). Le tacche (02) erano quasi invisibili. Il contropunzone orizzontale della o (07)
   si leggeva come un trattino («s-li»).
2. Correzioni: taglio di spina accorciato a 0,78 della larghezza della s; tacche portate a 0,20 xh di
   profondità; o di 07 con contropunzone verticale; variante small anche per 05; aggiunto 08. Poi un
   controllo a 16 px reali, pixel per pixel: i tagli normali (≈ 0,075 xh) si chiudono a 16 px e diventano
   grigi. Servono le varianti small (taglio × 1,7-1,8).

## Concetti

| # | Nome | Cosa è | Perché risponde al brief | Rischi (cliché · letture errate · 16 px) |
|---|---|---|---|---|
| 01 | Linea | Inter 900, «soli». Un taglio orizzontale costante (0,075 xh, a 0,47 xh) attraversa o, l, i. Nella s il taglio segue la spina e la divide in due uncini: è l'unico taglio obliquo, l'accento. Monogramma: la s con il taglio di spina. | Solido (peso pieno) e preciso (una sola linea di taglio, un solo spessore). L'accento ha una ragione: la s è l'iniziale della crasi, ed è l'unica lettera tagliata «a modo suo». Il monogramma è lo stesso segno del wordmark. | Le due metà della s richiamano da lontano C12 (S a lastre, SolidJS), ma qui sono due uncini curvi, non lastre diagonali. Nessuna lettura errata nuova; la i resta distinta dalla l per il punto. A 16 px il normale si chiude; la small (taglio × 1,8) regge. |
| 02 | Tacche | Archivo 900, «soli». Ogni lettera ha una tacca di misura che entra da sinistra alla stessa altezza; la tacca della s entra da destra (accento). | Idea di «misura, tolleranza» (preciso). | La tacca della s si legge come un morso, non come un taglio. Le tacche su l e i sporcano le aste e si chiudono già a 24 px. Tiene poco: vedi Scarti. |
| 03 | Ponte | IBM Plex Sans 700, «soli». Ponti da stencil verticali al centro di s e o; la l ha l'unico taglio obliquo (accento) che la separa dalla i. | Il taglio obliquo della l ha una funzione (M2/M5: l ≠ i). | S1 militare-industriale pieno: è uno stencil classico. La s divisa in verticale si legge «$» (anche al monogramma). Vedi Scarti. |
| 04 | Mezzeria | Archivo 800 largo, «SOLI». Taglio orizzontale a metà altezza in S, O, L; la I è tagliata in obliquo (accento). Monogramma: la S con il taglio di mezzeria. | Maiuscolo largo e pesante = molto solido; l'accento sulla I ha una ragione: rompe la coppia L-I contro M6 (SOIL / SOLL). | La S tagliata a metà sembra una S barrata (segno di valuta, «cancellato»), e il maiuscolo largo e tagliato tende a S1 freddo. L'accento sulla I non arriva al monogramma. A 16 px il normale perde il taglio; la small regge. |
| 05 | Crasi | DM Sans 900, «Soli». Un solo taglio continuo: nella S scende lungo la spina, alla giunzione S\|oli piega e prosegue orizzontale in o, l, i. La piega è l'accento. Monogramma: la S con il taglio di spina. | Il segno racconta l'origine del nome senza illustrarla: S + oli sono una sola linea con una sola piega. La struttura è stabile (un taglio, uno spessore) e l'accento è uno, con una ragione concettuale. La grafia «Soli» rende evidente la giunzione. | Il taglio lungo la spina sfiora C12 (S in due parti), da controllare a F4 contro SolidJS. Lettura «Soli» ok; il taglio basso attraversa la o senza farla sembrare uno zero. A 16 px la small (× 1,7) tiene la piega. |
| 06 | Bisello | Manrope 800, «soli». Ogni lettera ha un taglio obliquo a 62°; la i ha l'angolo opposto (accento). | Esplora l'angolo come variabile. | Tagli obliqui paralleli = C9 (`//`, shadcn). La o barrata si legge **ø** («søli»), la s barrata «$». Vedi Scarti. |
| 07 | Blocco | Costruzione geometrica, non da font: ogni lettera è un blocco pieno e gli intagli (larghezza costante) fanno i contropunzoni. La i è un blocco unico, separato dal punto da un taglio obliquo (accento) che la distingue dalla l. | Il più «solido» di tutti: è un'intaglio puro, con stilizzazione propria (non dipende dal font). Regge benissimo a 16 px. | La s squadrata si legge **5** (M4: «5oli»), sia nel wordmark sia nel monogramma; la o a blocco con fessura si legge come uno zero o un «0» da display. Look da segnaletica industriale (S1). Non parte dai tracciati del font (regola F2 §4): vedi Scarti. |
| 08 | Zoccolo | Archivo stretto 900, «soli». Un taglio orizzontale basso (0,20 xh) stacca uno zoccolo comune a tutte le lettere: la base su cui la parola appoggia. Nella l il taglio è obliquo (accento) e le dà un piede che la distingue dalla i. Monogramma: la s con il taglio di zoccolo. | «Base piatta, appoggio» dalla mappa delle parole (solido); l'accento sulla l ha una funzione contro M2/M5. | L'accento sta sulla l e il monogramma (s) non lo porta: il segno piccolo è solo «una s tagliata». Lo zoccolo stacca la base della o e della s, che a distanza possono sembrare sottolineate. A 16 px lo zoccolo si chiude: servirebbe una small. |

## Scarti

| # | Motivo |
|---|---|
| 02 Tacche | Le tacche si leggono come morsi, non come tagli netti; a 24 px spariscono e a 16 px il monogramma è una s qualsiasi (il marchio dipende solo dal font: brief §C, vincolo comune). |
| 03 Ponte | Stencil classico: è proprio il look militare-industriale (S1) che la direzione deve evitare, e la s divisa in verticale si legge «$». |
| 06 Bisello | Tagli obliqui paralleli = C9 (`//` di shadcn); la o barrata si legge «ø» e la s barrata «$»: due letture errate in una parola di quattro lettere. |
| 07 Blocco | La s si legge «5» (M4) a tutte le taglie e il blocco tagliato porta a S1 (segnaletica industriale). Tiene a 16 px, ma tiene **un 5**. Il principio «la i è un blocco unico separato dal punto da un taglio obliquo» va però conservato: è l'accento più funzionale della direzione e si può innestare su 01 o 05 se l'accento si sposta sulla i. |

04 e 08 **non** sono scartati, ma restano dietro: 04 per la S barrata e il rischio S1, 08 perché il
monogramma non porta l'accento.

## I 2 concetti più forti della direzione

1. **05 Crasi** («Soli», un taglio che piega una volta). È l'unico in cui l'intaglio dice qualcosa del nome
   senza diventare figurativo: una linea, una piega, nel punto esatto in cui S incontra oli. Rispetta alla
   lettera «stabile con un accento», e il monogramma S con il taglio di spina è lo stesso gesto del wordmark.
   Debolezze oneste: (a) parte da DM Sans quasi intatto, quindi a F3 serve un disegno proprio della S e del
   taglio; (b) va verificata la distanza da SolidJS (C12) perché la S esce in due parti; (c) la grafia
   «Soli» lega la scelta GAP-023 a questo concetto.
2. **01 Linea** («soli», s tagliata lungo la spina). Lo stesso principio in minuscolo e su Inter: più
   compatto, più calmo, regge meglio in piccolo (s più larga, small netta a 16 px). Debolezze: l'accento
   (taglio lungo la spina) sta sulla s mentre la linea orizzontale corre sul resto, per cui nel wordmark le
   due direzioni si leggono come due tagli separati più che come un'unica linea che piega. 05 risolve
   proprio questo.

In sintesi, 01 e 05 sono la stessa idea in due grafie. Se a G2 si sceglie il minuscolo, conviene portare
in 01 la continuità del taglio di 05. Una nota più ampia: tutta la direzione D5 vive sul filo di S1. I
concetti sopravvissuti lo evitano perché usano **un** taglio solo, non una serie: appena i tagli si
moltiplicano, il segno diventa stencil.
