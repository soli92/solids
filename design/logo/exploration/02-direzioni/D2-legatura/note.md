---
title: F2 · D2 — Legatura «li», note sugli schizzi
fase: F2 (esplorazione, non master)
autore: agente IA (schizzi SVG), vedi prompt.md
created: 2026-12-03
---

# D2 — Legatura «li»: note

Ogni concetto ha due file: `d2-NN-wordmark.svg` e `d2-NN-mark.svg` (quadrato). I tracciati partono dai font OFL
(`_build.py`, unione booleana con skia-pathops) e restano schizzi. Vista d'insieme: `sheet.html` / `sheet.png`
(wordmark a 120 e 24 px, monogramma a 240/48/32/16 px, su bianco e su nero).

Ragione comune della direzione: la legatura è la **giunzione** della crasi (S + oli = due metà che reggono
insieme). La «l» e la «i» sono le due aste più simili della parola (rischio M2/M5), quindi legarle in modo
asimmetrico le **distingue** invece di confonderle.

## Giro di correzione (dopo il primo render)

- d2-02: monogramma da «sli» a «li» con tendine spesso (16 px illeggibile).
- d2-04: intaglio più largo (0,36 → 0,5 dell'asta) e più profondo (fino a 0,24 dell'occhio), per non chiudersi in piccolo.
- d2-05: bandiera in alto scartata (lettura «Sofi»), sostituita dalla squadretta a V.
- d2-06: stacco fra «i» e coda da 0,42 a 0,5 dell'asta.

## Concetti

