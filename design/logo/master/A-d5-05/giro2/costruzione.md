---
title: Candidato A — D5-05 «Crasi», giro 2 — costruzione delle varianti A2
fase: F3
candidato: A (D5-05), secondo giro dopo la pre-revisione G3 (tests/g3-prerevisione.md, finding A1-A5)
stato: base di costruzione, NON master definitivo (brief §E)
created: 2026-12-03
---

# Candidato A, giro 2: taglio corto, sola piega, giunto

> **Base di costruzione, non master definitivo.** Tracciati generati da `_build.py` con nodi espliciti su una
> griglia in *u*. Il master lo rifinisce **a mano l'autore** (brief §E). Il giudizio G3 lo dà un revisore
> separato; qui non c'è autovalutazione da gate. I file del giro 1 (cartella superiore) non sono stati toccati.

## 1. Esito in breve

- **Nessuna variante ha un taglio che attraversa la spina.** Il taglio sta tutto nel nodo fra spalla e fianco
  destro, sotto la metà della S, ed esce solo a destra. Il tratto diagonale più lungo è 2,5 u (A2-corto) contro
  11 u del giro 1. La spina torna **una massa sola** da 4 u (niente più due bande: C12 rimosso nella forma).
- **Proposta: A2-piega**, con **A2-giunto** come ripiego. A2-corto non regge: con un tratto di 2,5 u la parete
  sotto il taglio scende a 0,8 u, cioè la spina ricomincia a dividersi in due. È la prova che un taglio più
  lungo di circa 1,5-2 u **riporta** il difetto del giro 1.
- **«S barrata» (M8): risolta nella geometria, non ancora nella lettura.** Lo dirà solo il test mescolato con
  persone (condizione del revisore). Ho guardato i render a 16-96 px: non vedo una barra, vedo una S con una
  tacca a destra. È un giudizio mio.
- **Racconto della crasi: indebolito.** Nel wordmark regge meglio del giro 1: il taglio esce dalla S,
  attraversa lo spazio e morde la o, e si legge come una giunzione S|o da 32 px in su. Nel monogramma da solo
  resta una tacca vicino alla giunzione; la «piega» si vede solo da 32 px in su e a 16 px le tre varianti sono
  **identiche** (stessa tacca 2 × 2 px). Se l'autore vuole che la piega si legga anche nel favicon, nessuna di
  queste varianti lo fa: va scritto come esito.

## 2. File

Per ogni variante `A2-corto/`, `A2-piega/`, `A2-giunto/`:

| File | Contenuto |
|---|---|
| `wordmark.svg` | «Soli»; il taglio esce dalla S, attraversa lo spazio S\|o e finisce cieco nel fianco sinistro della o |
| `mark.svg` | monogramma, viewBox 240 (24 u), **la stessa S del wordmark** |
| `mark-small-16.svg`, `-24`, `-32` | ridisegnate sulla griglia dei pixel (§5) |
| `appicon-1024.svg` | quadrato a vivo, S in negativo, 1 u = 30 px |
| `lockup.svg` | monogramma 1,5× + wordmark, spazio 4 u (struttura del giro 1) |

Comuni: `_build.py` (genera tutto), `lint.txt` (controlli vettoriali e di forma, anche sul giro 1),
`sheet.html` / `sheet.png` (confronto), `prompt.md`.

Ogni SVG: un solo `<path fill="currentColor">`, nessuno stroke/mask/clipPath/g/transform/opacity, tracciati
chiusi, sovrapposizioni rimosse (skia-pathops), direzioni normalizzate, **coordinate intere** (nodi e
maniglie). I nodi stanno sugli estremi orizzontali/verticali, sui due flessi della spina (N4, N11, come giro 1),
sugli spigoli dei terminali e sugli spigoli del taglio. Esito in `lint.txt`.

Rigenerare: `<venv>/bin/python -I giro2/_build.py`. Il font (DM Sans, OFL) serve solo nel foglio, per «$» e per
la S generica.

## 3. Misure (u = 1/24 del lato del monogramma; master 1 u = 10 unità)

