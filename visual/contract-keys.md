---
type: contract
epic: EP-129
story: US-485
task: TSK-1350
created: 2026-12-04
updated: 2026-12-04
status: draft
---

# Mappa delle chiavi della plancia: vecchia (italiano) -> nuova (inglese)

Piano di rinomina per TSK-1351..1356. Derivata dalle **risposte reali** della plancia avviata su una radice
sintetica (e, per le diramazioni che la radice sintetica non raggiunge, sulla radice del repo in sola lettura),
non dalla memoria. Il controllo e' `python3 tools/visual/check_contract_keys.py`: percorre le risposte sintetiche e
fallisce se una chiave servita non ha riga qui.

Questo file e' l'**unico** posto dove le vecchie chiavi possono restare (US-485 AC4): i controlli di grep lo
escludono per nome.

## Come leggere la tabella

- Una sezione per endpoint (`### \`METHOD /percorso\``) o messaggio SSE (`### \`SSE nome\``); le **forme condivise**
  (`### \`shape Nome\``) sono scritte una volta e richiamate con `shape:Nome` nella colonna tipo. Una riga con
  `shape:Nome` a percorso `.x[]` significa «sotto `.x[]` valgono le righe di `shape Nome`»; il percorso `.` e' la radice.
- I percorsi cominciano con `.`; `[]` e' un elemento di array (`.[]` per una forma la cui radice e' un array);
  `{nome}` e' un segmento **il cui nome e' un dato** (vedi regola R3), non una chiave del codice.
- `.in.<chiave>` e' una chiave **in ingresso** (corpo della richiesta o parametro di query), non della risposta.
- Colonna **Tipo**: tipo JSON osservato; `|null` se osservato anche nullo; `es.` elenca valori osservati per i campi
  enumerati (non e' l'elenco completo: i valori restano com'e' scritto, vedi R2 e la sezione Valori).
- Colonna **Consumatori**: etichette dei file che citano la vecchia chiave come parola (`git grep -w`, escluso questo
  file e il verificatore): `BE` produttore Python in `visual/` (esclusi i collettori), `COL` collettori
  `visual/collectors/`, `FE` frontend `visual/static/`, `AP` `voice/review/azioni_pagina.cjs`, `VOICE` altro codice in
  `voice/`, `A11Y` `tools/a11y/`, `TOOLS` altri `tools/`, `T` test (`tests/`, `voice/tests/`); `T:12` = 12 file.
  E' un **sovrainsieme**: una parola comune (`stato`, `fonte`, `id`, `testo`) compare anche fuori dal contratto. Per
  l'elenco dei file di una chiave: `python3 tools/visual/check_contract_keys.py --consumers <chiave-vecchia>`. `-`
  = nessun file la cita (chiave prodotta ma non letta, o dato).
- Colonna **Note**: i dubbi di traduzione sono scritti qui, non decisi in silenzio. Le righe con `dubbio:` sono state
  risolte da TSK-1351 con la regola P5 (nome proposto, salvo errore evidente).
- Colonna **Fatto**: `fatto` = la riga e' stata applicata (server e consumatori servono e leggono solo la chiave nuova);
  vuota = la chiave servita e' ancora quella vecchia. Il verificatore usa la chiave **nuova** per le righe `fatto` e la
  **vecchia** per le altre: una riga non si cancella mai, cambia solo stato. Applicate da TSK-1351: messaggi SSE, `/api/state`,
  forme `Identity`, `Panel`, `Context`, `Reading` e le righe di `/api/voce` che sono lo stesso oggetto di `voice`.
  Applicate da TSK-1353: le forme `Detail` e `Value` (dati dei collettori) e gli elementi di
  `write.current_turn.activity[]`. Righe aggiunte da TSK-1353 per chiavi non osservate sulla radice sintetica (rami rari).
  Le chiavi-dato che sono id di gravita' (`lint.errore`, `lint.avviso`) restano com'e' (R3), a differenza di quanto proposto da TSK-1350.

## Regole

- **R1 - chiavi**: inglese, `snake_case`, come oggi. Le chiavi gia' inglesi restano (`source`, `observed_at`,
  `age_seconds`, `readings`...) e hanno comunque una riga (nuova = vecchia) cosi' il controllo non ha eccezioni.
- **R2 - valori**: i **valori** non si traducono. Restano in italiano gli stati mostrati alle persone (`parola`,
  `titolo`, `descrizione`, `ragione`, `label`, `vuoto`, i testi) **e** gli id enumerati che il frontend confronta
  (`stato`: `letta`/`stantia`/`guasta`/`spenta`/`in_lettura`; `gravita`: `errore`/`avviso`/`info`/`non_osservabile`;
  `phase` del turno; `stato` di `/api/invia`: `in-coda`, `conferma-richiesta`...). US-485 AC2 cambia solo chiavi e
  nomi di tipo/evento: un valore che cambia e' un'altra storia. I valori enumerati sono elencati nella sezione Valori.
- **R3 - chiavi-dato**: un oggetto la cui chiave e' un dato (id di reparto, stato kanban, id di gravita', nome di
  strumento o di file, tipo di pagina, codice di anomalia) non ha una «chiave da tradurre»: la chiave **resta il dato**,
  scritta `{nome}`. Le righe `{department}`, `{status}`, `{severity}`, `{origin}`, `{code}`, `{level}`, `{type}`,
  `{id}` e `{key}` sono questi casi. **Punto aperto P1**: US-485 AC3 («nessuna chiave italiana resta nelle risposte
  servite») va letto come «nessuna chiave **del codice**»; le chiavi-dato italiane (`guasta` in `per_stato`,
  `conoscenza` fra i reparti) restano finche' il valore resta (R2). Alternativa per il maintainer: servire queste mappe
  come array di `{id, ...}` (cambio di forma, non di nome).
- **R4 - messaggi SSE**: cambia il **nome del messaggio** (`event:`) e le chiavi del payload; vedi la tabella dei nomi.
- **R5 - percorsi degli endpoint**: **non cambiano** in questo TSK (US-485 parla di chiavi JSON). `/api/stato-dati`,
  `/api/fatti`, `/api/rilievi`, `/api/grafo/{mappa,ricerca,citazioni,nodo,cerca}`,
  `/coordinamento/vista`, `/api/invia`, `/api/rispondi`, `/api/voce` restano. **Punto aperto P2**: se anche i
  percorsi vanno in inglese serve un'altra tabella (e un alias per i consumatori esterni).
- **R6 - chiavi dei motori**: le chiavi con spazi di `coordinamento` (`chiusi senza esito`, `in attesa di prerequisito`...)
  sono **etichette verbatim del motore** `tools/coordinamento`, non del contratto della plancia: scritte `{label}`;
  si rinominano nel motore o non si rinominano (**punto aperto P3**).


## Nomi dei messaggi SSE

| Nome vecchio | Nome nuovo | Note | Consumatori | Fatto |
|---|---|---|---|---|
| `stato` | `state` | primo messaggio alla connessione: forma di `/api/state` piu' `canale` | BE:7 COL:12 FE:4 VOICE:6 T:52 | fatto |
| `pannello` | `panel` | un riquadro appena letto | BE FE:8 A11Y:4 T:5 | fatto |
| `contorno` | `context` | dubbio: `context`/`frame`/`surroundings`; turno, scrittura, concorrenza, voce | BE FE T:2 | fatto |
| `battito` | `heartbeat` | ogni `HEARTBEAT_S`; il canale caduto si dichiara stantio | BE FE T | fatto |
| `chiusura` | `close` | dubbio: `close`/`closing`/`shutdown`; il server si arresta o il client non tiene il passo | BE FE VOICE T:4 | fatto |

Il nome viaggia nel campo `event:` (`visual/api/events.py`, `format_message(kind, ...)`) e nei `_pubblica(tipo, ...)` di `visual/dashboard.py`; il frontend li ascolta con `addEventListener`. La riga `retry:` e il campo `id:` non cambiano.

## Endpoint coperti

