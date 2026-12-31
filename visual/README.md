# visual/ — la plancia

Pacchetto Python (solo libreria standard) che serve in locale una pagina sull'attivita' della
factory: sprint, avanzamento, sessioni, costo, flusso degli agenti, reparti. Si avvia con
`python3 -m visual`; il comando, la configurazione e il modo d'uso sono in
[`.claude/commands/plancia.md`](../.claude/commands/plancia.md), che e' il testo da leggere
per **usarla**. Questo file descrive il **contratto del pacchetto** per chi la modifica.

> Stato: 2026-12-09. Descrive il codice di `main` a quella data, con i **nomi attuali** di moduli, rotte e
> chiavi (in italiano): li rinominano in inglese US-485 e US-486 di EP-129, e ogni TSK che rinomina riallinea
> questo file. I limiti ancora aperti sono dichiarati dove compaiono.

**Il frontend** e' una pagina Vite, React 19, TypeScript, Tailwind v4 e shadcn/ui dal registry `@solids` di soli-ds
4.1.0 (ADR-EP129-001, nella `wiki/decisions/` del master): sorgente in `visual/web/` (struttura e regole in
[`web/README.md`](web/README.md)), bundle in `visual/static/dist/`, **committato**.

**Il bundle e' la plancia su `/`.** `python3 -m visual` serve `static/dist/` su `/` (la pagina e `/assets/*`); `/next/`, dove il bundle stava
prima dello scambio, rimanda a `/`; ogni altro indirizzo che non sia una rotta dell'API risponde 404. Gli indirizzi
sono quelli che vede chi apre la pagina, per questo restano in italiano.
I nomi dei file del bundle **non** hanno hash (nomi stabili, per la riproducibilita'): per questo `index.html` e gli
asset escono con `Cache-Control: no-cache` e un `ETag` (il browser rivalida a ogni richiesta e riceve un 304 se nulla e'
cambiato), mai con una cache lunga. Tipi MIME espliciti; `..` (anche codificato), backslash, NUL e link simbolici che
escono da `dist/` sono rifiutati con 404. Il server non invoca mai Node ne' npm; l'aggiunta e' di sola lettura e il
perimetro di scrittura non cambia.

**Per usare la plancia basta `python3 -m visual`** (con `--force` finche' `visual_channel.enabled` e' `false`): niente
Node, niente build. Node serve solo a chi sviluppa il frontend.

## Invarianti

Sono verificate da test, non solo dichiarate (`tests/visual/`).

1. **Scrive solo nel perimetro di ADR-EP121-001** (revoca di US-288). Le azioni deterministiche
   (direttive dei Rilievi) le esegue la plancia da un solo punto di scrittura, che rifiuta un
   file cambiato dopo la lettura. Nessun modulo scrive in `wiki/`, `management/` o `analytics/`:
   le azioni col modello sono una `FactoryRuntime.submit()` (`visual/submit.py`). Altra eccezione nominata: `visual/access_log.py`, opt-in e spento
   per impostazione, scrive `analytics/plancia-accessi-AAAAMMGG.jsonl` (orario, metodo, rotta
   normalizzata; mai contenuti, percorsi o IP).
2. **Ogni dato ha una fonte e un'eta'.** Ogni lettura porta la fonte, l'eta' della lettura e
   l'eta' del dato: sono cose distinte (`visual/collectors/base.py`, `Reading`).
3. **Fonte illeggibile = «non osservabile», mai 0.** Una lettura non disponibile porta la
   ragione; «misurato, ed e' zero» e «non lo so» si leggono uguali e significano l'opposto.
4. **Spento non e' guasto.** Una capability spenta da configurazione e' uno stato (`spenta`,
   con la ragione), contato a parte dai guasti (`visual/data_status.py`). Le rotte del grafo,
   a capability spenta, rispondono 200 con `stato: "spento"`, non 404.
5. **Non arbitra la concorrenza.** Dichiara le altre sessioni con l'eta' dell'osservazione;
   nessun lock, nessun lease, nessun arbitro. Non impedisce la doppia presa e non garantisce
   alcuna latenza: la visibilita' e' al ciclo di push, minuti e non secondi.
6. **Fail-closed in scrittura, fail-open in lettura.** Runtime irraggiungibile: i comandi si
   disabilitano dichiarando la ragione, le viste continuano.
7. **Il contenuto degli artefatti non raggiunge mai la sintesi vocale** (`visual/channel.py`,
   `tts_payload`).
8. **La plancia non dichiara di essere accessibile** ne' conforme a WCAG 2.2 AA: e'
   progettata sui criteri, gli strumenti automatici non rilevano violazioni, nessuna persona
   l'ha validata.

## Moduli

| Modulo | Ruolo |
|---|---|
| `__main__.py`, `config.py` | avvio e lettura del blocco `visual_channel:` (spento = esce 0 e spiega) |
| `server.py` | server HTTP locale (`ThreadingHTTPServer`), instradamento |
| `dist.py` | serve il bundle committato `static/dist/` su `/` e `/assets/` (sola lettura, nessun percorso fuori da `dist/`); dichiara il vecchio `/next` |
| `dashboard.py` | `Dashboard`: legge i collettori, compone lo stato, concorrenza, identita', iscritti al canale |
| `collectors/` | un collettore per fonte, sola lettura (vedi sotto) |
| `invalidation.py` | rilettura guidata dai file sorgente (polling di `stat()`), solo con almeno un client |
| `channel.py`, `parity.py`, `voice_channel.py` | implementazione del canale del contratto `FactoryRuntime`, `Tee` voce/schermo, canale vocale |
| `submit.py`, `catalog.py` | azioni: catalogo da `CAPABILITIES.md` e `.claude/commands/`, stato da `factory.config.yaml` |
| `facts.py`, `data_status.py` | funzioni pure sui pannelli: fatti del Resoconto con gravita'; stato per fonte |
| `composition.py` | compositore a regole del Resoconto: sceglie la disposizione dei fatti, mai le affermazioni |
| `graph.py` | grafo della wiki e del kanban, in memoria (opt-in `grafo_conoscenza`) |
| `api/` | una rotta per modulo: `ROUTES_GET` e `ROUTES_POST` |
| `web/` | sorgente del frontend (Vite, React, TypeScript); `static/dist/` e' il suo bundle committato |

## Endpoint

Solo loopback. Letture (GET): `/api/state`, `/api/identity`, `/api/eventi` (SSE),
`/api/stato-dati`, `/api/fatti`, `/api/grafo/mappa`,
`/api/grafo/ricerca`, `/api/grafo/citazioni`, `/api/grafo/nodo` e `/api/grafo/cerca` (instradate in `server.py`), `/healthz`, `/coordinamento/vista`, `/api/rilievi` (i candidati
della review vocale, `api/findings.py`), `/api/console` (la console degli agenti, EP-134: eventi del turno, azioni
della sessione che lo esegue, sub-agenti ed eventi recenti in un solo flusso, `api/console.py`), `/api/chat` (il filo
della conversazione con la factory, EP-134, in memoria, `api/chat.py`). Scritture (POST): verso il runtime o il ciclo di vita della
voce, `/api/invia`, `/api/rispondi`, `/api/voce`; `/api/chat` (un messaggio: un turno della stessa coda dei comandi,
con le stesse risposte di `/api/invia`), `/api/chat/ferma` (ferma un messaggio in coda o in corso) e `/api/chat/nuovo`
(filo nuovo); nessuna di queste scrive file; e `/api/rilievi/azione`, la direttiva sul candidato
(conferma, riclassifica, scarta), eseguita dalla plancia dal punto unico di scrittura di ADR-EP121-001. L'elenco autorevole e' il dizionario
`ROUTES_GET`/`ROUTES_POST` di ogni modulo in `api/`.

**Aggiornamento.** Il percorso normale e' il canale push `GET /api/eventi`
(`text/event-stream`): `stato`, `pannello`, `contorno`, `battito`, `chiusura`; non attende
alcuna lettura alla connessione e chiude i client che non tengono il passo. Il client e'
`web/src/lib/channel.ts` (`EventSource`). `GET /api/state` e' il **ripiego dichiarato**: lo
stato completo a ogni richiesta, interrogato ogni 5 s solo mentre il canale non e' connesso. A
canale non connesso i comandi sono disattivati e i fatti marcati «stantio». Al ridisegno si
conservano fuoco, testo dei campi, gruppi aperti e scorrimento (`web/src/lib/kept-ui.ts`); gli
annunci dello stato delle fonti si riassumono in una finestra di 15 s (`web/src/lib/announce.ts`).
**Limite dichiarato:** la prova «25 s fermi» sulla radice sintetica non e' stabile, e il suo TSK e'
chiuso con una deroga del maintainer, non per verifica. **Latenza:** sulla pagina servita oggi non
c'e' una misura del tempo fra l'evento scritto e il DOM; il comportamento del canale e' provato da
`tests/visual/test_next_channel.py`, non il tempo. Una fonte spenta non oscilla: vince l'esito piu'
recente (`dashboard.py`, `_known`).

## Collettori

| Chiave | Fonte |
|---|---|
| `sessione` | transcript del runtime in `~/.claude/projects/` |
| `events` | `analytics/events/*.jsonl` |
| `flusso` | `analytics/events/*.jsonl`: gli archi nascono solo da un `parent_id` dichiarato |
| `flussi_sessioni` | `analytics/events/*.jsonl`: la sequenza di sub-agenti per sessione (`parent_id` e' la sessione) |
| `reparti` | campo `reparto:` di `.claude/agents/*.md` + event store |
| `reparti_letture` | le quattro forme di dettaglio dei Reparti (soglia, esiti, gate, documenti) di `collectors/department_details/`; lente, con cache |
| `sprint` | `management/kanban/sprint.md` |
| `coordinamento` | `tools/coordinamento/run.py` (numeri del motore, gia' verificati) |
| `sessions` | registro sessioni locale al clone |
| `tokens` | `tools/analytics/statusline-ledger.py --json` |
| `cost_alert` | `tools/analytics/cost_alert.py check --json` |
| `subagenti_in_corso` | transcript dei sub-agenti in `~/.claude/projects/<slug>/<sessione>/subagents/` (sub-agenti in corso e finiti di recente) |
| `ascolto_review` | `<trascrizione>.stato.json` dell'ascolto della review vocale: stato, fase, segmenti, eta'; mai il testo |
| `rilievi` | `<trascrizione>.estrattore.json`: i candidati a rilievo della review vocale |

`cost_attribution` (costo per TSK, epica e reparto, dall'event store del mese) e `cost_words` (le ragioni dei
costi nelle parole della plancia) sono **moduli di supporto** di `cost_alert` e `tokens`, non collettori registrati
in `ALL_COLLECTORS`.

L'elenco e l'ordine sono in `collectors/__init__.py` (`ALL_COLLECTORS`), una sola volta.

## Regole provvisorie (da confermare dal committente)

- **Dato dominante di un reparto**: la lettura piu' grave, a parita' la piu' recente
  (`collectors/departments.py`, `DOMINANT_RULE`).
- **Gravita' `info` per default** per le letture che non sono di coordinamento, assegnata dal
  collettore che le dichiara, mai dalla composizione (`collectors/departments.py`, `facts.py`).
  Per `coordinamento.qualita_livelli` vale la scala del motore `ERRORE/AVVISO/INFO`; una fonte
  illeggibile e' `non_osservabile`, fuori scala.

## Limite noto: cache del coordinamento in sviluppo

Il collettore `coordinamento` rilancia la pipeline solo se cambia l'impronta (HEAD, file del
kanban, config dell'operatore, store, `factory.config.yaml`, data). L'impronta **non**
comprende `tools/coordinamento/`: se in sviluppo cambia solo il motore (o il formato del suo
RIEPILOGO), la pagina mostra l'esito precedente. **Riavviare la plancia dopo ogni modifica al
motore.** Non e' un difetto da correggere: si dichiara
(`collectors/coordination.py`, `_fingerprint`).

## Navigazione, pannelli e Impostazioni

Cinque settori scelti dal frammento dell'indirizzo (`web/src/lib/sectors.ts`): Panoramica
(`#panoramica`; `#plancia` e' un nome alternativo e apre la Panoramica), Grafo della wiki, Flusso degli
agenti, Stato dei dati, Reparti; sotto i 64 rem la navigazione e' un cassetto modale. Nomi:
`wiki/concepts/dizionario-plancia.md`. Un pannello e' una cartella di `web/src/panels/<id>/`, scoperta dal
bundler: aggiungerne uno non tocca file condivisi. Oggi: `report` (Resoconto, con il verificatore del confine),
`gate`, `commands`, `wiki-map`, `wiki-page`, `wiki-flows`, `agent-flow`, `data-status`, `departments`, `rilievi`,
`rilievi-notice`, `costs`, `facts`. Le Impostazioni (canale vocale, mascotte, tema; `web/src/features/settings/`)
sostituiscono le Preferenze: un pulsante sulla barra apre un foglio, modale sotto gli 840 px; Esc riporta il
fuoco al pulsante.

## soli-ds

La plancia usa [soli-ds](https://soli92.github.io/solids/) (`@soli92/solids`, MIT) 4.1.0: i componenti shadcn/ui
del registry `@solids` stanno in `web/src/components/ui/` (non si modificano: si aggiunge un componente di
funzionalita') e i token (`--sd-*`) arrivano compilati nel bundle, che non ha indirizzi esterni da raggiungere.

- **Colori e misure**: solo token di soli-ds, nessun colore scritto a mano (lo prova `tests/visual/test_next_guards.py`
  sul sorgente e sul bundle). Dove un token semantico scende sotto la soglia della plancia (7:1 sul testo corrente,
  4,5:1 sul testo di stato, 3:1 sui bordi) si usa quello che la supera, e il commento dice perche'. Mappa del
  testo in [`web/README.md`](web/README.md).
- **Segno di stato**: uno solo per tutta la plancia (`web/src/features/state-mark.tsx`): parola, simbolo
  (decorativo, fuori dal nome accessibile) e forma del bordo, per `letta`, `stantia`, `guasta`, `spenta`,
  `in_lettura`.
- **Temi**: light e dark di soli-ds. Senza scelta segue il sistema (`prefers-color-scheme`); la scelta di chi guarda
  si ricorda nel browser e si applica prima del disegno (`web/src/lib/theme.ts`); il controllo sta nelle
  Impostazioni. Gli altri temi di soli-ds non sono esposti.
- **Bersagli**: `--sd-layout-touch-target-min` (48 px); `tools/a11y/target-checks.mjs` misura con la stessa soglia,
  e il contrasto, su ogni settore in chiaro e scuro.

**Come si aggiorna** soli-ds: si porta la nuova versione in `web/package.json` e si rigenera il bundle (`npm run
build` in `visual/web/`, poi il bundle si committa), si legge il CHANGELOG di soli-ds per i token rinominati o
cambiati di valore, e si rieseguono prima e dopo `FACTORY_STRICT_VISUAL=1 python3 tools/tests/suite.py --capability
plancia` e `node tools/a11y/target-checks.mjs <url>/#<settore> --tema=chiaro|scuro`. Un contrasto che scende sotto
soglia si corregge scegliendo un altro token, non abbassando la soglia.

## Architettura e disegno

Il progetto del ridisegno e' in
[`deliverables/plancia-redesign/`](../deliverables/plancia-redesign/README.md): HLD
([`01-hld.md`](../deliverables/plancia-redesign/01-hld.md), con il banner che ne dichiara
superata l'architettura a pagina unica) e LLD
([`02-lld.md`](../deliverables/plancia-redesign/02-lld.md), compresa §7.4 sulla cache del
coordinamento). Il contratto d'uso resta in `.claude/commands/plancia.md`.
