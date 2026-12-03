---
title: D6 — Incastro · note degli schizzi
fase: F2 (esplorazione, non master)
direzione: D6, strada (b) idea non letterale
generati da: agente IA (prompt in prompt.md), script _build.py + _lib.py, foglio sheet.html / sheet.png
created: 2026-12-03
---

# D6 — Incastro · note

Idea: due parti piene, una sola fuga, un giunto che le tiene insieme. S + oli = un pezzo solido.
Tutti i monogrammi sono quadrati pieni tagliati da una fuga di 7/100 del lato (≈ 1 px a 16 px).
Due giri di render: nel primo il tenone del wordmark in 01 e 06 stava a metà altezza x e si leggeva come un trattino («s-oli»).
L'ho abbassato sulla pancia inferiore della s. Nel primo giro 07 ripeteva il monogramma di 01, quindi l'ho sostituito.
Nel primo giro la coda sul punto della i di 02 era troppo piccola per vedersi, quindi l'ho allargata.

## Concetti

| # | Cosa è | Perché risponde al brief | Rischi (cliché, letture errate, 16 px) |
|---|---|---|---|
| 01 · Tenone (Inter 700) | Quadrato in due pezzi: «S» stretto a sinistra, «oli» largo a destra. Il pezzo S entra nell'altro con un tenone cieco rettangolare. Nel wordmark un piccolo tenone esce dalla pancia della s ed entra nella o. | Ortogonale, base piatta, tutto in ordine tranne il tenone (accento unico). Il rapporto stretto/largo racconta 1 lettera + 3 senza scriverle. | Il monogramma si legge «F», «E» o «ㅂ», o come una presa elettrica. Nel wordmark il tenone si legge ancora un po' come un trattino («s-oli»), fragile a 24 px. A 16 px la fuga regge. Nessuna diagonale, quindi lontano da SolidJS. |
| 02 · Coda di rondine (Archivo 800) | Base piena in basso, coda di rondine che sale e si allarga dentro il pezzo superiore. Nel wordmark il punto della i è un trapezio con la stessa svasatura. | «Solido» nel senso letterale: la base tiene e il pezzo sopra non si sfila. Le uniche oblique sono i fianchi corti della coda, non lastre. L'accento ha un posto naturale (il punto della i, D1). | Il monogramma si legge come incudine, coppa, «T» o «Ω». Il trapezio della i a 24 px torna un quadrato e l'accento sparisce. A 16 px la sagoma regge bene: è il più leggibile dei sette. |
| 03 · Pettine (IBM Plex 700, SOLI) | Giunto a dita: due pezzi con quattro dita alternate, fuga a meandro. Nel wordmark il piede della L si allunga sotto la I, e la I lo attraversa con un tenone passante. | Grafia maiuscola (GAP-023). Il giunto tiene insieme L e I e le distingue (M6, «SOLL»). Il meandro è preciso e modulare. | Il monogramma si legge «F», «FJ» o «5», vicino a C9 per il ritmo di tratti paralleli. Nel wordmark «SOL⊥» e un piede da logo edile. A 16 px dita e fughe si impastano. |
| 04 · Ganci (Manrope 800) | Quadrato tagliato da una fuga ortogonale a forma di «s»: due ganci pieni che si tengono a vicenda. Nel wordmark la spina della s è tagliata da un piccolo gradino a mezzo legno. | La crasi è nel giunto: la s è il punto in cui le due metà si agganciano. Non è una lettera in un contenitore: la s è il vuoto fra due pezzi pieni. Ortogonale e molto stabile. | **C12**: una S a gradoni, anche se ortogonale e in negativo, va verificata contro SolidJS. Anche C7 (lettera nel quadrato) e la greca/meandro. Nel wordmark il taglio sembra un difetto di stampa. A 16 px la «S» resta leggibile, cosa rara in questa direzione. |
| 05 · Spina (DM Sans 700) | Due pezzi affiancati con una spina tonda a cavallo della fuga, unica curva del segno. Nel wordmark il punto della i è una spina incassata in una sede sull'asta. | Accento = una sola curva fra forme nette, come chiede il brief («l'accento può introdurre una curva»). Evoca la o di oli senza scriverla. | **C10/C7**: un cerchio dentro un quadrato si legge «o», moneta, «Φ», interruttore o lucchetto. Nel wordmark la i con il punto incassato a 24 px diventa «l» con una pallina (**M5**). A 16 px la sagoma regge, la fuga del cerchio no. |
| 06 · Tenone tondo (Inter 800, Soli) | Come 01, ma il tenone ha la testa tonda. Nel wordmark la S maiuscola entra nella o con un tenone tondo. | Variante «non solo ortogonale». La testa tonda richiama S·O. Prova la grafia «Soli». | Il monogramma si legge «b», «Ь», «P» o un pezzo di puzzle (cliché «collaborazione»). Il wordmark «Soli» sans con S maiuscola è vicino al lockup di **Project Soli (C13)**. Il tenone si legge come un gancio o un trattino. |
| 07 · Coda laterale (Inter 700) | Pezzo S stretto a sinistra con una coda di rondine orizzontale che si apre verso destra dentro il pezzo «oli». Nel wordmark la cima della l si allarga a coda. | La coda nel wordmark ha anche una funzione: separa la l dalla i (M2 «soil», M5 «soll»). L'accento è uno e ha una ragione. Le oblique sono brevi e convergenti, non lastre parallele. | Il monogramma si legge come una «K» o «H» spezzata, o una freccia/clessidra. A 16 px la coda diventa un triangolo bianco poco chiaro. La l a cuneo può sembrare un chiodo o una «t» a piccole dimensioni. Nessuna diagonale di gruppo, quindi lontano da SolidJS. |