| Endpoint | Metodo | Forma | Sezione |
|---|---|---|---|
| `/api/state` | GET | JSON | GET /api/state |
| `/api/identity` | GET | JSON | GET /api/identity |
| `/api/stato-dati` | GET | JSON | GET /api/stato-dati |
| `/api/fatti` | GET | JSON | GET /api/fatti |
| `/api/grafo/mappa, /ricerca, /citazioni, /nodo, /cerca` | GET | JSON | GET /api/grafo/* |
| `/api/rilievi` | GET | JSON | GET /api/rilievi |
| `/api/rilievi/azione` | POST | JSON | POST /api/rilievi/azione |
| `/coordinamento/vista` | GET | **HTML** (nessuna chiave JSON) | GET /coordinamento/vista |
| `/api/invia` | POST | JSON | POST /api/invia |
| `/api/rispondi` | POST | JSON | POST /api/rispondi |
| `/api/voce` | POST | JSON | POST /api/voce |
| `/api/eventi` | GET | SSE | SSE * |
| `/healthz` | GET | testo `ok` (nessuna chiave) | - |

### `GET /api/state`

Stato completo. `panels[]` e' una forma condivisa con `SSE pannello` e `SSE stato`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | shape:Context | - | radice: `observed_at`, `concorrenza`, `scrittura`, `turn`, `voce` | fatto |
| `.identity` | `.identity` | shape:Identity | BE:4 FE T:10 |  | fatto |
| `.panels[]` | `.panels[]` | shape:Panel | BE:4 FE:12 A11Y T:17 |  | fatto |

### `GET /api/identity`

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | shape:Identity | - |  | fatto |

### `GET /api/stato-dati`

Una riga per fonte con stato esplicito. `righe[].valori[]` e' una lettura (`shape Reading`).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.fonti` | `.sources` | int | BE:9 COL:4 FE:17 VOICE A11Y:5 T:23 |  | fatto |
| `.gruppi[]` | `.groups[]` | array<object> | BE:3 COL FE:12 A11Y:3 T:11 |  | fatto |
| `.gruppi[].domanda` | `.groups[].question` | string | BE:5 COL:2 FE:8 VOICE:4 A11Y T:15 |  | fatto |
| `.gruppi[].id` | `.groups[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.gruppi[].titolo` | `.groups[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.guasti.completo` | `.failures.complete` | bool | BE:4 COL:2 FE:2 VOICE:2 A11Y:2 T:6 |  | fatto |
| `.guasti.fonti[]` | `.failures.sources[]` | array<string> | BE:9 COL:4 FE:17 VOICE A11Y:5 T:23 |  | fatto |
| `.guasti.n` | `.failures.count` | int | BE:11 COL:8 FE:24 AP VOICE:28 A11Y:30 TOOLS:3 T:173 |  | fatto |
| `.in_lettura.fonti[]` | `.loading.sources[]` | array<string> | BE:9 COL:4 FE:17 VOICE A11Y:5 T:23 |  | fatto |
| `.in_lettura.n` | `.loading.count` | int | BE:11 COL:8 FE:24 AP VOICE:28 A11Y:30 TOOLS:3 T:173 |  | fatto |
| `.limite_in_lettura_s` | `.loading_limit_s` | int | BE FE |  | fatto |
| `.parole.{stato}` | `.words.{status}` | string | - |  | fatto |
| `.per_stato.{stato}` | `.by_status.{status}` | int | - |  | fatto |
| `.righe[]` | `.rows[]` | array<object> | BE:4 COL:9 FE:19 VOICE:6 A11Y:9 T:63 |  | fatto |
| `.righe[].age_seconds` | `.rows[].age_seconds` | number | BE:5 COL:2 FE:5 T:6 |  | fatto |
| `.righe[].data_age_seconds` | `.rows[].data_age_seconds` | number|null | BE:2 COL FE:5 T:4 | fatto |
| `.righe[].descrizione` | `.rows[].description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.righe[].gruppo` | `.rows[].group` | string | BE:2 COL FE:18 A11Y:3 T:11 |  | fatto |
| `.righe[].in_lettura_da_s` | `.rows[].loading_for_s` | number|null | BE:2 FE:2 T:3 | fatto |
| `.righe[].key` | `.rows[].key` | string | BE:8 COL:18 FE:19 VOICE:7 A11Y:4 T:40 |  | fatto |
| `.righe[].letture` | `.rows[].readings` | int | BE:5 COL:11 FE:10 A11Y:2 T:35 |  | fatto |
| `.righe[].letture_non_disponibili` | `.rows[].unavailable_readings` | int | BE |  | fatto |
| `.righe[].parola` | `.rows[].word` | string es. `non osservabile`, `osservabile`, `spenta`, `in lettura` | BE:3 COL:2 FE:20 VOICE:15 A11Y:5 T:26 |  | fatto |
| `.righe[].parziale` | `.rows[].partial` | bool | BE COL:4 FE:7 A11Y T:9 |  | fatto |
| `.righe[].ragione` | `.rows[].reason` | string|null | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 | fatto |
| `.righe[].ragioni_letture_mancanti[]` | `.rows[].missing_readings_reasons[]` | array | BE FE T |  | fatto |
| `.righe[].source` | `.rows[].source` | string | BE:5 COL:16 FE:5 VOICE:2 T:25 |  | fatto |
| `.righe[].stato` | `.rows[].status` | string es. `guasta`, `letta`, `spenta`, `in_lettura` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.righe[].titolo` | `.rows[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.righe[].valori[]` | `.rows[].values[]` | shape:Reading | BE COL FE:10 VOICE A11Y:5 T:17 |  | fatto |
| `.spenti.fonti[]` | `.disabled.sources[]` | array<string> | BE:9 COL:4 FE:17 VOICE A11Y:5 T:23 |  | fatto |
| `.spenti.n` | `.disabled.count` | int | BE:11 COL:8 FE:24 AP VOICE:28 A11Y:30 TOOLS:3 T:173 |  | fatto |
| `.stantie.fonti[]` | `.stale_sources.sources[]` | array | BE:9 COL:4 FE:17 VOICE A11Y:5 T:23 |  | fatto |
| `.stantie.n` | `.stale_sources.count` | int | BE:11 COL:8 FE:24 AP VOICE:28 A11Y:30 TOOLS:3 T:173 |  | fatto |

### `GET /api/fatti`

Fatti del Resoconto, verbatim dai collettori; `valore` ha la forma del `value` di una lettura.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.aggregati[]` | `.aggregates[]` | array | BE:2 COL:2 FE:2 A11Y T:9 |  | fatto |
| `.fatti[]` | `.facts[]` | array<object> | BE:3 COL:2 FE:6 A11Y:6 T:27 | come chiave di `/api/fatti` e' l'elenco dei fatti; come CHIAVE-DATO di `sprint.*` e' lo stato kanban `fatti` (vedi {chiave}) | fatto |
| `.aggregati[].id` | `.aggregates[].id` | string | BE | rami rari: aggregato di qualita' dei livelli | fatto |
| `.aggregati[].gravita` | `.aggregates[].severity` | string or null | BE | idem | fatto |
| `.aggregati[].parti[]` | `.aggregates[].parts[]` | array<string> | BE | idem | fatto |
| `.aggregati[].presenti[]` | `.aggregates[].present[]` | array<string> | BE | idem | fatto |
| `.fatti[].livello` | `.facts[].level` | string | BE FE T | solo fatti della qualita' (ERRORE/AVVISO/INFO) | fatto |
| `.fatti[].dettaglio_totale` | `.facts[].total_detail` | number | BE | solo qualita' con livello non disponibile | fatto |
| `.fatti[].stantio.minuti` | `.facts[].stale.minutes` | int | BE FE T | solo se la lettura e' stantia | fatto |
| `.fatti[].stantio.avvertenza` | `.facts[].stale.warning` | string | BE FE T | solo se la lettura e' stantia | fatto |
| `.fatti[].eta_dato_s` | `.facts[].data_age_s` | number|null | BE FE T | fatto |
| `.fatti[].eta_s` | `.facts[].age_s` | number | BE FE:2 T:4 |  | fatto |
| `.fatti[].fonte` | `.facts[].source` | string | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.fatti[].gravita` | `.facts[].severity` | string es. `non_osservabile`, `info` | BE:3 COL:6 FE:8 A11Y:2 T:17 |  | fatto |
| `.fatti[].id` | `.facts[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.fatti[].negativo` | `.facts[].negative` | bool | BE:4 FE:5 VOICE A11Y T:11 |  | fatto |
| `.fatti[].perimetro.eta_s` | `.facts[].scope.age_s` | number | BE FE:2 T:4 |  | fatto |
| `.fatti[].perimetro.fonte` | `.facts[].scope.source` | string es. `analytics/events/*.jsonl`, `registro sessioni locale al cl` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.fatti[].perimetro.lettura` | `.facts[].scope.reading` | string | BE:16 COL:15 FE:41 AP VOICE:2 A11Y:5 T:63 |  | fatto |
| `.fatti[].perimetro.osservato_alle` | `.facts[].scope.observed_at` | number | BE |  | fatto |
| `.fatti[].stantio` | `.facts[].stale` | null | BE:4 COL:3 FE:22 A11Y:3 T:17 |  | fatto |
| `.fatti[].stato` | `.facts[].status` | string es. `non_osservabile`, `letto`, `spenta`, `in_lettura` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.fatti[].testo` | `.facts[].text` | string | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.fatti[].titolo` | `.facts[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.fatti[].unita` | `.facts[].unit` | string | BE COL FE:6 T:8 |  | fatto |
| `.fatti[].valore` | `.facts[].value` | shape:Value | BE:8 COL:9 FE:24 VOICE:2 A11Y:7 T:43 |  | fatto |
| `.gravita_massima` | `.max_severity` | string | BE:2 FE:3 T:8 |  | fatto |
| `.negli_aggregati.{id}.in_corso` | `.in_aggregates.{id}.in_corso` | string | BE COL:4 FE:5 VOICE:2 A11Y T:14 | `{id}` e' l'id di un fatto e la coda `.in_corso` fa parte della chiave-dato `flusso.in_corso` (P1): la chiave da rinominare e' solo `negli_aggregati` -> `in_aggregates` | fatto |
| `.non_osservabili[]` | `.unobservable[]` | array<string> | BE:2 COL FE:3 T:6 |  | fatto |
| `.disabled[]` | `.disabled[]` | array<string> | BE:1 FE:2 T:1 | nuova (TSK-1369): capability spente, fuori da `.unobservable` | fatto |
| `.per_gravita.{gravita}[]` | `.by_severity.{severity}[]` | array<string> | - |  | fatto |
| `.piano.piani.per_gravita.blocchi[]` | `.plan.plans.by_severity.blocks[]` | array<object> | BE:3 COL:2 FE:3 VOICE:6 A11Y:2 T:11 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].chiuso` | `.plan.plans.by_severity.blocks[].closed` | bool | BE:2 COL:3 FE:17 AP VOICE:5 A11Y:4 T:25 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].cornice` | `.plan.plans.by_severity.blocks[].frame` | string | BE:3 FE:4 A11Y T:3 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].livello` | `.plan.plans.by_severity.blocks[].level` | string es. `info` | BE:3 COL:3 FE:7 VOICE:6 A11Y TOOLS T:15 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].reparto` | `.plan.plans.by_severity.blocks[].department` | null | BE COL:7 FE:7 VOICE:2 A11Y:5 T:22 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].tipo` | `.plan.plans.by_severity.blocks[].type` | string es. `testa`, `info`, `info_altre` | BE:6 COL:6 FE:15 VOICE:9 A11Y:3 T:30 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].voci[]` | `.plan.plans.by_severity.blocks[].entries[]` | array<object> | BE:5 COL:3 FE:20 AP VOICE:2 A11Y:4 T:28 | voci di concorrenza/piano | fatto |
| `.piano.piani.per_gravita.blocchi[].voci[].collegamento` | `.plan.plans.by_severity.blocks[].entries[].link` | null | BE COL FE:16 A11Y T:11 |  | fatto |
| `.piano.piani.per_gravita.blocchi[].voci[].fatto` | `.plan.plans.by_severity.blocks[].entries[].fact` | string | BE:4 COL:3 FE:11 VOICE:2 A11Y:9 T:45 |  | fatto |
| `.piano.piani.per_reparto.blocchi[]` | `.plan.plans.by_department.blocks[]` | array<object> | BE:3 COL:2 FE:3 VOICE:6 A11Y:2 T:11 |  | fatto |
| `.piano.piani.per_reparto.blocchi[].chiuso` | `.plan.plans.by_department.blocks[].closed` | bool | BE:2 COL:3 FE:17 AP VOICE:5 A11Y:4 T:25 |  | fatto |
| `.piano.piani.per_reparto.blocchi[].cornice` | `.plan.plans.by_department.blocks[].frame` | string | BE:3 FE:4 A11Y T:3 |  | fatto |
| `.piano.piani.per_reparto.blocchi[].reparto` | `.plan.plans.by_department.blocks[].department` | string|null es. `esercizio`, `governo`, `prodotto` | BE COL:7 FE:7 VOICE:2 A11Y:5 T:22 | fatto |
| `.piano.piani.per_reparto.blocchi[].tipo` | `.plan.plans.by_department.blocks[].type` | string es. `testa`, `reparto` | BE:6 COL:6 FE:15 VOICE:9 A11Y:3 T:30 |  | fatto |
| `.piano.piani.per_reparto.blocchi[].voci[]` | `.plan.plans.by_department.blocks[].entries[]` | array<object> | BE:5 COL:3 FE:20 AP VOICE:2 A11Y:4 T:28 | voci di concorrenza/piano | fatto |
| `.piano.piani.per_reparto.blocchi[].voci[].collegamento` | `.plan.plans.by_department.blocks[].entries[].link` | null | BE COL FE:16 A11Y T:11 |  | fatto |
| `.piano.piani.per_reparto.blocchi[].voci[].fatto` | `.plan.plans.by_department.blocks[].entries[].fact` | string | BE:4 COL:3 FE:11 VOICE:2 A11Y:9 T:45 |  | fatto |
| `.piano.raggruppamento` | `.plan.grouping` | string | BE FE:4 A11Y:4 T:7 |  | fatto |
| `.piano.regole.limite` | `.plan.rules.limit` | string | BE:7 COL:3 FE:5 VOICE:3 A11Y:18 T:16 |  | fatto |
| `.piano.regole.ordine` | `.plan.rules.order` | string | BE:9 COL:5 FE:12 VOICE:9 A11Y:5 T:28 |  | fatto |
| `.piano.regole.promozione` | `.plan.rules.promotion` | string | BE FE |  | fatto |
| `.piano.regole.raggruppamento` | `.plan.rules.grouping` | string | BE FE:4 A11Y:4 T:7 |  | fatto |
| `.piano.regole.scelta` | `.plan.rules.selection` | string | BE:4 COL:2 FE:22 VOICE:8 A11Y:2 T:19 |  | fatto |
| `.piano.vocabolario[]` | `.plan.vocabulary[]` | array<string> | BE FE VOICE A11Y T:5 |  | fatto |
| `.regola_gravita.altre_fonti` | `.severity_rule.other_sources` | string | BE T |  | fatto |
| `.regola_gravita.coordinamento.qualita_livelli` | `.severity_rule.coordination.quality_levels` | string | BE COL T:4 |  | fatto |
| `.regola_gravita.fonte_illeggibile` | `.severity_rule.unreadable_source` | string | BE |  | fatto |
| `.regola_gravita.soglia_costo` | `.severity_rule.cost_threshold` | string | BE T |  | fatto |
| `.scala[]` | `.scale[]` | array<string> | BE COL:2 FE:2 A11Y:2 T |  | fatto |
| `.testi_del_modulo.stantio` | `.module_texts.stale` | string | BE:4 COL:3 FE:22 A11Y:3 T:17 |  | fatto |
| `.{etichetta}` | `.{label}` | null | - |  | fatto |

### `GET /api/grafo/*`

Le sei rotte del grafo (`mappa`, `ricerca`, `citazioni`, `nodo`, `cerca`) condividono il bordo `stato`/`spento`/`osservabile`. Spento (capability off) risponde 200 con `stato: spento` (non e' un 404 ne' un guasto, invariante 4).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.archi[]` | `.edges[]` | array<array> | BE COL:3 FE:6 A11Y:2 T:7 |  | fatto |
| `.archi[][]` | `.edges[][]` | array<int> | BE COL:3 FE:6 A11Y:2 T:7 |  | fatto |
| `.conteggi.collegamenti` | `.counts.links` | int | BE:2 COL FE:7 A11Y T:3 |  | fatto |
| `.conteggi.non_disegnati.non_risolti` | `.counts.not_drawn.unresolved` | int | BE FE T:2 |  | fatto |
| `.conteggi.non_disegnati.totale_uscenti_dalle_pagine` | `.counts.not_drawn.total_outgoing_from_pages` | int | BE |  | fatto |
| `.conteggi.non_disegnati.verso_fuori_dalla_wiki` | `.counts.not_drawn.outside_wiki` | int | BE FE |  | fatto |
| `.conteggi.pagine` | `.counts.pages` | int | BE:2 COL:3 FE:6 A11Y:2 T:14 |  | fatto |
| `.conteggi.tipi.{tipo}` | `.counts.types.{type}` | int | - |  | fatto |
| `.costruito_in_s` | `.built_in_s` | number | BE COL |  | fatto |
| `.da` | `.offset` | int | BE:21 COL:17 FE:50 VOICE:44 A11Y:16 TOOLS T:138 | paginazione di `/api/grafo/*` (`da`=offset di partenza); NON e' `from` | fatto |
| `.errore` | `.error` | string | BE:11 COL:5 FE:20 VOICE:18 A11Y:5 T:43 |  | fatto |
| `.flusso` | `.flow` | string | BE:10 COL:4 FE:12 VOICE:5 A11Y:19 T:38 |  | fatto |
| `.fonte` | `.source` | string es. `tools/graph/build_graph.py (wi`, `prova-2026-11-26-1159.jsonl.es` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.forma.archi` | `.shape.edges` | string | BE COL:3 FE:6 A11Y:2 T:7 |  | fatto |
| `.forma.nodi` | `.shape.nodes` | string | BE COL:3 FE:10 A11Y:8 TOOLS T:17 |  | fatto |
| `.hop` | `.hop` | int | BE:2 FE T |  | fatto |
| `.id` | `.id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.in.aggiorna` | `.in.refresh` | null | BE:4 COL:2 FE:14 VOICE T:13 | parametro di query `aggiorna=1`: ricostruisce il grafo in memoria | fatto |
| `.in.da` | `.in.offset` | null | BE:21 COL:17 FE:50 VOICE:44 A11Y:16 TOOLS T:138 | paginazione di `/api/grafo/*` (`da`=offset di partenza); NON e' `from` | fatto |
| `.in.hop` | `.in.hop` | null | BE:2 FE T |  | fatto |
| `.in.id` | `.in.id` | null | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.in.limite` | `.in.limit` | null | BE:7 COL:3 FE:5 VOICE:3 A11Y:18 T:16 |  | fatto |
| `.in.q` | `.in.q` | null | BE:3 FE:2 VOICE:7 A11Y:20 T:31 |  | fatto |
| `.letto_da_s` | `.read_age_s` | number | BE FE | dubbio: da `letto_da_s` dei grafi: secondi dalla lettura; verificare in `visual/graph.py` | fatto |
| `.letto_il` | `.read_at` | string | BE COL FE T:2 |  | fatto |
| `.limite` | `.limit` | int|null | BE:7 COL:3 FE:5 VOICE:3 A11Y:18 T:16 | fatto |
| `.nodi[]` | `.nodes[]` | array<object> | BE COL:3 FE:10 A11Y:8 TOOLS T:17 |  | fatto |
| `.nodi[].id` | `.nodes[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.nodi[].status` | `.nodes[].status` | string es. `draft`, `approved`, `non dichiarato`, `review` | BE:4 COL:3 FE:17 VOICE:6 A11Y:6 T:58 |  | fatto |
| `.nodi[].tipo` | `.nodes[].type` | string | BE:6 COL:6 FE:15 VOICE:9 A11Y:3 T:30 |  | fatto |
| `.nodi[].titolo` | `.nodes[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.nodo_trovato` | `.node_found` | bool | BE:3 FE:2 T:3 |  | fatto |
| `.osservabile` | `.observable` | bool | BE:8 COL:6 FE:25 VOICE A11Y:8 T:38 |  | fatto |
| `.q` | `.q` | string | BE:3 FE:2 VOICE:7 A11Y:20 T:31 |  | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.restituiti` | `.returned` | int | BE T |  | fatto |
| `.risultati[]` | `.results[]` | array<object> | BE COL FE:4 VOICE T:10 |  | fatto |
| `.risultati[].id` | `.results[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.risultati[].sottotipo` | `.results[].subtype` | string | BE FE |  | fatto |
| `.risultati[].status` | `.results[].status` | string | BE:4 COL:3 FE:17 VOICE:6 A11Y:6 T:58 |  | fatto |
| `.risultati[].tipo` | `.results[].type` | string es. `commit`, `kanban`, `pr`, `raw`, `wiki` | BE:6 COL:6 FE:15 VOICE:9 A11Y:3 T:30 |  | fatto |
| `.risultati[].titolo` | `.results[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.spento` | `.disabled` | bool | BE:10 COL:6 FE:13 VOICE A11Y:2 T:21 |  | fatto |
| `.stato` | `.status` | string | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.totale` | `.total` | int | BE:3 COL:5 FE:8 VOICE:4 A11Y T:18 | stesso nome nuovo di `detail.total` (kanban) ma su letture diverse: nessuna collisione nello stesso oggetto | fatto |
| `.troncato` | `.truncated` | bool | BE:2 COL FE:2 VOICE A11Y:2 T:5 |  | fatto |
| `.avvertenza` | `.warning` | string | BE | `/nodo`: nota sulla fonte trovata | fatto |
| `.nodo` | `.node` | object | BE FE T | `/nodo` e `/citazioni`: la pagina chiesta | fatto |
| `.nodo.id` | `.node.id` | string | BE FE T |  | fatto |
| `.nodo.titolo` | `.node.title` | string | BE FE T |  | fatto |
| `.nodo.tipo` | `.node.type` | string | BE FE T |  | fatto |
| `.nodo.sottotipo` | `.node.subtype` | string | BE FE T |  | fatto |
| `.nodo.status` | `.node.status` | string | BE FE T |  | fatto |
| `.in_ingresso[]` | `.incoming[]` | shape:GraphNeighbour | BE FE T |  | fatto |
| `.in_uscita[]` | `.outgoing[]` | shape:GraphNeighbour | BE FE T |  | fatto |
| `.conteggi.in_ingresso.totale` | `.counts.incoming.total` | int | BE T |  | fatto |
| `.conteggi.in_ingresso.per_origin.{origin}` | `.counts.incoming.by_origin.{origin}` | int | - | chiave-dato (R3) | fatto |
| `.conteggi.in_ingresso.per_resolution.{resolution}` | `.counts.incoming.by_resolution.{resolution}` | int | - | chiave-dato (R3) | fatto |
| `.conteggi.in_uscita.totale` | `.counts.outgoing.total` | int | BE T |  | fatto |
| `.conteggi.in_uscita.per_origin.{origin}` | `.counts.outgoing.by_origin.{origin}` | int | - | chiave-dato (R3) | fatto |
| `.conteggi.in_uscita.per_resolution.{resolution}` | `.counts.outgoing.by_resolution.{resolution}` | int | - | chiave-dato (R3) | fatto |
| `.cita` | `.cites` | object | BE FE T | `/citazioni`: «Cosa cita» (archi in uscita) | fatto |
| `.cita.righe[]` | `.cites.rows[]` | shape:GraphNeighbour | BE FE T |  | fatto |
| `.cita.totale` | `.cites.total` | int | BE FE T |  | fatto |
| `.cita.restituite` | `.cites.returned` | int | BE T |  | fatto |
| `.cita.troncato` | `.cites.truncated` | bool | BE T |  | fatto |
| `.citata_da` | `.cited_by` | object | BE FE T | `/citazioni`: «Chi la cita» (archi in ingresso) | fatto |
| `.citata_da.righe[]` | `.cited_by.rows[]` | shape:GraphNeighbour | BE FE T |  | fatto |
| `.citata_da.totale` | `.cited_by.total` | int | BE FE T |  | fatto |
| `.citata_da.restituite` | `.cited_by.returned` | int | BE T |  | fatto |
| `.citata_da.troncato` | `.cited_by.truncated` | bool | BE T |  | fatto |

### `shape GraphNeighbour`

Una riga di vicino di `/api/grafo/nodo` e `/api/grafo/citazioni` (aggiunta da TSK-1354: non osservata sulla radice sintetica, il cui grafo non e' costruibile).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.id` | `.id` | string | BE FE T |  | fatto |
| `.titolo` | `.title` | string | BE FE T |  | fatto |
| `.tipo` | `.type` | string | BE FE T | es. `wiki`, `kanban`, `raw`, `fuori dal grafo` (valore) | fatto |
| `.sottotipo` | `.subtype` | string | BE FE T |  | fatto |
| `.status` | `.status` | string | BE FE T |  | fatto |
| `.passo` | `.step` | int | BE FE T | 1 o 2 | fatto |
| `.origin` | `.origin` | string | BE FE T | gia' inglese | fatto |
| `.resolution` | `.resolution` | string|null | BE FE T | gia' inglese | fatto |
| `.risoluzione_testo` | `.resolution_text` | string | BE FE T | testo per le persone (valore invariato) | fatto |
| `.citazioni` | `.citations` | int | BE FE T | numero di occorrenze | fatto |
| `.via_nodo` | `.via_node` | string|null | BE FE T | vicino a un passo attraverso cui si arriva a un nodo a due passi | fatto |
| `.nota` | `.note` | string | BE FE T | solo se `resolution` e' `resolved` | fatto |
| `.area` | `.area` | string | BE FE T | solo per archi dichiarati non risolti | fatto |
| `.status_citante` | `.citing_status` | string | BE FE T |  | fatto |
| `.a_chi_spetta` | `.responsible` | string | BE FE T | chi deve riparare l'arco | fatto |
| `.file_citante` | `.citing_file` | string | BE FE T |  | fatto |

### `GET /api/rilievi`

Le chiavi dei candidati (`.candidati[]...`) non compaiono nelle risposte sintetiche del controllo (nessuna sessione di ascolto): le righe vengono dal codice (`visual/collectors/findings.py`) e dai test, che servono i candidati veri. I valori di `stato` del candidato (`proposto`, `confermato`, `scartato`) e `ora`/`classe_proposta` restano come sono. Il file di stato dell'estrattore (`<trascrizione>.estrattore.json`) tiene le sue chiavi: sono formato su disco di `voice/review`, non risposta della plancia. `.cursore` e' l'identificativo opaco dell'ultimo segmento letto (stringa o null).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.azioni.disponibili` | `.actions.available` | bool | BE FE T:2 |  | fatto |
| `.azioni.ragione` | `.actions.reason` | string | BE FE T:2 |  | fatto |
| `.azioni.verbale` | `.actions.minutes` | string|null | BE FE T:2 | nome del file del verbale dichiarato, mai il percorso | fatto |
| `.candidati` | `.candidates` | array|null | BE COL FE T:4 |  | fatto |
| `.candidati[].cn` | `.candidates[].cn` | string|null | BE FE T | `Cn` e' il codice del rilievo nel verbale: nome di dominio, resta |  |
| `.candidati[].citazione` | `.candidates[].quote` | string | BE FE T:3 |  | fatto |
| `.candidati[].classe_proposta` | `.candidates[].proposed_class` | string | BE FE T:3 | valori `A`-`D` | fatto |
| `.candidati[].da_testo_scartato` | `.candidates[].from_discarded_text` | bool|null | BE | | fatto |
| `.candidati[].id` | `.candidates[].id` | string | BE FE T:4 |  | fatto |
| `.candidati[].motivazione` | `.candidates[].rationale` | string | BE T:2 |  | fatto |
| `.candidati[].ora` | `.candidates[].time` | string | BE FE T:3 |  | fatto |
| `.candidati[].stato` | `.candidates[].status` | string es. `proposto`, `confermato`, `scartato` | BE FE T:4 | i VALORI restano in italiano | fatto |
| `.candidati[].testo` | `.candidates[].text` | string | BE FE T:4 | parafrasi mostrata alla persona | fatto |
| `.candidati[].voce_non_attribuita` | `.candidates[].speaker_unattributed` | bool | BE FE T | `voce` = chi parla, non l'audio | fatto |
| `.cursore` | `.cursor` | string|null | BE | | fatto |
| `.eta_ultimo_blocco_s` | `.last_block_age_s` | null | BE FE T | `null` se non osservabile, mai 0 | fatto |
| `.fonte` | `.source` | string es. `tools/graph/build_graph.py (wi`, `prova-2026-11-26-1159.jsonl.es` | BE FE T | nome del file di stato, non il percorso | fatto |
| `.osservabile` | `.observable` | bool | BE FE T:3 |  | fatto |
| `.ragione` | `.reason` | string | BE FE T:3 |  | fatto |

### `GET /coordinamento/vista`

Risponde **HTML** (`text/html`), non JSON: nessuna chiave. Non c'e' nulla da rinominare nel contratto; l'HTML e' prodotto dal motore `tools/coordinamento`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | HTML | - | nessuna chiave: la riga esiste per dichiarare la copertura |fatto |

### `POST /api/invia`

Ingresso `.in.*`; uscita: `stato` e `ragione`/`errore` come da errore (400/409/422/503) o esito.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.argomento` | `.argument` | object|null | BE FE | presente solo con `stato`=`argomento-mancante`; `nome` -> `name`, `descrizione` -> `description` (stessa forma di `.scrittura.azioni[].argomento`) | fatto |
| `.conseguenza` | `.consequence` | string | BE FE:3 A11Y T |  | fatto |
| `.direttiva` | `.directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.errore` | `.error` | string | BE:11 COL:5 FE:20 VOICE:18 A11Y:5 T:43 |  | fatto |
| `.in.conferma` | `.in.confirm` | null | BE:4 COL FE:10 VOICE:7 A11Y T:15 |  | fatto |
| `.in.testo` | `.in.text` | null | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.posizione` | `.position` | int | BE:2 FE:6 AP VOICE A11Y:2 T:12 |  | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.stato` | `.status` | string | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.turno` | `.turn` | string | BE:6 COL FE:11 VOICE:8 A11Y T:22 |  | fatto |

### `POST /api/rispondi`

Ingresso `.in.*`; stessa famiglia di esiti di `/api/invia`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.direttiva` | `.directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.in.testo` | `.in.text` | null | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.posizione` | `.position` | int | BE:2 FE:6 AP VOICE A11Y:2 T:12 |  | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.stato` | `.status` | string | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.turno` | `.turn` | string | BE:6 COL FE:11 VOICE:8 A11Y T:22 |  | fatto |

### `POST /api/voce`

Ingresso `.in.attiva`; uscita: lo stato della voce (come `voce` in `/api/state`).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.artefatti_non_pronunciati` | `.unspoken_artifacts` | int | BE FE T |  | fatto |
| `.attivo` | `.active` | bool | BE:3 COL FE:9 VOICE:4 A11Y T:34 |  | fatto |
| `.disponibile` | `.available` | bool | BE:9 COL:5 FE:13 VOICE:12 A11Y:3 T:31 |  | fatto |
| `.in.attiva` | `.in.enable` | null | BE:5 COL:5 FE:4 VOICE:7 A11Y T:21 | chiave in ingresso di `/api/voce` (booleano) | fatto |
| `.in_coda` | `.queued` | int | BE |  | fatto |
| `.pronunciati` | `.spoken` | int | BE FE VOICE T:2 |  | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.voce` | `.voice` | object|null | BE:9 COL:4 FE:27 AP VOICE:14 A11Y:6 T:44 | `voce.voce` e' il nome della voce di sintesi: `voice.voice_name`? dubbio | fatto |

### `POST /api/rilievi/azione`

Ingresso `.in.*` (`azione`, `id`, `classe`, `motivo`); le azioni (`conferma`, `riclassifica`, `scarta`) sono **valori**, restano. Risposta: `status` (`eseguito`, `rifiutato`, `conflitto`, `non-disponibile`: valori invariati), `reason` (rifiuto, testo per la persona) oppure `result` (esito della direttiva eseguita). `.esito.*` non compare nelle risposte sintetiche (nessuna sessione): le righe vengono dal codice (`visual/findings_actions.py`) e dai test. `voice/review/direttive.py` e il suo file di stato tengono le chiavi proprie: l'esito si traduce solo in `visual/findings_actions.py`, al confine della plancia.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.esito` | `.result` | object | BE FE T:4 | esito della direttiva, solo con `status: eseguito` | fatto |
| `.esito.azione` | `.result.action` | string es. `conferma`, `scarta` | BE FE T | valore invariato | fatto |
| `.esito.cancellata` | `.result.deleted` | bool | BE FE T:3 | `true` se i rilievi sono tutti decisi e la sessione di ascolto e' stata cancellata | fatto |
| `.esito.classe` | `.result.class` | string | BE FE T:2 | solo conferma/riclassifica | fatto |
| `.esito.cn` | `.result.cn` | string | BE FE T:3 | solo conferma/riclassifica; nome di dominio, resta | fatto |
| `.esito.id` | `.result.id` | string | BE T | | fatto |
| `.esito.motivo` | `.result.reason` | string | BE FE T:2 | solo scarta | fatto |
| `.esito.ora` | `.result.time` | string|null | BE T | solo conferma/riclassifica | fatto |
| `.esito.segmenti` | `.result.segments` | array<string> | BE T | solo conferma/riclassifica | fatto |
| `.in.azione` | `.in.action` | string | BE FE T:6 |  | fatto |
| `.in.classe` | `.in.class` | string | BE FE T | `class` e' parola riservata in JS ma `obj.class` e' valido: tenuta (dubbio P5) | fatto |
| `.in.id` | `.in.id` | string | BE FE T:6 |  | fatto |
| `.in.motivo` | `.in.reason` | string | BE FE T | motivo dello scarto; nell'oggetto di ingresso non c'e' collisione con `ragione` (solo in risposta) | fatto |
| `.ragione` | `.reason` | string | BE FE T:6 |  | fatto |
| `.stato` | `.status` | string | BE FE T:6 | i VALORI restano in italiano (regola dei valori) | fatto |

### `SSE stato`

Forma di `/api/state` piu' `in_lettura` per riquadro e il blocco `canale`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | shape:Context | - |  | fatto |
| `.canale.battito_s` | `.channel.heartbeat_s` | number | BE FE |  | fatto |
| `.canale.connessioni` | `.channel.connections` | int | BE VOICE T:4 |  | fatto |
| `.canale.max_connessioni` | `.channel.max_connections` | int | BE |  | fatto |
| `.canale.osservatore[]` | `.channel.observer[]` | array<object> | BE:3 FE:2 A11Y:2 T:5 |  | fatto |
| `.canale.osservatore[].cambi` | `.channel.observer[].changes` | int | BE:3 A11Y:2 T:8 |  | fatto |
| `.canale.osservatore[].collettori[]` | `.channel.observer[].collectors[]` | array<string> | BE:6 COL:3 FE:2 A11Y:2 T:6 |  | fatto |
| `.canale.osservatore[].costo_max_ms` | `.channel.observer[].max_cost_ms` | number | BE |  | fatto |
| `.canale.osservatore[].costo_ms` | `.channel.observer[].cost_ms` | number | BE |  | fatto |
| `.canale.osservatore[].file` | `.channel.observer[].file` | int | BE:13 COL:18 FE:10 VOICE:27 A11Y:14 TOOLS:3 T:82 |  | fatto |
| `.canale.osservatore[].fonte` | `.channel.observer[].source` | string es. `event_store`, `transcript`, `config`, `kanban`, `sessioni` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.canale.osservatore[].passo_s` | `.channel.observer[].step_s` | number | BE |  | fatto |
| `.identity` | `.identity` | shape:Identity | BE:4 FE T:10 |  | fatto |
| `.panels[]` | `.panels[]` | shape:Panel | BE:4 FE:12 A11Y T:17 |  | fatto |

### `SSE pannello`

Un riquadro, appena la sua lettura finisce: la forma di `panels[]` piu' `causa`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | shape:Panel | - |  | fatto |
| `.causa` | `.cause` | string | BE:3 COL FE VOICE:2 T:10 |  | fatto |

### `SSE contorno`

Turno, scrittura, concorrenza e voce, quando cambiano.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.` | `.` | shape:Context | - |  | fatto |

### `SSE battito`

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.connessioni` | `.connections` | int | BE VOICE T:4 |  | fatto |
| `.in_lettura[]` | `.loading[]` | array<string> | BE:3 FE:5 T:8 | dubbio: `loading` vs `reading_in_progress`; e' un booleano/elenco, non un valore mostrato | fatto |
| `.intervallo_s` | `.interval_s` | number | BE FE T |  | fatto |
| `.inviato_a` | `.sent_at` | number | BE:2 FE T |  | fatto |
| `.observed_at` | `.observed_at` | string | BE:4 COL:2 T:7 |  | fatto |

### `SSE chiusura`

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.observed_at` | `.observed_at` | string | BE:4 COL:2 T:7 |  | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |

## Forme condivise


### `shape Identity`

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.eccezioni_read_only[]` | `.read_only_exceptions[]` | array | BE |  | fatto |
| `.pattern_version` | `.pattern_version` | string | BE:4 FE A11Y T:40 |  | fatto |
| `.pattern_version_drift` | `.pattern_version_drift` | bool | BE:2 FE T |  | fatto |
| `.pattern_version_expected` | `.pattern_version_expected` | string | BE:2 |  | fatto |
| `.perimetro_scrittura` | `.write_scope` | string | BE FE T |  | fatto |
| `.plancia_version` | `.plancia_version` | string | BE:2 FE T |  | fatto |
| `.read_only` | `.read_only` | bool | BE FE T |  | fatto |
| `.root` | `.root` | string | BE:11 COL:17 FE:5 VOICE:6 A11Y:2 TOOLS:3 T:42 |  | fatto |
| `.stale_after_seconds` | `.stale_after_seconds` | int | BE:4 T |  | fatto |
| `.started_at` | `.started_at` | string | BE:2 COL FE VOICE T:6 |  | fatto |
| `.titolo` | `.title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |

### `shape Context`

Cornice dello stato che non e' un riquadro: concorrenza, scrittura, turno, voce, `observed_at`. Gli elementi di `scrittura.azioni[]`/`comandi[]` (catalogo dei comandi di `visual/submit.py`) compaiono solo con la config del repo, non con la radice sintetica.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.concorrenza.altre_sessioni` | `.concurrency.other_sessions` | int|null | BE FE T |  | fatto |
| `.concorrenza.arbitra` | `.concurrency.arbitrates` | bool | BE COL T |  | fatto |
| `.concorrenza.avvertenza` | `.concurrency.warning` | null | BE:3 FE:12 A11Y T:8 |  | fatto |
| `.concorrenza.eta_osservazione_s` | `.concurrency.observation_age_s` | number | BE FE T |  | fatto |
| `.concorrenza.in_lettura` | `.concurrency.loading` | bool | BE:3 FE:5 T:8 | dubbio: `loading` vs `reading_in_progress`; e' un booleano/elenco, non un valore mostrato | fatto |
| `.concorrenza.osservabile` | `.concurrency.observable` | bool | BE:8 COL:6 FE:25 VOICE A11Y:8 T:38 |  | fatto |
| `.concorrenza.ragione` | `.concurrency.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.concorrenza.voci[]` | `.concurrency.entries[]` | array | BE:5 COL:3 FE:20 AP VOICE:2 A11Y:4 T:28 | voci di concorrenza/piano | fatto |
| `.observed_at` | `.observed_at` | string | BE:4 COL:2 T:7 |  | fatto |
| `.scrittura.azioni[]` | `.write.actions[]` | array<object> | BE:7 COL FE:12 AP VOICE:5 A11Y:5 T:30 |  | fatto |
| `.scrittura.azioni[].argomento` | `.write.actions[].argument` | object|null | BE:3 FE:6 VOICE:2 A11Y:2 TOOLS:3 T:6 |  | fatto |
| `.scrittura.azioni[].argomento.descrizione` | `.write.actions[].argument.description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.scrittura.azioni[].argomento.nome` | `.write.actions[].argument.name` | string | BE:12 COL:10 FE:31 AP VOICE:16 A11Y:13 T:88 |  | fatto |
| `.scrittura.azioni[].classe` | `.write.actions[].class` | string es. `solo-lettura`, `scrive` | BE:5 FE:14 VOICE:5 A11Y:2 T:19 | dubbio: `class` e' parola riservata in JS (`obj.class` valido, `{class}` no); alternativa `category` | fatto |
| `.scrittura.azioni[].conseguenza` | `.write.actions[].consequence` | string|null | BE FE:3 A11Y T |  | fatto |
| `.scrittura.azioni[].descrizione` | `.write.actions[].description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.scrittura.azioni[].difficile_da_annullare` | `.write.actions[].hard_to_undo` | bool | BE FE T:2 |  | fatto |
| `.scrittura.azioni[].direttiva` | `.write.actions[].directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.scrittura.azioni[].famiglia` | `.write.actions[].family` | string | BE:2 FE:3 T:8 |  | fatto |
| `.scrittura.azioni[].in_evidenza` | `.write.actions[].highlighted` | bool | BE FE |  | fatto |
| `.scrittura.azioni[].nome` | `.write.actions[].name` | string | BE:12 COL:10 FE:31 AP VOICE:16 A11Y:13 T:88 |  | fatto |
| `.scrittura.azioni[].obbligatorio` | `.write.actions[].required` | bool | BE:2 COL FE A11Y:2 TOOLS:3 T:6 |  | fatto |
| `.scrittura.azioni[].ragione` | `.write.actions[].reason` | null | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.scrittura.azioni[].ragione_non_classificato` | `.write.actions[].unclassified_reason` | null | BE T |  | fatto |
| `.scrittura.azioni[].stato` | `.write.actions[].status` | string es. `acceso` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.scrittura.coda[]` | `.write.queue[]` | array<object> | BE:3 COL FE:5 VOICE:10 A11Y:4 T:12 |  | fatto |
| `.scrittura.coda[].direttiva` | `.write.queue[].directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.scrittura.coda[].errore` | `.write.queue[].error` | null | BE:11 COL:5 FE:20 VOICE:18 A11Y:5 T:43 |  | fatto |
| `.scrittura.coda[].id` | `.write.queue[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.scrittura.coda[].inviato_a` | `.write.queue[].sent_at` | number | BE:2 FE T |  | fatto |
| `.scrittura.coda[].stato` | `.write.queue[].status` | string es. `in corso`, `in coda` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.scrittura.comandi[]` | `.write.commands[]` | array<object> | BE:3 FE:18 VOICE:7 A11Y:3 T:25 |  | fatto |
| `.scrittura.comandi[].argomento` | `.write.commands[].argument` | object|null | BE:3 FE:6 VOICE:2 A11Y:2 TOOLS:3 T:6 |  | fatto |
| `.scrittura.comandi[].argomento.descrizione` | `.write.commands[].argument.description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.scrittura.comandi[].argomento.nome` | `.write.commands[].argument.name` | string | BE:12 COL:10 FE:31 AP VOICE:16 A11Y:13 T:88 |  | fatto |
| `.scrittura.comandi[].classe` | `.write.commands[].class` | string es. `solo-lettura`, `scrive` | BE:5 FE:14 VOICE:5 A11Y:2 T:19 | dubbio: `class` e' parola riservata in JS (`obj.class` valido, `{class}` no); alternativa `category` | fatto |
| `.scrittura.comandi[].conseguenza` | `.write.commands[].consequence` | string|null | BE FE:3 A11Y T |  | fatto |
| `.scrittura.comandi[].descrizione` | `.write.commands[].description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.scrittura.comandi[].difficile_da_annullare` | `.write.commands[].hard_to_undo` | bool | BE FE T:2 |  | fatto |
| `.scrittura.comandi[].direttiva` | `.write.commands[].directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.scrittura.comandi[].famiglia` | `.write.commands[].family` | string | BE:2 FE:3 T:8 |  | fatto |
| `.scrittura.comandi[].in_evidenza` | `.write.commands[].highlighted` | bool | BE FE |  | fatto |
| `.scrittura.comandi[].nome` | `.write.commands[].name` | string | BE:12 COL:10 FE:31 AP VOICE:16 A11Y:13 T:88 |  | fatto |
| `.scrittura.comandi[].obbligatorio` | `.write.commands[].required` | bool | BE:2 COL FE A11Y:2 TOOLS:3 T:6 |  | fatto |
| `.scrittura.comandi[].ragione` | `.write.commands[].reason` | string|null | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.scrittura.comandi[].ragione_non_classificato` | `.write.commands[].unclassified_reason` | null | BE T |  | fatto |
| `.scrittura.comandi[].stato` | `.write.commands[].status` | string es. `acceso`, `spento`, `non verificabile` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.scrittura.parita.consumatori` | `.write.parity.consumers` | int | BE:2 T:2 |  | fatto |
| `.scrittura.parita.eventi_distribuiti` | `.write.parity.events_distributed` | int | BE T:2 |  | fatto |
| `.scrittura.parita.guasti[]` | `.write.parity.failures[]` | array | BE:3 COL FE:4 T:7 |  | fatto |
| `.scrittura.parita.guasti[].a` | `.write.parity.failures[].at` | number | - | elementi dei guasti di parita': non osservati dalla radice sintetica (rami rari) | fatto |
| `.scrittura.parita.guasti[].consumatore` | `.write.parity.failures[].consumer` | string | - |  | fatto |
| `.scrittura.parita.guasti[].errore` | `.write.parity.failures[].error` | string | - |  | fatto |
| `.scrittura.parita.guasti[].evento` | `.write.parity.failures[].event` | string | - |  | fatto |
| `.scrittura.parita.in_parita` | `.write.parity.in_parity` | bool | BE T:2 |  | fatto |
| `.scrittura.parita.ritardo_ultimo_evento_s` | `.write.parity.last_event_delay_s` | number|null | BE |  | fatto |
| `.scrittura.ragione_indisponibile` | `.write.unavailable_reason` | null | BE FE A11Y |  | fatto |
| `.scrittura.scrittura_disponibile` | `.write.write_available` | bool | BE FE:4 A11Y:2 T |  | fatto |
| `.scrittura.storico[]` | `.write.history[]` | array<object> | BE:2 COL T:4 |  | fatto |
| `.scrittura.storico[].a` | `.write.history[].queued_at` | number | BE:23 COL:19 FE:52 AP VOICE:51 A11Y:49 TOOLS:3 T:201 | `a` e' il timestamp di accodamento (`accodato_a` in Python): era `queued_to` nella bozza, corretto in `queued_at` perche' il valore e' un istante, non un destinatario (TSK-1351, P5) | fatto |
| `.scrittura.storico[].direttiva` | `.write.history[].directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.scrittura.storico[].origine` | `.write.history[].origin` | string es. `canale-visivo` | BE:3 FE:2 VOICE T:5 |  | fatto |
| `.scrittura.storico[].turno` | `.write.history[].turn` | string | BE:6 COL FE:11 VOICE:8 A11Y T:22 |  | fatto |
| `.scrittura.timeout_secondi` | `.write.timeout_seconds` | int | BE |  | fatto |
| `.scrittura.turno_in_corso` | `.write.current_turn` | object|null | BE FE:3 A11Y T:2 |  | fatto |
| `.scrittura.turno_in_corso.attivita[]` | `.write.current_turn.activity[]` | array | BE:3 COL FE:2 VOICE:2 T:2 |  | fatto |
| `.scrittura.turno_in_corso.da_secondi` | `.write.current_turn.elapsed_seconds` | number | BE:2 FE | secondi dall'avvio del turno | fatto |
| `.scrittura.turno_in_corso.direttiva` | `.write.current_turn.directive` | string | BE:5 COL FE:8 VOICE:3 A11Y:2 T:12 |  | fatto |
| `.scrittura.turno_in_corso.id` | `.write.current_turn.id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.scrittura.turno_in_corso.scade_fra_secondi` | `.write.current_turn.expires_in_seconds` | int | BE FE |  | fatto |
| `.turn.ack_latency_ms` | `.turn.ack_latency_ms` | number|null | BE T |  | fatto |
| `.turn.acknowledgment` | `.turn.acknowledgment` | string|null | BE:2 FE VOICE T |  | fatto |
| `.turn.artifact_count` | `.turn.artifact_count` | int | BE FE T |  | fatto |
| `.turn.artifacts[]` | `.turn.artifacts[]` | array | BE VOICE:3 |  | fatto |
| `.turn.done` | `.turn.done` | bool | BE:2 COL:5 VOICE:5 A11Y TOOLS:4 T:56 |  | fatto |
| `.turn.error` | `.turn.error` | null | BE FE:7 AP VOICE:14 A11Y:10 TOOLS:3 T:42 |  | fatto |
| `.turn.phase` | `.turn.phase` | string es. `inattivo`, `in-lavorazione` | BE:2 FE:3 VOICE T:3 |  | fatto |
| `.turn.progress` | `.turn.progress` | null | BE:3 COL FE:2 VOICE:4 T:17 |  | fatto |
| `.turn.question` | `.turn.question` | null | BE:2 FE:2 T:3 |  | fatto |
| `.turn.ritardo_s` | `.turn.delay_s` | number|null | BE T |  | fatto |
| `.turn.summary` | `.turn.summary` | null | BE COL FE:23 VOICE:2 A11Y:9 T:20 |  | fatto |
| `.turn.timeline[]` | `.turn.timeline[]` | array<object> | BE T:2 |  | fatto |
| `.turn.timeline[].at` | `.turn.timeline[].at` | number | BE FE VOICE:13 A11Y T:9 |  | fatto |
| `.turn.timeline[].kind` | `.turn.timeline[].kind` | string es. `acknowledgment` | BE:2 FE:3 VOICE:9 T:14 |  | fatto |
| `.turn.timeline[].speakable` | `.turn.timeline[].speakable` | string | BE VOICE:3 T |  | fatto |
| `.turn.timeline[].text` | `.turn.timeline[].text` | string | BE:5 COL:7 FE:17 VOICE:21 A11Y:4 T:123 |  | fatto |
| `.voce.artefatti_non_pronunciati` | `.voice.unspoken_artifacts` | int | BE FE T |  | fatto |
| `.voce.attivo` | `.voice.active` | bool | BE:3 COL FE:9 VOICE:4 A11Y T:34 |  | fatto |
| `.voce.disponibile` | `.voice.available` | bool | BE:9 COL:5 FE:13 VOICE:12 A11Y:3 T:31 |  | fatto |
| `.voce.in_coda` | `.voice.queued` | int | BE |  | fatto |
| `.voce.pronunciati` | `.voice.spoken` | int | BE FE VOICE T:2 |  | fatto |
| `.voce.ragione` | `.voice.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.voce.voce` | `.voice.voice` | null | BE:9 COL:4 FE:27 AP VOICE:14 A11Y:6 T:44 | `voce.voce` e' il nome della voce di sintesi: `voice.voice_name`? dubbio | fatto |
| `.scrittura.turno_in_corso.attivita[].strumento` | `.write.current_turn.activity[].tool` | string | COL FE | da `azioni_da` del collettore `sessione` | fatto |
| `.scrittura.turno_in_corso.attivita[].su` | `.write.current_turn.activity[].target` | string | COL FE |  | fatto |
| `.scrittura.turno_in_corso.attivita[].a` | `.write.current_turn.activity[].at` | number | COL FE | istante dell'azione | fatto |

### `shape Panel`

Un riquadro (collettore). `in_lettura`/`in_lettura_da_s` compaiono nello stato iniziale del canale e in `stato-dati`.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.causa` | `.cause` | string | BE:3 COL FE VOICE:2 T:10 |  | fatto |
| `.descrizione` | `.description` | string | BE:4 COL:15 FE:8 VOICE A11Y:2 T:11 |  | fatto |
| `.in_lettura` | `.loading` | bool | BE:3 FE:5 T:8 | dubbio: `loading` vs `reading_in_progress`; e' un booleano/elenco, non un valore mostrato | fatto |
| `.in_lettura_da_s` | `.loading_for_s` | number | BE:2 FE:2 T:3 |  | fatto |
| `.key` | `.key` | string | BE:8 COL:18 FE:19 VOICE:7 A11Y:4 T:40 |  | fatto |
| `.observable` | `.observable` | bool | BE:2 FE:3 T:13 |  | fatto |
| `.readings[]` | `.readings[]` | shape:Reading | BE:4 COL:3 FE:11 A11Y T:13 |  | fatto |
| `.source` | `.source` | string | BE:5 COL:16 FE:5 VOICE:2 T:25 |  | fatto |
| `.spento` | `.disabled` | bool | BE:10 COL:6 FE:13 VOICE A11Y:2 T:21 |  | fatto |
| `.titolo` | `.title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |

### `shape Reading`

Una lettura (`Reading` di `visual/collectors/base.py`): mai un numero senza fonte ed eta' (invarianti 2-4). `detail` e `value` sono per collettore.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.age_seconds` | `.age_seconds` | number | BE:5 COL:2 FE:5 T:6 |  | fatto |
| `.available` | `.available` | bool | BE:5 COL:4 FE:10 VOICE:7 TOOLS T:31 |  | fatto |
| `.data_age_seconds` | `.data_age_seconds` | number|null | BE:2 COL FE:5 T:4 |  | fatto |
| `.detail` | `.detail` | shape:Detail | BE:2 COL:5 FE:11 VOICE:2 A11Y:2 T:32 |  | fatto |
| `.key` | `.key` | string | BE:8 COL:18 FE:19 VOICE:7 A11Y:4 T:40 |  | fatto |
| `.label` | `.label` | string | BE:2 COL:16 FE:23 AP VOICE A11Y:4 T:25 |  | fatto |
| `.observed_at` | `.observed_at` | number | BE:4 COL:2 T:7 |  | fatto |
| `.reason` | `.reason` | string|null | BE:5 COL:6 FE:6 VOICE A11Y T:37 |  | fatto |
| `.source` | `.source` | string | BE:5 COL:16 FE:5 VOICE:2 T:25 |  | fatto |
| `.stale` | `.stale` | bool | BE:2 COL FE:4 VOICE:3 T:8 |  | fatto |
| `.unit` | `.unit` | string | BE:2 COL:14 FE:3 VOICE T:12 |  | fatto |
| `.value` | `.value` | shape:Value | BE:5 COL:3 FE:21 AP VOICE:5 A11Y:4 TOOLS T:56 |  | fatto |
| `.vuoto` | `.empty_label` | string | BE:6 COL:13 FE:16 VOICE:10 A11Y:5 T:61 | etichetta dell'elemento quando non ce ne sono (`nessuna sessione attiva`); il testo resta italiano | fatto |
| `.{etichetta}` | `.{label}` | null | - |  | fatto |

### `shape Detail`

`detail` di una lettura: chiavi per collettore. Le chiavi-dato sono `{...}`. Le righe `non osservato` vengono dalle chiamate `Reading.ok(..., chiave=...)` di `visual/collectors/` (rami rari: costi, soglie, flusso) che ne' la radice sintetica ne' quella del repo raggiungono.

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.action` | `.action` | null | BE COL:2 FE:2 VOICE:6 A11Y T:4 | non osservato; prodotto da cost_alert.py | fatto |
| `.age_days` | `.age_days` | int | COL |  | fatto |
| `.agenti_con_reparto` | `.agents_with_department` | int | COL |  | fatto |
| `.agenti_letti` | `.agents_read` | int | COL FE T |  | fatto |
| `.agenti_senza_reparto` | `.agents_without_department` | int | COL |  | fatto |
| `.altre_attive` | `.other_active` | int | COL T |  | fatto |
| `.attiva_da_secondi` | `.active_for_seconds` | number | COL T |  | fatto |
| `.breached` | `.breached` | null | COL:2 FE A11Y T:4 | non osservato; prodotto da cost_alert.py | fatto |
| `.ciclo_secondi` | `.cycle_seconds` | number | COL FE T |  | fatto |
| `.costo_esatto` | `.exact_cost` | null | COL FE T:2 | non osservato; prodotto da cost_alert.py | fatto |
| `.costo_totale` | `.total_cost` | null | COL T | non osservato; prodotto da cost_alert.py | fatto |
| `.criterio` | `.criterion` | string es. `la più recente` | BE:2 COL A11Y:16 T:6 |  | fatto |
| `.descrizioni.{codice}` | `.descriptions.{code}` | string | - |  | fatto |
| `.disponibile` | `.available` | bool | BE:9 COL:5 FE:13 VOICE:12 A11Y:3 T:31 |  | fatto |
| `.done` | `.done` | int | BE:2 COL:5 VOICE:5 A11Y TOOLS:4 T:56 |  | fatto |
| `.eta_secondi` | `.age_seconds` | number | COL:6 FE T:8 |  | fatto |
| `.eta_ultimo_blocco_s` | `.last_block_age_s` | null | COL FE T | non osservato; prodotto da findings.py | fatto |
| `.eventi` | `.events` | null | BE:4 COL:5 FE:10 VOICE:8 A11Y:4 T:33 | non osservato; prodotto da cost_attribution.py | fatto |
| `.fase` | `.phase` | string es. `attesa_parola_chiave` | BE COL FE:2 VOICE:2 T:5 |  | fatto |
| `.file` | `.file` | string | BE:13 COL:18 FE:10 VOICE:27 A11Y:14 TOOLS:3 T:82 |  | fatto |
| `.files[]` | `.files[]` | array<string> | COL:4 VOICE:5 TOOLS T:12 |  | fatto |
| `.finestra` | `.window` | null | BE:3 COL:2 FE:14 VOICE:4 TOOLS T:13 | non osservato; prodotto da cost_alert.py | fatto |
| `.finestra_secondi` | `.window_seconds` | int | COL |  | fatto |
| `.fonte` | `.source` | string es. `registro di lavoro della sessi` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.fonte_in_corso` | `.in_progress_source` | string | COL FE |  | fatto |
| `.fonte_mappa` | `.map_source` | string | COL FE |  | fatto |
| `.href` | `.href` | string | COL FE:14 A11Y:7 T:25 |  | fatto |
| `.in_corso` | `.in_progress` | int | BE COL:4 FE:5 VOICE:2 A11Y T:14 |  | fatto |
| `.in_pausa` | `.paused` | bool | COL VOICE T:2 |  | fatto |
| `.lanci` | `.launches` | int | COL:3 FE:2 T:3 |  | fatto |
| `.letto_il` | `.read_at` | number | BE COL FE T:2 |  | fatto |
| `.limite` | `.limit` | string | BE:7 COL:3 FE:5 VOICE:3 A11Y:18 T:16 |  | fatto |
| `.malformate` | `.malformed_count` | int | COL:3 FE A11Y T:3 | dubbio: `malformate` (flussi) vs `malformed` (events): stesso significato? | fatto |
| `.malformed` | `.malformed` | int | COL:2 FE T |  | fatto |
| `.modelli` | `.models` | null | BE COL FE:2 VOICE:2 T:4 | non osservato; prodotto da cost_alert.py | fatto |
| `.motivo` | `.reason` | null | BE:6 COL:5 FE:13 VOICE:9 A11Y:2 TOOLS T:40 | non osservato; prodotto da cost_alert.py | fatto |
| `.muto_durante_tts` | `.muted_during_tts` | bool | COL VOICE T:2 |  | fatto |
| `.non_attribuiti_reparto` | `.unattributed_department` | null | COL FE T:2 | non osservato; prodotto da cost_attribution.py | fatto |
| `.non_attribuiti_tsk` | `.unattributed_tsk` | null | COL FE T:2 | non osservato; prodotto da cost_attribution.py | fatto |
| `.non_osservabili` | `.unobservable` | object | BE:2 COL FE:3 T:6 | non osservato; prodotto da departments.py | fatto |
| `.note` | `.notes` | string | COL:4 FE:7 VOICE:4 TOOLS T:7 |  | fatto |
| `.parziale` | `.partial` | bool | BE COL:4 FE:7 A11Y T:9 |  | fatto |
| `.per_codice.{livello}.{codice}` | `.by_code.{level}.{code}` | int | - |  | fatto |
| `.per_epica` | `.by_epic` | null | COL FE T:2 | non osservato; prodotto da cost_attribution.py | fatto |
| `.per_reparto` | `.by_department` | null | BE COL:3 FE:2 A11Y T:8 | non osservato; prodotto da cost_attribution.py | fatto |
| `.per_stato` | `.by_status` | null | BE COL:2 T | non osservato; prodotto da findings.py | fatto |
| `.per_tsk` | `.by_tsk` | null | COL FE T:2 | non osservato; prodotto da cost_attribution.py | fatto |
| `.periodo` | `.period` | null | COL:2 FE:2 T:4 | non osservato; prodotto da cost_attribution.py | fatto |
| `.primo_proposto_ora` | `.first_proposed_now` | null | COL FE | non osservato; prodotto da findings.py | fatto |
| `.ragione` | `.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.ragioni` | `.reasons` | null | BE:2 COL:2 FE T:6 | non osservato; prodotto da cost_attribution.py | fatto |
| `.ratio` | `.ratio` | null | COL FE:2 A11Y T:3 | non osservato; prodotto da cost_alert.py | fatto |
| `.regole` | `.rules` | object | BE COL:4 FE:10 VOICE:4 A11Y:3 TOOLS T:17 | non osservato; prodotto da departments.py | fatto |
| `.regole.dato_dominante` | `.rules.dominant_data` | string | COL FE T |  | fatto |
| `.regole.gravita[]` | `.rules.severity[]` | array<string> | BE:3 COL:6 FE:8 A11Y:2 T:17 |  | fatto |
| `.regole.gravita_default` | `.rules.default_severity` | string | COL |  | fatto |
| `.regole.gravita_non_coordinamento` | `.rules.non_coordination_severity` | string | COL FE T |  | fatto |
| `.regole.provvisoria` | `.rules.provisional` | bool | BE COL:3 FE VOICE T:5 |  | fatto |
| `.reparti[]` | `.departments[]` | array<object> | BE:2 COL:4 FE:8 VOICE:4 A11Y:18 T:16 |  | fatto |
| `.reparti[].agenti[]` | `.departments[].agents[]` | array<string> | BE:4 COL:6 FE:15 VOICE:3 A11Y:20 T:43 |  | fatto |
| `.reparti[].agenti_n` | `.departments[].agents_count` | int | COL FE T |  | fatto |
| `.reparti[].agenti_non_in_elenco[]` | `.departments[].agents_not_listed[]` | array | COL FE T |  | fatto |
| `.reparti[].conteggi_gravita.{gravita}` | `.departments[].severity_counts.{severity}` | int | - |  | fatto |
| `.reparti[].dominante` | `.departments[].dominant` | null | COL:2 FE T:3 |  | fatto |
| `.reparti[].in_corso` | `.departments[].in_progress` | null | BE COL:4 FE:5 VOICE:2 A11Y T:14 |  | fatto |
| `.reparti[].in_corso_osservabile` | `.departments[].in_progress_observable` | bool | COL T |  | fatto |
| `.reparti[].in_corso_perimetro` | `.departments[].in_progress_scope` | string | COL FE T |  | fatto |
| `.reparti[].in_corso_ragione` | `.departments[].in_progress_reason` | string | COL FE T |  | fatto |
| `.reparti[].in_corso_stantio` | `.departments[].in_progress_stale` | bool | COL FE T |  | fatto |
| `.reparti[].letture[]` | `.departments[].readings[]` | array | BE:5 COL:11 FE:10 A11Y:2 T:35 |  | fatto |
| `.reparti[].nessuna_lettura` | `.departments[].no_reading` | string | COL T |  | fatto |
| `.reparti[].nome` | `.departments[].name` | string | BE:12 COL:10 FE:31 AP VOICE:16 A11Y:13 T:88 |  | fatto |
| `.reparti[].slug` | `.departments[].slug` | string | BE COL:4 FE A11Y T:17 |  | fatto |
| `.righe` | `.rows` | null | BE:4 COL:9 FE:19 VOICE:6 A11Y:9 T:63 |  | fatto |
| `.segmenti` | `.segments` | int | COL FE VOICE:14 T:30 |  | fatto |
| `.senza_costo` | `.without_cost` | null | COL FE T | non osservato; prodotto da cost_attribution.py | fatto |
| `.senza_sessione` | `.without_session` | null | COL T | non osservato; prodotto da session_flows.py | fatto |
| `.sessione` | `.session` | string | BE:10 COL:16 FE:13 AP VOICE:30 A11Y:3 T:63 |  | fatto |
| `.sessioni` | `.sessions` | null | BE:6 COL:8 FE:10 VOICE:4 A11Y:2 T:16 | non osservato; prodotto da cost_alert.py | fatto |
| `.silenzio_secondi` | `.silence_seconds` | int | COL FE:2 |  | fatto |
| `.singolare` | `.singular` | string | COL FE:2 VOICE T:2 |  | fatto |
| `.soglia` | `.threshold` | null | BE:2 COL:5 FE:11 VOICE:5 A11Y:23 TOOLS T:29 | non osservato; prodotto da cost_alert.py | fatto |
| `.stati` | `.statuses` | object | BE:3 COL:2 FE:8 VOICE:3 A11Y:8 T:27 | non osservato; prodotto da department_readings.py | fatto |
| `.stati.{reparto}` | `.statuses.{department}` | string | - |  | fatto |
| `.stato` | `.status` | string es. `vuoto`, `non_osservabile`, `spenta` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.stimati` | `.estimated` | null | COL FE:2 T:2 | non osservato; prodotto da cost_alert.py | fatto |
| `.task` | `.task` | string | BE COL:5 FE:3 VOICE:8 A11Y T:32 |  | fatto |
| `.terminati` | `.finished` | int | COL:2 FE A11Y T:2 |  | fatto |
| `.threshold_usd` | `.threshold_usd` | null | COL:2 FE A11Y T:3 | non osservato; prodotto da cost_alert.py | fatto |
| `.total` | `.total` | int | COL:2 VOICE:2 A11Y T:4 |  | fatto |
| `.totale` | `.total` | int | BE:3 COL:5 FE:8 VOICE:4 A11Y T:18 | stesso nome nuovo di `detail.total` (kanban) ma su letture diverse: nessuna collisione nello stesso oggetto | fatto |
| `.troncato` | `.truncated` | null | BE:2 COL FE:2 VOICE A11Y:2 T:5 | non osservato; prodotto da cost_attribution.py | fatto |
| `.valuta` | `.currency` | null | BE COL T:2 | non osservato; prodotto da cost_attribution.py | fatto |
| `.{etichetta}` | `.{label}` | null | - |  | fatto |
| `.modelli[]` | `.models[]` | array<object> | COL FE | dettaglio costi per modello | fatto |
| `.sessioni[]` | `.sessions[]` | array<object> | COL FE | dettaglio costi per sessione | fatto |

### `shape Value`

`value` di una lettura (e `valore` di un fatto): scalare, array, o oggetto chiavi-dato (R3).

| Chiave vecchia | Chiave nuova | Tipo / valori | Consumatori | Note | Fatto |
|---|---|---|---|---|---|
| `.{chiave}` | `.{key}` | int | - |  | fatto |
| `.{reparto}.data_at` | `.{department}.data_at` | number|null | COL:17 FE T:12 | fatto |
| `.{reparto}.dati.bypass.adr` | `.{department}.data.bypass.adr` | string | COL T |  | fatto |
| `.{reparto}.dati.bypass.data_at` | `.{department}.data.bypass.data_at` | number | COL:17 FE T:12 |  | fatto |
| `.{reparto}.dati.bypass.fonte` | `.{department}.data.bypass.source` | string es. `validation/release-gates/v2.50` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.{reparto}.dati.bypass.motivo` | `.{department}.data.bypass.reason` | string | BE:6 COL:5 FE:13 VOICE:9 A11Y:2 TOOLS T:40 | controllare collisione con `ragione`/`reason` sullo stesso oggetto | fatto |
| `.{reparto}.dati.bypass.presente` | `.{department}.data.bypass.present` | bool | COL:10 FE:5 VOICE:4 A11Y:2 T:18 |  | fatto |
| `.{reparto}.dati.cqrl.finding.{gravita}` | `.{department}.data.cqrl.finding.{severity}` | int | - |  | fatto |
| `.{reparto}.dati.cqrl.report_letti` | `.{department}.data.cqrl.reports_read` | int | COL FE T |  | fatto |
| `.{reparto}.dati.cqrl.report_malformati` | `.{department}.data.cqrl.reports_malformed` | int | COL FE T:2 |  | fatto |
| `.{reparto}.dati.cqrl.verdetti.{gravita}` | `.{department}.data.cqrl.verdicts.{severity}` | int | - |  | fatto |
| `.{reparto}.dati.lint.avviso` | `.{department}.data.lint.avviso` | int | BE:2 COL:6 FE:12 VOICE:5 T:25 | id di gravita': e' anche un VALORE di `gravita`/`severity`; vedi regola dei valori | fatto |
| `.{reparto}.dati.lint.errore` | `.{department}.data.lint.errore` | int | BE:11 COL:5 FE:20 VOICE:18 A11Y:5 T:43 |  | fatto |
| `.{reparto}.dati.malformati[]` | `.{department}.data.malformed[]` | array<object> | COL FE T:2 |  | fatto |
| `.{reparto}.dati.malformati[].fonte` | `.{department}.data.malformed[].source` | string es. `code_quality/reports/wiki-lint` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.{reparto}.dati.malformati[].ragione` | `.{department}.data.malformed[].reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.{reparto}.dati.min_run_reports` | `.{department}.data.min_run_reports` | int | COL T |  | fatto |
| `.{reparto}.dati.mode` | `.{department}.data.mode` | string es. `blocking` | COL VOICE:6 T:19 |  | fatto |
| `.{reparto}.dati.pagine_per_stato.{stato}` | `.{department}.data.pages_by_status.{status}` | int | - |  | fatto |
| `.{reparto}.dati.pagine_totale` | `.{department}.data.pages_total` | int | COL FE T |  | fatto |
| `.{reparto}.dati.passi[]` | `.{department}.data.steps[]` | array<object> | BE COL FE VOICE A11Y:4 T:8 |  | fatto |
| `.{reparto}.dati.passi[].esito` | `.{department}.data.steps[].outcome` | string es. `mancante`, `non_osservabile`, `fatto` | BE:9 COL:5 FE:24 VOICE:8 A11Y:24 T:70 |  | fatto |
| `.{reparto}.dati.passi[].eta_di` | `.{department}.data.steps[].age_of` | string | COL FE T:2 |  | fatto |
| `.{reparto}.dati.passi[].eta_secondi` | `.{department}.data.steps[].age_seconds` | number | COL:6 FE T:8 |  | fatto |
| `.{reparto}.dati.passi[].fonte` | `.{department}.data.steps[].source` | string es. `validation/runs/`, `.claude/skills/release-validat`, `validation/release-gates/v2.50`, `CHANGELOG.md` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.{reparto}.dati.passi[].numero` | `.{department}.data.steps[].number` | int | BE:4 COL:8 FE:12 VOICE:9 A11Y:6 TOOLS T:32 |  | fatto |
| `.{reparto}.dati.passi[].testo` | `.{department}.data.steps[].text` | string | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.{reparto}.dati.relazioni.costruito_in_s` | `.{department}.data.relations.built_in_s` | number | BE COL |  | fatto |
| `.{reparto}.dati.relazioni.eta_secondi` | `.{department}.data.relations.age_seconds` | number | COL:6 FE T:8 |  | fatto |
| `.{reparto}.dati.relazioni.non_risolte` | `.{department}.data.relations.unresolved` | int | COL FE T |  | fatto |
| `.{reparto}.dati.relazioni.nota_eta` | `.{department}.data.relations.age_note` | string | COL FE T |  | fatto |
| `.{reparto}.dati.relazioni.per_origine.{origine}` | `.{department}.data.relations.by_origin.{origin}` | int | - |  | fatto |
| `.{reparto}.dati.relazioni.totale` | `.{department}.data.relations.total` | int | BE:3 COL:5 FE:8 VOICE:4 A11Y T:18 | stesso nome nuovo di `detail.total` (kanban) ma su letture diverse: nessuna collisione nello stesso oggetto | fatto |
| `.{reparto}.dati.tag` | `.{department}.data.tag` | string | BE COL FE:4 A11Y:8 T:11 |  | fatto |
| `.{reparto}.dati.tag_data_at` | `.{department}.data.tag_data_at` | number | COL |  | fatto |
| `.{reparto}.dati.ultima_voce_log` | `.{department}.data.last_log_entry` | string | COL FE T |  | fatto |
| `.{reparto}.dati.voci_log_lette` | `.{department}.data.log_entries_read` | int | COL T |  | fatto |
| `.{reparto}.dominante` | `.{department}.dominant` | object|null | COL:2 FE T:3 | fatto |
| `.{reparto}.dominante.agente` | `.{department}.dominant.agent` | null | BE COL:12 FE:8 VOICE:10 A11Y T:38 |  | fatto |
| `.{reparto}.dominante.data_at` | `.{department}.dominant.data_at` | number | COL:17 FE T:12 |  | fatto |
| `.{reparto}.dominante.esito` | `.{department}.dominant.outcome` | string es. `mancante` | BE:9 COL:5 FE:24 VOICE:8 A11Y:24 T:70 |  | fatto |
| `.{reparto}.dominante.eta_di` | `.{department}.dominant.age_of` | string | COL FE T:2 |  | fatto |
| `.{reparto}.dominante.eta_secondi` | `.{department}.dominant.age_seconds` | number | COL:6 FE T:8 |  | fatto |
| `.{reparto}.dominante.fonte` | `.{department}.dominant.source` | string es. `wiki/lint/2026-11-18-lint-repo`, `validation/runs/`, `wiki/log.md` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.{reparto}.dominante.gravita` | `.{department}.dominant.severity` | string es. `errore`, `avviso`, `info` | BE:3 COL:6 FE:8 A11Y:2 T:17 |  | fatto |
| `.{reparto}.dominante.numero` | `.{department}.dominant.number` | int | BE:4 COL:8 FE:12 VOICE:9 A11Y:6 TOOLS T:32 |  | fatto |
| `.{reparto}.dominante.pagina` | `.{department}.dominant.page` | string | BE:6 COL:12 FE:36 AP VOICE:9 A11Y:22 TOOLS T:74 |  | fatto |
| `.{reparto}.dominante.ragione` | `.{department}.dominant.reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.{reparto}.dominante.report` | `.{department}.dominant.report` | string | BE:2 COL:2 FE:2 VOICE:2 A11Y T:21 |  | fatto |
| `.{reparto}.dominante.stato_pagina` | `.{department}.dominant.page_status` | string es. `non dichiarato` | COL FE T:2 |  | fatto |
| `.{reparto}.dominante.testo` | `.{department}.dominant.text` | string | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.{reparto}.dominante.titolo` | `.{department}.dominant.title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.{reparto}.eta_secondi` | `.{department}.age_seconds` | number|null | COL:6 FE T:8 | fatto |
| `.{reparto}.fonte` | `.{department}.source` | string es. `tools/analytics/cost_alert.py `, `code_quality/reports/*.json|*.`, `.claude/skills/release-validat`, `tools/graph/build_graph.py (wi` | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 | fatto |
| `.{reparto}.forma` | `.{department}.shape` | string es. `soglia`, `esiti`, `gate`, `documenti` | BE:6 COL:6 FE:16 VOICE:2 A11Y:6 T:43 | dubbio: `form`/`shape`; valori `valore`/`mappa` ecc. restano | fatto |
| `.{reparto}.letture[]` | `.{department}.readings[]` | array<object> | BE:5 COL:11 FE:10 A11Y:2 T:35 |  | fatto |
| `.{reparto}.letture[].agente` | `.{department}.readings[].agent` | null | BE COL:12 FE:8 VOICE:10 A11Y T:38 |  | fatto |
| `.{reparto}.letture[].data_at` | `.{department}.readings[].data_at` | number|null | COL:17 FE T:12 | fatto |
| `.{reparto}.letture[].esito` | `.{department}.readings[].outcome` | string es. `mancante`, `non_osservabile`, `fatto` | BE:9 COL:5 FE:24 VOICE:8 A11Y:24 T:70 |  | fatto |
| `.{reparto}.letture[].eta_di` | `.{department}.readings[].age_of` | string | COL FE T:2 |  | fatto |
| `.{reparto}.letture[].eta_secondi` | `.{department}.readings[].age_seconds` | number|null | COL:6 FE T:8 | fatto |
| `.{reparto}.letture[].fonte` | `.{department}.readings[].source` | string | BE:11 COL:16 FE:25 VOICE:2 A11Y:9 T:54 |  | fatto |
| `.{reparto}.letture[].gravita` | `.{department}.readings[].severity` | string es. `avviso`, `info`, `errore` | BE:3 COL:6 FE:8 A11Y:2 T:17 |  | fatto |
| `.{reparto}.letture[].numero` | `.{department}.readings[].number` | int | BE:4 COL:8 FE:12 VOICE:9 A11Y:6 TOOLS T:32 |  | fatto |
| `.{reparto}.letture[].pagina` | `.{department}.readings[].page` | string | BE:6 COL:12 FE:36 AP VOICE:9 A11Y:22 TOOLS T:74 |  | fatto |
| `.{reparto}.letture[].ragione` | `.{department}.readings[].reason` | string | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 |  | fatto |
| `.{reparto}.letture[].report` | `.{department}.readings[].report` | string | BE:2 COL:2 FE:2 VOICE:2 A11Y T:21 |  | fatto |
| `.{reparto}.letture[].stato_pagina` | `.{department}.readings[].page_status` | string es. `non dichiarato`, `draft` | COL FE T:2 |  | fatto |
| `.{reparto}.letture[].testo` | `.{department}.readings[].text` | string | BE:12 COL:15 FE:46 AP VOICE:28 A11Y:22 TOOLS T:110 |  | fatto |
| `.{reparto}.letture[].titolo` | `.{department}.readings[].title` | string | BE:6 COL:16 FE:30 VOICE:3 A11Y:2 T:36 |  | fatto |
| `.{reparto}.letture[].verdetto` | `.{department}.readings[].verdict` | string es. `conditional`, `pass`, `reject` | BE COL:3 FE:3 A11Y:5 T:10 |  | fatto |
| `.{reparto}.ragione` | `.{department}.reason` | string|null | BE:13 COL:15 FE:32 VOICE:2 A11Y TOOLS T:42 | fatto |
| `.{reparto}.regola_gravita` | `.{department}.severity_rule` | string | BE COL:4 FE T:7 |  | fatto |
| `.{reparto}.reparto` | `.{department}.department` | string es. `governo`, `qualita`, `rilascio`, `conoscenza` | BE COL:7 FE:7 VOICE:2 A11Y:5 T:22 |  | fatto |
| `.{reparto}.stato` | `.{department}.status` | string es. `non_osservabile`, `spenta`, `leggibile` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.{reparto}.{etichetta}` | `.{department}.{label}` | null | - |  | fatto |
| `.[]` | `.[]` | array<object/string> | BE:5 COL:3 FE:21 AP VOICE:5 A11Y:4 TOOLS T:56 |  | fatto |
| `.[].agente` | `.[].agent` | string | BE COL:12 FE:8 VOICE:10 A11Y T:38 |  | fatto |
| `.[].avanzamento` | `.[].progress` | string | BE:3 COL FE VOICE:2 T:5 |  | fatto |
| `.[].avvisi` | `.[].warnings` | int | BE COL FE:5 VOICE T:8 |  | fatto |
| `.[].epica` | `.[].epic` | string | BE COL:2 FE T:11 |  | fatto |
| `.[].fatti` | `.[].facts` | string | BE:3 COL:2 FE:6 A11Y:6 T:27 | come chiave di `/api/fatti` e' l'elenco dei fatti; come CHIAVE-DATO di `sprint.*` e' lo stato kanban `fatti` (vedi {chiave}) | fatto |
| `.[].fine_ts` | `.[].end_ts` | string|null | COL:2 FE:2 | | fatto |
| `.[].id` | `.[].id` | string | BE:10 COL:9 FE:30 AP VOICE:17 A11Y:17 T:133 |  | fatto |
| `.[].in_corso` | `.[].in_progress` | bool | BE COL:4 FE:5 VOICE:2 A11Y T:14 |  | fatto |
| `.[].inizio_ts` | `.[].start_ts` | string | COL:2 FE:2 |  | fatto |
| `.[].letture[]` | `.[].readings[]` | array | BE:5 COL:11 FE:10 A11Y:2 T:35 |  | fatto |
| `.[].obiettivo` | `.[].goal` | string | BE COL T:3 |  | fatto |
| `.[].padre` | `.[].parent` | null | BE COL:2 FE:2 A11Y T:6 |  | fatto |
| `.[].quando` | `.[].at` | string | BE:9 COL:12 FE:33 VOICE:16 A11Y:5 TOOLS T:40 | dubbio: `when` vs `at`; e' un timestamp | fatto |
| `.[].scadenza` | `.[].deadline` | string | BE:2 COL:5 FE:2 VOICE:2 A11Y T:7 |  | fatto |
| `.[].secondi` | `.[].seconds` | number | BE:4 COL:4 FE:12 VOICE:8 T:14 |  | fatto |
| `.[].sessione` | `.[].session` | string | BE:10 COL:16 FE:13 AP VOICE:30 A11Y:3 T:63 |  | fatto |
| `.[].silenzio_secondi` | `.[].silence_seconds` | number | COL FE:2 |  | fatto |
| `.[].stato` | `.[].status` | string es. `done`, `in_corso`, `finito` | BE:19 COL:16 FE:53 VOICE:22 A11Y:35 T:136 | i VALORI restano in italiano (regola dei valori) | fatto |
| `.[].strumento` | `.[].tool` | string es. `Grep` | BE:2 COL:7 FE:5 VOICE:5 A11Y:2 T:9 |  | fatto |
| `.[].su` | `.[].target` | string | BE:11 COL:9 FE:25 VOICE:32 A11Y:33 TOOLS:2 T:108 | `su` = su cosa agisce lo strumento (file/pattern) | fatto |
| `.[].task` | `.[].task` | string | BE COL:5 FE:3 VOICE:8 A11Y T:32 |  | fatto |
| `.[].task_id` | `.[].task_id` | string | COL:5 FE:3 A11Y:2 T:15 |  | fatto |
| `.[].tipo` | `.[].type` | null | BE:6 COL:6 FE:15 VOICE:9 A11Y:3 T:30 |  | fatto |
| `.[].ts` | `.[].ts` | string | BE COL:6 FE:2 VOICE:3 A11Y:4 TOOLS T:19 |  | fatto |
| `.[].{etichetta}` | `.[].{label}` | int | - |  | fatto |
| `.[].costo` | `.[].cost` | number | COL | costi per TSK/epica/reparto, per modello, per sessione | fatto |
| `.[].reparto` | `.[].department` | string | COL FE | riga di `by_department` | fatto |
| `.[].agenti` | `.[].agents` | int | COL FE | riga di `by_department`; nei flussi e' l'elenco degli agenti (`.[].agents[]`) | fatto |
| `.[].modello` | `.[].model` | string | COL FE |  | fatto |
| `.[].titolo` | `.[].title` | string|null | COL FE | titolo della sessione | fatto |
| `.[].livello` | `.[].level` | string | COL | riga degli avvisi del coordinamento | fatto |
| `.[].avviso` | `.[].warning` | string | COL FE | testo dell'avviso del coordinamento | fatto |
| `.[].da` | `.[].from` | string | COL FE | arco del flusso | fatto |
| `.[].a` | `.[].to` | string | COL FE | arco del flusso | fatto |
| `.[].padre_nel_registro` | `.[].parent_in_log` | bool | COL FE | arco del flusso | fatto |
| `.[].sequenza` | `.[].sequence` | array<string> | COL FE | flussi per sessione | fatto |
| `.[].agenti[]` | `.[].agents[]` | array<object> | COL FE | flussi per sessione | fatto |
| `.[].agenti[].agente` | `.[].agents[].agent` | string | COL FE |  | fatto |
| `.[].agenti[].lanciato_ts` | `.[].agents[].launched_ts` | string|null | COL FE |  | fatto |
| `.[].agenti[].terminato_ts` | `.[].agents[].finished_ts` | string|null | COL FE |  | fatto |
| `.[].agenti[].esito` | `.[].agents[].outcome` | string | COL FE | i VALORI restano in italiano | fatto |
| `.[].agenti[].durata_secondi` | `.[].agents[].duration_seconds` | number|null | COL FE |  | fatto |
| `.[].agenti[].pagine_wiki[]` | `.[].agents[].wiki_pages[]` | array<string> | COL FE |  | fatto |
| `.[].agenti[].letture[]` | `.[].agents[].readings[]` | array<object> | COL FE |  | fatto |
| `.[].agenti[].letture[].pagina` | `.[].agents[].readings[].page` | string | COL FE |  | fatto |
| `.[].agenti[].letture[].ts` | `.[].agents[].readings[].ts` | string | COL FE |  | fatto |
| `.[].agenti[].task_id` | `.[].agents[].task_id` | string | COL FE |  | fatto |
| `.[].durata_secondi` | `.[].duration_seconds` | number|null | COL FE |  | fatto |
| `.[].esito` | `.[].outcome` | string | COL FE | i VALORI restano in italiano | fatto |
| `.[].pagine_wiki[]` | `.[].wiki_pages[]` | array<string> | COL FE |  | fatto |
| `.[].nota_wiki` | `.[].wiki_note` | string|null | COL FE |  | fatto |
| `.[].letture[].pagina` | `.[].readings[].page` | string | COL FE | sub-agenti in corso | fatto |
| `.[].letture[].ts` | `.[].readings[].ts` | string | COL FE | sub-agenti in corso | fatto |
| `.{reparto}.letture[].valore` | `.{department}.readings[].value` | number | COL FE | lettura di dettaglio Governo (soglia) | fatto |
| `.{reparto}.letture[].soglia` | `.{department}.readings[].threshold` | number | COL FE |  | fatto |
| `.{reparto}.letture[].unita` | `.{department}.readings[].unit` | string | COL FE |  | fatto |
| `.{reparto}.letture[].periodo` | `.{department}.readings[].period` | string | COL FE |  | fatto |
| `.{reparto}.letture[].superata` | `.{department}.readings[].exceeded` | bool | COL FE |  | fatto |
| `.{reparto}.letture[].regola_fonte` | `.{department}.readings[].rule_source` | string | COL FE |  | fatto |
| `.{reparto}.letture[].regola_testo` | `.{department}.readings[].rule_text` | string|null | COL FE |  | fatto |
| `.{reparto}.letture[].action` | `.{department}.readings[].action` | string | COL FE |  | fatto |
| `.{reparto}.dati.regole[]` | `.{department}.data.rules[]` | array<object> | COL FE |  | fatto |
| `.{reparto}.dati.regole[].valore` | `.{department}.data.rules[].value` | number | COL FE |  | fatto |
| `.{reparto}.dati.regole[].soglia` | `.{department}.data.rules[].threshold` | number | COL FE |  | fatto |
| `.{reparto}.dati.regole[].unita` | `.{department}.data.rules[].unit` | string | COL FE |  | fatto |
| `.{reparto}.dati.regole[].periodo` | `.{department}.data.rules[].period` | string | COL FE |  | fatto |

## Consumatori reali del contratto (per TSK-1351..1356)

File che chiamano un endpoint della plancia o aprono il canale SSE (ricerca testuale di `/api/<endpoint>`, `EventSource`, `coordinamento/vista`). Una chiave si rinomina in **ognuno** di questi, nello stesso commit logico (US-485 AC4).

Nota: le righe `FE`, `A11Y` e `T` sono lo stato dei file al momento della rinomina; la pagina precedente, i suoi test e i suoi oracoli sono stati tolti (la pagina servita e' `visual/static/dist/`, il sorgente `visual/web/src/`), e l'endpoint `/api/vista/pannelli` con loro.

| Etichetta | File |
|---|---|
| `BE` (14) | `visual/api/events.py`, `visual/api/facts.py`, `visual/api/graph_map.py`, `visual/api/findings.py`, `visual/api/writing.py`, `visual/api/state.py`, `visual/api/data_status.py`, `visual/api/view.py`, `visual/facts.py`, `visual/dashboard.py`, `visual/access_log.py`, `visual/findings_actions.py`, `visual/server.py`, `visual/data_status.py` |
| `COL` (2) | `visual/collectors/coordination.py`, `visual/collectors/findings.py` |
| `FE` (23) | `visual/static/mascotte.js`, `visual/static/vista/canale.js`, `visual/static/vista/ciclo.js`, `visual/static/vista/comandi.js`, `visual/static/vista/costi-letture.js`, `visual/static/vista/eventi.js`, `visual/static/vista/fonti.js`, `visual/static/vista/grafo-liste.js`, `visual/static/vista/grafo-riproduzione.js`, `visual/static/vista/grafo-vicinato.js`, `visual/static/vista/pannelli.js`, `visual/static/vista/pannelli/_resoconto-struttura.js`, `visual/static/vista/pannelli/avviso-rilievi.js`, `visual/static/vista/pannelli/costi.js`, `visual/static/vista/pannelli/flusso.js`, `visual/static/vista/pannelli/gate.js`, `visual/static/vista/pannelli/grafo.js`, `visual/static/vista/pannelli/plancia.js`, `visual/static/vista/pannelli/reparti.js`, `visual/static/vista/pannelli/rilievi.js`, `visual/static/vista/pannelli/stato.js`, `visual/static/vista/resoconto-regole.js`, `visual/static/vista/verificatore.js` |
| `A11Y` (6) | `tools/a11y/difetti-simulazione.mjs`, `tools/a11y/oracoli/bersagli.js`, `tools/a11y/oracoli/lib.js`, `tools/a11y/oracoli/mutazioni/v7-gate-non-osservabile.js`, `tools/a11y/oracoli/v6-build.mjs`, `tools/a11y/oracoli/v7v8v11g6.js` |
| `T` (49) | `tests/visual/_fuoco_riavvio_oracolo.mjs`, `tests/visual/_ordine_tab_oracolo.js`, `tests/visual/_pannelli_sintetici.py`, `tests/visual/_plancia_altezza_oracolo.js`, `tests/visual/_resoconto_aperti_oracolo.js`, `tests/visual/_resoconto_canale_oracolo.js`, `tests/visual/_resoconto_filtro_oracolo.js`, `tests/visual/_resoconto_oracolo.js`, `tests/visual/_verifica_aperta_oracolo.js`, `tests/visual/_verificatore_prova.js`, `tests/visual/avvio_comando.mjs`, `tests/visual/canale_oracolo.mjs`, `tests/visual/conserva_oracolo.mjs`, `tests/visual/gate_browser.mjs`, `tests/visual/grafo_attesa_browser.mjs`, `tests/visual/grafo_rimontaggio_browser.mjs`, `tests/visual/oracolo_grafo_liste.js`, `tests/visual/pannello_comandi.mjs`, `tests/visual/test_api_findings.py`, `tests/visual/test_avviso_rilievi.py`, `tests/visual/test_canale_client.py`, `tests/visual/test_action_queue.py`, `tests/visual/test_difetti_pagina_proposte.py`, `tests/visual/test_facts.py`, `tests/visual/test_gate.py`, `tests/visual/test_graph.py`, `tests/visual/test_graph_lists.py`, `tests/visual/test_graph_map.py`, `tests/visual/test_grafo_rimontaggio.py`, `tests/visual/test_mascot_and_parity.py`, `tests/visual/test_nessun_ponteggio.py`, `tests/visual/test_pannello_flusso.py`, `tests/visual/test_pannello_reparti.py`, `tests/visual/test_pannello_rilievi.py`, `tests/visual/test_status_panel.py`, `tests/visual/test_dashboard.py`, `tests/visual/test_access_log.py`, `tests/visual/test_report_agents.py`, `tests/visual/test_report_open.py`, `tests/visual/test_report_channel.py`, `tests/visual/test_rilievi.py`, `tests/visual/test_findings_writing.py`, `tests/visual/test_api_router.py`, `tests/visual/test_writing.py`, `tests/visual/test_sse.py`, `tests/visual/test_data_status.py`, `tests/visual/test_data_status_minor.py`, `tests/visual/test_open_check.py`, `tests/visual/test_voice_channel.py` |

Note sul perimetro, verificate con la stessa ricerca:

- `AP` (`voice/review/azioni_pagina.cjs`) **non legge l'API**: elenca le azioni dall'albero di accessibilita' della pagina
  (id, `data-nav`, ruoli). La sua dipendenza dal contratto e' indiretta: passa dal DOM che il frontend nuovo produce, non
  dalle chiavi JSON. I match `AP` nelle righe sono omonimie. Il TSK che lo allinea deve guardare gli **id/`data-nav`**, non questa tabella.
- `COL` (`visual/collectors/*.py`) **producono** le chiavi di `detail`/`value`: sono il lato server della rinomina, non consumatori.
  Il collettore `ascolto_review` produce `detail.fase`, `segmenti`, `eta_secondi`, `in_pausa`, `muto_durante_tts`, `attiva_da_secondi`.
- `VOICE` altro (`voice/runtime/*`) chiama `/api/chat` di Ollama: non e' la plancia.
- La plancia nuova (React) non esiste ancora: non ha consumatori da elencare; nasce con le chiavi nuove (US-485 AC4).
- `deliverables/plancia-redesign/**` contiene prototipi e oracoli storici che citano le vecchie chiavi: fuori perimetro del contratto
  (non sono serviti ne' eseguiti dalla suite); se TSK-1357 li vuole nel grep va deciso li'.


## Valori: cosa resta in italiano e cosa cambia (AC3)

**Restano in italiano (R2)**: tutti i testi per le persone (`titolo`, `descrizione`, `ragione`, `label`, `vuoto`,
`parola`, `testo`, `domanda`, `conseguenza`, `avvertenza`, `nota_eta`, `note`) e gli id enumerati sotto, che il
frontend e i test confrontano come stringhe:

| Campo (vecchio -> nuovo) | Valori (invariati) | Origine |
|---|---|---|
| `stato` -> `status` (righe di `stato-dati`) | `letta`, `stantia`, `guasta`, `spenta`, `in_lettura` | `visual/data_status.py` |
| `parola` -> `word`, `parole` -> `words` | testi mostrati (`letta`, `in lettura`...) | `visual/data_status.py` |
| `gravita` -> `severity`, `gravita_massima` -> `max_severity` | `errore`, `avviso`, `info`, `non_osservabile` | `visual/facts.py` |
| `stato` -> `status` (esito di `/api/invia`, `/api/rispondi`) | `avviato`, `in-coda`, `conferma-richiesta`, `non-disponibile`, `occupato`, `nessun-gate`, `argomento-mancante`, `nessun-turno` | `visual/submit.py`, `visual/api/writing.py` |
| `stato` -> `status` (esito di `/api/rilievi/azione`) | `eseguito`, `rifiutato`, `conflitto`, `non-disponibile` | `visual/api/findings.py` |
| `stato` -> `status` (grafo) | `ok`, `spento`, `non osservabile` | `visual/api/graph_map.py` |
| `turn.phase` | valori del turno (es. `inattivo`) | `visual/channel.py` |
| `azione` -> `action` (ingresso) | `conferma`, `riclassifica`, `scarta` | `visual/findings_actions.py` |
| `tipo` -> `type` in `valore[]` degli eventi | gia' inglesi (`finished`, `started`...) | `visual/collectors/events.py` |
| `reparto` -> `department` | id di reparto (`conoscenza`, `governo`, `qualita`, `rilascio`, ...): dato (R3) | `visual/collectors/department_details/` |

**Cambiano** (nomi, non valori): le chiavi di tutte le sezioni sopra; i **nomi dei messaggi SSE** (tabella dedicata);
Nessun tipo
dell'API ha un nome proprio a parte i messaggi SSE (le risposte non portano un campo `type` discriminante).

**Punto aperto P4**: gli id enumerati sono interni (non mostrati: la persona vede `parola`). Tradurli in inglese
sarebbe coerente con il codice in inglese ma cambia i **valori**, fuori da US-485 AC2: da decidere in una storia a parte.

## Punti aperti

| # | Punto | Proposta |
|---|---|---|
| P1 | AC3 di US-485 («nessuna chiave italiana») vs chiavi-dato (R3) | leggere AC3 come «chiavi del codice»; il controllo di TSK-1357 esclude i segmenti `{...}` di questa tabella |
| P2 | percorsi degli endpoint italiani (`/api/stato-dati`, `/api/fatti`, `/api/rilievi`) | fuori scope; se si cambiano serve alias di compatibilita' |
| P3 | etichette verbatim del motore `coordinamento` con spazi (`{label}`) | rinominare nel motore (fuori da `visual/`) o escluderle dall'AC3 |
| P4 | valori enumerati italiani (R2) | restano; storia a parte |
| P5 | righe `dubbio:` (colonna Note): `class`, `loading`, `at`, `queued_to`, `read_age_s`, `minutes`, `shape`, `context`, `close` | confermare o correggere prima di TSK-1351 |
| P6 | rami non osservati dalla radice sintetica (catalogo comandi, costi, soglie, flusso) | coperti da radice reale e dall'AST dei collettori; il verificatore segnala le righe non prodotte |

## Decisioni applicate in TSK-1351 (orchestrazione, 2026-12-04)

- **P1**: le chiavi che sono un dato (reparti, etichette, id) restano com'e'; si rinominano solo le chiavi del codice. AC3 di US-485 si legge come «nessuna chiave italiana del codice».
- **P2**: i percorsi degli endpoint non cambiano in US-485 (solo chiavi JSON); resta come seguito per US-489/EP-130.
- **P3**: le etichette del motore di coordinamento (`{label}`) passano invariate.
- **P4**: i valori (id di stato, di gravita', stati, testi) restano in italiano (R2).
- **P5**: righe `dubbio:` applicate con il nome proposto (`class`, `loading`, `context`, `close`, `read_age_s`...), salvo `scrittura.storico[].a`, corretto da `queued_to` a `queued_at` (il valore e' un istante di accodamento, non un destinatario).
