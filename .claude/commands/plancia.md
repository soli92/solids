---
name: plancia
description: >-
  Avvia la plancia — superficie locale sull'attività della factory (EP-067). Mostra event store,
  sprint, avanzamento delle attività (report PM di EP-070, aggiornato a runtime), sessioni attive
  e costo, ciascuno con la propria fonte e la propria età; permette di
  avviare lavoro, rispondere ai gate umani e accendere il canale vocale, che legge la stessa
  sequenza di eventi dello schermo. Console degli agenti in sola lettura e conversazione con
  la factory: ogni messaggio è un turno della stessa coda, con conferma. Scrive solo nel perimetro di ADR-EP121-001: esegue le azioni
  deterministiche (direttive dei Rilievi) da un punto unico che rifiuta i conflitti; le azioni col
  modello sono una FactoryRuntime.submit() in coda. Non arbitra la concorrenza. Opt-in via
  visual_channel.enabled.
---
# /plancia

Canale visivo della factory: l'implementazione del canale che il contratto
`FactoryRuntime` dichiara e che finora era «stdout strutturato in MVP»
(`voice-channel-factory` §Interfaccia FactoryRuntime).

**La plancia scrive solo nel perimetro di ADR-EP121-001** (nel master
`wiki/decisions/ADR-EP121-001-la-plancia-scrive.md`; revoca di US-288,
2026-11-26): esegue le azioni deterministiche, oggi le direttive dei Rilievi (riga di R2 del
verbale della sessione, stato dei candidati, cancellazione della trascrizione a rilievi decisi).
Ogni scrittura passa da un solo punto, che rifiuta un file cambiato dopo la lettura e non lo
sovrascrive mai. Non modifica `wiki/`, non modifica `management/kanban/`, non cambia nessun
`status:`: quelle azioni passano ancora dalla sessione.

> **Unica eccezione, dichiarata.** Con `visual_channel.registro_accessi.enabled: true` — opt-in,
> **spento per impostazione** — la plancia scrive `analytics/plancia-accessi-AAAAMMGG.jsonl`:
> solo orario, metodo e rotta normalizzata, mai contenuti, mai percorsi, mai IP. Non è stato
> della factory ed è fuori dai file versionati, ma è una scrittura: va nominata qui, perché un
> contratto che la tace mentre il codice la esegue è un difetto. A flag spento non viene creato
> alcun file.

Le azioni che richiedono un modello — avviare lavoro, rispondere a un gate — restano una
`FactoryRuntime.submit()`, in coda: il clic torna subito e ognuna ha il proprio stato. Il
perimetro di scrittura è verificato da un test (US-288 riscritto, TSK-1242), non affidato a
questa frase. Gli scrittori sono due o più (plancia, sessione, altre chat): è il rischio che
US-288 copriva, ora **dichiarato** e mitigato dal controllo d'impronta, non eliminato.

Runtime irraggiungibile ⇒ i comandi si disabilitano dichiarando la ragione e le viste
continuano a funzionare: **fail-closed in scrittura, fail-open in lettura**.

### Concorrenza — cosa la plancia non fa

Se un'altra sessione risulta attiva sullo stesso repo, la plancia lo **dichiara**, con
l'età dell'osservazione. Non arbitra: **nessun lock, nessun lease, nessun arbitro**. È la
posizione che EP-064 ha raggiunto sul kanban dopo averne misurato il costo, e qui non si
ri-delibera.

La plancia **non impedisce** il conflitto e **non garantisce** alcuna latenza: la
visibilità è al ciclo di scrittura dei claim, quindi **minuti, non secondi**.

## Uso

Per **usare** la plancia si lancia solo `python3 -m visual` (con `--force` finche' `visual_channel.enabled` e'
`false`): niente Node e niente build. Il frontend e' una pagina React (Vite, React 19, TypeScript, Tailwind v4, shadcn/ui da `@solids` 4.1.0, Chat 4.3.1), servita come bundle committato in `visual/static/dist/`: Node serve solo a chi sviluppa la plancia.

