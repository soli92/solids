---
title: Pre-revisione G3 — basi di costruzione A (D5-05) e B (D1-04)
fase: F3, gate G3 (pre-revisione, non formale)
revisore: ux-ui-reviewer (agente separato, non ha prodotto gli artefatti)
date: 2026-12-03
oggetto: design/logo/master/A-d5-05/ e design/logo/master/B-d1-04/ (basi generate da script, non rifinite a mano)
prove: design/logo/tests/g3-pre/ (pagine HTML e PNG)
---

# Pre-revisione G3 — A «Crasi» e B «Ṡ / SOLİ»

## 0. Metodo e limiti

- Ho renderizzato gli SVG io, in Chromium headless (`chrome-headless-shell`), a 1x per le taglie piccole e poi ingrandito il PNG con `image-rendering: pixelated`. Pagine e PNG in `tests/g3-pre/` (`t1-*`, `t2t3-*`, `t5t6-*`, `t7-*`, `t10-*`, `t11-*`, `wm-*`).
- Non ho usato il lint di `_build.py` come prova: ho riletto i tracciati con un parser mio (nodi, maniglie, spigoli, bbox, distanza dal centro). I numeri di `lint.txt` di A tornano. Per B non c'è `lint.txt`: i controlli sono dentro `sheet.png`.
- **T1**: 4 distrattori costruiti da me, a 16 e 32 px, fondo chiaro e scuro: S di Helvetica Bold, Futura Bold, Georgia Bold, più un distrattore «vicino» per candidato (per A una S Helvetica con taglio diagonale bianco, per B una S Helvetica con punto tondo sopra). Il test è una valutazione mia di distinguibilità, **non** un test con persone. La posizione del candidato non è stata mescolata davvero (sempre prima: limite).
- **T5/T6**: blur CSS (T5 raggio = 4% del lato a 80/120/160 px; T6 raggio = lato/16 e lato/8 a 32/64/128 px). Le soglie di blur non sono fissate dalle fonti: sono mie, dichiarate.
- **T10**: simulata con una striscia di tab (chiara e scura) a DPR 1 e 2, non un browser reale con favicon vera.
- **T9** (contrasto) escluso, è di F5. I giudizi sono su un nero, senza colore.
- Le basi sono dichiarate non finite. Un esito «da correggere» qui non è un difetto dell'agente che le ha generate: è l'elenco di lavoro per la rifinitura.

## 1. Esiti dei test

Legenda: **passa** / **da correggere** (recuperabile con la rifinitura) / **fallisce** (problema di concetto o di forma, non di rifinitura).

### Candidato A — D5-05 «Crasi»

