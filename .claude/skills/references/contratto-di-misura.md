# Contratto di misura: quando un oracolo dice qualcosa della build

Ambito: regola unica per ogni protocollo che giudica una superficie con una misura: visual oracle, functional
oracle, revisione UX/UI, prototipo, Kowalski, conformance check, guida di design review. I protocolli la
richiamano per numero («contratto §4»), senza copiarla (EP-120, TSK-1180).

Nasce da EP-118: 25 errori di misura documentati in sei giorni, cioè strumenti che dicevano il falso
(`analytics/sessioni-studio/2026-11-25-ep118-dossier.md` §5). Ogni regola porta la sua fonte.

## Le regole

**§1 — Esiti.** Ogni riga di un oracolo ha uno di quattro esiti: `pass`, `fail`, `non_applicabile`,
`informativo`. `non_applicabile` (selettore assente, ramo non esercitato) e un test saltato **non sono pass**.
L'esito riporta il conteggio dei `non_applicabile` e dei saltati; un verde senza quel conteggio non si cita.
Fonte: gli oracoli della plancia precedente (`tools/a11y/oracoli/lib.js`, tolti con quella plancia in
EP-129, TSK-1386); `ci-locale.sh` del 25/11, PASS con 166 test visivi saltati.

**§2 — Prova per mutazione.** Un oracolo vale solo se è verde senza il difetto e **rosso con il difetto
iniettato**. La mutazione si applica davvero (una pagina che riscrive l'elemento la cancella in silenzio: va
riapplicata), resta applicata per tutta la misura e sta nel dominio di ciò che l'oracolo legge. Le mutazioni
sono versionate e si lanciano per nome: oggi `tests/visual/test_next_mutations.py` (una riga del sorgente
cambiata, bundle ricostruito, che fallisce se la riga non c'è più) e `tests/visual/next_boundary_mutations.mjs`; un
nome sconosciuto è un errore, non un lancio pulito. La cartella `tools/a11y/oracoli/mutazioni/` con `--muta=<nome>`
è stata tolta con la plancia precedente (EP-129, TSK-1386). Fonte: TSK-1175, TSK-1127 AC8.

**§3 — Guardia di precondizione.** La prova dimostra di aver provocato il caso che giudica: la caduta del
canale è avvenuta, il riquadro era aperto, i dati sono cambiati fra due letture. Un'azione che non cambia
nulla rende la riga «a vuoto», non `pass`. Fonte: TSK-1145 (guardia verde 3/3 perché i fatti non cambiavano),
TSK-1174 (precondizione «riquadro aperto»).

**§4 — I dati di prova accendono la funzione misurata.** Prima del giudizio una sonda verifica che la funzione
sia accesa e abbia contenuto (l'endpoint risponde `ok`, l'elemento esiste e ha uno stato). L'esistenza del file
della fixture non basta. Fixture spenta → `non_applicabile` dichiarato, mai un verde o un rosso.
Fonte: TSK-1128, la radice di `tests/visual/_served_states.py` (tolto con la plancia precedente, EP-129)
con il Grafo spento (l'intera colonna `grafo-wiki` aveva misurato un pannello vuoto).

**§5 — Attesa: segnale, non tempo.** Si aspetta, in quest'ordine:
1. il segnale di pronto della superficie (`html[data-pronto]`);
2. il segnale della regione misurata (`data-pronto-<regione>` o lo stato del pannello);
3. il contenuto fermo per N letture consecutive uguali, con un tetto.
Mai un'attesa fissa (`waitForTimeout`, `setTimeout`, `wait_ms`) come condizione. Allo scadere del tetto
l'esito porta `stabile: false`, dichiarato. Una pagina che si completa a ondate (fatti a 3 s e a 8 s) chiude
in anticipo un «DOM fermo per 1000 ms». Fonte: proposta di revisione §5.1 (cinque regole diverse);
memoria «pagina a ondate» del 23/11; V3 da 4-5 su 7 a 7 su 7 solo con l'attesa del segnale (TSK-1099).

**§6 — Identità e visibilità.** Un elemento si riconosce con una chiave strutturale (id, attributo `data-*`),
**mai con testo che porta dati vivi**. Si misura il contenuto, non il contenitore. Visibile vuol dire
`checkVisibility()`: il contenuto di un `<details>` chiuso ha riquadri reali ma non si vede.
Fonte: seconda passata di TSK-1130 (12 NO falsi su 14 con la chiave sul testo del sommario; 6 foglie
«ritagliate» false a 1920; A8f misurato al 86 % contro il 29 % reale).

**§7 — Stato dei dati e rami.** L'oracolo conosce lo stato dei dati che giudica (`--stato-dati=` o la prima
parola di `--stato`) e applica la regola di quello stato. Un ramo che i dati disponibili non esercitano è
«non osservabile», dichiarato. Fonte: TSK-1175 (G6 e V7 in `guasta` con un ramo morto, giudicati con la regola
di `riposo`).

**§8 — Criterio adattato solo per misura.** Un criterio si cambia solo con un comando che mostra perché il
criterio originale non si applica, e il comando va scritto nell'esito. Il verdetto ha due forme distinte:
`conditional-loop` (difetti da correggere, si rilancia) e `conditional-chiuso` (chiuso con condizioni elencate e
accettate da chi coordina). Fonte: TSK-1175 (V7 sulla fonte dei gate, misurato con `/api/state`); TSK-1130
chiusa conditional con due condizioni.

**§9 — Quando misurare (gate proporzionato).**

| Che cosa cambia | Che cosa si misura |
|---|---|
| un oracolo nuovo, o la superficie che misura | la prova per mutazione (§2), una volta |
| un TSK di codice | i test dei file toccati, più il test nuovo |
| solo documenti, kanban, deliverable | controllo rapido (lint, sintassi) |
| la consegna di un'epica | una suite completa, con i test visivi in strict e zero saltati |
| una rilettura dopo una correzione | solo le righe che erano NO, un lancio per riga |

Una misura esplorativa si fa solo se la causa è ignota **e** la misura decide che cosa correggere. Un NO si
classifica (difetto della build o della misura) con **un** comando che distingue i due casi, prima di
diventare un TSK. Fonte: invarianti 21-22 del protocollo di analisi funzionale; 25/11, quota dei commit di
verifica al 46 %.

**§10 — Ambiente.**
- Playwright si risolve dalla cartella di lavoro: in un worktree senza `node_modules` i test si saltano in
  silenzio. `FACTORY_STRICT_VISUAL=1` trasforma quei salti in fallimenti.
- Il carico della macchina si registra accanto all'esito: una soglia di tempo sotto carico non è un difetto.
- I grezzi non si sovrascrivono: ogni passata ha il suo prefisso.
- Due lanci su interpreti diversi si dichiarano come tali.

Fonte: memoria «il worktree spegne le misure»; seconda passata di TSK-1130 (grezzi sovrascritti);
TSK-1128 (Python 3.15 e 3.12).

## Matrice minima di viewport

Se il TSK non ne dichiara un'altra: 320, 375 con testo al 200 %, 1280 e la larghezza più grande supportata.
Fonte: A8j (TSK-1179, sorvegliato solo da una sonda costruita apposta).

## Che cosa questo contratto non garantisce

Non dice che la superficie sia accessibile né usabile: dice solo che un esito, verde o rosso, riguarda la build e
non la misura. La validazione con persone resta fuori.
