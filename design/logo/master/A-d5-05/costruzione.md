---
title: Candidato A — D5-05 «Crasi», costruzione della base del master
fase: F3
candidato: A (D5-05, tests/g2-revisione.md §4)
stato: base di costruzione, NON master definitivo (brief §E)
created: 2026-12-03
---

# Candidato A — D5-05 «Crasi»: costruzione

> **Base di costruzione, non master definitivo.** Questi file sono una base generata da script con nodi espliciti
> su una griglia in *u*. Il master finale lo rifinisce **a mano l'autore**, nodo per nodo (brief §E,
> protocollo F3.1). La verifica G3 la fa un revisore separato: qui non c'è autovalutazione da gate.

## 1. File

| File | Contenuto |
|---|---|
| `wordmark.svg` | «Soli», il taglio attraversa **S e o** (proposta principale, §5.5) |
| `wordmark-variante-oli.svg` | «Soli», il taglio attraversa S, o, l, i (come lo schizzo F2), per confronto |
| `mark.svg` | monogramma, viewBox 0 0 240 240 (24 × 24 u) |
| `mark-small-16.svg`, `-24`, `-32` | monogramma ridisegnato sulla griglia dei pixel (non ridotto) |
| `appicon-1024.svg` | quadrato a vivo 1024 con la S in negativo (la maschera la applica la piattaforma) |
| `lockup.svg`, `lockup-verticale.svg` | monogramma 1,5× + wordmark, spazio 4 u |
| `_build.py` | genera tutti i file sopra, `sheet.html` e `lint.txt` da parametri espliciti |
| `sheet.html` / `sheet.png` | foglio di verifica (griglia quotata, taglie, pixel ×8, app icon, avatar, chiaro/scuro) |
| `lint.txt` | controllo vettoriale automatico e verifica numerica della zona sicura |
| `correzioni-ottiche.md` | overshoot, orizzontali, giunzioni, centratura |

Ogni SVG ha **un solo `<path fill="currentColor">`**, nessuno stroke, mask o clipPath; tracciati chiusi;
sovrapposizioni rimosse con skia-pathops; direzioni normalizzate (esterni antiorari, interni orari nel sistema
y-su della costruzione, cioè la convenzione dei font; nel file SVG, con la y verso il basso, lo stesso verso
appare invertito); **coordinate intere** in tutti i file (nodi e maniglie). Esito in `lint.txt`.

Rigenerare: `<venv>/bin/python -I _build.py` (fonttools e skia-pathops). Il font serve solo a disegnare in
trasparenza la S di DM Sans nel foglio; se manca, il foglio esce senza quel riferimento e gli SVG non cambiano.

## 2. Unità base

**u = 1/24 del lato del monogramma.** Nel master 1 u = 10 unità di disegno (lato = 240). Tutte le misure sotto
sono in u. Le coordinate intere del master hanno quindi una risoluzione di 0,1 u. L'app icon usa 1 u = 30 px
(scala 3), il lockup scala il wordmark ×2 e il monogramma ×3, così le coordinate restano intere.

Il monogramma e il wordmark condividono la stessa *u*, lo stesso spessore dei fianchi, gli stessi archi, lo
stesso overshoot e lo stesso taglio (brief §C, DA-008): la S del wordmark **è** il monogramma.

## 3. Misure

### 3.1 La S (monogramma = prima lettera del wordmark)

| Misura | u | Ragione |
|---|---|---|
| Larghezza × altezza delle maiuscole | 14 × 18 | DM Sans 900 ha 13,4 × 18: la S si allarga di 0,6 u per fare posto alla spina più spessa senza chiudere le controforme |
| Overshoot (sopra e sotto) | 0,3 | vedi `correzioni-ottiche.md` §1 |
| Fianchi (Tv: fianco alto a sinistra, fianco basso a destra) | 4 | peso pieno: «solido» |
| Archi sopra e sotto (Th) | 3,4 | 85 % di Tv (correzioni ottiche §2) |
| Spina, in perpendicolare | **5 = 2 + 1 + 2** | ospita il taglio: due pareti da 2 u più il taglio da 1 u. Il nero della spina resta 4 u, come i fianchi |
| Pendenza della spina al centro e del taglio | **3:4** (≈ 36,9°) | triangolo 3-4-5: gli spostamenti perpendicolari di 0,5 u e 2,5 u cadono su interi; DM Sans ha la spina più piatta (≈ 20° al centro) |
| Centro della spina C | (7 ; 9) | centro geometrico della S |
| Terminale alto (taglio orizzontale) | 13 = altezza x | la S chiude il tratto sulla linea di «oli» |
| Terminale basso | 6 | |
| Larghezza dei terminali | 4,2 | ≈ Tv |
| Estremi interni delle controforme | sinistro alto 14,0 · destro basso 4,0 | scelti per tenere ≥ 1,25 u di parete ai lati del taglio |

