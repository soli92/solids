# Names: old (Italian) -> new (English) for `visual/`

Mapping written by EP-129 US-486. One section per task: the core (TSK-1358) is here; `api/`, `scrittore`,
the Findings actions and the graph module (TSK-1360) and the collectors (TSK-1359) append their own sections.
This file is a reference for readers and for the diff of the rename: it is not imported by any code.

What did **not** change on purpose (see `contract-keys.md`): URL paths, SSE event names, served JSON keys
(already English after US-485), the values shown to people or compared by the frontend (`letta`, `stantia`,
`errore`, `in-coda`, ...), the collector keys (`sessione`, `flusso`, `reparti`, ...), the keys of
`factory.config.yaml` (`visual_channel.titolo`, `registro_accessi`, `coordinamento.fonte`, ...) and the on-disk
record keys of the access log (`metodo`, `rotta`).

## Core (TSK-1358)

### Modules

| Old | New |
|---|---|
| `visual/plancia.py` | `visual/dashboard.py` |
| `visual/invalidazione.py` | `visual/invalidation.py` |
| `visual/stato_dati.py` | `visual/data_status.py` |
| `visual/registro_accessi.py` | `visual/access_log.py` |
| `visual/fatti.py` | `visual/facts.py` |
| `visual/catalogo.py` | `visual/catalog.py` |
| `visual/composizione.py` | `visual/composition.py` |
| `visual/parita.py` | `visual/parity.py` |
| `visual/voce.py` | `visual/voice_channel.py` |

Unchanged module names: `__main__.py`, `__init__.py`, `config.py`, `channel.py`, `server.py`, `submit.py`, `dist.py`.
`python3 -m visual` is still the entry point.

### `dashboard.py` (was `plancia.py`)

| Old | New |
|---|---|
| `Plancia` | `Dashboard` |
| `GRAFO_CAPABILITY` | `GRAPH_CAPABILITY` |
| `Plancia.capability_attive()` | `Dashboard.active_capabilities()` |
| `Plancia.grafo_acceso()` | `Dashboard.graph_enabled()` |
| `Plancia.concorrenza()` | `Dashboard.concurrency()` |
| `Plancia.contorno()` | `Dashboard.context()` |
| `Plancia.iscrivi(massimo, coda_max)` | `Dashboard.subscribe(maximum, queue_max)` |
| `Plancia.disiscrivi()` | `Dashboard.unsubscribe()` |
| `Plancia.iscritti` | `Dashboard.subscribers` |
| `Plancia.stato_osservatore()` | `Dashboard.watcher_state()` |
| `Plancia.pannelli_senza_attesa()` | `Dashboard.panels_without_waiting()` |
| `Plancia.istantanea()` | `Dashboard.snapshot()` |
| `Plancia.in_lettura()` | `Dashboard.reading_now()` |
| `Plancia.registro` | `Dashboard.access_log` |
| `Plancia.voce` | `Dashboard.voice` |
| `Plancia.grafo` | `Dashboard.graph` |
| `Iscritto` (`.coda`, `.traboccato`) | `Subscriber` (`.queue`, `.overflowed`) |
| `RILETTURA_NON_OSSERVATI_S`, `PASSO_CONTORNO_S`, `TETTO_CONTORNO_S` | `UNWATCHED_REREAD_S`, `CONTEXT_STEP_S`, `CONTEXT_CEILING_S` |
| private: `_valida`, `_leggi`, `_conclusa`, `_noto`, `_in_volo_da`, `_spenta_da_config`, `_pannello`, `_istanza`, `_invalida`, `_soglia_tempo`, `_giro`, `_lancia_sporchi`, `_calcola_concorrenza`, `_concorrenza_pronta`, `_pubblica` | `_is_valid`, `_read`, `_finished`, `_known`, `_in_flight_for`, `_disabled_by_config`, `_panel`, `_instance`, `_invalidate`, `_time_threshold`, `_round`, `_launch_dirty`, `_compute_concurrency`, `_concurrency_ready`, `_publish` |
| private state: `_esito_non_disponibile`, `_pendenti`, `_istanze`, `_ultime`, `_avviata_a`, `_sporchi`, `_iscritti`, `_osservatore`, `_sequenza`, `_contorno_cache`, `_concorrenza_in_volo`, `_contorno_a`, `_contorno_firma` | `_unavailable_outcome`, `_pending`, `_instances`, `_latest`, `_started_at`, `_dirty`, `_subscribers`, `_watcher`, `_sequence`, `_context_cache`, `_concurrency_in_flight`, `_context_at`, `_context_signature` |

### `invalidation.py` (was `invalidazione.py`)