```bash
python3 -m visual                      # avvia sulla porta configurata
python3 -m visual --check              # configurazione risolta, senza avviare
python3 -m visual --port 9000          # porta esplicita
python3 -m visual --root ../altra-factory   # osserva una factory derivata
python3 -m visual --force              # avvia anche a gate spento
```

## Azioni

Le azioni offerte sono **derivate dalle capability dichiarate**, non da un elenco scritto a
mano, in due passi (`visual/catalog.py`, `visual/submit.py`):

1. **Quali comandi esistono**: il catalogo si costruisce da `CAPABILITIES.md` (famiglie =
   intestazioni `## Quando ...`) e da `.claude/commands/`. Un comando citato in
   `CAPABILITIES.md` senza file non entra nel catalogo; un file senza riga entra in «Altri
   comandi». Se `CAPABILITIES.md` o la cartella dei comandi non si leggono, le azioni sono zero
   e la ragione e' dichiarata: mai un elenco di ripiego.
2. **Quali si possono lanciare**: lo stato (`acceso`, `spento`, `non verificabile`) si legge
   dal **gate che il comando dichiara in `CAPABILITIES.md`**, colonna «Sempre attiva?»
   (`gate_dichiarati()` in `visual/submit.py`), confrontato con `enabled:` in
   `factory.config.yaml`; non esiste piu' una mappa scritta a mano. Un comando senza gate
   dichiarato, o con un gate che non e' una chiave `enabled` leggibile, e' «non verificabile»; lo
   e' anche uno spento che dichiara di girare anche a flag spento. Ogni stato porta la sua
   ragione. Il pannello «Tutti i comandi» mostra l'intero catalogo con i tre stati e una ricerca
   senza tetto di risultati (pannello `commands`, `visual/web/src/panels/commands/`); l'elenco delle azioni di default
   offre solo le accese (`Submitter.azioni(tutte=False)`).

Ogni azione difficile da annullare richiede una conferma che **descrive la conseguenza** — non
chiede «sei sicuro». Un comando che la plancia non sa classificare non parte mai senza
conferma, con una conseguenza di default che lo dice.

Un turno alla volta: due turni paralleli dalla stessa superficie sarebbero due richieste
concorrenti alla stessa sessione. Le direttive inviate sono tracciate **in memoria** con
l'origine `canale-visivo`; il record durevole lo produce la sessione eseguendo la
direttiva, perché scriverlo qui violerebbe US-288.

Arresto: `Ctrl-C` oppure `kill`. La porta è rilasciata entro 5 s e non resta
nessuno stato su disco — dopo un `kill -9` il riavvio immediato riesce.

## Cosa mostra

| riquadro | fonte |
|---|---|
| `events` | `analytics/events/*.jsonl` |
| `sprint` | `management/kanban/` |
| `coordinamento` | `tools/coordinamento/run.py` (report PM, EP-070) |
| `sessione` | transcript del runtime (`~/.claude/projects/<progetto>/*.jsonl`) |
| `flusso` | `analytics/events/*.jsonl` (nodi e archi dai soli `parent_id` dichiarati) |
| `reparti` | `.claude/agents/*.md` (campo `reparto:`) + `analytics/events/*.jsonl` |
| `sessions` | registro sessioni locale al clone (git common dir; fallback `memory/active-sessions.yaml` fuori da git) |
| `tokens` | `tools/analytics/statusline-ledger.py --json` |
| `cost_alert` | `tools/analytics/cost_alert.py check --json` (soglie, alert pendenti, note) |
| console degli agenti | `GET /api/console`: canale del turno, transcript della sessione che lo esegue, sub-agenti, event store |
| conversazione | `GET /api/chat`: il filo in memoria del processo della plancia |

Ogni lettura porta **la propria fonte e la propria età**. Una fonte illeggibile
produce «non osservabile» con la ragione, **mai uno zero**: le due cose si leggono
uguali e significano l'opposto. Un dato oltre `stale_after_seconds` è marcato stantio
anziché nascosto.

