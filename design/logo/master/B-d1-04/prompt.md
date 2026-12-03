---
title: Master B (D1-04) — prompt e passaggi
fase: F3
scopo: conservare prompt, output e passaggi dell'IA in git (brief §E.2)
created: 2026-12-03
---

# Master B — prompt e passaggi

Questa base di costruzione l'ha prodotta un agente IA (Claude Code, sotto-agente) su incarico della sessione
principale. **Non è il master definitivo**: l'autore lo rifinisce a mano (brief §E.1).

## Prompt ricevuto (integrale)

> Lavori nel repo /Users/simone.olivieri/Documents/Personal/Repos/solids (in italiano, per file e risposta). Progetto: nuovo logo del marchio personale «soli» (crasi di **S**imone + **Oli**vieri), tre forme di un solo segno: wordmark, monogramma, lockup monogramma+wordmark. Siamo in F3 (costruzione del master) del protocollo `.claude/skills/logo-creation-protocol.md` (leggi §F3 e §Gate G3). Brief: `design/logo/brief.md` (leggi §E: il master finale lo rifinisce a mano l'autore; tu produci la **base di costruzione**, non il master definitivo — scrivilo così nei file).
>
> **Il tuo candidato: B = D1-04 «SOLİ» / Ṡ.** Wordmark maiuscolo in cui la I porta un punto tondo; monogramma Ṡ: la S con il punto centrato sopra, simmetrico. Personalità «stabile con un accento»: il punto è l'unico accento. Fonti da leggere:
> - `design/logo/exploration/02-direzioni/D1-punto/` (note.md riga 04, `_gen.py`/`_lib.py` per il metodo, d1-04-*.svg, sheet.png)
> - `design/logo/tests/g2-revisione.md` §«Candidato B» (5 correzioni da fare in F3: distintività da costruire nel disegno — S propria, proporzione e posizione del punto; il punto del mark deve essere lo stesso della I (stessa u, stessa distanza) così il mark è un estratto del wordmark; verificare «SOLi» misto e «İ» turca; Archivo maiuscolo largo rischia il «corporate freddo» che il brief vieta; gesto di D1-05 solo senza raddoppiare l'accento). Applicale tutte, motivando.
> - `design/logo/research/cliche.md`, `design/logo/research/misreading.md` (M1-M8)
> - `wiki/concepts/logo-costruzione-geometrica-vettoriale.md`, `wiki/concepts/logo-responsive-varianti-favicon.md`, `wiki/concepts/logo-logotipo-tipografia.md`
> - `design/logo/tests/misreading-risultati.md` (test di lettura: a 16 px il mark è stato letto «s accentata»: il punto si legge come diacritico. Valuta se contrastarlo col disegno — proporzione, distanza — o accettarlo, motivando)
>
> **Cosa produrre in `design/logo/master/B-d1-04/`** (crea la cartella; non toccare altro fuori da essa, non modificare `src/` né `registry/`):
> 1. `wordmark.svg`, `mark.svg` (viewBox quadrato), `mark-small-16.svg`, `mark-small-24.svg`, `mark-small-32.svg` (ridisegnati, non ridotti: viewBox 0 0 16 16 ecc., coordinate intere, tratti ispessiti, punto staccato dalla S anche a 16 px con almeno 1 px di luce), `appicon-1024.svg` (segno nella zona sicura ≈61%, verifica anche cerchio di raggio 40%), `lockup.svg` (mark + wordmark, spaziatura in multipli di u).
>    Tutti: un solo `<path fill="currentColor">` per file se possibile, nessuno stroke/mask/clipPath, path chiusi, sovrapposizioni rimosse (skia-pathops), direzioni coerenti (esterni antiorari, interni orari), nodi sugli estremi, pochi nodi, coordinate arrotondate (interi nel master grande su griglia in u).
> 2. `costruzione.md`: unità base *u* dichiarata (es. 1/24 del lato del monogramma) e tutte le misure in u (spessore aste, diametro e posizione del punto, luce punto-lettera, spaziature, kerning ottico manuale per coppia — in maiuscolo la spaziatura conta molto); carattere di partenza e **ogni modifica con la sua ragione concettuale** (la S va ridisegnata, non presa dal font; il brief vieta di lasciare il font quasi intatto); come hai risolto ciascuna correzione della revisione; la grafia maiuscola chiuderebbe GAP-023: proponi, l'autore decide; elenco nodi/punti che l'autore deve rivedere a mano.
> 3. `correzioni-ottiche.md`: overshoot dei tondi (O, punto), orizzontali vs verticali, giunzioni, centratura ottica del mark (S + punto: il baricentro ottico non è quello geometrico); valori e motivo.
> 4. `_build.py`: script riproducibile che genera tutti gli SVG da parametri espliciti (niente ricalco automatico di raster). Puoi partire dai tracciati del font, ma i punti che modifichi vanno definiti esplicitamente.
> 5. `sheet.html` + `sheet.png`: foglio con griglia di costruzione quotata (u), wordmark 48/20 px, mark 96/32/16 px, small 16/24/32 al 100% e ingrandite ×8 con griglia pixel, app icon con zona sicura e cerchio 40%, avatar in maschera circolare, nero su bianco e bianco su nero. Guardalo davvero (leggi il PNG) e correggi prima di finire.
> 6. `prompt.md`: questo prompt e i passaggi principali (il brief chiede di conservare i prompt in git).
>
> Strumenti: Python venv con fonttools, uharfbuzz, skia-pathops (usa `-I`). Font OFL variabili in `.../scratchpad/fonts/` (Inter, DMSans, IBMPlexSans, Archivo, Manrope, SpaceGrotesk). Helper `design/logo/exploration/_tools/word2svg.py`. Screenshot: chrome-headless-shell `--headless --disable-gpu --window-size=W,H --screenshot=OUT.png file://...` (macOS: niente `timeout`). Solo nero, niente colore (il colore è F5).
>
> Non fare auto-valutazione da gate: la verifica G3 la fa un revisore separato dopo. Non fare commit. Nella risposta finale (breve): file prodotti, decisioni prese con motivo (grafia, S ridisegnata, punto, u), punti aperti e cosa l'autore deve ritoccare a mano.

(Percorsi assoluti del venv e del browser abbreviati qui sopra.)

## Rigenerazione

```sh
cd design/logo/master/B-d1-04
<venv>/bin/python -I _build.py          # SVG + sheet.html, stampa i controlli (nodi, interi, zona sicura)
<chrome-headless-shell> --headless --disable-gpu --hide-scrollbars --virtual-time-budget=3000 \
  --window-size=1600,2760 --screenshot=sheet.png file://$PWD/sheet.html
```

`--virtual-time-budget` serve a far completare il disegno dei canvas «raster ×8» prima dello screenshot.
`_build.py --no-sheet` genera solo gli SVG.

## Passaggi principali (cosa è stato fatto e corretto)

1. **Letture**: protocollo F3/G3, brief, note e metodo di D1, revisione G2 del candidato B, cliché, letture errate,
   risultati del test di lettura, tre pagine wiki sulla costruzione. Misure di Archivo 700 (larghezza 100) con
   fontTools: asta/maiuscole 0.217, overshoot 1.75%, larghezze di S, O, L e I. Sono il riferimento di proporzioni.
2. **Scelta della u**: 1/24 del monogramma, 40 unità. H = 14 u, asta 3 u, punto 4 u, luce 2 u. Il monogramma
   (S + punto) sta in 20.35 u dei 24.
3. **S ridisegnata da zero** (nodi espliciti in `S_contour`), in tre giri guardando un'anteprima con nodi e maniglie
   accanto alla S di Archivo:
   - giro 1: spina con un nodo nel mezzo e angolo fisso. Le giunzioni con le pance facevano gobbe.
   - giro 2: spina come **una sola curva** fra due estremi (12 nodi in tutto). Forma pulita, ma il contropunzone
     alto aveva un angolo squadrato.
   - giro 3: la misura automatica dello spessore ha mostrato una **spina di 20 unità** (quasi un filo). Esplorati
     i parametri con lo script, scelte le maniglie 160/64 e l'estremo interno a 424: spina di 119 (2.98 u).
4. **O, L, I e punto** costruiti su griglia. L accorciata (8.8 u) e luce L–I ridotta (1.5 u) dopo l'anteprima,
   perché la I si staccava.
5. **Small**: stessa funzione della S con parametri interi per 16, 24 e 32.
   - Primo giro a 16 px: spina auto-intersecante (spessore negativo). Corretto.
   - Spessori delle spine cercati con una ricerca sui parametri interi (obiettivo 2.3 / 3.3 / 4.4 px), scartando le
     soluzioni con spina orizzontale (lettura «5», M4) e quelle con la pancia a punta.
   - Punto: ottagono a 16 px, cerchi a maniglie intere a 24 e 32 px.
   - skia riduceva a quadratica la cubica del punto a 32 px: lo script la rialza a cubica.
6. **Uscita**: unione e sottrazione con skia-pathops, contorni orientati (esterni antiorari, interni orari in
   coordinate y-su). Controlli automatici stampati dallo script e nel foglio: numero di nodi, coordinate non intere
   (zero ovunque), estremi senza nodo (zero), zona sicura 61% e cerchio 40% dell'app icon.
7. **Foglio**: letto il PNG a ogni giro. Correzioni fatte dopo averlo guardato:
   - etichette di overshoot sovrapposte, spostate a sinistra;
   - app icon fuori zona sicura di 3 px dopo l'ispessimento della spina: scala da 0.72 a 0.70;
   - lockup orizzontale con il segno sotto la base: allineamento sulla linea mediana;
   - lockup verticale troppo stretto: luce da 8 a 10 u.

Nessun ricalco di raster. Nessun tracciato del font nei file finali. Il carattere serve solo come riferimento
di misura.