Tenuta generale a 16 px: i monogrammi sono pieni al 90%, quindi la sagoma tiene sempre. La fuga di 1 px però è il limite inferiore.
Per il favicon servirebbe una versione small con la fuga a 1,5-2 px e un dettaglio interno in meno.

## Scarti

| Scartato | Motivazione |
|---|---|
| 07 prima versione «due pezzi, s \| oli» (Archivo condensato, raccordo s-o a dente) | Il monogramma era un duplicato di 01. Il raccordo s-o a metà altezza si leggeva «s-o». |
| Incastro a croce a mezzo legno (due barre incrociate) | In nero pieno diventa una croce: croce svizzera o sanitaria, nessuna lettura di «incastro». |
| Due quadrati-anello intrecciati | È l'icona «link/collega» standard: generica e descrittiva. |
| Giunto a «L» annidate (battente) | Due L a incastro sono l'icona del ritaglio (crop). In pieno diventa un quadrato con una riga. |
| Lettere in negativo dentro due blocchi a incastro | È una lettera nel quadrato (C7) per costruzione, con aspetto da timbro o etichetta (S1). |
| Fuga curva a «S» in un quadrato | Diventa yin-yang squadrato, e C7. 04 copre la stessa idea in modo ortogonale. |
| Coda di rondine multipla (più code in fila) | Il ritmo di oblique parallele porta dritto a C12 (SolidJS) e C9 (`//`). |

## I 2 concetti più forti della direzione

1. **02 · Coda di rondine.** È il giunto più riconoscibile come «cosa che tiene», ha la base piatta (solido) ed è il monogramma che regge meglio a 16 px.
   L'accento ha un posto naturale nel wordmark (punto della i a coda) con la stessa svasatura del segno: un'unica costruzione per tutte e tre le forme.
   Onestamente: la sagoma può leggersi incudine o coppa, e l'accento nel wordmark sparisce sotto i 32 px.
2. **07 · Coda laterale.** È il collegamento wordmark-monogramma più motivato della direzione.
   La l a coda risolve un problema reale di lettura (l contro i, M2/M5), non decora. Il monogramma è orizzontale e asimmetrico 1:3, come il nome S + oli.
   Onestamente: il monogramma è il meno chiaro a 16 px e la lettura «K» va testata.

Fuori dal podio ma da tenere d'occhio: **04 · Ganci** ha la crasi più leggibile e regge 16 px.
Però è il più esposto a C12 (SolidJS) e C7: lo porterei al test di falso riconoscimento P3 solo come controllo.
Lettura critica di tutta la direzione: un quadrato pieno con una fuga è una famiglia di segni molto comune.
La distintività si gioca tutta nel profilo del giunto, quindi qualunque concetto di D6 va verificato per anteriorità del segno (F4) prima di investirci.