| Old | New |
|---|---|
| `Osservatore` (`su_cambio`, `ad_ogni_giro`, `osservati`, `avvia`, `ferma`, `vivo`, `stato`) | `Watcher` (`on_change`, `on_each_round`, `watched`, `start`, `stop`, `alive`, `state`) |
| `Fonte` (`nome`, `collettori`, `passo_s`, `elenca`, `impronta`, `prossima`, `costo_ms`, `costo_max_ms`, `file`, `cambi`, `misura`) | `WatchedSource` (`name`, `collectors`, `step_s`, `list_files`, `fingerprint`, `next_at`, `cost_ms`, `max_cost_ms`, `files`, `changes`, `measure`) |
| `fonti_predefinite` | `default_sources` |
| `CONTORNO` (`"_contorno"`) | `CONTEXT` (`"_context"`) |
| `RILETTURA_MINIMA_S` | `MIN_REREAD_S` |
| `DIPENDONO_DAL_TEMPO` | `TIME_DEPENDENT` |
| private: `_file_in`, `_md_sotto`, `_impronta` | `_files_in`, `_md_under`, `_fingerprint` |

### `data_status.py` (was `stato_dati.py`)

| Old | New |
|---|---|
| `LETTA`, `STANTIA`, `GUASTA`, `SPENTA`, `IN_LETTURA` (values unchanged) | `READ`, `STALE`, `FAILED`, `DISABLED`, `LOADING` |
| `STATI`, `PAROLE` | `STATES`, `WORDS` |
| `CAPABILITY_DEI_PANNELLI`, `RAGIONE_SPENTA` | `PANEL_CAPABILITY`, `DISABLED_REASON` |
| `LIMITE_IN_LETTURA_S` | `LOADING_LIMIT_S` |
| `GRUPPI` (`titolo`, `domanda`, `fonti`), `ALTRE` | `GROUPS` (`title`, `question`, `sources`), `OTHER_GROUP` |
| `CON_VALORI_LETTI` | `WITH_READ_VALUES` |
| `spente_da_config()` | `disabled_from_config()` |
| `classifica()` -> `{stato, ragione}` | `classify()` -> `{status, reason}` |
| `valori_letti()` | `read_values()` |
| `riga()` | `row()` |
| `stato_dei_dati(pannelli, spente)` | `data_status(panels, disabled)` |

### `facts.py` (was `fatti.py`)

| Old | New |
|---|---|
| `fatti_dei_pannelli(pannelli, spente)` | `facts_from_panels(panels, disabled)` |
| `QUALITA`, `LIVELLI`, `SCALA` | `QUALITY`, `LEVELS`, `SCALE` |
| `NON_OSSERVABILE`, `GRAVITA_DEFAULT` (values unchanged) | `UNOBSERVABLE`, `DEFAULT_SEVERITY` |
| `REGOLA_GRAVITA`, `NEGLI_AGGREGATI`, `TESTI_DEL_MODULO` | `SEVERITY_RULE`, `IN_AGGREGATES`, `MODULE_TEXTS` |
| private: `_vuoto`, `_perimetro`, `_stantio`, `_fatto`, `_gravita_dichiarata`, `_fatti_qualita`, `_fatti_pannello` | `_is_empty`, `_scope`, `_stale`, `_fact`, `_declared_severity`, `_quality_facts`, `_panel_facts` |

### `composition.py` (was `composizione.py`)

| Old | New |
|---|---|
| `componi(pannelli, spente)` | `compose(panels, disabled)` |
| `componi_dai_fatti` | `compose_from_facts` |
| `valida_piano` | `validate_plan` |
| `scegli_raggruppamento` | `choose_grouping` |
| `PianoNonValido` | `InvalidPlan` |
| `REPARTI`, `REPARTI_ORDINE` | `DEPARTMENTS`, `DEPARTMENT_ORDER` |
| `PER_REPARTO`, `PER_GRAVITA` (values unchanged), `ID_GRAVITA_MASSIMA` (value unchanged) | `BY_DEPARTMENT`, `BY_SEVERITY`, `MAX_SEVERITY_ID` |
| `COLLEGAMENTI`, `REPARTO_DEL_PANNELLO`, `REPARTO_DEFAULT` | `LINKS`, `PANEL_DEPARTMENT`, `DEFAULT_DEPARTMENT` |
| `CORNICE_TESTA`, `CORNICE_AGGREGATI`, `CORNICE_INFO`, `CORNICE_INFO_ALTRE`, `CORNICE_LIVELLO` | `FRAME_HEAD`, `FRAME_AGGREGATES`, `FRAME_INFO`, `FRAME_INFO_OTHER`, `LEVEL_FRAME` |
| `cornice_reparto`, `cornice_reparto_altri`, `cornice_livello` | `department_frame`, `department_other_frame`, `level_frame` |
| `VOCABOLARIO` | `VOCABULARY` |
| `REGOLE` (`scelta`, `raggruppamento`, `promozione`, `ordine`, `limite`) | `RULES` (`selection`, `grouping`, `promotion`, `order`, `limit`) |
| private: `_parole`, `_BASE`/`_GRUPPI`, `_RANGO`, `_GRAVI`, `_chiave`, `_chiave_id`, `_grave`, `_voci`, `_blocco`, `_testa`, `_piano_per_reparto`, `_piano_per_gravita`, `_reparti_dichiarati`, `_reparto_del_fatto` | `_words`, `_BASE`/`_GROUP_WORDS`, `_RANK`, `_SERIOUS`, `_key`, `_key_id`, `_serious`, `_entries`, `_block`, `_head`, `_plan_by_department`, `_plan_by_severity`, `_declared_departments`, `_fact_department` |