| Test | Esito | Evidenza |
|---|---|---|
| T1 favicon 16/32 tra 4 distrattori | **da correggere** | A 32 px il segno si riconosce (S con spina a doppia banda), distinto dalle S di font. A 16 px il taglio (1,79 px) diventa due fili grigi: contro la «S con taglio diagonale» costruita da me non si distingue (`t1-A-chiaro-x6.png`, 16 px, terzo e quarto riquadro). A 16 px si riconosce «S con righe», non «questa S». |
| T2 app icon 48/64/128, quadrato e arrotondato | **da correggere** | Zona sicura rispettata (S x 302-722, y 233-791; distanza massima 281 px, cerchio 410). A 48 px il taglio è 1,4 px: nel render resta una riga grigia (`t2t3-A.png`). `costruzione.md` §7 lo ammette e rimanda alla small 32: va fatto. |
| T3 avatar 40/80/160, cerchio e quadrato, chiaro e scuro | **da correggere** | Forma intatta in entrambe le maschere. A 40 px il taglio è appena una linea chiara; a 80/160 funziona. Nessun taglio dalla maschera. |
| T4 monocromo pieno | **passa** | Un solo `<path fill="currentColor">` per file; nessun gradient/opacity/filter/mask/stroke/g/transform/text (grep su tutti i 9 SVG). |
| T5 squint 80-160 px | **passa** | La sagoma S resta (`t5t6-A.png`, riga 1). Il taglio resta visibile come banda. |
| T6 blur 32/64/128 | **da correggere** | A lato/16 la S regge. A lato/8 diventa una macchia larga con un nucleo grigio al posto della spina: la sagoma c'è, ma l'idea (il taglio) è sparita e resta una S pesante e generica. |
| T7 grande formato | **da correggere** | A 900 px (`t7-A.png`) i contorni interni sono irregolari: spalla destra della spina (N3→N4) con gobba, controforma alta con goccia pizzicata a sinistra (N5/N6), controforma bassa asimmetrica. Il taglio è dritto e pulito. Vedi finding A1, A3. |
| T8 safe zone maskable | **passa** | Calcolo da `appicon-1024.svg`: distanza massima dal centro 281 px ≤ 410 (cerchio 40%); bbox nel quadrato 200-824. |
| T10 tab chiara e scura | **da correggere** | Si legge «S con righe»; nella tab non attiva (grigia) le due bande si fondono (`t10-A-2x.png`). Leggibile, ma l'idea non arriva. |
| T11 pixel 16/32 | **da correggere** | Pixel grigi (valori 20-235) sul totale dei pixel non bianchi: 16 px 44%, 24 px 36%, 32 px 30%. Il taglio a pendenza 1:2 / 3:4 non cade sulla griglia: bordi a scaletta. Il terminale alto e il taglio orizzontale stanno sulle righe intere (bene). Vedi `t11-A-x10.png`. |
| Lint vettoriale | **da correggere** | `lint.txt` ok (path 1, chiusi, coordinate intere, niente stroke). Mio controllo: (a) micro-segmento (170,164)→(169,163) di 0,14 u all'uscita del taglio, un residuo di arrotondamento; (b) ai punti (190,164) e (190,154) le maniglie sono oblique (97,9° e 85,6°) su un bordo che dovrebbe essere verticale; (c) maniglie oblique a 36-38° con lunghezze diverse (29/39/42/27) intorno a (135,100) e (105,140): continuità sulla diagonale non G2. |

### Candidato B — D1-04 «SOLİ» / Ṡ

| Test | Esito | Evidenza |
|---|---|---|
| T1 favicon 16/32 tra 4 distrattori | **da correggere** | A 16 e 32 px si riconosce come «S con punto» (punto ben staccato), ma **non si distingue dalla mia S Helvetica con punto** (`t1-B-chiaro-x6.png`, primo e quarto riquadro): la S disegnata è quasi una grottesca neutra. L'unicità sta tutta nel punto, che è generico. A 16 px il segno è piccolo (S 9×10 px, più debole delle S dei distrattori). |
| T2 app icon 48/64/128 | **passa** | Il segno regge in tutte le taglie e in entrambe le forme (`t2t3-B.png`). Bbox reale x 348-676, y 206-776, distanza massima 306 px ≤ 410. **Discrepanza**: `costruzione.md` §6 dichiara y 248-818, i file danno 206-776 (21 px più in alto del centro 512). Margine in alto 6 px dalla zona sicura 200: stretto. |
| T3 avatar | **passa** | Forma intatta in cerchio e quadrato, fondo chiaro e scuro, 40-160 px. A 40 px il punto è piccolo ma staccato. |
| T4 monocromo pieno | **passa** | Come A: un path per file, niente effetti. |
| T5 squint | **passa** | Sagoma S + punto, riconoscibile a tutte e tre le taglie. |
| T6 blur | **da correggere** | A lato/16 regge, il punto resta separato. A lato/8 diventa una macchia verticale in cui il punto si fonde con la S: resta «qualcosa di alto e tondo», non una S. Come A, ma la silhouette alta e stretta è più fragile. |
| T7 grande formato | **da correggere** | Curve pulite a 900 px (`t7-B.png`), nessuna gobba. Difetti: terminali a becco, con la punta a 22° (nodi (686,383) e (274,751)) e angolo a 130° in (274,643) / (686,491). Sono spigoli aguzzi in una forma morbida. |
| T8 safe zone | **passa** | Come sopra: 306 ≤ 410. |
| T10 tab | **passa** | Si legge «ṡ» in tab chiara e scura, a DPR 1 e 2, anche nella tab non attiva (`t10-B-2x.png`). |
| T11 pixel 16/32 | **da correggere** | Grigi 45% a 16 px, 41% a 24, 31% a 32. A 16 px il punto è un ottagono (rende come «*» con spigoli grigi), la S 9×10 px è mezzo pixel fuori centro, le sbarre hanno righe grigie. A 24 e 32 px sta bene. Vedi `t11-B-x10.png`. |
| Lint vettoriale | **passa** | 2 contorni, direzioni ok, coordinate intere, niente effetti. Maniglie oblique solo sui terminali (intenzionali). Un'avvertenza: nelle small ci sono maniglie a lunghezza zero (`k_li = 0`), da ricontrollare nell'editor. |

