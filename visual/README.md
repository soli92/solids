# visual/ — la plancia

Pacchetto Python (solo libreria standard) che serve in locale una pagina sull'attivita' della
factory: sprint, avanzamento, sessioni, costo, flusso degli agenti, reparti. Si avvia con
`python3 -m visual`; il comando, la configurazione e il modo d'uso sono in
[`.claude/commands/plancia.md`](../.claude/commands/plancia.md), che e' il testo da leggere
per **usarla**. Questo file descrive il **contratto del pacchetto** per chi la modifica.

> Stato: 2026-11-23, durante l'attuazione della plancia a pannelli. Descrive il codice di
> `main` a quella data. I limiti ancora aperti sono dichiarati dove compaiono.

## Invarianti

Sono verificate da test, non solo dichiarate (`tests/visual/`).

1. **Scrive solo nel perimetro di ADR-EP121-001** (revoca di US-288). Le azioni deterministiche
   (direttive dei Rilievi) le esegue la plancia da un solo punto di scrittura, che rifiuta un
   file cambiato dopo la lettura. Nessun modulo scrive in `wiki/`, `management/` o `analytics/`:
   le azioni col modello sono una `FactoryRuntime.submit()` (`visual/submit.py`). Altra eccezione nominata: `visual/registro_accessi.py`, opt-in e spento
   per impostazione, scrive `analytics/plancia-accessi-AAAAMMGG.jsonl` (orario, metodo, rotta
   normalizzata; mai contenuti, percorsi o IP).
2. **Ogni dato ha una fonte e un'eta'.** Ogni lettura porta la fonte, l'eta' della lettura e
   l'eta' del dato: sono cose distinte (`visual/collectors/base.py`, `Reading`).
3. **Fonte illeggibile = «non osservabile», mai 0.** Una lettura non disponibile porta la
   ragione; «misurato, ed e' zero» e «non lo so» si leggono uguali e significano l'opposto.
4. **Spento non e' guasto.** Una capability spenta da configurazione e' uno stato (`spenta`,
   con la ragione), contato a parte dai guasti (`visual/stato_dati.py`). Le rotte del grafo,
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
| `server.py` | server HTTP locale (`ThreadingHTTPServer`), file statici, instradamento |
| `plancia.py` | `Plancia`: legge i collettori, compone lo stato, concorrenza, identita', iscritti al canale |
| `collectors/` | un collettore per fonte, sola lettura (vedi sotto) |
| `invalidazione.py` | rilettura guidata dai file sorgente (polling di `stat()`), solo con almeno un client |
| `channel.py`, `parita.py`, `voce.py` | implementazione del canale del contratto `FactoryRuntime`, `Tee` voce/schermo, canale vocale |
| `submit.py`, `catalogo.py` | azioni: catalogo da `CAPABILITIES.md` e `.claude/commands/`, stato da `factory.config.yaml` |
| `fatti.py`, `stato_dati.py` | funzioni pure sui pannelli: fatti del Resoconto con gravita'; stato per fonte |
| `composizione.py` | compositore a regole del Resoconto: sceglie la disposizione dei fatti, mai le affermazioni |
| `grafo.py` | grafo della wiki e del kanban, in memoria (opt-in `grafo_conoscenza`) |
| `api/` | una rotta per modulo: `ROTTE_GET` e `ROTTE_POST` |
| `static/` | pagina, foglio di stile, mascotte; `static/vista/` i moduli ES della vista |

## Endpoint

Solo loopback. Letture (GET): `/api/state`, `/api/identity`, `/api/eventi` (SSE),
`/api/stato-dati`, `/api/fatti`, `/api/vista/pannelli`, `/api/grafo/mappa`,
`/api/grafo/ricerca`, `/api/grafo/citazioni`, `/api/grafo/nodo`, `/api/grafo/cerca`,
`/coordinamento/vista`. Scritture (POST), tutte verso il runtime o il ciclo di vita della
voce: `/api/invia`, `/api/rispondi`, `/api/voce`. L'elenco autorevole e' il dizionario
`ROTTE_GET`/`ROTTE_POST` di ogni modulo in `api/`.