### 3.1 La S (comune alle tre varianti) e cosa cambia rispetto al giro 1

| Misura | Giro 2 | Giro 1 | Ragione |
|---|---|---|---|
| Larghezza × altezza, overshoot | 14 × 18, 0,3 | uguale | |
| Fianchi Tv / archi Th | 4 / 3,4 | uguale | |
| Spina (perpendicolare) | **4 di nero pieno** | 5 = 2 + 1 + 2 | non ospita più il taglio: torna allo spessore dei fianchi, una massa sola |
| Pendenza della spina al centro | 3:4 | 3:4 | provata 1:2: la S si schiacciava e le controforme diventavano fessure |
| Estremo esterno destro N3 | **diviso in N3a (14 ; 5,0) e N3b (14 ; 6,5)**, tangenti verticali | un nodo a 5,2, taglio che lo attraversa | il taglio esce lungo un tratto verticale fra due nodi propri: niente maniglie oblique sul bordo destro, niente micro-segmento (A4) |
| Estremo interno sinistro N5 | (4 ; **13,0**) | (4 ; 14,0) | controforma alta: con N5 a 0,9 u sotto N6 il giro finiva a goccia (A3) |
| Estremo interno destro N12 | (10 ; **4,8**) | (10 ; 4,0) | stessa correzione sulla controforma bassa, quasi simmetrica alla alta |
| Terminale basso | **5,0 = bordo basso del taglio** | 6,0 (a 0,4 u dal bordo del taglio 5,6) | la quasi coincidenza segnalata nel giro 1 diventa un allineamento esatto |
| Terminale alto | 13 = altezza x | uguale | la S chiude sulla linea di «oli» |
| Tensioni | tondi 0,58 / 0,56; uscita da N5 e N12 **0,68**; spina 0,60-0,50 (estremo→flesso) e 0,50-0,80 (flesso→estremo interno) | 0,50-0,58 uniformi | scelte a mano sul pettine di curvatura (`sheet.png` §1). Il fairing automatico è stato provato e scartato (S squadrata) |

