---
title: Candidato A — D5-05 «Crasi», prompt e passaggi (F3)
fase: F3
stato: registro del contributo IA (brief §E.2)
created: 2026-12-03
---

# Prompt e passaggi — base del master, candidato A

Conservato in git come chiede il brief (§E.2), per documentare cosa ha prodotto l'IA e cosa resta all'autore.

## Prompt (testo integrale del compito affidato all'agente)

> Lavori nel repo solids (in italiano, per file e risposta). Progetto: nuovo logo del marchio personale «soli»
> (crasi di **S**imone + **Oli**vieri), tre forme di un solo segno: wordmark, monogramma, lockup
> monogramma+wordmark. Siamo in F3 (costruzione del master) del protocollo
> `.claude/skills/logo-creation-protocol.md` (leggi §F3 e §Gate G3). Brief: `design/logo/brief.md` (leggi §E:
> il master finale lo rifinisce a mano l'autore; tu produci la **base di costruzione**, non il master
> definitivo — scrivilo così nei file).
>
> **Il tuo candidato: A = D5-05 «Crasi».** Un solo taglio continuo a spessore costante: nella S scende lungo
> la spina, alla giunzione S|oli piega una volta e prosegue orizzontale attraverso o, l, i. La piega è l'unico
> accento. Monogramma = la S con lo stesso taglio. Fonti da leggere:
> - `design/logo/exploration/02-direzioni/D5-intaglio/` (note.md riga 05, `_gen.py` per il metodo,
>   d5-05-*.svg, sheet.png)
> - `design/logo/tests/g2-revisione.md` §«Candidato A» (6 correzioni da fare in F3: «$»/S barrata, distanza da
>   SolidJS C12, grafia Soli vs soli e Project Soli C13, taglio ≥1,5 px a 16 px, taglio al massimo su due
>   lettere nel wordmark... leggi e applica tutte, motivando)
> - `design/logo/research/cliche.md`, `design/logo/research/misreading.md` (M1-M8)
> - `wiki/concepts/logo-costruzione-geometrica-vettoriale.md`, `wiki/concepts/logo-responsive-varianti-favicon.md`,
>   `wiki/concepts/logo-logotipo-tipografia.md`
> - `design/logo/tests/misreading-risultati.md` (test di lettura: D5-05 letto correttamente, nessun «$»)
>
> Nota sul conflitto: la revisione dice «taglio al massimo su due lettere nel wordmark», il concetto attraversa
> o,l,i. Decidi tu con motivazione scritta (es. il taglio è uno solo e continuo, non una serie), oppure proponi
> due varianti del wordmark.
>
> **Cosa produrre in `design/logo/master/A-d5-05/`** (crea la cartella; non toccare altro fuori da essa, non
> modificare `src/` né `registry/`):
> 1. `wordmark.svg`, `mark.svg` (viewBox quadrato), `mark-small-16.svg`, `mark-small-24.svg`,
>    `mark-small-32.svg` (ridisegnati, non ridotti: viewBox 0 0 16 16 ecc., coordinate intere, tratti
>    ispessiti, taglio ≥ 1,5 px... valuta tu se a 16 serve 2 px), `appicon-1024.svg` (segno nella zona sicura
>    ≈61%, verifica anche cerchio di raggio 40%), `lockup.svg` (mark + wordmark, spaziatura in multipli di u).
>    Tutti: un solo `<path fill="currentColor">` per file se possibile, nessuno stroke/mask/clipPath, path
>    chiusi, sovrapposizioni rimosse (skia-pathops), direzioni coerenti (esterni antiorari, interni orari),
>    nodi sugli estremi, pochi nodi, coordinate arrotondate (interi nel master grande su griglia in u).
> 2. `costruzione.md`: unità base *u* dichiarata (es. 1/24 del lato del monogramma) e tutte le misure in u
>    (spessore aste, larghezza e posizione del taglio, angolo della spina, raggio, spaziature, kerning ottico
>    manuale per coppia); carattere di partenza e **ogni modifica con la sua ragione concettuale** (brief: il
>    font non può restare quasi intatto); come hai risolto ciascuna delle 6 correzioni della revisione;
>    decisione sulla grafia (Soli/soli) con motivazione (resta aperta GAP-023: proponi, l'autore decide);
>    elenco nodi/punti che l'autore deve rivedere a mano.
> 3. `correzioni-ottiche.md`: overshoot dei tondi (valore scelto), orizzontali vs verticali, giunzioni
>    assottigliate, centratura ottica del mark; valori e motivo.
> 4. `_build.py`: script riproducibile che genera tutti gli SVG da parametri espliciti (niente ricalco
>    automatico di raster). Puoi partire dai tracciati del font come fa `_gen.py` della D5, ma poi i punti che
>    modifichi vanno definiti esplicitamente.
> 5. `sheet.html` + `sheet.png`: foglio con griglia di costruzione quotata (u), wordmark 48/20 px, mark
>    96/32/16 px, small 16/24/32 al 100% e ingrandite ×8 con griglia pixel, app icon con zona sicura e cerchio
>    40%, avatar in maschera circolare, nero su bianco e bianco su nero. Guardalo davvero (leggi il PNG) e
>    correggi prima di finire.
> 6. `prompt.md`: questo prompt e i passaggi principali (il brief chiede di conservare i prompt in git).
>
> Strumenti: Python venv con fonttools, uharfbuzz, skia-pathops; font OFL variabili nello scratchpad; helper
> `design/logo/exploration/_tools/word2svg.py`; screenshot con chrome-headless-shell. Solo nero, niente colore
> (il colore è F5). Non fare auto-valutazione da gate: la verifica G3 la fa un revisore separato dopo. Non fare
> commit.

(Percorsi assoluti locali dello scratchpad omessi.)

## Passaggi principali

1. **Lettura.** Protocollo §F3/§G3, brief §C-§E, note e `_gen.py` di D5, revisione G2 (candidato A),
   cliché C9/C12/C13, letture M1-M8, test G2 di P1, i tre concetti della wiki. Estratti i valori di DM Sans 900
   (altezza maiuscole 700, x 496, aste 150, overshoot 12) come riferimento.
2. **Primo tentativo: spina rettilinea a 3:4 con bordi dritti.** Il taglio era centrato in una spina-lastra
   dritta. Risultato: la S sembrava fatta di due uncini più una lastra diagonale, cioè proprio C12 (SolidJS).
   Scartato.
3. **Secondo tentativo: S con spina curva, taglio curvo lungo la linea mediana** (offset Tiller-Hanson di due
   cubiche). La S migliorava, ma il taglio a «~» si leggeva come un segno gestuale: C13 (Project Soli).
   Scartato; il codice resta in `_build.py` (`cut_mode="curva"`) per confronto.
4. **Scelta: S con spina curva e flesso a 3:4, taglio retto da S0 a F che passa per il centro**, inizio cieco
   dentro la spina, una piega al centro del fianco destro, orizzontale verso la o. Misurate le pareti ai lati
   del taglio (minimo 1,1 u); spostati gli estremi interni delle controforme (N5 a 14,0 u, N12 a 4,0 u) per
   portarle a 1,25 u.
5. **Wordmark in due varianti** (taglio su S+o, proposta; taglio su S+o+l+i, confronto), o/l/i costruite su *u*.
6. **Small.** Primi tentativi con parametri scritti a mano: S deformate e taglio che toccava le controforme
   (a 24 px un pezzo si staccava). Poi: quote riprese dal master in proporzione, spessori ispessiti, taglio a
   vertici interi (2 px), estremo cieco spostato verso il centro, piega su colonna intera, controforma bassa
   abbassata in automatico per tenere la parete. A 16 px la spina passa a 1:2.
7. **App icon e lockup** a scala intera (×3, ×2). Verifica numerica di zona sicura e cerchio 40 % in `lint.txt`.
8. **Foglio.** Tre giri di `sheet.png` letti e corretti: etichette sovrapposte, pagina tagliata, spazio del
   lockup portato da 3 a 4 u, centratura ottica riportata a 0 dopo la prova a −0,1 u.

## Cosa resta all'autore

Vedi `costruzione.md` §8: rifinitura a mano di flessi della spina, estremi interni, inizio e piega del taglio,
terminali, nodi d'uscita nella o, small pixel per pixel, centratura in contesto. Più le decisioni aperte:
grafia (GAP-023), wordmark sotto 24 px, lockup «S Soli».
