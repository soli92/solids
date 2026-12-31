---
name: gitlab-mapping
description: Mapping provider-specific GitLab per il gitlab-publisher (PATTERN §17). EP → milestone, US/TSK non chiusi → issue con label, assegnatari dei TSK nuovi o riassegnati per la To-Do di GitLab, identità senza external_id (marcatore nel corpo). Eseguita dallo script deterministico tools/kanban_publish/gitlab_publish.py.
---
# Mapping GitLab (provider-specific per gitlab-publisher)

Riferimenti: PATTERN-integration §17 (Publisher adapters, contratto per un nuovo Publisher adapter),
`publisher-protocol` (5 fasi agnostic), `github-mapping` (modello).

Questa skill e' invocata da `publisher-protocol` (Fasi 1-4). Definisce **come** un artefatto del kanban
diventa un artefatto GitLab sul progetto indicato in `kanban_publish.target`. Oltre al mirror, lo scopo e'
dare a chi lavora una **To-Do di GitLab** sui TSK che gli vengono assegnati. Il kanban resta la fonte di
verita'.

L'esecuzione e' deterministica: `tools/kanban_publish/gitlab_publish.py` fa discovery, piano e chiamate
REST; l'agente non costruisce le chiamate a mano.

## Configurazione

```yaml
kanban_publish:
  provider: gitlab
  target: "<gruppo>/<progetto>"      # percorso del progetto GitLab
  auth_env: GITLAB_TOKEN             # NOME della variabile con il personal access token (scope api)
  mode: push-only
  batch_limit: 10
```