### `catalog.py` (was `catalogo.py`)

| Old | New |
|---|---|
| `CatalogoErrore` | `CatalogError` |
| `Catalogo` (`voci`, `senza_file`, `ripetuti`, `nomi()`, `per_famiglia()`) | `Catalog` (`entries`, `without_file`, `repeated`, `names()`, `by_family()`) |
| `Voce` (`famiglia`, `nome`, `descrizione`, `origine`, `file`, `argomento`) | `Entry` (`family`, `name`, `description`, `origin`, `file`, `argument`) |
| `Argomento` (`nome`, `descrizione`, `obbligatorio`) | `Argument` (`name`, `description`, `required`) |
| `costruisci()` | `build()` |
| `comandi_su_disco()`, `descrizione_file()`, `argomento_da_testo()`, `argomento_file()`, `leggi_capabilities()` | `commands_on_disk()`, `file_description()`, `argument_from_text()`, `argument_from_file()`, `read_capabilities()` |
| `COMANDI_DIR`, `ALTRI` (value unchanged), `DESCRIZIONE_MAX` | `COMMANDS_DIR`, `OTHER_COMMANDS`, `DESCRIPTION_MAX` |
| `RilievoErrore` | `FindingError` |
| `direttiva_rilievo(azione, id_candidato, classe=, motivo=)` | `finding_directive(action, candidate_id, finding_class=, reason=)` |
| `invia_rilievo(submitter, azione, id_candidato, classe=, motivo=)` | `send_finding(submitter, action, candidate_id, finding_class=, reason=)` |
| `COMANDO_RILIEVI`, `CLASSI_RILIEVO`, `AZIONI_RILIEVO` (values unchanged) | `FINDINGS_COMMAND`, `FINDING_CLASSES`, `FINDING_ACTIONS` |
| private: `_COMANDO`, `_CELLA`, `_breve`, `_celle`, `_separatore`, `_ID_CANDIDATO` | `_COMMAND`, `_CELL`, `_brief`, `_cells`, `_separator`, `_CANDIDATE_ID` |

### `submit.py`