### Wordmark e lockup (prove `wm-A-x3.png`, `wm-B-x3.png`)

| | A «Soli» | B «SOLİ» |
|---|---|---|
| 48 px | **passa**: taglio S+o visibile, «Soli» si legge | **passa** |
| 20-24 px | **da correggere**: il taglio nella o diventa un filo grigio e la o si legge come «e» o «θ»; S come «S con righe» | **da correggere**: la İ puntata e grossa si legge «SOLi» (misto); la coppia L-I (1,5 u) tiene, ma «Li» |
| 16 px | **fallisce** come wordmark: non c'è un secondo master (già in `costruzione.md` §7) | **da correggere**: leggibile ma pesa |
| lockup | S compare due volte («S Soli»): struttura DA-008, ma la ripetizione è visibile | Anche il punto compare due volte («Ṡ SOLİ»): idem |

## 2. Griglia dei 7 criteri di Rand (1-3)

Punteggio inferenziale [I] sulla base costruita; nessun criterio a 1 → non blocca G3.

| Criterio | A | B |
|---|---|---|
| Distintività | **2**. Il taglio che nasce cieco e piega una volta è proprio. Ma a 16-32 px si legge «S con righe» e la spina a due bande avvicina SolidJS (C12). | **2, al limite dell'1**. La S è quasi una grottesca generica; il punto è l'unico elemento e si confonde col mio distrattore Helvetica+punto. Distingue solo la proporzione del punto (4/3 dell'asta). |
| Visibilità (a distanza e in piccolo) | **2**. Silhouette solida, ma il taglio sparisce sotto i 24 px e a blur forte. | **3**. Silhouette pulita, punto staccato, regge da 16 a 1024 px. |
| Usabilità (un colore, ogni taglia, ogni fondo) | **2**. Monocromo ok; servono master dedicati per wordmark < 24 px e app icon ≤ 48 px. | **3**. Tutto monocromo e scalabile; wordmark piccolo da verificare. |
| Memorabilità | **2**. Descrivibile in una frase («S con un taglio che piega»), ma lo stile ricorda tagli da stencil e S barrate in genere. | **2**. «S col punto» è facile da ricordare, ma facile anche da confondere con altre S puntate. |
| Universalità | **2**. La S «barrata» ha anche una lettura di «cancellato» e di «$» (M8): rischio non nullo. | **2**. Ṡ e İ sono lettere reali (turco, maltese ecc.); «SOLİ» vs «SOLi» a caratteri misti. |
| Durabilità | **2**. Il taglio è una scelta da stencil; l'invecchiamento dipende da quanto resta personale. | **3**. Grottesca con punto: stabile, nessun effetto. |
| Atemporalità | **2**. | **2**. Il punto sopra la lettera ha un sapore da marchio tech anni 2010-2020. |

## 3. Cliché e letture errate sulla forma costruita

| Rischio | A | B |
|---|---|---|
| M8 «$» / S barrata | **Peggiorato dalla bozza**. La correzione G2 chiedeva che il taglio non attraversasse la S «da parte a parte in diagonale». Qui nasce cieco ma percorre **tutta la spina in diagonale e esce a destra**: a 24-48 px si legge come S con una barra obliqua, non come «S che incontra oli». Nel wordmark, la parte che dice «crasi» (il filo nella o) è la prima a sparire. | — |
| C12 (SolidJS, S a lastre) | **Peggiorato**. Con taglio 1 u e pareti 2+2, la spina è due bande parallele nere: «lastre» a 24-96 px. Lo segnala già `costruzione.md` §5.2; la prova lo conferma. | — |
| C13 (Project Soli) | Grafia «Soli» + taglio retto: distanza ok per il taglio, ma resta il nome identico. | Grafia SOLİ (tutto maiuscolo): più lontana da C13. |
| C11 (primitiva accanto a lettera neutra) | — | **Nuovo rischio, non risolto**: la S ridisegnata è quasi neutra e il punto è una primitiva separata. G2 aveva scartato D1-01 per C11; B si salva solo se la S è davvero propria. Oggi non lo è abbastanza. |
| S1 (corporate freddo) | non presente | **Peggiorato**: «SOLİ» in quattro maiuscole pesanti, senza altro, ha il tono da banca/assicurazione (`costruzione.md` §4.4 lo ammette: «resta istituzionale»). |
| M6 / M5 (SOLL, SOIL, soll) | M2/M5 ok: l è più alta di i, punto staccato. | M6 mitigato dal punto; **nuovo**: «SOLi» misto a 16-24 px, aggravato dal punto grosso. |
| Lettura «s accentata» | — | Accettata in G2; confermata dai miei render, non una lettura errata. |
| S barrata come «cancellato» (semantica) | **Nuovo**: nel testo una lettera barrata significa «eliminato». Per un marchio personale è una connotazione da non lasciare in giro. | — |

## 4. Coerenza fra le tre forme e con il brief

**A.** Il monogramma è la S del wordmark (stessa *u*, stessi archi, stesso taglio): **coerente**. Il taglio nel monogramma esce a destra; nel wordmark prosegue nella o: la logica regge. Il lockup ripete la S; il lockup verticale funziona. Al brief: *solido* sì (fianchi 4 u), *preciso* sì (taglio retto, un solo spigolo), *accento personale* sì (crasi). Rischi: il segno si legge come tecnico/industriale più che «personale e curioso»; il taglio diagonale lungo è più che «un solo accento»: occupa metà del monogramma.

**B.** Il monogramma è un estratto del wordmark (stesse funzioni `glyph_S` e `dot`, S di 468 unità identica; verificato sui nodi): **coerente**. Il lockup orizzontale è equilibrato; il verticale è ok. Al brief: *solido* e *preciso* sì; *accento personale/curioso* è la sola il punto; *non corporate freddo* è il punto debole (SOLİ). Il punto ripetuto nel lockup (S-punto + İ-punto) è per costruzione, ma dà due accenti vicini (T3 borderline in lockup).

## 5. Finding ordinati per gravità

### Gravi

**A1 — Il taglio si legge come S barrata e la spina come due lastre (A, `mark.svg`, `wordmark.svg`; nodi S0, N4, N11, F).**
- Perché: M8 e C12 della scheda `misreading.md`/`cliche.md`; Rand: distintività e universalità.
- Evidenza: `t1-A-chiaro-x6.png`, `t11-A-x10.png`, `t10-A-2x.png`.
- Correzione: il rischio è di concetto, non di nodo. Prima di rifinire, decidere (con il test di lettura mescolato e almeno una persona non tecnica) se «S + taglio lungo» regge. Nella rifinitura: accorciare il taglio nel monogramma (inizio cieco S0 più verso il centro, ora a (3,4;11,7) u) così che la spina resti una massa con una fessura e non due bande; provare la variante con taglio solo orizzontale-piegato vicino al fianco destro (la «piega» come unico gesto, senza il tratto lungo) e confrontare.

**B1 — La S non è abbastanza propria: Ṡ = grottesca + punto (B, `mark.svg`, `wordmark.svg`; S, nodi spina L_o → R_i').**
- Perché: C11 e Rand: distintività; è il rischio che G2 aveva già segnalato come «limite» (D1-04, G2.6).
- Evidenza: `t1-B-chiaro-x6.png` (16 e 32 px) e `t7-B.png`: la S è quasi Arial/Helvetica con terminali verticali.
- Correzione: dare alla S una decisione sua e visibile, che regga a 16 px: es. terminali con inclinazione diversa da quella della spina, spina più piatta o più ripida, un'apertura più larga a un solo lato. Poi misurare di nuovo contro la S Helvetica+punto. Provare anche punto 3,5 / 4,5 u (`costruzione.md` §7.8) ma la leva non basta da sola.

**B2 — «SOLİ» come blocco di maiuscole pesanti ha il tono S1 (B, `wordmark.svg`).**
- Perché: S1 corporate freddo; brief «da evitare». Con la İ a caratteri misti si somma la lettura «SOLi».
- Correzione: aumentare il contrasto tra le lettere (O più tonda dei fianchi, L più stretta ancora), allentare il peso (V/H 0,214 → provare 0,19) o decidere la grafia minuscola; GAP-023 resta aperto, serve la decisione dell'autore prima di rifinire il wordmark.

### Medi

**A2 — Il taglio è sotto 1,5 px nel wordmark (< 24 px) e nell'app icon (≤ 48 px) (A).** Rand: usabilità; T2, wordmark 20-24 px (`wm-A-x3.png`). Correzione: il secondo master del wordmark piccolo (k = 1,5 u, S|o 1,8 u) e app icon ≤ 48 da `mark-small-32.svg` in negativo, come già in `costruzione.md` §7; farli ora, non in F5. Nel wordmark piccolo la o con filo si legge «e»: alzare il taglio nella o o fermarlo prima.

**A3 — Contorni interni irregolari a grande formato (A, `mark.svg`, nodi N3→N4 spalla destra, N5/N6 controforma alta, N10→N11).** Rand: durabilità; T7. Evidenza `t7-A.png`. Correzione: bilanciare le maniglie a mano (le tensioni uniformi 0,50-0,58 generano gobbe); portare le maniglie a una continuità G2 con il pettine di curvatura; allungare le maniglie oblique 36° a lunghezze uguali (ora 27-42).

**A4 — Micro-segmento all'uscita del taglio e maniglie oblique sul bordo destro (A, `mark.svg`, punti (170,164)→(169,163), (190,164), (190,154)).** Lint vettoriale (nodi sugli estremi, nessun segmento inutile). Correzione: cancellare il segmento di 0,14 u (unire (170,164) e (81,97) con una sola retta, ricalcolando la pendenza), rimettere le maniglie dell'estremo destro verticali.

**A5 — T11 a 16 px: il taglio non cade sulla griglia (A, `mark-small-16.svg`).** Evidenza `t11-A-x10.png`. Correzione: provare un taglio verticale a 2 px su una colonna intera con la piega a 45° netta (1 pixel per riga), invece della pendenza 1:2; oppure togliere il taglio a 16 px e tenere solo la piega orizzontale (decisione dell'autore: perde il concetto ma diventa nitido).

**B3 — Terminali a becco con punta a 22° (B, `mark.svg`, nodi (686,383), (274,751); angoli 130° in (274,643) e (686,491)).** Lint/stile: spigoli aguzzi che a 16 px diventano punte grigie. Correzione: portare l'angolo del terminale vicino a 90° (inclinare la maniglia di arrivo, ora 62,7° e 40,2°) o raccordare di 1-2 u di raggio; tenere il taglio verticale.

**B4 — T1/T11 a 16 px: S piccola, punto ottagonale, mezzo pixel fuori centro (B, `mark-small-16.svg`).** Evidenza `t11-B-x10.png`. Correzione: allargare la S a 10 px (x 3-13) con punto da 4 px su asse intero (spostare tutto di 0,5 px: il segno pesa più degli altri a quella taglia), oppure punto quadrato 3×3 con angoli tagliati a 1 pixel. Controllare dopo con T1.

**B5 — Numeri di `costruzione.md` §6 non coincidono con i file (B, `appicon-1024.svg`).** Dichiarato «x 348-676, y 248-818», reale y 206-776; centro del bbox 21 px sopra il centro. Correzione: aggiornare la pagina e valutare se spostare il segno di 15-20 px in basso: il margine alto dalla zona sicura è 6 px.

### Minori

- **A6** — Lockup con S doppia («S Soli»): provare la variante del §7 di `costruzione.md` (monogramma più grande, wordmark senza spazio aggiuntivo) o un lockup con solo wordmark.
- **A7** — Controllare la differenza di pendenza tra il master (3:4) e la small 16 (1:2): scelta dichiarata; basta tenerla in nota per G3 formale.
- **B6** — Maniglie a lunghezza zero nelle small: verificare che l'editor non le segnali.
- **B7** — L–I a 20 px: «Li». Provare luce 1,7 u.
- **B8** — `lint.txt` assente per B: aggiungerlo, per simmetria con A.

## 6. Raccomandazione

**Portare avanti entrambi, con una condizione ciascuno, oppure una sola via se l'autore ha poco tempo: B.**

Motivi:

- **B** ha una forma tecnicamente pulita (T2, T3, T4, T5, T8, T10, lint passano) e i difetti sono di rifinitura (terminali, small 16). Il rischio è di **concetto**: la S non è ancora propria (B1) e il wordmark in maiuscolo pesa (B2). Condizione: nella rifinitura la S deve guadagnare un tratto riconoscibile, e va ritestata contro la S Helvetica+punto.
- **A** ha l'idea più propria (la crasi), ma la forma costruita la tradisce: il taglio lungo e diagonale porta M8 e C12, e sparisce proprio nelle taglie piccole (T1, T2, T11, wordmark < 24 px). Il G2 aveva ammesso questo rischio. Condizione: prima di investire nella rifinitura nodo per nodo, provare la versione con taglio più corto o con la sola piega (A1) e rifare il test di lettura mescolato con almeno una persona non tecnica. Se anche così «S barrata» ricompare, A va fermato.
- Non va fermato nessuno ora: nessun criterio di Rand è a 1 e i problemi sono tutti correggibili o testabili. Il G3 formale si farà sul master rifinito.

## 7. Elenco delle correzioni per l'autore (ordine di lavoro)

**A**
1. Decidere il taglio: accorciare o ridurre alla sola piega (A1), poi rifare lettura mescolata.
2. Bilanciare a mano N3→N4, N5/N6, N10→N11 (A3).
3. Eliminare il micro-segmento (170,164)→(169,163) e raddrizzare le maniglie in (190,164)/(190,154) (A4).
4. Master piccolo del wordmark (k 1,5 u) e app icon ≤ 48 da `mark-small-32.svg` (A2).
5. Ridisegnare il taglio della small 16 sulla griglia (A5).
6. Decidere il lockup senza S doppia (A6).

**B**
1. Dare alla S un tratto proprio e rimisurare T1 contro S Helvetica+punto (B1).
2. Decidere la grafia (GAP-023) e il peso del wordmark (B2).
3. Smussare i terminali a becco (B3).
4. Ridisegnare la small 16: S più larga, punto su asse intero (B4).
5. Correggere `costruzione.md` §6 e ricentrare l'app icon (B5).
6. Aggiungere `lint.txt`, controllare le maniglie nulle, luce L–I a 20 px (B6-B8).

## 8. Limiti di questa pre-revisione

- T1 senza persone e senza mescolare la posizione del candidato; T10 simulata; T6 con soglie di blur mie.
- Punteggio di Rand inferenziale; nessuna ricerca di anteriorità (F4).
- Non ho misurato B su un monitor 1× reale: le valutazioni sui pixel vengono dal raster di Chromium headless.
- Il test di lettura resta di 1 persona (`misreading-risultati.md`): le conclusioni su M8, C12, C11 sono giudizio mio, da confermare in F4.
