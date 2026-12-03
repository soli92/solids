---
title: D3 — Crasi S·oli · note sugli schizzi
fase: F2
direzione: D3 (design/logo/exploration/direzioni.md §3)
brief: design/logo/brief.md (G1 approvato)
autore: agente IA (schizzi di esplorazione, non master, brief §E)
created: 2026-12-03
---

# D3 — Crasi S·oli · note

Sette concetti, ognuno con wordmark (`d3-NN-wordmark.svg`) e monogramma (`d3-NN-mark.svg`, viewBox quadrato).
Il confronto è in `sheet.html` / `sheet.png`: wordmark a 120 e 24 px, monogramma a 240, 48, 32 e 16 px, su bianco e su nero.
I file si rigenerano con `_build.py` (booleane skia-pathops sui tracciati dei font OFL) e `_sheet.py`.
Caratteri di partenza: Inter, DM Sans, Archivo, Manrope, IBM Plex Sans, più una costruzione geometrica propria (D3-05).

## Concetti

| # | Cosa è | Perché risponde al brief | Rischi (cliché, letture errate, 16 px) |
|---|---|---|---|
| **01 · Due pesi** | Inter: «s» a 900 (nome), «oli» a 430 (cognome), passaggio stretto. Monogramma: la S pesante passa davanti a una O sottile, con un margine bianco costante. | La crasi si vede nella differenza di peso e la lettura resta intera. La S piena dà il «solido», il contrasto è l'unico accento. | Lettura «s oli» o «s + oli» (due parole). L'accento sta sulla «s», non sulla «o», quindi C10 è evitato. A 16 px la O sottile sparisce e resta una «S»: lettera singola, quindi segno debole. Il contrasto di peso è una mossa comune nei wordmark («nome **cognome**»). |
| **02 · Linea d'unione** | DM Sans 700: il braccio alto della «s» corre dritto sull'altezza x e diventa la spalla della «o». Monogramma: la coppia «so» unita. | Mostra la continuità S → oli con un solo tratto orizzontale (preciso, geometrico). Il tratto ha una ragione: è il punto in cui il nome entra nel cognome. | T2 (legatura che sembra decorativa), più un vago richiamo a un lettering «startup». A 24 px la «s» con il tetto piatto si legge come una «s» strana, o come «5o» (M4). Resta un piccolo dente nel punto di attacco, da ridisegnare a mano. A 16 px «so» diventa una macchia. **Debole.** |
| **03 · Giunto piatto** | Archivo 800: «s» e «o» rifilate sulla stessa verticale e accostate a filo, come due pezzi giuntati. Monogramma: S e O maiuscole con lo stesso giunto. | Il giunto piatto è la crasi resa come lavorazione: due parti che combaciano su un taglio netto. Dà solido e preciso, ed è sobrio. | A grande taglia è troppo sottile: si legge come una «so» con kerning molto stretto, e la ragione si capisce solo da vicino. A 16 px «so» si impasta. Vicino a D6 (incastro): va deciso dove abita l'idea. Nessun cliché. |
| **04 · Parte comune** | Manrope 700: «s» e «o» si sovrappongono e la parte che hanno in comune è svuotata (XOR). Monogramma: S e O maiuscole sovrapposte con la lente vuota. | È la definizione letterale di crasi: due elementi che si fondono in una parte comune. Il vuoto a lente è l'unico accento, sta fra le due lettere e non sulla «o». | Sovrapposizioni con area in XOR sono un espediente diffuso (rischio di genericità e di somiglianza con marchi esistenti, P3). La lente rompe la «o» del wordmark, quindi una parte di C10 rientra. A 16 px la lente diventa rumore e il monogramma si legge «SO» con un difetto. |
| **05 · O spostata** | Costruzione propria, senza font: la «s» è fatta dalle due metà di un anello, una verso sinistra e una verso destra, con terminali piatti. Il monogramma è una O tagliata in verticale, con la metà destra abbassata di mezzo diametro: è insieme una S e una O. | È la risposta più diretta a «una S che genera la O» senza lettera nel cerchio (C7). Il segno è proprio (non dipende da un font), si stilizza bene e regge a 16 px come sagoma. Il wordmark ne condivide la costruzione (stesso spessore, stesse metà d'anello), come chiede DA-008. | Lettura come «S» non garantita: può sembrare una «G», una «ς» o due parentesi, e sfiora l'estetica «glitch». Il wordmark monoline geometrico tende a S2/C13 (Project Soli usa un sans geometrico): va tenuto pesante. La «s» geometrica con terminali piatti richiama Futura. Rischio «sole» (C8) basso. |
| **06 · SO in legatura** | IBM Plex Sans 700, grafia «SOLI»: la S presta la curva bassa alla O, così le due lettere condividono un tratto. Monogramma: la legatura SO. | Crasi visibile come tratto condiviso. Il maiuscolo dà il massimo di «solido» e la «I» con grazie di Plex tiene a bada M6 (SOLL/SOIL). | In maiuscolo «SOLI» rischia M6 e M2, mitigati solo dalla «I» con grazie. Le legature SO sono un luogo comune dei monogrammi, quindi la distintività va verificata. Il look tende al corporate (S1). A 16 px «SO» resta leggibile ma generico. |
| **07 · La S apre** | Inter 800, grafia «Soli»: la «o» entra sotto il braccio alto della S, e un margine bianco costante separa le due lettere. Monogramma: «So» annidata. | La S maiuscola (il nome) apre e accoglie il cognome. La continuità si vede senza tagli o legature, e la lettura di «Soli» è la più naturale dei sette. Un solo gesto: l'annidamento. | È un kerning «a incastro» molto visto, quindi l'idea è debole come segno proprietario. Il monogramma «So» a due lettere è meno compatto di una forma unica. A 16 px la «o» si attacca alla S. Rischio basso di letture errate. |

## Scarti

Ogni scarto è formulato come bisogno («needs, not wants»).

- **S che contiene una O nel bowl basso (O chiusa dentro la S).** Il monogramma deve evitare C7 (lettera nel contenitore) e la lettura «8», «&» o «g». Chiudere il bowl basso della S produce proprio quelle letture.
- **«s» e «oli» in larghezze diverse (Archivo wdth 125 contro 62).** La giunzione deve restare dentro una sola parola leggibile. Larghezze così diverse dividono «s» e «oli» in due blocchi e portano a M3/«s oli».
- **Punto mediano «S·oli» nel wordmark.** Il brief vuole la crasi visibile *senza* separare. Un punto o uno spazio dice «due parole» e sposta l'accento su un segno di punteggiatura (vicino a D1).
- **S inclinata (corsiva) e «oli» dritto.** Serve un solo accento, coerente con «preciso». Un'inclinazione su una sola lettera sembra un errore di composizione e porta verso M7 (corsivo).
- **Ponte rettangolare fra il terminale della «s» e la «o» (prima versione di 02).** Ogni modifica deve sembrare costruita, non incollata. Il ponte aggiunto sopra il terminale originale lasciava due terminali e un gradino: è stato sostituito dal tratto unico sull'altezza x.
- **Margine bianco ottenuto con copie spostate della S (prima versione di 01 e 07).** Il margine deve essere costante e senza residui. Le copie spostate lasciavano frammenti della O nei vuoti della S: si è passati a un contorno allargato vero (stroke + unione).
- **O spostata anche nel wordmark (la «o» di «soli» resa come O spostata).** Va evitato C10: un accento sulla «o» del wordmark è il caso Mobil. La O spostata resta solo nel monogramma, e il wordmark ne prende la costruzione nella «s».
- **«s» geometrica con metà d'anello circolari (prima versione di 05).** La «s» deve avere la stessa presenza della «o». Con metà circolari era stretta e piccola accanto alla «o»: si sono usate metà ellittiche (rapporto 1,45).

## I 2 concetti più forti della direzione

1. **D3-05 · O spostata.** È l'unico dei sette in cui il monogramma è un segno *proprio* e non una coppia di lettere di un font. Dice «S + O» in una sola forma, regge come sagoma a 16 px e il wordmark ne condivide la costruzione (tre forme, un segno). Il dubbio onesto è la lettura: non è sicuro che si legga «S», quindi va verificato con il test di misreading. Va anche tenuto lontano dal monoline di moda (S2, C13).
2. **D3-04 · Parte comune.** Rende la crasi in modo letterale e comprensibile (la parte comune è il vuoto), con un solo accento posto fra le lettere. Funziona sia nel wordmark sia nel monogramma con la stessa regola. Il rischio è la genericità dell'espediente XOR e la «o» incisa (in parte C10), quindi la somiglianza con marchi esistenti è il primo controllo da fare in F4.

Seguono, a distanza: 06 (la più leggibile in maiuscolo, ma meno distintiva) e 07 (la lettura migliore di «Soli», ma un'idea debole come segno proprietario).
Il revisore finale non è questo agente: le valutazioni sopra sono una prima lettura, da confermare a G2 con `ux-ui-reviewer` e con il test di misreading.