| Old | New |
|---|---|
| `Submitter.invia(direttiva, conferma=)` | `Submitter.send(directive, confirm=)` |
| `Submitter.rispondi()` | `Submitter.reply()` |
| `Submitter.azioni(attive, tutte=)` | `Submitter.actions(active, include_all=)` |
| `Submitter.catalogo()`, `.errore_catalogo` | `Submitter.catalog()`, `.catalog_error` |
| `Submitter.storico`, `.coda()`, `.stato()`, `.disponibile()` | `Submitter.history`, `.queue()`, `.status()`, `.available()` |
| `Submitter.attivita_del_turno()` | `Submitter.turn_activity()` |
| `Azione` (`nome`, `direttiva`, `descrizione`, `conseguenza`, `richiede_capability`, `stato`, `ragione`, `gate`, `famiglia`, `argomento`, `difficile_da_annullare`, `classe`, `obbligatorio`) | `Action` (`name`, `directive`, `description`, `consequence`, `requires_capability`, `status`, `reason`, `gate`, `family`, `argument`, `hard_to_undo`, `confirmation_class`, `required`) |
| `Gate` (`chiave`, `leggibile`, `dichiarato`, `fonte`, `anche_spento`) | `Gate` (`key`, `readable`, `declared`, `source`, `also_when_off`) |
| `Turno` (`avviato_a`, `concluso`, `errore`, `accodato_a`, `partito`, `stato`) | `Turn` (`started_at`, `finished`, `error`, `queued_at`, `started`, `status`) |
| `RuntimeNonDisponibile` | `RuntimeUnavailable` |
| `STATO_ACCESO`, `STATO_SPENTO`, `STATO_NON_VERIFICABILE` (values unchanged) | `STATE_ON`, `STATE_OFF`, `STATE_UNVERIFIABLE` |
| `CONSEGUENZA_DEFAULT`, `ECCEZIONI_GATE` | `DEFAULT_CONSEQUENCE`, `GATE_EXCEPTIONS` |
| `CONSEGUENZE_COMANDI`, `NON_CLASSIFICATI`, `ETICHETTE_COMANDI`, `DESCRIZIONI_COMANDI` | `COMMAND_CONSEQUENCES`, `UNCLASSIFIED`, `COMMAND_LABELS`, `COMMAND_DESCRIPTIONS` |
| `CLASSE_SOLO_LETTURA`, `CLASSE_SCRIVE`, `CLASSE_NON_CLASSIFICATO` (values unchanged) | `CLASS_READ_ONLY`, `CLASS_WRITES`, `CLASS_UNCLASSIFIED` |
| `gate_dichiarati()`, `normalizza_apostrofi()`, `stato_capability()` | `declared_gates()`, `normalize_apostrophes()`, `capability_state()` |
| private: `_mappa_enabled`, `_valore_enabled`, `_config_in_cache`, `_CONFIG_IN_CACHE`, `_config_vocale`, `_famiglia_leggibile`, `_con_stato`, `_avvia`, `_prossimo`, `_consuma` | `_enabled_map`, `_enabled_value`, `_cached_config`, `_CONFIG_CACHE`, `_voice_config`, `_readable_family`, `_with_status`, `_start`, `_next`, `_consume` |

### `parity.py` (was `parita.py`)

| Old | New |
|---|---|
| `Consumatore` | `Consumer` |
| `Tee.aggiungi()`, `.contati`, `.ultimo_a`, `.guasti`, `.stato()` | `Tee.add()`, `.counted`, `.last_at`, `.failures`, `.status()` |

### `voice_channel.py` (was `voce.py`)

| Old | New |
|---|---|
| `CanaleVocale` | `VoiceChannel` |
| `CanaleVocale.attiva()`, `.disattiva()`, `.disponibile()`, `.stato()`, `.di()` | `VoiceChannel.activate()`, `.deactivate()`, `.available()`, `.state()`, `.say()` |
| `StatoVoce` (`attivo`, `disponibile`, `ragione`, `voce`, `pronunciati`, `in_coda`, `scartati_artifact`) | `VoiceState` (`active`, `available`, `reason`, `voice`, `spoken`, `queued`, `dropped_artifacts`) |
| `MAX_CARATTERI` | `MAX_CHARACTERS` |

### `access_log.py` (was `registro_accessi.py`)

| Old | New |
|---|---|
| `RegistroAccessi` (`cartella`, `abilitato`, `nome_file()`, `registra()`) | `AccessLog` (`directory`, `enabled`, `file_name()`, `record()`) |
| `acceso()` | `is_enabled()` |
| `normalizza()` | `normalize()` |
| `RETENZIONE_GIORNI`, `PREFISSO`, `ROTTE_NOTE` | `RETENTION_DAYS`, `FILE_PREFIX`, `KNOWN_ROUTES` |

### `config.py`

| Old | New |
|---|---|
| `VisualConfig.titolo` (config key `visual_channel.titolo` unchanged) | `VisualConfig.title` |
| `VisualConfig.coordinamento_config`, `.coordinamento_fonte` (config keys `coordinamento.config` / `.fonte` unchanged) | `VisualConfig.coordination_config`, `.coordination_source` |

### `server.py`

| Old | New |
|---|---|
| `Handler.plancia` | `Handler.dashboard` |
| `Handler._registra`, `_grafo_spento`, `_instrada_grafo`, `_statico`, `_grafo` | `_record_access`, `_graph_off`, `_route_graph`, `_static_file`, `_graph` |
| `query_di()` | `query_params()` |
| re-export `Plancia`, `GRAFO_CAPABILITY` | re-export `Dashboard`, `GRAPH_CAPABILITY` |

## API, writer, findings actions, graph (TSK-1360)