Piu' la variabile d'ambiente `GITLAB_URL` con l'URL base dell'istanza (es. `https://gitlab.example.com`;
un `/api/v4` finale e' accettato). URL e token stanno **solo nell'ambiente**, mai in file versionati.
Le chiavi `mapping`, `labels` e `filter` del blocco valgono per `github-mapping`: con GitLab il mapping e'
fisso (sotto) e i filtri non si applicano (il perimetro e' «non chiusi»).

## Auth check (Fase 1)

- Client: `tools/kanban_publish/gitlab_client.py` (libreria standard, token solo nell'header
  `PRIVATE-TOKEN`, mai in output o negli errori).
- Lo script rifiuta di partire se `kanban_publish.provider` non e' `gitlab`.
- Ping: `GET /projects/:id` deve rispondere 200, il `path_with_namespace` restituito deve coincidere con
  `target` (un progetto spostato risponde con un redirect: si ferma) e `permissions` deve dare almeno
  Developer (30), che serve per le milestone. 401/403 → ABORT «token rifiutato: rinnovalo»; rete →
  ABORT «GitLab non raggiungibile».
- Questi controlli li esegue lo script anche in `plan` e `apply`, non solo in `check`; il piano stampa il
  progetto di destinazione e il token di conferma lega istanza e progetto.

## Discovery (Fase 2)

Tutti i file EP/US/TSK di `management/kanban/` (con o senza prefisso di namespace negli ID), letti con
`tools/lint/lint_comune.py`.

**Filtro di perimetro:** solo artefatti **non chiusi** (`status` diverso da `done`, `completed`,
`wontfix`, `cancelled`, `superseded`, `obsolete`). Un artefatto gia' pubblicato che passa a chiuso si
aggiorna (label di stato) ma non si chiude (vedi §Stato). `--no-deferred` esclude i `deferred`/`on_hold`
non ancora pubblicati.

## Identita' senza `external_id` (scostamento dal protocollo, Fase 3)

Il protocollo decide CREATE/UPDATE leggendo `external_id:` nel frontmatter. Qui **non si scrive
`external_id:`**: scriverlo toccherebbe a ogni run centinaia di file del kanban condivisi da piu' operatori
(contesa con il lavoro in corso sugli stessi TSK). L'identita' sta nel provider:

- ogni issue (US/TSK) porta nella descrizione la riga marcatore `` `kanban-id: <ID>` `` e il titolo
  comincia con `<ID>: `;
- ogni milestone (EP) ha titolo `<ID>: <title>`;
- il piano legge tutte le issue con label `kanban` e tutte le milestone del progetto: marcatore trovato →
  **UPDATE**, assente → **CREATE**. Due issue con lo stesso marcatore → SKIP con WARNING (duplicato da
  risolvere a mano). Vale l'ultimo marcatore del corpo: il testo del TSK puo' citarne uno.

Il publisher resta nel suo perimetro di isolamento (§17) con un sottoinsieme: nessuna scrittura nel kanban,
solo GitLab e la voce `publish` in `wiki/log.md`. Un `external_id:` di altri provider gia' presente non
blocca la pubblicazione su GitLab e non viene toccato. Per questo il Check 4f non emette
`unpublished-active-artifact` con `provider: gitlab`.

## Mapping artefatti

### Epica → milestone

- **Milestone di progetto**: titolo `<EP-ID>: <title>` (max 255), descrizione = corpo (§Body).
- Stato: `active`; con epica chiusa e nessun figlio aperto → `close` della milestone (la milestone non e'
  una issue e non genera To-Do: chiuderla non tocca il lavoro di nessuno).
- Perche' la milestone e non la label: GitLab mostra per milestone l'avanzamento delle issue collegate, e
  una issue ne ha una sola, come una storia ha una sola epica.

### Storia → issue

- Titolo `<US-ID>: <title>`; label `kanban`, `kanban:story`, `status:<status>`, `priority:<priority>` se
  c'e'; milestone dell'epica genitore; nessun assegnatario.

### Task → issue

- Titolo `<TSK-ID>: <title>`; label `kanban`, `kanban:task`, `status:<status>`, `layer:<layer>`,
  `consumer:<consumer>`, `priority:<priority>`, `estimate:<estimate|size>` (solo i campi presenti);
  milestone dell'epica genitore.
- **Assegnatario**: campo `assignee:` del TSK se c'e', altrimenti `owner:`. Risolto sui membri del
  progetto con `tools/kanban_publish/gitlab_members.py` (abbinamento per nome in qualunque ordine, email,
  slug; ambiguo o mancante → nessun assegnatario). La parte tra parentesi del nome si ignora
  («Nome Cognome (username)»). Un `owner` che e' un agente o un nome generico non si risolve e resta senza
  assegnatario. Nessuna tabella di corrispondenza versionata: niente nomi di persone nei file.
- **Quando si assegna** (la To-Do nasce all'assegnazione):
  - primo caricamento: mai. Con il mirror vuoto lo script disattiva gli assegnatari anche senza
    `--no-assignees`;
  - CREATE nei run successivi: si', se risolto;
  - UPDATE: solo sulla riassegnazione nel kanban, cioe' quando il nome nel kanban e' diverso da quello
    registrato nella riga `` `kanban-assignee: <nome>` `` del corpo e l'utente risolto non e' gia'
    assegnato. Se il kanban non indica nessuno risolvibile, l'assegnatario su GitLab non si toglie;
  - cosa si registra: il nome risolto (anche col primo caricamento senza assegnatari, che fa da base e non
    genera To-Do arretrate); `-` se il nome non si risolve, cosi' l'issue viene assegnata quando diventa
    risolvibile. Una riassegnazione saltata con `--no-assignees` lascia la registrazione precedente: il
    run successivo senza il flag assegna;
  - oltre 20 assegnazioni in un'esecuzione serve `--allow-assignments`.

### Sprint

Non pubblicato (fuori perimetro per GitLab in questa versione).

## Stato

- `status:<status>` e' la sola rappresentazione dello stato: a ogni UPDATE si toglie la label `status:*`
  vecchia e si mette la nuova. Le label non gestite dal mirror (es. `bug`) restano.
- **Mai chiudere ne' cancellare issue** (invariante §17): un TSK `done` diventa `status:done` e resta
  aperto; la chiusura e' di chi lavora (che cosi' svuota anche la propria To-Do). Una issue chiusa a mano
  con il TSK ancora aperto **non** si riapre (scostamento da `github-mapping`: riaprire rigenera notifiche
  a chi l'ha chiusa).
- Nessuna lettura dello stato GitLab verso il kanban.

## §Body

Corpo del file locale verbatim, con:

1. intestazione `> **Kanban:** management/kanban/<path> · mirror push-only, fonte di verita' nel repo della factory`;
2. in fondo `---` e la riga marcatore `` `kanban-id: <ID>` `` (solo issue); per i TSK anche
   `` `kanban-assignee: <nome>` ``;
3. `[^src: ...]` e `[[wikilink]]` lasciati testuali;
4. limite: 1.000.000 caratteri; oltre → troncamento con
   `[Corpo troncato: vedi il file nel repo della factory]`. Mai perdita silenziosa.

Titolo e corpo di tutti gli artefatti nel perimetro passano da `secrets_guard` (gitleaks, un'unica
esecuzione) **prima** del piano: un finding → SKIP dell'artefatto, mostrato nel piano; un controllo non
eseguibile (gitleaks assente) → nessun piano e niente pubblicato (fail-closed).

## API (REST v4, via `gitlab_client`)

| Operazione | Chiamata |
|---|---|
| Elenco issue mirror | `GET /projects/:id/issues?labels=kanban&state=all` (paginato) |
| Elenco milestone | `GET /projects/:id/milestones?state=all` (paginato) |
| Membri | `GET /projects/:id/members/all` (paginato) |
| CREATE issue | `POST /projects/:id/issues` (`title`, `description`, `labels`, `milestone_id`, `assignee_ids[]`) |
| UPDATE issue | `PUT /projects/:id/issues/:iid` (`title`, `description`, `add_labels`, `remove_labels`, `milestone_id`, `assignee_ids[]` solo in riassegnazione) |
| CREATE milestone | `POST /projects/:id/milestones` (`title`, `description`) |
| UPDATE milestone | `PUT /projects/:id/milestones/:milestone_id` (`title`, `description`, `state_event=close` a epica chiusa) |

Le label mancanti le crea GitLab alla prima issue che le usa. UPDATE solo se titolo, corpo, label,
milestone o assegnatario cambiano (confronto con l'issue letta nel piano): niente chiamate a vuoto.

## Piano e token di conferma (Fase 3, gate §7 r.15)

- `gitlab_publish.py plan [--no-assignees] [--no-deferred] [--json]`: sola lettura; stampa CREATE/UPDATE/
  CLOSE milestone per tipo, assegnazioni, SKIP, WARNING e un **token** di 12 caratteri.
- `gitlab_publish.py apply --confirm <token> [stessi flag]`: ricalcola il piano; se il token non coincide
  (kanban o GitLab cambiati, altro progetto) rifiuta e chiede un piano nuovo. Il gate `batch_limit` del
  protocollo resta all'agente (conferma secondaria `publish <N>`).

## Ritmo ed errori

- Una richiesta alla volta, pausa di 0,2 s; per gli UPDATE, 429, 5xx o rete → al massimo 2 ripetizioni con
  attesa 1,5 s e 3 s, poi l'artefatto va in ERROR e si prosegue. Le CREATE non si ripetono: una risposta
  persa puo' nascondere una creazione riuscita, e il run successivo la ritrova dal marcatore. 3 errori di rete
  consecutivi → ABORT (run idempotente: il successivo riparte dai marcatori). 400/409/422 sono errori della
  richiesta: ERROR senza ripetizioni e senza contare come rete.
- Elenchi oltre 100 pagine da 100 → ABORT: un elenco troncato sembrerebbe completo e produrrebbe duplicati.
- Issue cancellata a mano: non ha piu' il marcatore, quindi il run successivo la ricrea (CREATE nel piano).

## Sicurezza

- Token solo da env, mai in chat, log, file o messaggi d'errore.
- Nulla da `code_repos/`: il perimetro e' `management/kanban/`.
- Il testo delle issue e' leggibile da tutti i membri del progetto: scegli un `target` con la stessa
  visibilita' del repo della factory.

## Non in scope

- Chiusura, riapertura, cancellazione di issue; sync di commenti, reaction, board; stato bidirezionale.
- Sprint e iterazioni; filtri `kanban_publish.filter`; label configurabili (`kanban_publish.labels`).