### Avanzamento delle attività (report PM)

Il riquadro `coordinamento` porta in plancia il report PM di EP-070: avanzamento per
obiettivo ed epica, avvisi dalle regole, provenienza e qualità del dato, e un link al
**report completo** (la vista HTML del motore, servita su `/coordinamento/vista`).

- **I numeri sono del motore**, già passati dalla verifica L0: la plancia non ne calcola
  nessuno. Uno scostamento L0 svuota il riquadro («nessun numero mostrato»), non lascia
  in pagina l'ultimo valore buono.
- **Si aggiorna a runtime, ma solo quando serve.** La pipeline costa secondi; ogni 15 s
  la plancia ricontrolla l'impronta di ciò che il motore legge (HEAD, file del kanban,
  config, store, data) e la rilancia solo se è cambiata. Con `fonte: worktree` un
  `status:` modificato compare entro ~20 s, senza commit.
- **Limite noto in sviluppo, non corretto, dichiarato.** L'impronta comprende HEAD, i file del
  kanban, la config, lo store, `factory.config.yaml` e la data, ma **non** i file di
  `tools/coordinamento/`: se cambia solo il motore (o il formato del suo RIEPILOGO) mentre la
  plancia gira, la pagina continua a mostrare l'esito precedente finche' l'impronta non cambia
  per altro. Si riavvia la plancia dopo ogni modifica al motore.
- **Non vede il lavoro degli altri prima del push**: la visibilità resta al ciclo di push,
  quindi minuti.
- **Non scrive nella factory.** Le uscite del motore (snapshot, misura, HTML) vanno in una
  cartella temporanea fuori dal repo, non in `deliverables/`.
- Richiede `pm_report.enabled: true` e una config operatore
  (`analytics/coordinamento/config-<git user.name>.json`, o quella indicata in
  `visual_channel.coordinamento.config`). In mancanza, il riquadro dice cosa manca.

### Dipendenze di un nodo (opt-in `grafo_conoscenza.enabled`)

A capability accesa compare il pannello **Dipendenze**: dato un nodo della wiki o del kanban mostra
«chi dipende da questo nodo» e «cosa cita», a 1 o 2 passi, con provenienza (`declared`, `derived`) e
risoluzione in testo. Il grafo lo costruisce `tools/graph/build_graph.py` come libreria e resta **in
memoria** (ricostruito oltre 120 s o con `aggiorna=1`): nessun file scritto. Endpoint di sola lettura
`GET /api/grafo/nodo?id=<id>&hop=1|2` e `GET /api/grafo/cerca?q=<testo>`; a flag spento rispondono 404 e la
pagina servita e' quella di sempre. Se la costruzione fallisce il pannello dice «non osservabile» col motivo.
«fonte trovata» significa che il file esiste, non che la pagina dica cio' che la fonte dice. Collegamento
diretto: `/#grafo=<id>&hop=2`.

## Come e' fatta la pagina e come si aggiorna

> **Stato di questo testo: 2026-12-09.** Descrive la pagina che `python3 -m visual` serve su `/`: il bundle
> committato `visual/static/dist/`, costruito dal sorgente `visual/web/src/` (Vite, React 19, TypeScript,
> Tailwind v4, shadcn/ui da `@solids` di soli-ds 4.1.0). Per usarla non serve Node ne' build; il contratto del
> frontend per chi lo modifica e' in [`visual/web/README.md`](../../visual/web/README.md). I limiti ancora aperti
> sono dichiarati dove compaiono.

**Settori.** La navigazione ha cinque voci (`visual/web/src/lib/sectors.ts`): Panoramica, Grafo della wiki, Flusso
degli agenti, Stato dei dati, Reparti. La scelta e' nel frammento dell'indirizzo (`#panoramica`, `#grafo-wiki`,
`#flusso-agenti`, `#stato-dati`, `#reparti`); `#plancia` e un frammento sconosciuto aprono la Panoramica, e
l'indirizzo si riscrive sul frammento del settore aperto. Sotto i 64 rem la navigazione e' un cassetto modale.