What did **not** change on purpose: the URL paths (`/api/eventi`, `/api/fatti`, `/api/stato-dati`, `/api/rilievi`,
`/api/rilievi/azione`, `/api/grafo/*`, `/api/voce`, `/api/invia`, `/api/rispondi`), the SSE event names, the served JSON
keys and values (`rifiutato`, `eseguito`, `conflitto`, `non-disponibile`, `spento`, `non osservabile`, ...), the
text of refusals and reasons shown to people (`CONFLICT_PHRASE`, the reasons of `declared_minutes`, `RESOLUTION_TEXT`,
`SOURCE_FOUND_NOTE`), the on-disk format of the minutes declaration (`{"verbale": ...}`, `.verbale.json`), the keys of the
`tools/graph` report and nodes (`nodi`, `archi`, `titolo`, `kanban_id`, `file_citante`, `non_risolti`, `a_chi_spetta`, ...)
and the voice review API (`voice.review.*`). The write perimeter is the same as before: only the review
transcripts directory and the declared `.md` minutes, never `wiki/`, `management/`, `analytics/` or the config.

## Collectors (TSK-1359)

The registration id of a collector (`Collector.key`, and the keys of its readings) is **served**: the frontend, the
data-status groups (`visual/data_status.py`) and the contract compare it, so the ids stay as they are (`sessione`,
`flusso`, `flussi_sessioni`, `reparti`, `reparti_letture`, `coordinamento`, `subagenti_in_corso`, `ascolto_review`,
`rilievi`, `cost_alert.attribuzione`, `cost_alert.dettaglio`, ...). Only module names, classes and code identifiers
changed. Texts shown to people (`title`, `description`, `label`, `empty`, reasons) stay in Italian, and so do the keys
of the on-disk records read from other tools (review state file: `stato`, `aggiornato`, `in_pausa`, ...; extractor
file: `candidati`, `classe_proposta`, ...; the engine summary of `tools/coordinamento/run.py`; event `extras.letture`).

### Modules

| Old | New |
|---|---|
| `visual/scrittore.py` | `visual/writer.py` |
| `visual/rilievi_azioni.py` | `visual/findings_actions.py` |
| `visual/grafo.py` | `visual/graph.py` |
| `visual/grafo_sorgente.py` | `visual/graph_source.py` |
| `visual/api/eventi.py` | `visual/api/events.py` |
| `visual/api/fatti.py` | `visual/api/facts.py` |
| `visual/api/grafo_mappa.py` | `visual/api/graph_map.py` |
| `visual/api/rilievi.py` | `visual/api/findings.py` |
| `visual/api/scrittura.py` | `visual/api/writing.py` |
| `visual/api/stato.py` | `visual/api/state.py` |
| `visual/api/stato_dati.py` | `visual/api/data_status.py` |
| `visual/api/vista.py` | `visual/api/view.py` |

Tests renamed with their subject: `tests/visual/test_api_rilievi.py` -> `test_api_findings.py`,
`tests/visual/test_import_grafo.py` -> `test_import_graph.py`.

### `api/__init__.py` (router)

| Old | New |
|---|---|
| `ROTTE_GET`, `ROTTE_POST` (per module and in the package) | `ROUTES_GET`, `ROUTES_POST` |
| `_scopri()` | `_discover()` |
| error `rotta duplicata ...` | `duplicate route ...` |

### `api/` routes

| Old | New |
|---|---|
| `events.py`: `BATTITO_S`, `MAX_CONNESSIONI`, `CODA_MAX`, `VEGLIA_S`, `RIPROVA_MS`, `ATTESA_USCITA_S` | `HEARTBEAT_S`, `MAX_CONNECTIONS`, `QUEUE_MAX`, `WAKE_S`, `RETRY_MS`, `EXIT_WAIT_S` |
| `events.py`: `formatta(tipo, dati, ident)` | `format_message(kind, data, ident)` |
| `events.py`: `_eventi`, `_canale`, `_conta`, `_adesso`, `_server_chiuso`, `_client_andato`, `_attendi_flussi_aperti`, `_aperti` | `_events`, `_channel`, `_count`, `_now`, `_server_closed`, `_client_gone`, `_wait_for_open_streams`, `_open` |
| `facts.py`: `_fatti` | `_facts` |
| `data_status.py`: `_stato_dati` | `_data_status` |
| `findings.py`: `_rilievi`, `_azione` | `_findings`, `_action` |
| `graph_map.py`: `RAGIONE_SPENTO`, `_intero`, `_servi`, `_mappa`, `_ricerca`, `_citazioni` | `OFF_REASON`, `_integer`, `_serve`, `_map`, `_search`, `_citations` |
| `state.py`: `_stato`, `_identita`, `_salute`, `_vista_coordinamento` | `_state`, `_identity`, `_health`, `_coordination_view` |
| `view.py`: `PANNELLI`, `_pannelli` | `PANELS`, `_panels` |
| `writing.py`: `_voce`, `_invia_o_rispondi` | `_voice`, `_send_or_reply` |