Nodi della S (y verso l'alto, unità di disegno): N1 (2,50) · N2 (70,−3) · N3a (140,50) · N3b (140,65) ·
N4 (82,106) · N5 (40,130) · N6 (70,149) · N7 (96,130) · N8 (138,130) · N9 (70,183) · N10 (0,131) ·
N11 (58,74) · N12 (100,48) · N13 (70,31) · N14 (44,50).

Effetto misurato (stesso controllo su giro 1 e giro 2, `lint.txt`):

| Controllo sul `mark.svg` | Giro 1 | Giro 2 |
|---|---|---|
| Micro-segmenti < 0,5 u | 1 (0,14 u all'uscita del taglio) | 0 |
| Maniglie quasi verticali ma oblique | 2 (82°, 86° sul bordo destro) | 0 |
| Salto massimo di curvatura a una giunzione liscia | **2,79 /u** (N5 e N12: le «gocce») | **0,27 /u** (N12), 0,16 (N11), 0,13 (N4) |
| Cubiche della spina con il flesso dentro la cubica invece che sul nodo | 4 | 4 (non risolto, §7) |

### 3.2 Il taglio

| Misura | u | Ragione |
|---|---|---|
| Larghezza k | **1,5** (giro 1: 1) | il taglio è corto, non divide più la spina: può essere più largo e restare un taglio. App icon a 48 px: 2,1 px (giro 1: 1,4) |
| Tratto orizzontale | da 5,0 a 6,5, esce dal bordo destro fra N3a e N3b | il bordo alto (6,5) è la metà dell'altezza x: nella o il taglio arriva esattamente all'estremo sinistro, che resta un nodo con maniglia verticale |
| Piega F (A2-corto, A2-piega) | (12,4 ; 5,75), spigolo vivo a mitra, tratto a 3:4 parallelo alla spina | la piega sta nel nodo spalla-fianco, sopra la controforma, dove c'è più massa |
| Estremo cieco | squadrato, perpendicolare al tratto (A2-corto, A2-piega); verticale (A2-giunto) | |

Pareti ai lati del taglio (minimo, raggi lungo la normale dalla linea mediana, `_build.py: walls`):

| Variante | Tratto diagonale | Estremo cieco | Parete sopra | Parete sotto |
|---|---|---|---|---|
| A2-corto | 2,5 u | (10,4 ; 7,25) | 1,31 | **0,80** |
| A2-piega | 1,5 u = k | (11,2 ; 6,65) | 1,50 | 1,27 |
| A2-giunto | nessuno, tacca profonda 2,4 u | x = 11,6 | 1,69 | 2,69 |

Ricerca a griglia (spina 4 u, controforma bassa a 4,6-5,0): con la piega a 12,4 u le pareti valgono circa
1,5 / 1,3 u a 1,5 u di tratto, 1,3 / 0,8-1,0 u a 2,5 u, 1,2 / 0,9 u a 3 u. Oltre 1,5-2 u il tratto entra nella
spina vera e propria e la divide: **è il limite fisico che separa «piega» da «S barrata»**.

### 3.3 Wordmark

o, l, i e spaziature come giro 1 (o 13,4 × 13, l 18,6, punto della i Ø 4,4; S\|o 1,4, o\|l 2,2, l\|i 2,6).
Unica modifica: il taglio **non attraversa più la o**. Esce dalla S, attraversa lo spazio S\|o e finisce
cieco nel fianco sinistro della o, 2,2 u dentro il suo bordo (parete verso la controforma ≥ 1,8 u).

- Sotto 24 px la tacca nella o sparisce **senza danni**: la o resta una o (niente più «e» o «θ», finding A2).
  Non serve un secondo master del wordmark piccolo per questo motivo; serve solo se l'autore vuole il taglio
  visibile anche a 16-20 px.
- Grafia: resta **«Soli»**, per le ragioni del giro 1 §6 (il concetto vive sulla maiuscola; il monogramma è
  la S maiuscola). GAP-023 resta aperto all'autore.

### 3.4 Lockup e app icon

Lockup: struttura del giro 1 (monogramma 1,5×, centri allineati a metà di H, spazio 4 u). La S doppia («S Soli»,
finding A6) **non è stata toccata**: resta una decisione dell'autore. App icon: S 420 × 558 px al centro del
1024 (x 302-722, y 233-791), punto più lontano dal centro 305 px ≤ 410 (cerchio 40 %); taglio 45 px.

## 4. Le tre varianti e la loro ragione

- **A2-corto** — il taglio del giro 1 accorciato (proposta del revisore, A1): orizzontale + 2,5 u di diagonale.
  Ragione: tenere il gesto «linea che piega e sale lungo la spina». Esito: è il massimo che la S tollera, e
  non lo tollera bene (parete 0,8 u). A 96 px si vede un uncino che punta verso il centro della S: è la
  variante più vicina a una barra. **Sconsigliata.**
- **A2-piega** — solo il gesto d'angolo: orizzontale + un tratto lungo quanto la larghezza del taglio.
  Ragione: è la «una sola piega» del concetto ridotta all'osso. L'estremo cieco piegato distingue la tacca da
  un semplice intaglio. Pareti ≥ 1,27 u. **Proposta.**
- **A2-giunto** (terza, a scelta) — nessuna piega: una tacca orizzontale cieca nella S che, nel wordmark,
  continua oltre lo spazio in una tacca cieca nella o. Ragione concettuale: la crasi come **incastro** di due
  pezzi, S e oli, sulla stessa linea; non c'è nulla di obliquo, quindi la lettura «$» non ha appigli.
  Prezzo: perde «la piega», metà del racconto originale. **Ripiego** se il test trova ancora «S barrata» in
  A2-piega.

## 5. Small (16 / 24 / 32)

| Taglia | Costruzione | Taglio | Pixel grigi (sul totale non di fondo) |
|---|---|---|---|
| 16 | **disegnata a pixel** (bitmap in `_build.py`), contorno a soli lati orizzontali e verticali | tacca 2 × 2 px sulle righe 9-10, **uguale nelle tre varianti** | **0 %** (giro 1: 46 %) |
| 24 | contorno del master in scala (x 18/140, y 22/186), nodi e maniglie al pixel | giunto 3 × 2 px; piega + 1 gradino; corto + 2 gradini | 30 % (giro 1: 37 %) |
| 32 | contorno del master in scala (x 22/140, y 28/186) | giunto 4 × 2 px; piega + 1 gradino; corto + 3 gradini | 24-25 % (giro 1: 31 %) |

- Il taglio è fatto **solo di rettangoli su righe e colonne intere**: è sempre alto 2 px per colonna, nessun filo
  grigio. La piega diventa una scala di gradini da 1 px (45° in pixel, non 3:4: a queste taglie la differenza
  non si vede e la 3:4 dà grigi).
- A 16 px la piega non sta: con una S da 12 × 16 px e tratti da 3 px, un gradino in più lascia un collo da 1 px
  fra spina e fianco. Per questo le tre 16 sono identiche.
- Una prima 16 a pixel aveva una colonna verticale al centro della S fra spina e fianco: **si leggeva «$»**. È
  stata ridisegnata con la spina che scende a gradini fino al fianco destro. Da ricontrollare nel test.
- A 24 px le tacche da 2 px di profondità sparivano (un puntino grigio): portate a 3 px.
- La 16 a pixel ha uno stile (a gradini) diverso dalle 24/32 (curve): è una scelta da favicon, da confermare.

## 6. Rischi residui

1. **M8 «S barrata»**: geometria a posto, lettura da verificare con il test mescolato (kit G2) e almeno una
   persona non tecnica. A2-corto è la più esposta.
2. **Nuova lettura possibile nel wordmark: «S-oli»**. Da 32 px il taglio nello spazio S\|o si vede come un
   trattino fra S e o. Può essere un vantaggio (è la crasi detta in chiaro) o una lettura errata («S-oli»,
   «S–o»). Va aggiunta al test.
3. **Distintività (Rand)**: la tacca è più discreta del taglio lungo. Il monogramma rischia di leggersi come «S
   pesante con un difetto» o «S con un morso»; a 16 px il segno proprio è una tacca di 4 pixel. Va rimisurato
   T1 contro la S generica (riga in fondo al foglio §2).
4. **Racconto della crasi**: nel monogramma da solo la direzione «verso oli» si capisce solo con il wordmark
   accanto. A 16 px la piega non c'è.
5. **Lockup «S Soli»** (A6): invariato.
6. **App icon ≤ 48 px**: il master a 48 px dà 2,1 px di taglio (accettabile); per 16-32 px usare le small in
   negativo.

## 7. Cosa resta all'autore (rifinitura a mano)

1. **Decidere la variante** dopo il test di lettura (A2-piega proposta; A2-giunto ripiego; A2-corto da
   scartare se il test conferma).
2. **Flesso della spina dentro le cubiche**: in tutte e quattro le cubiche della spina (N3b→N4, N4→N5,
   N10→N11, N11→N12) la curvatura cambia segno prima del nodo di flesso (`lint.txt`). Il giro 1 aveva lo stesso
   difetto. Si corregge allineando la maniglia lontana alla tangente 3:4 del flesso, oppure togliendo N4 e N11
   e lasciando una sola cubica fra gli estremi.
3. **Spalla sopra il taglio (N3b→N4)**: niente gobba, ma raggio stretto subito sopra il taglio: a 96 px si
   vede un piccolo labbro. Bilanciare la maniglia in N3b (0,60) con il pettine.
4. **Controforma bassa** (N11→N12→N13): salto di curvatura residuo 0,27 /u in N12; bilanciare a occhio.
5. **Piega e estremo cieco**: spigoli a mitra arrotondati all'intero; decidere se l'estremo va perpendicolare
   al tratto (ora) o verticale.
6. **Small**: rivedere pixel per pixel la 16 (stile a gradini), la scala dei gradini a 24/32 e la profondità
   delle tacche (24: 3 px, 32: 4 px).
7. **Lockup** senza S doppia (A6) e **grafia** (GAP-023).