Nodi della S prima del taglio (unità di disegno, y-su, linea di base a 0). Sono 14: 10 sugli estremi
orizzontali/verticali, 2 sui flessi della spina, più i due spigoli di ciascun terminale.

| Nodo | Punto | Tangente |
|---|---|---|
| N1 terminale basso, esterno | (2, 60) | verticale |
| N2 estremo basso | (70, −3) | orizzontale |
| N3 estremo destro | (140, 52) | verticale |
| N4 flesso, bordo alto della spina | (85, 110) | 3:4 |
| N5 estremo interno sinistro | (40, 140) | verticale |
| N6 estremo interno alto | (70, 149) | orizzontale |
| N7-N8 terminale alto | (96, 130) – (138, 130) | verticale |
| N9 estremo alto | (70, 183) | orizzontale |
| N10 estremo sinistro | (0, 131) | verticale |
| N11 flesso, bordo basso della spina | (55, 70) | 3:4 |
| N12 estremo interno destro | (100, 40) | verticale |
| N13 estremo interno basso | (70, 31) | orizzontale |
| N14 terminale basso, interno | (44, 60) | verticale |

Maniglie: tutte orizzontali o verticali sugli estremi, sulla direzione 3:4 ai flessi; lunghezza = tensione ×
proiezione della corda (0,58 tondi esterni, 0,56 interni, 0,50-0,52 sui tratti della spina).

### 3.2 Il taglio