### `writer.py` (was `scrittore.py`)

| Old | New |
|---|---|
| `RADICE`, `VIETATI` | `ROOT`, `FORBIDDEN` |
| `FRASE_CONFLITTO` (value unchanged, Italian) | `CONFLICT_PHRASE` |
| `ConflittoScrittura` | `WriteConflict` |
| `FuoriPerimetro` | `OutsidePerimeter` |
| `Lettura` (`percorso`, `impronta`) | `FileRead` (`path`, `fingerprint`) |
| `SUFFISSO_STATO_CANDIDATI`, `SUFFISSI_SESSIONE` | `CANDIDATE_STATE_SUFFIX`, `SESSION_SUFFIXES` |
| `nel_perimetro(percorso, cartella_review, operazione="scrivi")` | `in_perimeter(path, review_dir, operation="write")` (operations: `"write"`, `"delete"`) |
| `leggi`, `verifica`, `scrivi`, `elimina`, `area_temporanea` | `read`, `verify`, `write`, `delete`, `temp_area` |
| private: `_impronta`, `_nel_perimetro_o_errore` | `_fingerprint`, `_require_in_perimeter` |
| temporary file `<name>.plancia.tmp`, temp directory prefix `plancia-` | `<name>.dashboard.tmp`, `dashboard-` |

### `findings_actions.py` (was `rilievi_azioni.py`)

| Old | New |
|---|---|
| `AzioneNonDisponibile` | `ActionUnavailable` |
| `trascrizione_corrente()`, `file_dichiarazione()`, `verbale_dichiarato()`, `stato_azioni()` | `current_transcript()`, `declaration_file()`, `declared_minutes()`, `actions_status()` |
| `esegui(azione, id_candidato, *, classe=, motivo=)` | `execute(action, candidate_id, *, finding_class=, reason=)` |
| `SUFFISSO_VERBALE` | `MINUTES_SUFFIX` |
| private: `_ESITO_CHIAVI`, `_esito_servito` | `_OUTCOME_KEYS`, `_served_outcome` |

### `graph.py` (was `grafo.py`) and `graph_source.py`

| Old | New |
|---|---|
| `Grafo` | `Graph` |
| `Grafo.leggi(forza=)`, `.cerca(q, forza, da, limite)`, `.mappa(forza)`, `.citazioni(ident, forza, da, limite)`, `.nodo(ident, hop, forza)`, `.attendi_sfondo()` | `Graph.read(force=)`, `.search(q, force, offset, limit)`, `.map(force)`, `.citations(node_id, force, offset, limit)`, `.node(node_id, hop, force)`, `.wait_background()` |
| `registra()`, `grafo_per_radice()`, `impronta()`, `carica_libreria()` | `register()`, `graph_for_root()`, `fingerprint()`, `load_library()` |
| `CONTROLLO_SECONDS`, `ALBERI_IMPRONTA`, `LIBRERIA`, `RISOLUZIONE_TESTO`, `NOTA_FONTE_TROVATA`, `ORDINE_TIPO` | `CHECK_SECONDS`, `FINGERPRINT_TREES`, `LIBRARY`, `RESOLUTION_TEXT`, `SOURCE_FOUND_NOTE`, `TYPE_ORDER` |
| index dict keys `nodi`, `entranti`, `uscenti`, `gruppi` (built from the `tools/graph` output) | `nodes`, `incoming`, `outgoing`, `groups` |
| private: `_costruisci`, `_costruisci_e_conserva`, `_sfondo`, `_indicizza`, `_nodo_breve`, `_riga`, `_vicini`, `_conta`, `_finestra`, `_proietta_mappa`, `_mappa`, `_REGISTRO` | `_build`, `_build_and_store`, `_background`, `_index`, `_brief_node`, `_row`, `_neighbours`, `_count`, `_window`, `_project_map`, `_map`, `_REGISTRY` |
| background thread name `grafo-controllo` | `graph-check` |
| `graph_source.SORGENTE` | `graph_source.SOURCE` |

Consumers fixed in place (no rename): `visual/server.py` (`api.ROUTES_*`, `Graph.search`/`.node`), `visual/dashboard.py`
(`Graph`, `register`), `visual/collectors/department_details/documents.py` (imports, `Graph.read()`, index keys `nodes`/`outgoing`),
`tools/visual/check_contract_keys.py` (`events.HEARTBEAT_S`).

