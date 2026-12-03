---
title: F2 — mappa delle parole e direzioni
fase: F2
protocollo: .claude/skills/logo-creation-protocol.md §F2
brief: design/logo/brief.md (v1.1, G1 approvato)
created: 2026-12-03
---

# F2 — Mappa delle parole e direzioni

Regole di F2: prima le parole, poi gli schizzi. Si lavora **solo in nero**, con il wordmark e il monogramma
**sempre insieme**. Ogni scarto ha una riga di motivazione.

## 1. Mappa delle parole

| Nodo | Parole collegate |
|---|---|
| **Solido** (primario) | peso, appoggio, base piatta, blocco, spessore costante, incastro, costruito per durare |
| **Preciso** (primario) | misura, modulo, griglia, taglio netto, tolleranza, allineamento, cura del dettaglio |
| **Personale** (accento) | firma, iniziali, crasi S + oli, mano, segno unico, punto |
| **Curioso** (accento) | domanda, scarto laterale, un dettaglio fuori asse, apertura, gioco controllato |
| **Origine del nome** | **S**imone + **Oli**vieri → due metà che si uniscono; giunzione; una lettera che ne contiene due |
| **Personalità** | stabile con **un** accento: tutto in ordine tranne una cosa, voluta |

**Incroci utili:**
- preciso + personale → «la firma di un artigiano»: segno esatto con una sola traccia d'autore.
- solido + origine → «giunzione»: due parti che si incastrano e reggono.
- curioso + punto → il punto della «i» come luogo naturale dell'accento.

**Da evitare** (dalla ricerca F1):
- tutto `research/cliche.md` (C1-C15);
- in particolare, accento sulla «o» (C10), forma geometrica separata accanto a una scritta neutra (C11), «S» a gradoni (C12), sole (C8/C15).

## 2. Caratteri di partenza

Campionario: `01-campionario/campionario.html` (6 caratteri OFL × 3 grafie × 3 pesi, con controllo a 16 px).

| Carattere | Licenza | Note per «soli» (osservazione F2) |
|---|---|---|
| Inter | OFL | carattere heading del DS; «l» e «i» distinte solo dal punto; neutro |
| DM Sans | OFL | usato dal DS in alcuni temi; geometrico, «o» molto tonda |
| IBM Plex Sans | OFL | «I» maiuscola con grazie: aiuta con SOLI (M6); tono ingegneristico |
| Archivo | OFL | asse larghezza: utile per un wordmark compatto e pesante (solido) |
| Manrope | OFL | semi-geometrico, terminali morbidi |
| Space Grotesk | OFL | dettagli caratteriali, rischio «startup di moda» (S2) |

Ogni direzione può partire da uno di questi e **deve modificarlo con una ragione concettuale**. La scelta
del carattere si chiude a G2.

## 3. Direzioni

Strada (a), lettere di «soli»: D1-D5. Strada (b), idea non letterale: D6. Il brief chiede almeno una
direzione per strada.

### D1 — Punto
L'accento è **il punto della «i»**, l'unico elemento vivace di un wordmark altrimenti rigoroso. Il punto
cambia forma rispetto al resto: per esempio un quadrato pieno fra forme tonde, oppure leggermente fuori asse
(«curioso»).
- **Monogramma:** la «s» con il punto come contrappunto (il punto annidato o affiancato in posizione fissa).
- **Rischi:**
  - un punto da solo è generico, quindi il monogramma deve reggere anche senza il punto;
  - a 16 px il punto si perde (M3, M5).

### D2 — Legatura «li»
La «l» e la «i» sono **unite** da un tratto continuo alla base o in alto: una sola giunzione fra le due aste.
È la «firma» dentro la parola.
- **Monogramma:** la legatura «li» da sola, oppure «s» + «li».
- **Rischi:**
  - lettura «su», «sol», «soll» (M3, M5);
  - la legatura deve avere una ragione, non essere decorativa (trappola T2).

### D3 — Crasi S·oli
La giunzione **S + oli** si vede nel segno: una differenza voluta fra la «S» e il resto (peso, taglio, un
passaggio di continuità fra la «S» e la «o»), mai una separazione che spezzi la lettura.
- **Monogramma:** S·O, cioè una «S» che contiene o genera una «O», senza ricadere nella lettera in un cerchio.
- **Rischi:**
  - C7 (lettera nel cerchio), C10 (accento sulla «o»), C12 (S a gradoni di SolidJS);
  - lettura «S oli».

### D4 — Modulo
Wordmark **costruito da un solo modulo** (un tratto di spessore costante con un raggio unico) su una griglia
stretta: solido e preciso nella forma. L'accento è **un solo angolo vivo** dove tutti gli altri sono
arrotondati, o viceversa.
- **Monogramma:** la «s» disegnata con lo stesso modulo, con l'angolo d'accento.
- **Rischi:**
  - monoline geometrico = rischio «startup di moda» (S2) e somiglianza con Project Soli (C13);
  - va tenuto pesante, non sottile.

### D5 — Intaglio
Lettere **piene e pesanti** con intagli costanti (tagli netti, come una sagoma tagliata o uno stencil).
L'intaglio comunica precisione; un solo intaglio con direzione diversa fa da accento.
- **Monogramma:** la «s» intagliata; l'intaglio d'accento la rende riconoscibile in piccolo.
- **Rischi:**
  - lo stencil può leggersi come «militare» o «industriale freddo» (S1);
  - gli intagli si chiudono a 16 px, quindi vanno ridisegnati per la versione piccola.

### D6 — Incastro (strada b)
Idea: **due parti che si incastrano e reggono**, come nella falegnameria (coda di rondine, tenone). Due
metà, nome e cognome, formano un unico pezzo solido. È un'idea non descrittiva e legata all'artigianato e
alla cura.
- **Monogramma:** il giunto stesso, due forme piene che si incastrano. Il wordmark lo riprende in un dettaglio,
  per esempio la giunzione «S|oli» o la base della «l».
- **Rischi:**
  - vicinanza a SolidJS (lastre a incastro, C12), quindi niente diagonali né lastre ripetute;
  - figurativo letterale («logo da falegname»).

## 4. Regole per gli schizzi digitali (agenti)

- Solo **nero** (`fill="currentColor"`), nessun colore, ombra o gradiente.
- Il wordmark parte dai tracciati reali del carattere (`_tools/word2svg.py`), poi si modifica.
- Per ogni direzione si producono **almeno 7 schizzi**, con wordmark e monogramma esplorati insieme, e si
  confrontano almeno 2 caratteri di partenza.
- Ogni schizzo ha una riga in `note.md`: cosa è, perché, rischi.
- Gli scarti hanno una riga di motivazione nel log degli scarti.
- Gli schizzi di agenti sono **esplorazione**, non master (brief §E).
- Prompt e output restano in git.