**Aggiornamento.** Il percorso normale e' il canale push `GET /api/eventi`
(`text/event-stream`): `stato`, `pannello`, `contorno`, `battito`, `chiusura`; non attende
alcuna lettura alla connessione e chiude i client che non tengono il passo. Il client e'
`static/vista/canale.js` (`EventSource`). `GET /api/state` e' il **ripiego dichiarato**: lo
stato completo a ogni richiesta, interrogato ogni 5 s solo mentre il canale non e' connesso
(`static/app.js`). A canale non connesso i comandi sono disattivati e i fatti marcati
«stantio». Al ridisegno si conservano fuoco, valori dei campi, gruppi aperti e scorrimento
(`vista/conserva.js`); gli annunci dello stato delle fonti si riassumono in una finestra di 15 s
(`vista/annunci.js`). **Limite dichiarato:** la prova «25 s fermi» sulla radice sintetica non e'
stabile, e il suo TSK e' chiuso con una deroga del maintainer, non per verifica. **Latenza**
(`tools/a11y/latenza-sse.mjs`, radice sintetica, loopback, macchina carica): eventi 131-154 ms,
token e costo 203-230 ms a regime; rete non locale e agenti attivi non misurati. Una fonte spenta
non oscilla: vince l'esito piu' recente (`plancia.py`, `_noto`).

## Collettori