| `visual/collectors/ascolto_review.py` | `visual/collectors/review_listening.py` |
| `visual/collectors/attribuzione_costi.py` | `visual/collectors/cost_attribution.py` |
| `visual/collectors/coordinamento.py` | `visual/collectors/coordination.py` |
| `visual/collectors/flussi_sessioni.py` | `visual/collectors/session_flows.py` |
| `visual/collectors/flusso.py` | `visual/collectors/flow.py` |
| `visual/collectors/parole_costi.py` | `visual/collectors/cost_words.py` |
| `visual/collectors/reparti.py` | `visual/collectors/departments.py` |
| `visual/collectors/reparti_letture.py` | `visual/collectors/department_readings.py` |
| `visual/collectors/rilievi.py` | `visual/collectors/findings.py` |
| `visual/collectors/sessione.py` | `visual/collectors/current_session.py` (not `session.py`: `sessions.py` is the claims collector) |
| `visual/collectors/subagenti_in_corso.py` | `visual/collectors/running_subagents.py` |
| `visual/collectors/letture_reparti/` | `visual/collectors/department_details/` |
| `.../letture_reparti/documenti.py`, `esiti.py`, `soglia.py` | `.../department_details/documents.py`, `outcomes.py`, `threshold.py` (`gate.py` unchanged) |

Unchanged module names: `base.py`, `events.py`, `kanban.py`, `sessions.py`, `tokens.py`, `cost_alert.py`.

Tests renamed with their subject: `test_collector_ascolto_review` -> `test_collector_review_listening`,
`test_coordinamento` -> `test_coordination`, `test_coordinamento_processi` -> `test_coordination_processes`,
`test_flussi_sessioni` -> `test_session_flows`, `test_flusso` -> `test_flow`, `test_letture_documenti` ->
`test_department_documents`, `test_letture_esiti` -> `test_department_outcomes`, `test_letture_gate` ->
`test_department_gate`, `test_reparti` -> `test_departments`, `test_reparti_letture` -> `test_department_readings`,
`test_sessione_scelta` -> `test_current_session_choice`.

### Classes

| Old | New |
|---|---|
| `AscoltoReviewCollector` | `ReviewListeningCollector` |
| `CoordinamentoCollector` | `CoordinationCollector` |
| `FlussiSessioniCollector` | `SessionFlowsCollector` |
| `FlussoCollector` | `FlowCollector` |
| `RepartiCollector` | `DepartmentsCollector` |
| `RepartiLettureCollector` | `DepartmentReadingsCollector` |
| `RilieviCollector` | `FindingsCollector` |
| `SessioneCollector` | `CurrentSessionCollector` |
| `SubagentiInCorsoCollector` | `RunningSubagentsCollector` |
| `GuastoDiLettura`, `FonteAssente` | `ReadFailure`, `MissingSource` |

### `base.py`

| Old | New |
|---|---|
| `ragione_del_guasto()` | `failure_reason()` |
| `spenta_in_config()` | `disabled_in_config()` |
| `Reading.vuoto` / `Reading.ok(vuoto=...)` (served as `empty_label`) | `Reading.empty` / `Reading.ok(empty=...)` |
| `Collector.titolo`, `Collector.descrizione` (served as `title`, `description`) | `Collector.title`, `Collector.description` |

### Public functions and constants

