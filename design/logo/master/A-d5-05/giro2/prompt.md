---
title: Candidato A — D5-05 «Crasi», giro 2, prompt e passaggi (F3)
fase: F3
stato: registro del contributo IA (brief §E.2)
created: 2026-12-03
---

# Prompt e passaggi — giro 2 del candidato A

Conservato in git come chiede il brief (§E.2), per documentare cosa ha prodotto l'IA e cosa resta all'autore.

## Prompt (testo integrale del compito affidato all'agente)

> Repo /Users/simone.olivieri/Documents/Personal/Repos/solids, in italiano. Logo del marchio personale «soli»
> (crasi Simone + Olivieri), protocollo `.claude/skills/logo-creation-protocol.md` §F3, brief
> `design/logo/brief.md` (§E: produci basi di costruzione, non master; il master lo rifinisce a mano l'autore).
>
> Candidato A = D5-05 «Crasi»: un taglio a spessore costante che lega la S a «oli» con una sola piega. Base
> attuale in `design/logo/master/A-d5-05/` (leggi `costruzione.md`, `correzioni-ottiche.md`, `_build.py`,
> `sheet.png`). La pre-revisione G3 `design/logo/tests/g3-prerevisione.md` (leggi tutto, specie i finding su A
> e §7) dice:
> - il taglio lungo tutta la spina in diagonale fa leggere «S barrata» (M8 in
>   `design/logo/research/misreading.md`) e la spina a due bande avvicina SolidJS (C12 in
>   `design/logo/research/cliche.md`); peggiorato rispetto alla bozza;
> - il taglio sparisce a 16 px (fili grigi) e a 48 px dell'app icon vale 1,4 px; nel wordmark sotto 24 px la
>   o con filo si legge «e»;
> - difetti di forma: gobbe sulla spalla destra N3→N4, controforme irregolari N5/N6, N10→N11, micro-segmento
>   0,14 u all'uscita del taglio, maniglie oblique sul bordo destro.
>
> Condizione del revisore: provare un taglio più corto o la sola piega; se «S barrata» ricompare, A si ferma.
>
> Compito: secondo giro in `design/logo/master/A-d5-05/giro2/` (non modificare i file del primo giro).
> Produci 2-3 varianti, per esempio:
> - A2-corto: taglio breve che non percorre la spina, concentrato sulla giunzione S|o;
> - A2-piega: solo la piega (il gesto d'angolo) come intaglio/tacca, senza la lunga diagonale;
> - una terza a tua scelta se ha una ragione concettuale.
>
> Per ciascuna: wordmark «Soli» (o motiva «soli»), mark 24 u, small 16/24/32 ridisegnate a coordinate intere
> con taglio leggibile (≥ 2 px a 16 se possibile, mai fili grigi), appicon-1024, lockup; correggi anche i
> difetti di forma elencati. Il mark deve restare derivato dal wordmark. Se nessuna variante evita la lettura
> «S barrata» o mantiene il racconto della crasi, scrivilo chiaramente: è un esito valido.
>
> Documenta in `giro2/costruzione.md` (misure in u, ragioni, cosa cambia rispetto al giro 1, rischi residui),
> `giro2/prompt.md` (questo prompt), `giro2/_build.py` riproducibile, `giro2/sheet.html` + `sheet.png` con
> confronto affiancato giro 1 vs varianti a 16/24/32/48/96 px, nero su bianco e bianco su nero, più una riga
> con la S barrata «$» e il logo-lettera generico per confronto. Guarda davvero il PNG e correggi.
>
> Strumenti: venv di scratchpad con fonttools, uharfbuzz, skia-pathops; font in `scratchpad/fonts/`;
> chrome-headless-shell per gli screenshot. Solo nero. Ogni SVG: un path `fill="currentColor"`, nessuno
> stroke/mask/clipPath, sovrapposizioni rimosse, nodi sugli estremi. Niente commit, niente modifiche fuori da
> `giro2/`. Risposta finale breve: varianti, quale proponi e perché, se il rischio «S barrata» è risolto,
> cosa resta all'autore. Elenca anche i path esatti dei mark-small-16 e wordmark di ogni variante (servono
> per il kit di lettura).

## Passaggi principali (cosa ha fatto l'agente, in ordine)

1. Letti `costruzione.md`, `correzioni-ottiche.md`, `_build.py`, `sheet.png` del giro 1, la pre-revisione G3,
   M8 e C12. Ricostruita la S del giro 1 per misurare cosa causava gobbe e gocce (pettine di curvatura).
2. Prima prova: taglio alla quota del giro 1 (4,5-6 u) con tratto diagonale lungo la spina. Le pareti sotto il
   tratto diagonale scendevano a 0,5 u: il tratto finiva sopra la controforma bassa. Spostato il taglio a
   5-6,5 u e la piega a 12,4 u.
3. Provato il fairing automatico delle maniglie (ottimizzazione sulle tensioni): con il vincolo G2 ai flessi
   la S diventava squadrata e la spalla sopra il taglio si appuntiva. Scartato: tensioni scelte a mano sul
   pettine di curvatura (`_build.py`, `TENSIONS`).
4. Spina da 5 u (giro 1) a 4,4 u e poi a 4 u; prova a 1:2 (spina più piatta, scartata: S schiacciata) e
   ritorno a 3:4. Ricerca a griglia di spina, quota del taglio, posizione della piega e lunghezza del tratto:
   con spina 4 u e pareti ≥ 1,2 u il tratto diagonale non può superare circa 1,5-2 u (tabella in
   `costruzione.md` §4).
5. Small: la costruzione parametrica a 16 px rompeva la topologia; ridisegnata la 16 pixel per pixel. Una
   prima versione a pixel si leggeva come «$» (colonna verticale al centro): ridisegnata senza asta centrale.
   24 e 32 derivate dal contorno del master, arrotondate al pixel; tacche su righe e colonne intere.
6. Foglio di confronto e controllo visivo a 1× e ingrandito; correzioni di profondità delle tacche a 24/32 px
   (troppo piccole: un puntino) e della 32 corta (si staccava un pezzo).