| Chiave | Fonte |
|---|---|
| `sessione` | transcript del runtime in `~/.claude/projects/` |
| `events` | `analytics/events/*.jsonl` |
| `flusso` | `analytics/events/*.jsonl`: gli archi nascono solo da un `parent_id` dichiarato |
| `flussi_sessioni` | `analytics/events/*.jsonl`: la sequenza di sub-agenti per sessione (`parent_id` e' la sessione) |
| `reparti` | campo `reparto:` di `.claude/agents/*.md` + event store |
| `reparti_letture` | le quattro forme di dettaglio dei Reparti (soglia, esiti, gate, documenti) di `collectors/letture_reparti/`; lente, con cache |
| `sprint` | `management/kanban/sprint.md` |
| `coordinamento` | `tools/coordinamento/run.py` (numeri del motore, gia' verificati) |
| `sessions` | registro sessioni locale al clone |
| `tokens` | `tools/analytics/statusline-ledger.py --json` |
| `cost_alert` | `tools/analytics/cost_alert.py check --json` |

L'elenco e l'ordine sono in `collectors/__init__.py` (`ALL_COLLECTORS`), una sola volta.

## Regole provvisorie (da confermare dal committente)

- **Dato dominante di un reparto**: la lettura piu' grave, a parita' la piu' recente
  (`collectors/reparti.py`, `REGOLA_DOMINANTE`).
- **Gravita' `info` per default** per le letture che non sono di coordinamento, assegnata dal
  collettore che le dichiara, mai dalla composizione (`collectors/reparti.py`, `fatti.py`).
  Per `coordinamento.qualita_livelli` vale la scala del motore `ERRORE/AVVISO/INFO`; una fonte
  illeggibile e' `non_osservabile`, fuori scala.

## Limite noto: cache del coordinamento in sviluppo

Il collettore `coordinamento` rilancia la pipeline solo se cambia l'impronta (HEAD, file del
kanban, config dell'operatore, store, `factory.config.yaml`, data). L'impronta **non**
comprende `tools/coordinamento/`: se in sviluppo cambia solo il motore (o il formato del suo
RIEPILOGO), la pagina mostra l'esito precedente. **Riavviare la plancia dopo ogni modifica al
motore.** Non e' un difetto da correggere: si dichiara
(`collectors/coordinamento.py`, `_impronta`).

## Navigazione, pannelli e Preferenze

Cinque settori scelti dal frammento dell'indirizzo (`static/vista/guscio.js`): Panoramica
(`#panoramica`; `#plancia` e' il nome vecchio e apre la Panoramica), Grafo della wiki, Flusso degli
agenti, Stato dei dati, Reparti; sotto i 64 rem la navigazione e' un cassetto modale. Nomi:
`wiki/concepts/dizionario-plancia.md`; nel codice il settore si chiama ancora «compartimento». Un pannello e' un file di `static/vista/pannelli/` (elenco servito da
`/api/vista/pannelli`). Oggi: `plancia` (Resoconto, con il verificatore del confine
`vista/verificatore.js`), `gate`, `comandi`, `grafo`, `flusso`, `stato`, `reparti`, `preferenze`. Le Preferenze (canale
vocale, mascotte) sono una voce compatta della navigazione che apre un piccolo pannello;
Esc riporta il fuoco al pulsante.

## soli-ds

La plancia usa gli strati CSS di [soli-ds](https://soli92.github.io/solids/) (`@soli92/solids`, MIT):
`variables.css`, `themes.css`, `base.css`, `utilities.css`, copiati senza modifiche in
`static/vendor/solids/<versione>/` con `PROVENIENZA.md` (versione, hash del tarball, SHA-256 per file). Niente
React, niente Tailwind, niente build: la pagina li carica in locale prima dei propri fogli (TSK-1258).

- **Colori**: la mappa sta in testa a `static/style.css` (`--fondo`, `--testo`, `--ok`, … su `--sd-*`). Fuori da
  quella mappa, e dai colori del grafo in `css/grafo-mappa.css`, nessun colore e' scritto a mano. Dove un token
  semantico di soli-ds scende sotto la soglia della plancia (AAA sul testo, 3:1 sui bordi) si usa una primitiva
  della stessa palette, e il commento della mappa dice perche'. Da soli-ds 3.3.0 (TSK-1264) i bordi forti
  usano `border-strong`. Soglie (DECISIONI EP-122, I10): **7:1 sul testo corrente, 4,5:1 sul testo di stato**.
  Il testo di stato nel chiaro usa tinte vive (TSK-1254 Q2: primitive 700, verde e ambra miscelate al 10% con
  la 900 per stare sopra 4,5 anche sul pannello); nello scuro `intent-*-text`. `target-checks.mjs` riconosce il
  testo di stato dal colore calcolato uguale a `--ok`, `--stantio`, `--assente` o `--info`.
- **Segno di stato** (TSK-1254, DECISIONI I5): uno solo per tutta la plancia, `css/segno-stato.css`:
  `<span class="segno-stato" data-stato="letta|stantia|guasta|spenta|in_lettura">parola</span>`. Parola,
  simbolo (✓ ▲ ✕ ○ ↻, fuori dal nome accessibile) e forma del bordo; campitura `intent-*-bg` per i tre stati
  con un esito. Spessori su `--sd-border-width-*` (soli-ds 3.4.0).
- **Temi**: light e dark di soli-ds. Senza `data-theme` segue il sistema (`prefers-color-scheme`); con
  `data-theme="light"` o `"dark"` e' quello. La scelta di chi guarda si ricorda nel browser (chiave
  `plancia-tema`): `tema-iniziale.js` la applica prima del disegno, `vista/tema.js` la legge e la cambia
  (`impostaTema('sistema'|'light'|'dark')`) e fa seguire le altre schede aperte. Il controllo sta nelle
  Impostazioni (TSK-1252). Gli altri temi di soli-ds non sono esposti.
- **Bersagli**: `--sd-layout-touch-target-min` (48 px); `tools/a11y/target-checks.mjs` misura con la stessa
  soglia.

**Come si aggiorna** (nuova versione = nuova cartella, mai una modifica sul posto):

1. `npm view @soli92/solids version` per la versione; `npm pack @soli92/solids@<versione>` in una cartella
   temporanea, e lo SHA-1 del tarball confrontato con `npm view @soli92/solids@<versione> dist.shasum`.
2. I quattro strati e `LICENSE` in `static/vendor/solids/<versione>/`, con un `PROVENIENZA.md` nuovo (SHA-256
   per file); `index.html` e `VERSIONE` di `tests/visual/test_solids_vendor.py` puntano alla cartella nuova; la
   vecchia si toglie nello stesso commit.
3. Il CHANGELOG di soli-ds per i token rinominati o cambiati di valore; la mappa di `style.css` si riallinea.
4. Si rieseguono gli oracoli, prima e dopo, su entrambi i temi: `node tools/a11y/target-checks.mjs <url>
   --tema=chiaro|scuro` (contrasto AAA, bersagli), `tools/a11y/oracoli/ac9.js` (axe), `v12.js` (archi del grafo,
   sulla radice vera), piu' `pytest tests/visual` con `FACTORY_STRICT_VISUAL=1`. Un contrasto che scende sotto
   soglia si corregge nella mappa con un'altra primitiva, non abbassando la soglia.

## Architettura e disegno

Il progetto del ridisegno e' in
[`deliverables/plancia-redesign/`](../deliverables/plancia-redesign/README.md): HLD
([`01-hld.md`](../deliverables/plancia-redesign/01-hld.md), con il banner che ne dichiara
superata l'architettura a pagina unica) e LLD
([`02-lld.md`](../deliverables/plancia-redesign/02-lld.md), compresa §7.4 sulla cache del
coordinamento). Il contratto d'uso resta in `.claude/commands/plancia.md`.