| Old | New |
|---|---|
| `review_listening`: `STANTIO_S`, `STATI`, `SUFFISSO`, `cartella_review()`, `ultimo_stato()` | `STALE_S`, `STATES`, `SUFFIX`, `review_directory()`, `latest_state()` |
| `findings`: `candidati_osservabili()`, `CAMPI`, `SUFFISSO_ESTRATTORE` | `observable_candidates()`, `FIELDS`, `EXTRACTOR_SUFFIX` |
| `cost_attribution`: `leggi()`, `ordina()`, `CHIAVE`, `ETICHETTA`, `MAX_RIGHE`, `MAX_CHIAMATE`, `_epiche`, `_agenti_e_reparti`; `{mese}` in `source_file` | `read()`, `sort_rows()`, `KEY`, `LABEL`, `MAX_ROWS`, `MAX_CALLS`, `_epics`, `_agents_and_departments`; `{month}` |
| `cost_words`: `SOSTITUZIONI`, `in_parole()`, `riscrivi_ragioni()` | `SUBSTITUTIONS`, `to_words()`, `rewrite_reasons()` |
| `cost_alert`: `PERIODO`, `DETTAGLIO_TIMEOUT`, `CODA_REGISTRAZIONE`, `titolo_della_sessione()`, `_dettaglio()` | `PERIOD`, `BREAKDOWN_TIMEOUT`, `RECORDING_TAIL`, `session_title()`, `_breakdown()` |
| `coordination`: `cartella_uscite()`, `cartella_esecuzione()`, `vista_corrente()`, `FONTI`, `_ESECUZIONE`, `_ULTIMO` (`esito`, `impronta`, `riepilogo`, `ragione`, `misurato_at`) | `outputs_directory()`, `run_directory()`, `current_view()`, `SOURCES`, `_RUN_LOCK`, `_LATEST` (`outcome`, `fingerprint`, `summary`, `reason`, `measured_at`) |
| `CoordinationCollector`: `_impostazioni`, `_impronta`, `_esegui`, `_letture` | `_settings`, `_fingerprint`, `_run`, `_readings` |
| `current_session`: `azioni_da()`, `prima_riga_a()`, `transcript_del_turno()`, `accorcia()`, `_cartella_progetto()`, `FINESTRA_S`, `CODA_BYTE` | `actions_since()`, `first_line_at()`, `turn_transcripts()`, `shorten()`, `_project_directory()`, `WINDOW_S`, `TAIL_BYTES` |
| `running_subagents`: `RECENTI_S`, `SILENZIO_S`, `VARIABILE_CARTELLA`, `_lettore()`, `_secondi()`, `_modulo` | `RECENT_S`, `SILENCE_S`, `DIRECTORY_VARIABLE`, `_reader()`, `_seconds()`, `_module` |
| `flow`: `LANCI`, `TERMINAZIONI`, `FlowCollector._leggi` | `LAUNCHES`, `TERMINATIONS`, `FlowCollector._read_file` |
| `session_flows`: `LANCI`, `FINALI`, `DATO_STANTIO_DOPO`, `LIMITE`, `NOTA_WIKI`, `_hook_spento`, `_di_subagente`, `_letture`, `_pagine`, `_nonoss` | `LAUNCHES`, `FINALS`, `STALE_AFTER`, `LIMIT`, `WIKI_NOTE`, `_hook_disabled`, `_is_subagent`, `_readings`, `_pages`, `_unobservable` |
| `departments`: `GRAVITA`, `SENZA_REPARTO`, `NESSUNA_LETTURA`, `DATO_STANTIO_DOPO`, `REGOLA_DOMINANTE`, `REGOLA_GRAVITA`, `_carica_reparti()`, `_dominante()`, `_mappa`, `_in_corso`, `_frase` | `SEVERITIES`, `NO_DEPARTMENT`, `NO_READING`, `STALE_AFTER`, `DOMINANT_RULE`, `SEVERITY_RULE`, `_load_departments()`, `_dominant()`, `_map`, `_in_progress`, `_sentence` |
| `department_readings`: `FORME`, `RepartiLettureCollector` | `SHAPES`, `DepartmentReadingsCollector` |
| `department_details/*`: `REPARTO`, `FORMA`, `FONTE`, `leggi()`, `REGOLA_GRAVITA`, `STANTIO_DOPO`/`STANTIA_DOPO`/`STANTIO_DOPO_S`/`DATO_STANTIO_DOPO`, `TIMEOUT_GIT`, `TAG_DI_RELEASE`, `GRAVITA*`, `UNITA`, `PERIODO` | `DEPARTMENT`, `SHAPE`, `SOURCE`, `read()`, `SEVERITY_RULE`, `STALE_AFTER` (`STALE_AFTER_S` in `documents`), `GIT_TIMEOUT`, `RELEASE_TAG`, `SEVERITIES`/`*_SEVERITY`, `UNIT`, `PERIOD` |
| `events`: `STATI_IT`, `STATI_IT_PLURALE`, `_breve` | `STATE_LABELS`, `STATE_LABELS_PLURAL`, `_short` |
| `kanban`: `STATI_IT`, `fonte_task`, `_campi`, `_CHIUSURA` | `STATE_LABELS`, `task_source`, `_fields`, `_CLOSING` |
| `sessions`: `_registro`, `_nota` | `_registry`, `_note` |
| `tokens`: `_ragione_leggibile` | `_readable_reason` |

### Edits outside `visual/collectors/` (imports and renamed identifiers only)

`visual/dashboard.py` (`failure_reason`, `c.title`, `c.description`), `visual/composition.py`, `visual/invalidation.py`,
`visual/submit.py`, `visual/findings_actions.py`, `visual/writer.py` and `visual/api/{findings,state}.py` (import lines
and the calls to the renamed functions), `tools/visual/check_contract_keys.py` (`empty` instead of `vuoto` among the
keywords that are not detail keys), the documents `visual/README.md` and `visual/contract-keys.md` (module names in
prose), and the tests listed above.