| # | Cosa è | Perché risponde al brief | Rischi (cliché, letture errate, 16 px) |
|---|---|---|---|
| d2-01 | Inter 700, «soli». La «l» e la «i» poggiano su un **piede comune squadrato** (spessore 0,8 dell'asta). Monogramma: la legatura «li» da sola. | Base piatta = solido; angoli vivi e spessori coerenti = preciso; il giunto è l'unico accento. | Lettura «Li» maiuscolo o «u» con asta alta (M3 inverso: «sou»). Nessun cliché vicino. A 16 px regge: due aste + piede + punto restano distinti. Rischio di genericità: è la legatura più ovvia. |
| d2-02 | Archivo 800, «soli». Giunzione a **tendine sottile** (0,22 dell'asta) nel wordmark, spessa (0,55) nel monogramma: taglio ottico, il giunto cresce quando la taglia cala. | Il dettaglio fine sul corpo pesante è l'accento «preciso/curioso»; a 24 px il wordmark degrada a un «soli» pulito, senza rischio di lettura. | A 120 px il tendine si nota appena (accento debole, forse troppo). Due disegni del giunto = regola in più da gestire in F3. Monogramma quasi uguale a d2-01: poca differenza di concetto in piccolo. |
| d2-03 | IBM Plex Sans 700, «SOLI». Il braccio della **L diventa la grazia inferiore della I**: base unica, la I tiene la grazia superiore. Monogramma: «LI» legato. | Risponde a M6 (in maiuscolo I e L si confondono): la grazia della I e la base condivisa le distinguono. Forte impressione di appoggio (solido). | Letture «SOU», «SOLL» o «SOЦ» se la grazia superiore si perde. Il monogramma «LI» a 16 px è il più largo e leggibile del gruppo, ma ricorda una «U» squadrata o un segno di misura. Plex ha un tono «ingegneristico» (rischio S1 freddo). |
| d2-04 | DM Sans 800, «soli». «l» e «i» sono **un solo blocco con un intaglio** dall'alto fino a un quarto dell'occhio: una forma che contiene due lettere. | È la crasi resa letterale in forma: due metà che diventano un pezzo solo. Massa piena = solido, taglio netto = preciso. | A 16 px l'intaglio quasi si chiude: il segno diventa un blocco a gradino con punto («sol.»: M3). Vicino a D5 (intaglio). Nel wordmark il blocco pesa più di «so»: equilibrio da correggere. |
| d2-05 | Manrope 800, «Soli». Il giunto alla base è una **squadretta a V a 45°**, il rinforzo che irrigidisce un incastro in falegnameria. | Lega D2 all'incrocio «solido + origine» (giunzione che regge); la V è l'unica diagonale del segno = un solo accento con una ragione strutturale. | La V può leggersi come pennino, freccia o «ν»/«v» (lettura «Solvi»?). Vicinanza lontana a C9 (obliqui) e a D6. A 16 px la V diventa un piede pieno: regge come d2-01, l'accento sparisce. |
| d2-06 | Inter 700, «Soli». La «l» **scende sotto la linea** e corre sotto la «i», staccata da un filo: la regge da sotto senza toccarla. | Gesto di firma (la sottolineatura) ridotto a geometria; la «i» resta intatta (punto e asta), quindi M2/M5 sono protetti. Accento curioso: l'unico elemento sotto la linea. | Letture «SoLi», «Soįi» o una «i» sottolineata (elemento separato: C11 se lo stacco si legge troppo). A 16 px il filo fra «i» e coda si chiude: diventa una legatura piena, va bene ma cambia il segno. Ingombro verticale maggiore (discendente). |
| d2-07 | IBM Plex Sans 700, «soli». La **coda della «l», già presente nel carattere**, prosegue fino alla «i»: la legatura nasce dal font, non da un ornamento. | Ragione concettuale chiara (T1/T2 evitate): si estende un tratto esistente. La curva unica in un insieme squadrato è l'accento. | Lettura «u» con asta alta («sou»); la dipendenza dal disegno di Plex indebolisce la distintività (brief: «stilizzazione propria»). A 16 px regge bene, simile a d2-01. |

## Scarti

Formulati come bisogni («needs, not wants»). Solo le prime due righe del log (bandiera in alto, «sli») sono
state disegnate e renderizzate; le altre sono state scartate a tavolino durante l'esplorazione.

| Idea scartata | Motivo (bisogno) |
|---|---|
| Bandiera in alto: la cima della «l» si prolunga fino al punto della «i» (prima versione di d2-05) | Serve che la parola si legga «soli» al primo sguardo: il punto fuso nella bandiera produceva «Sofi», «Soπi», «Sori» (M5), e toglieva alla «i» il suo punto. |
| Monogramma «sli» per d2-02 (prima versione) | Serve un monogramma che regga a 16 px: tre lettere in un quadrato hanno aste di circa 2 px e non si leggono. |
| Giunzione all'altezza dell'occhio (barra fra «l» e «i» a x-height) | Serve evitare forme di altre lettere: l'arco o la barra in alto fra un'asta alta e una bassa forma una «h» o una «n» («sohi», «soni»). |
| Barra a metà altezza fra le aste | Stessa esigenza: si legge «lt», «H» o «soti». |
| «LI» senza grazie in Archivo, braccio della L che sale a formare la I | Serve distinguere I e L in maiuscolo (M6): senza grazie la legatura è una «U» squadrata. |
| «i» ricavata in negativo dentro un blocco a forma di «l» | Serve evitare il contenitore: una lettera bianca in un rettangolo pieno ricade in C7. |
| Legatura con raccordo curvo disegnato a mano su un font senza coda (curva «calligrafica» l→i) | Serve una ragione per ogni curva (T1): la curva senza origine nel carattere era decorativa e spostava verso il corsivo (M7) e il lettering tondo (S2). La versione con ragione è d2-07. |
| Graffa staccata sotto «li» (sottolineatura separata) | Serve un segno unico: un elemento separato accanto a un wordmark neutro è C11. Tenuta la versione in cui la coda appartiene alla «l» (d2-06). |

## I 2 concetti più forti della direzione

1. **d2-03 — SOLI, la L regge la I.** È l'unico che risolve un problema reale del brief invece di aggiungere
   un ornamento: in maiuscolo I e L si confondono (M6), e la base condivisa con la grazia della I le separa.
   Il monogramma «LI» è il più leggibile a 16 px e il più solido. Limiti onesti: rischio «U» squadrata, tono
   un po' freddo (Plex), e il grafismo deve diventare proprio (oggi è ancora molto Plex).
2. **d2-06 — la «l» regge la «i» da sotto.** È il segno più personale e meno generico del gruppo: un solo
   gesto fuori dalla griglia, con ragione (firma, sostegno), mentre la «i» resta intatta. Limiti onesti:
   la discendente cambia l'ingombro del lockup, il filo si chiude a 16 px e c'è il rischio di leggere una «i»
   sottolineata.

Nota: d2-01 e d2-07 sono i più sicuri per la leggibilità ma i più ovvi; d2-05 ha l'idea più ricca (squadretta)
ma la sua V non regge in piccolo. La scelta resta a G2, al revisore separato.