| Misura | u | Ragione |
|---|---|---|
| Larghezza k | 1 | sottile rispetto ai fianchi (1:4): è un taglio, non una lastra (correzione G2 n. 2) |
| Tratto diagonale | **retto**, da S0 (3,4 ; 11,7) a F (12,2 ; 5,1), lungo 11 u, passa per C | «preciso»; vedi §4 per la versione curva scartata |
| Inizio S0 | **cieco**, squadrato, 3 u dentro il bordo sinistro | il taglio nasce dentro la S e ne esce solo verso «oli» (correzione n. 1) |
| Piega F | al centro del fianco destro, alla quota dell'estremo esterno (5,1 u) | è l'unico spigolo vivo del segno: l'accento |
| Tratto orizzontale | da 4,6 a 5,6 u, esce dal fianco destro | nel wordmark prosegue nella o (0,35-0,43 dell'altezza x: sotto il centro, la o non diventa «θ») |
| Pareti ai lati del taglio | 2 al centro, ≥ 1,25 alle estremità | misurate da `_build.py` campionando la normale ogni 1/40 del tratto; il profilo è simmetrico rispetto a C, come la S |

### 3.3 o, l, i

| Misura | u | Ragione |
|---|---|---|
| Altezza x | 13 | 0,72 dell'altezza delle maiuscole (DM Sans 0,71): leggermente più alta per le taglie piccole |
| o | 13,4 × 13 (+0,3 overshoot); fianchi 4, archi 3,4 | stessi spessori della S |
| l | asta 4 × 18,6 | 0,6 u sopra H: la l si distingue dalla i anche per l'altezza (M2, M5) |
| i | asta 4 × 13; punto tondo Ø 4,4; spazio asta-punto 1,2 u | il punto è più largo dell'asta (come in DM Sans) per apparire dello stesso peso; lo spazio di 1,2 u regge a 20 px (M5) |

### 3.4 Spaziature e kerning ottico manuale (bordo-bordo delle sagome)

| Coppia | u | Ragione |
|---|---|---|
| S\|o | 1,4 | tondo-tondo: lo spazio più stretto, così il taglio si legge come **una** linea che passa da S a o |
| o\|l | 2,2 | tondo-dritto; il taglio finisce a metà di questo spazio |
| l\|i | 2,6 | dritto-dritto, il più aperto: due aste vicine, va tenuto aperto contro M2/M3 |

Lockup: monogramma alto 1,5 volte la S del wordmark, centri verticali allineati a metà di H, spazio
monogramma-wordmark **4 u** (del wordmark). Verticale: monogramma sopra, wordmark centrato sotto, spazio 4 u.

### 3.5 Varianti small (ridisegnate)

Stessa topologia (14 nodi, un taglio, una piega), parametri propri, coordinate intere, posizionate nella
griglia dei pixel:

| Taglia | S (px) | Tv / Th | Spina | Taglio | Note |
|---|---|---|---|---|---|
| 16 | 12 × 16, x 2-14 | 3 / 3 | 1:2, pareti ≈ 1,5 | 2 px in verticale = **1,79 px** in perpendicolare; orizzontale 2 px su righe intere | la 3:4 consuma troppa altezza a 16 px (controforme < 2 px), quindi la spina si appiattisce a 1:2 |
| 24 | 18 × 22 | 4 / 4 | 3:4, pareti ≈ 2 | 2 px verticali = **1,6 px** | |
| 32 | 24 × 28 | 5 / 5 | 3:4, pareti ≈ 2,5 | 2 px verticali = **1,6 px** | |

In tutte: estremo cieco **verticale** (si appoggia a una colonna di pixel), bordi del taglio a pendenza esatta
con vertici interi, piega su una colonna intera, orizzontale su due righe intere. Il taglio è **più corto**
del master (parte verso il centro della spina): a queste taglie un estremo più a sinistra toccherebbe la
controforma alta. Ho scelto 2 px anche a 16: 1,5 px non è disegnabile a vertici interi senza mezze righe, e
la G2 chiede ≥ 1,5 px.

## 4. Carattere di partenza e modifiche

**Partenza: DM Sans 900 (opsz 40), OFL.** Solo come riferimento: in `sheet.png` §1 la sua S è in tratteggio
rosso sotto la S nuova. Nessun nodo è copiato dal font; la S è ridisegnata sui 14 nodi della tabella §3.1.
o, l, i sono costruite con geometria propria (o a 4+4 nodi, l e i rettangoli, punto tondo).

| Modifica rispetto a DM Sans | Ragione concettuale |
|---|---|
| Spina più spessa (5 u contro ≈ 3,5) e più ripida al centro (3:4 contro ≈ 20°) | la spina ospita il taglio: deve avere due pareti piene e una direzione costante, così il taglio può essere **una retta** che scende lungo la spina («preciso») |
| Taglio retto a spessore costante, con inizio cieco e una sola piega | è il concetto: la S (iniziale di Simone) e «oli» sono una sola linea con una sola piega, nel punto in cui si incontrano (la crasi) |
| Terminale alto della S esattamente sull'altezza x | la S chiude il suo tratto sulla linea su cui corre «oli»: la giunzione S\|oli diventa una relazione di costruzione, non solo un taglio |
| S più larga di 0,6 u | compensa la spina più spessa e tiene aperte le controforme a 16 px |
| Archi a 85 % dei fianchi, overshoot espliciti | correzioni ottiche dichiarate, non ereditate dal font |
| l alta 18,6 u, punto della i più largo dell'asta | differenzia l e i (M2, M3, M5) |
| o, l, i senza riferimento ai contorni del font | geometria su *u*: stessi spessori della S, così il wordmark è un sistema e non «DM Sans più un taglio» |

**Taglio curvo, provato e scartato.** `_build.py` contiene ancora `cut_mode="curva"`: il taglio segue la
linea mediana della spina con due cubiche (S0 → C → F). Si legge come un segno gestuale (uno «swoosh»), cioè
proprio il cliché **C13** (Project Soli: wordmark «Soli» con un segno gestuale a linea continua). Il taglio
retto è più lontano da C13 e più coerente con «preciso».

## 5. Le sei correzioni della revisione G2 (g2-revisione.md, candidato A)

1. **«$» / S barrata (M8).** Il taglio non attraversa la S da parte a parte: **nasce cieco dentro la spina**,
   3 u dentro il bordo sinistro, e **esce solo a destra**, verso «oli». Non è mai verticale. La S resta **un
   solo contorno** (vedi `lint.txt`: mark = 1 contorno). Nello schizzo F2 il taglio usciva anche in alto a
   sinistra; qui no. Il test G2 di P1 non aveva dato «$» nemmeno sullo schizzo.
2. **Distanza da SolidJS (C12).** SolidJS è una S fatta di **lastre** diagonali separate. Qui: S in un pezzo
   solo, taglio sottile (1 u contro fianchi di 4 u), senza gradoni, senza seconda tinta. Rischio residuo che
   segnalo: a 96-160 px il taglio e il bordo basso della spina formano due diagonali parallele vicine, e da
   lontano la spina può sembrare «doppia». Va controllato in F4 con P3 (falso riconoscimento) e nel confronto
   di anteriorità con il logo SolidJS accanto.
3. **Grafia Soli / soli e Project Soli (C13, GAP-023).** Vedi §6.
4. **Taglio ≥ 1,5 px a 16 px e in avatar.** Varianti small ridisegnate: taglio 1,79 px (16) e 1,6 px (24, 32)
   in perpendicolare, 2 px nel tratto orizzontale. Avatar 40 px con il master: 1 u = 1,67 px. Dove il master
   scende sotto 1,5 px (wordmark a 20 px: 1,06 px; app icon a 48 px: 1,4 px) lo segnalo in §7.
5. **Taglio su al massimo due lettere nel wordmark.** Ho fatto **due varianti** e propongo la prima:
   - `wordmark.svg`: il taglio attraversa **S e o** e finisce nello spazio o\|l. È la regola della revisione
     e resta fedele al concetto: la crasi è **S + o**li, e la piega sta esattamente nella giunzione S\|o. «li»
     resta intatto, quindi l e i non si confondono (niente fessura nella i, M5 «soll»).
   - `wordmark-variante-oli.svg`: il taglio prosegue in o, l, i come nello schizzo F2. Il taglio è comunque
     **uno** (una linea continua, non una serie di tacche), ma su tre aste parallele il wordmark scivola verso
     lo stencil (S1) e la i resta in tre pezzi (asta, asta, punto). La tengo per il confronto in F4.
6. **Il carattere quasi intatto (brief §E).** La S è ridisegnata (§4): spina, pendenza, larghezza, terminale
   alto, archi e taglio hanno ciascuno una ragione. o, l, i sono geometria su *u*. La rifinitura a mano resta
   all'autore (§8).

## 6. Grafia: proposta «Soli» (decide l'autore, GAP-023 resta aperto)

Propongo **«Soli»** per questo candidato. Motivi:

- il concetto vive sulla **maiuscola**: la S è l'iniziale di un nome proprio (Simone) e la differenza di
  altezza S/oli rende visibile la giunzione della crasi. Il terminale alto della S sull'altezza x lega le due parti;
- in minuscolo questo concetto diventa **D5-01**, che la G2 ha scartato (due tagli con direzioni diverse);
- il monogramma è la S maiuscola: con «soli» il wordmark e il monogramma avrebbero due S diverse.

Distanza da Project Soli (C13: «Soli» sans geometrico, blu elettrico, segno gestuale a linea continua):
peso 900 (non leggero), nessun colore in questa fase, taglio retto con uno spigolo vivo (non gestuale),
la linea è **negativa** (un taglio nel nero, non un tratto aggiunto). Contro: il pacchetto si chiama
`@soli92/solids` in minuscolo. Se l'autore sceglie «soli», questo candidato va riprogettato (non basta
cambiare la lettera).