**Pannelli.** Un pannello e' una cartella `visual/web/src/panels/<id>/` con un `index.tsx` che dichiara il settore
e l'ordine: aggiungerne uno non tocca nessun file condiviso. Oggi: `report` (il **Resoconto**: i fatti dei collettori
con gravita', fonte ed eta', disposti dal compositore `visual/composition.py`, con il verificatore del confine che
confronta la pagina con `/api/fatti`), `gate` («Serve qualcuno?»), `commands` («Tutti i comandi»), `rilievi` e
`rilievi-notice` (i candidati della review vocale e l'avviso), `facts`, `wiki-map`, `wiki-page` e `wiki-flows` (mappa
della wiki, vicinato e liste «Cosa cita» e «Chi la cita», riproduzione dei flussi), `agent-flow` (nodi e archi
dell'event store, un arco solo dove un evento porta `parent_id`), `data-status` (da `/api/stato-dati`: una riga per
fonte, guasti e spenti contati a parte), `departments` (elenco dei reparti e dettaglio nella forma del reparto, con le
quattro letture lente di `collectors/department_details/`: soglia, esiti, gate, documenti, che all'inizio arrivano
«in lettura»), `costs` e `console` (la console degli agenti, prima nel settore «Flusso degli agenti»). La
**conversazione** non e' un pannello di settore: la apre un pulsante dell'intestazione, da ogni settore
(`features/conversation/`).