## 7. Punti aperti

- **Wordmark sotto 24 px.** A 20 px il taglio è 1,06 px. Serve un secondo master di spaziatura e taglio per
  il wordmark piccolo (k = 1,5 u, S|o 1,8 u), oppure sotto 24 px si usa il lockup con il monogramma small.
- **App icon a 48 px.** Con il master il taglio è 1,4 px: per le esportazioni ≤ 48 px partire da
  `mark-small-32.svg` in negativo, non dal 1024.
- **Lockup «S Soli».** La S compare due volte. È la struttura decisa in DA-008 (il simbolo del lockup è il
  monogramma), ma la ripetizione va guardata in F4: un'alternativa è un lockup in cui il monogramma è più
  grande e il wordmark parte senza spazio aggiuntivo.
- **C12 a media taglia** (§5.2) e **C13** (§6): verifiche di F4.
- La pendenza 1:2 della small 16 differisce dal master 3:4; a 16 px non si vede, ma il revisore G3 deve saperlo.

## 8. Cosa deve rivedere a mano l'autore

1. **N4 e N11 (flessi della spina):** le curve N3→N4→N5 e N10→N11→N12 sono costruite con tensioni uniformi;
   vanno bilanciate a occhio, soprattutto la spalla destra (N3→N4) che oggi è un po' tesa.
2. **N5 e N12 (estremi interni):** decidono quanto restano le pareti alle estremità del taglio (oggi 1,25 u):
   sono il compromesso fra controforme aperte e pareti piene.
3. **S0 (inizio cieco):** posizione e squadratura. Valutare se l'estremo va perpendicolare al taglio (ora) o
   verticale (come nelle small).
4. **Spigoli della piega:** vengono dall'intersezione di rette arrotondata all'intero; controllare che lo
   spessore del taglio non cambi visibilmente nella piega.
5. **Terminali N1/N14 e N7/N8:** larghezza e quota. Il terminale basso a 6 u è vicino al taglio (5,6 u): una
   quasi coincidenza da decidere (allinearli o allontanarli di più).
6. **Uscita del taglio nella o:** i quattro nodi d'intersezione sono il risultato della booleana; rivederli
   come nodi propri (con maniglie orizzontali/verticali dove possibile).
7. **Small 16/24/32:** sono la parte più fragile. Rivederle pixel per pixel nel foglio ×8, in particolare la
   parete sotto il taglio a 16 px e l'estremo del taglio a 24 px.
8. **Centratura ottica** del monogramma nel contesto (avatar, tab del browser): oggi è centrato in modo
   matematico (vedi `correzioni-ottiche.md` §4).