**Aggiornamento.** Il percorso normale e' il **canale SSE**: il client (`lib/channel.ts`, `EventSource` su
`GET /api/eventi`) riceve i messaggi `stato` (alla connessione), `pannello` (una fonte riletta), `contorno` (turno,
scrittura, concorrenza, voce), `battito` (ogni 5 s) e `chiusura` (`visual/api/events.py`, solo stdlib). Un chip dice
lo stato del canale (`connesso`, `riconnessione`, `caduto`, in parole e con un'icona); a canale non connesso i fatti
portano l'avvertenza «stantio» e i comandi sono disattivati (restano focalizzabili, descritti dalla ragione: nessuna
richiesta POST parte). Il **polling di `GET /api/state` ogni 5 s (`FALLBACK_INTERVAL_MS`) e' il ripiego
dichiarato**: parte solo mentre il canale non e' connesso. Le fonti si rileggono quando cambia il file da cui
leggono (`visual/invalidation.py`, polling di `stat()`, non eventi del sistema operativo) e solo mentre c'e' almeno
un client collegato. Al ridisegno la pagina **conserva** cio' che la persona stava facendo: il fuoco, il testo dei
campi, i gruppi aperti, lo scorrimento (`lib/kept-ui.ts`, `features/kept-details.tsx`, `features/scroll-region.tsx`;
React non rifa' i nodi). Gli annunci dello **stato delle fonti** sono un flusso: il primo esce subito, quelli che
arrivano entro 15 s (`FLOW_WINDOW_MS`, `lib/announce.ts`) si raccolgono e escono insieme in un solo messaggio; chi
agisce (esito di un comando, cambio di settore) parla subito. **Limite dichiarato:** la prova «25 s fermi»
dell'assestamento delle fonti sulla radice sintetica non e' verde in modo stabile; il TSK che la riguardava e' stato
chiuso con una **deroga del maintainer**, non per verifica. La latenza dell'evento fino al DOM non ha oggi una misura
sulla pagina nuova: la misura della pagina precedente (131-154 ms in loopback, a macchina carica) non vale per questa.
Il limite dell'osservatore di file resta quello di `visual/invalidation.py`: il kanban entro ~2 s piu' la lettura.

Una fonte **spenta** non oscilla: l'esito piu' recente di un collettore vince, anche dopo un
guasto, e un collettore spento (es. `cost_alert`) non lancia lo strumento
(`visual/dashboard.py`, `_known`).

Un `git` che non risponde entro 10 s nel collettore `coordinamento` e' una fonte **non
osservabile** con la ragione («git non ha risposto entro 10 s»), non un riquadro vuoto
(`visual/collectors/coordination.py`, `ReadFailure`).

Altre rotte di sola lettura: `/api/identity`, `/api/stato-dati` (una riga per fonte, con stati
`letta`, `stantia`, `guasta`, `spenta`, `in_lettura`), `/api/fatti` (fatti del Resoconto),
`/api/grafo/mappa`, `/api/grafo/ricerca`, `/api/grafo/citazioni`. **Spento non e' guasto**: una
fonte spenta da configurazione porta la ragione e non conta fra i guasti.

### Regole provvisorie (da confermare dal committente)

Due regole sono scelte non ancora decise e sono marcate come tali nel codice e in pagina:

- **Dato dominante di un reparto**: la lettura **piu' grave**; a parita', la **piu' recente**
  (`visual/collectors/departments.py`, `DOMINANT_RULE`). Un reparto senza lettura lo dice
  («Nessuna lettura per questo reparto nelle fonti lette»), non mostra uno zero.
- **Gravita' `info` per default**: per le letture che non sono di coordinamento la gravita' e'
  `info`, assegnata dal collettore che dichiara la lettura (o dal livello che la lettura
  stessa porta in `detail.gravita`), mai dalla composizione (`SEVERITY_RULE` in
  `visual/collectors/departments.py` e in `visual/facts.py`). Per `coordinamento.qualita_livelli`
  vale la scala del motore `ERRORE/AVVISO/INFO`. Una fonte illeggibile e' `non_osservabile`,
  fuori scala, mai `info`.

### Impostazioni

Il **canale vocale**, la **mascotte** e il **tema** stanno nelle **Impostazioni**, che hanno sostituito le
Preferenze: un pulsante a icona sulla barra (`#impostazioni-btn`) apre il foglio (`features/settings/`), modale sotto
gli 840 px e non modale da 840 px; Esc riporta il fuoco al pulsante. Il tema segue il sistema o e' light o dark di
soli-ds; la scelta si ricorda nel browser (`lib/theme.ts`) e si applica prima del disegno. La mascotte resta nascosta
alle tecnologie assistive e spegnerla non perde nessuna informazione.

### Console degli agenti e conversazione (EP-134)

Decisione: ADR-EP134-001 (`design_&_architecture/decisions/ADR-EP134-001-chat-nella-plancia.md`). Le due
superfici usano la Chat di soli-ds (varianti `console` e `default`), aggiornata solo dal registry
(`npx shadcn add @solids/solids-chat --overwrite`), senza modifiche locali.

**Console degli agenti** — settore «Flusso degli agenti», `GET /api/console` (`visual/console.py`). **Sola lettura:
non avvia e non ferma nulla.** Un solo flusso in ordine di tempo con quattro fonti: gli eventi del turno avviato
dalla plancia, gli strumenti chiamati dalla sessione che lo esegue (dal transcript), i sub-agenti avviati e finiti, gli
ultimi eventi del registro. Ogni riga dice ora, fonte, livello in parole ed età; ogni fonte dice se è letta, vuota,
spenta o non osservabile, e una fonte spenta non conta fra i guasti. Segue le righe nuove solo mentre chi legge è in
fondo. Se la plancia smette di rispondere, le ultime righe restano marcate come vecchie.

**Conversazione con la factory** — pulsante nell'intestazione, raggiungibile da ogni settore; `GET /api/chat`,
`POST /api/chat` (`text`, `confirm`), `POST /api/chat/ferma` (`message`), `POST /api/chat/nuovo` (`visual/chat.py`).

- **Non scrive file.** Un messaggio chiede alla sessione di agire, come un comando: è un turno di
  `Submitter.send()`, nella **stessa coda** dei comandi, con la stessa scadenza e gli stessi stati (`in coda`,
  `in corso`, `fatta`, `errore`, `fermata`). Nessuna seconda coda, nessun turno parallelo.
- **Conferma per messaggio** (decisione del maintainer): ogni messaggio apre il dialogo di conferma dei comandi,
  che nomina la conseguenza; annullare non invia nulla e rimette il testo nel campo.
- **Risposta e passi**: la risposta è il testo completo della sessione (testo semplice, a capo conservati: la plancia
  non ha un rendering markdown); i passi sono gli avanzamenti del turno. Un messaggio in coda o in corso si ferma con
  «Ferma» (`FactoryRuntime.cancel()`).
- **Continuità**: i messaggi di un filo continuano la stessa sessione della CLI (`--resume`) quando l'adapter lo
  dichiara (`supports_threads`); altrimenti la pagina dice «ogni messaggio è una sessione nuova».
- **Filo in memoria**: al massimo 50 messaggi, nel processo della plancia. «Nuovo filo» lo dimentica (rifiutato
  mentre un messaggio è in coda o in corso).
- A pannello chiuso il filo si rilegge ogni 10 s e il pulsante dice in parole cosa è in corso, in coda, da leggere
  o se la sessione chiede qualcosa.

**Rischi dichiarati** (ADR-EP134-001), scritti qui senza attenuarli:

| Rischio | Cosa succede |
|---|---|
| Costo | ogni messaggio è una sessione della factory e consuma token come un comando; la pagina lo dice accanto al campo, il ledger lo conta come ogni sessione |
| Filo perso | al riavvio della plancia il filo in memoria si perde; con `--resume` la sessione della CLI esiste ancora, ma la plancia non la ritrova da sola |
| Attesa | un messaggio scritto mentre un comando è in corso aspetta in coda, e la pagina lo dice («in coda: parte quando finisce l'azione in corso») |
| Console non esaustiva | mostra ciò che i collettori leggono (transcript, event store, canale); le sessioni interattive dell'operatore fuori dalla plancia compaiono solo per quello che scrivono nelle stesse fonti |

La sessione headless della conversazione è **un altro scrittore** accanto alla sessione dell'operatore e alle altre
chat: la plancia non arbitra (§Concorrenza). Con la voce accesa si sente il riassunto parlato del turno, come per i
comandi; la risposta completa non va mai alla sintesi vocale.

### Rilievi della review vocale

`GET /api/rilievi` elenca i candidati a rilievo; `POST /api/rilievi/azione` esegue la direttiva (conferma,
riclassifica, scarta) dal punto unico di scrittura di ADR-EP121-001, che rifiuta un file cambiato dopo la lettura.

## Configurazione

```yaml
visual_channel:
  enabled: false                # opt-in
  host: 127.0.0.1               # solo loopback
  port: 8756
  runtime_timeout_seconds: 300  # quanto attende una direttiva prima di dichiararla scaduta
  stale_after_seconds: 120      # oltre questa età una lettura è marcata «dato stantio»
  coordinamento:                # riquadro «Avanzamento delle attività» (EP-070)
    fonte: worktree             # worktree (anche non committato) | commit (solo HEAD)
    config: analytics/coordinamento/config-<operatore>.json   # opzionale
```

Il canale vocale riusa il blocco `voice_channel:` del Voice Channel (EP-041): stesso
runtime, stessi parametri. Una seconda configurazione sarebbe una seconda verità sullo
stesso oggetto.

A gate spento il comando esce con codice **0** e spiega come abilitarlo: fallback
esplicito, non un errore. Zero dipendenze esterne.

## Canale vocale

Il canale audio non è un secondo sistema: è **lo stesso flusso di eventi** letto da un
secondo consumatore, agganciato al `Tee` costruito per la parità (US-295). Voce e schermo
non hanno due verità da riconciliare — hanno una sequenza e due rese.

Si accende dalla plancia, dalle **Impostazioni**, oppure:

```bash
curl -X POST -H 'Content-Type: application/json' -d '{"enable":true}' \
     http://127.0.0.1:8756/api/voce
```

**Gli artefatti non vengono mai pronunciati.** Il filtro è `visual.channel.tts_payload` —
lo *stesso* che il canale visivo usa per decidere cosa sarebbe pronunciabile: una seconda
copia della regola sarebbe una seconda occasione di sbagliarla. La plancia conta quante
volte l'invariante ha lavorato e lo mostra («N artefatti non pronunciati»).

Il modello TTS si carica alla **prima attivazione**, non all'avvio: chi non usa la voce non
ne paga il costo, e la plancia parte in un secondo anche su una macchina senza. Se manca un
prerequisito il comando è disabilitato e dice **quale**.

### Dove si sceglie la voce

La voce dipende da cosa è scaricato su **ciascuna macchina**, quindi non sta nella config
condivisa: si sceglie nel file personale `.env.voice-local` alla radice della factory
(gitignorato; modello commentato in `.env.voice-local.example`, lo scrive `/voice-install`).

```bash
PIPER_VOICE=it_IT-paola-medium                 # nome della voce, senza .onnx
PIPER_MODEL_DIR=~/.local/share/piper/voices    # cartella con <voce>.onnx e <voce>.onnx.json
```

Precedenza, uguale per le due chiavi: **variabile d'ambiente > `.env.voice-local` >
`voice_channel.tts` in `factory.config.yaml` > predefinito del codice** (`it_IT-paola-medium`).
Il file non sovrascrive una variabile già presente nell'ambiente; senza file e senza
variabili vale quello che c'era prima. `it_IT-riccardo-medium` non esiste nel catalogo
piper (riccardo c'è solo `x_low`).

### Con quale Python avviare la plancia

piper deve essere installato **nel Python con cui gira la plancia**. Se è in un venv (per
esempio `~/.local/share/soli-voice/venv`), avvia la plancia con quell'interprete:

```bash
~/.local/share/soli-voice/venv/bin/python -m visual    # dalla radice della factory
```

Altrimenti la plancia dice «manca il programma che legge ad alta voce» e nomina il Python
che ha usato: lì va installato `piper-tts` (`pip install piper-tts`), oppure si cambia
interprete. piper-tts 1.9 ha rinominato il modulo in `piper_tts`: la plancia accetta
entrambi i nomi.

## Mascotte

Indicatore di stato **non testuale e ridondante**: nove stati della factory su nove
espressioni, tabella dichiarata in `visual/web/src/features/mascot/mascot-states.ts`.

**Non è un canale di accesso.** È sempre `aria-hidden` — per uno screen reader la
mascotte non esiste, ed è il trattamento corretto per contenuto decorativo. Ogni stato che
mostra è scritto anche in chiaro accanto al titolo, e un test verifica che il testo sia
prodotto *prima* del ramo che decide se disegnare: spegnere la mascotte non deve poter
spegnere l'informazione. Si nasconde con un comando, la scelta persiste, e rispetta
`prefers-reduced-motion`.

Il default è disegnato **in codice** (SVG): nessun asset esterno, nessuna rete, nessun
binario versionato. Per usare fogli veri si passano due sprite sheet 3×3 — stesso
contratto di [`nilbuild/page-mascot`](https://github.com/nilbuild/page-mascot) (MIT), da
cui viene la tecnica. Per generarne di nuovi c'è il backend `mascot` del Prototype
Generation Layer:

```bash
python3 tools/prototype/mascot-backend.py probe              # disponibile?
python3 tools/prototype/mascot-backend.py verify <dir>       # i due fogli si allineano?
python3 tools/prototype/mascot-backend.py reproduce          # gli artefatti si rigenerano?
```

`verify` è un **gate**, non un rapporto: due fogli che non si allineano non vengono
accettati. `reproduce` esiste perché l'anti-pattern misurato a monte — 41 artefatti su 58
non riproducibili dai propri sorgenti — non entri qui.

## Accessibilità

**La plancia non dichiara di essere accessibile ne' conforme a WCAG 2.2 AA.** E' progettata
sui criteri WCAG 2.2 AA (US-282): contrasto AAA in entrambi i temi, navigazione da tastiera,
bersagli di almeno 44 px, regione live per le transizioni di stato senza spostare il focus,
nessuna informazione veicolata dal solo colore. Su questi criteri gli strumenti automatici non
rilevano violazioni: **axe 0 critical / 0 major / 0 minor**, piu' **17 check deterministici**
(`tools/a11y/target-checks.mjs`) sui cinque criteri che axe restituisce come manuali.

**Il verde non dice «accessibile».** Dice «nessuna violazione rilevata su N criteri».
Restano fuori la comprensibilita' del linguaggio — non si misura in un browser — e
l'esperienza reale con una tecnologia assistiva: **US-287 e' fuori scope** ([Q-007](../../management/questions.md),
esito (b)): nessuna persona ha validato la plancia, e la plancia non dichiara di essere accessibile.

## Le tre età

Ogni misura dichiara **la fonte**, **l'età della lettura** e **l'età del dato**. Sono cose
distinte: «letto 0 s fa» su un event store fermo da due giorni è vero e inutile. Se leggi
`dato di 48 h fa`, la fonte è viva e il contenuto no.

Una fonte illeggibile dice **«non osservabile» con la ragione**, mai `0`: «misurato, ed è
zero» e «non lo so» si leggono uguali e significano l'opposto.

I riquadri **Sessione in corso** e **Attività registrata** rispondono a domande diverse, ed
è il motivo per cui esistono entrambi. L'event store registra l'esecuzione formale dei TSK
— `dev-protocol`, `parallel-scheduling` e `dev-handoff` chiamano `record-event.py`. Il
lavoro fatto fuori da quella pipeline non ci finisce: un dato vecchio lì con una sessione
attiva **non è un guasto**.

## Quando qualcosa non risponde

| sintomo | causa | rimedio |
|---|---|---|
| Esce «opt-in ed è spenta» e termina con 0 | `visual_channel.enabled: false` | usa `--force`, o accendi il flag in una factory derivata |
| «la porta N è occupata» | un'altra istanza, o un altro servizio | il messaggio propone la prima porta libera |
| Un riquadro dice «non osservabile» | quella fonte non è leggibile | la ragione è scritta nel riquadro: leggila, non indovinare |
| «Attività registrata» ferma da giorni | nessun TSK è passato da `dev-protocol` | normale — guarda «Sessione in corso» |
| «Sessione in corso» non osservabile | il transcript del runtime non è dove la plancia lo cerca | verifica che la radice osservata sia quella della sessione |
| I comandi sono disabilitati | runtime non raggiungibile | la ragione è nella sezione Comandi |
| Un turno resta «in attesa» | con `ClaudeCodeAdapter` gli avanzamenti arrivano (TSK-689); con gli altri cinque adapter no, perché non fanno streaming | la barra dice da quanto attende e quanto manca alla scadenza, e il dettaglio del turno viene comunque letto dal transcript |

### Esporla in rete

`host: 127.0.0.1` è il default e va lasciato tale salvo decisione esplicita. La plancia è in
sola lettura, ma mostra kanban, telemetria e costi: metterla su `0.0.0.0` la rende leggibile
a chiunque sia sulla rete locale.

## Perché non c'è ancora un runbook né una sezione in PATTERN.md

Non è una dimenticanza. `PATTERN.md` §23.8 vieta a una capability **nel bucket di ingresso**
— cioè nuova, fuori dall'allowlist di grandfathering — di arrivare con la cerimonia in mano:
sezione PATTERN, invariante §7, lint check, runbook o concept page **prima di un artefatto di
esercizio**. Il divieto è a severità ERROR e lo verifica
`tests/test_fleet_contract.py::test_asse4_nessuna_capability_nel_bucket_di_ingresso_porta_cerimonia`.

Il caso che ha reso necessaria la regola è EP-061, che spedì una capability a flag spento con
§37, runbook, concept page, dieci invarianti e uno schema JSON — «ho confuso un interruttore
di runtime con uno stadio di maturità».

Questo file **non è cerimonia**: è la documentazione del comando, ed è dove sta cio' che
serve per usarlo. Runbook e sezione PATTERN arrivano quando la capability è stata esercitata.
