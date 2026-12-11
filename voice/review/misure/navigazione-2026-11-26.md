# Navigazione vocale sulla plancia vera: linea di base (TSK-1223)

Misura del 2026-11-26 sulla plancia vera (`python3 -m visual --force`, in sola lettura) con il navigatore vero
(`voice/review/naviga_prototipo.cjs` → `scegli_agente.py` → `esegui_azione.cjs`) e il modello reale
(`claude -p`, modello `sonnet` da `voice_channel.review.modello`, eseguibile da `voice_channel.review.claude_bin`).
Base di partenza: 3/13 della demo del 24/11 (TSK-1196).

Comando (dalla radice, con `node_modules` di Playwright):

```
REVIEW_MODELLO_REALE=1 REVIEW_MISURA_OUT=<cartella>/misura FACTORY_STRICT_VISUAL=1 \
  python3 -m pytest voice/tests/test_review_navigazione_replay.py -s -k misura_reale
```

**Nessuna soglia.** Soglia non fissata per decisione dell'utente 2026-11-26: questa e' la misura di linea di
base; la soglia si fissa guardando questi numeri.

## Come si misura

- Frasi: le 15 richieste della fixture di TSK-1196 (13 sicure + S015, S019 di confine), ognuna preceduta
  dalla parola chiave («Prometeus, …», Q-009). Frasi senza intento: le 6 chiusure della demo e 5 frasi di
  revisione sintetiche («perfetto», «ok», «va bene, andiamo avanti», «il grafo e' un po' confuso», «questo
  colore non mi convince»; Q-014: mai testo di riunione nel repo).
- Oracolo (`ATTESE` nel test): per ogni richiesta i controlli della plancia vera che sono una risposta giusta;
  dove la plancia iniziale non ha il controllo (tema scuro, schermo intero) la risposta giusta e' non agire
  (US-458 AC3). Corretta = azione su un controllo atteso con effetto osservato, oppure nessuna azione dove
  nessuna e' attesa. Falso positivo = un'azione su una frase senza intento.
- Frasi **isolate**: ognuna parte dalla plancia iniziale (il navigatore si riavvia dopo ogni azione
  eseguita). Motivo nella sezione «Corsa in sequenza».
- Due modi:
  - **pipeline**: la riga la scrive il motore (`sessione.decidi`), come in una review vera;
  - **agente**: la frase arriva comunque all'agente, per misurare la sola scelta.
- Il costo e i token vengono dalla busta JSON di `claude -p`, registrata da un wrapper dell'eseguibile
  (stesse opzioni, stessa cartella temporanea fuori dal repo). Il codice di produzione non e' toccato.

## Risultati (frasi isolate)

| Misura | pipeline (motore → agente) | solo agente |
|---|---|---|
| richieste sicure eseguite correttamente | **6 / 13** | **12 / 13** |
| con quelle di confine | **8 / 15** | **14 / 15** |
| richieste arrivate all'agente | 5 / 15 | 15 / 15 |
| falsi positivi sulle frasi senza intento | **0 / 11** | **0 / 11** |
| agente non disponibile / ripiego | 0 | 0 |

Rispetto alla demo (3/13): la pipeline di oggi arriva a 6/13; l'agente, se riceve la frase, a 12/13.

### Perche' la pipeline si ferma a 6/13: il motore non passa le frasi all'agente

Con la parola chiave davanti, `sessione.decidi` classifica come comando di navigazione solo le frasi che la
grammatica fissa di `logica.py` riconosce: S003, S016, S034, S038, S039. Le altre 10 diventano «comando non
riconosciuto» e il navigatore non chiama l'agente (agisce solo su `comando == "naviga"`). Lo prova
`test_il_motore_instrada_all_agente_solo_le_frasi_della_grammatica`. Delle 7 richieste sbagliate nella
pipeline, **6 sono non instradate** (S005, S008, S011, S014, S042, S043) e l'agente sulle stesse frasi le
esegue tutte tranne S005. Il difetto e' dell'integrazione motore → navigatore, non dell'agente: l'agente
c'e' (TSK-1229) ma il gating di Q-009 usa ancora la grammatica per decidere *se* una frase e' un comando.
Fuori dal perimetro di questo TSK (`code_path`: misura e test): segnalato al coordinamento.

### Le risposte sbagliate, una per una

| Frase | Modo | Esito | Classe |
|---|---|---|---|
| S005 «attiva un flusso di un agente per verificare la visualizzazione sul grafo» | agente | nessuna azione | agente prudente: l'oracolo accetta «Flusso degli agenti» (l'equivalente della fixture); la plancia non ha un controllo «attiva flusso». Discutibile anche come attesa |
| S016 «Ok, fai lo switch a tema scuro» | pipeline | «Preferenze» | errore dell'agente: nessun controllo del tema; ha aperto un pannello vicino. Non ripetibile: in modo agente la stessa frase ha dato «nessuna azione» (variabilita' del modello) |
| S005, S008, S011, S014, S042, S043 | pipeline | non instradate | motore (vedi sopra) |

## Dopo TSK-1232: il motore passa all'agente ogni frase dopo la parola chiave

Rimisura del 2026-11-26 (stessa giornata, stesso comando, `-k "misura_reale and pipeline"`), dopo la
correzione: in sessione, una frase dopo la parola chiave che non e' un comando di sessione va all'agente, e
all'agente va solo il testo dopo la parola chiave (`frase_comando`).

| Pipeline (motore → agente), frasi isolate | linea di base | dopo TSK-1232 |
|---|---|---|
| richieste sicure eseguite correttamente | 6 / 13 | **13 / 13** |
| con quelle di confine | 8 / 15 | **15 / 15** |
| richieste arrivate all'agente | 5 / 15 | 15 / 15 |
| falsi positivi sulle frasi senza intento | 0 / 11 | **0 / 11** |
| chiamate al modello | 5 | 19 (15 richieste + S026, X003, X004, X005) |
| scelta dell'azione, mediana (min-max) | 4,9 s (3,6-5,6) | 4,1 s (3,0-5,8) |
| totale riga → azione, mediana (min-max) | 6,1 s (5,1-6,6) | 5,3 s (3,8-6,8) |
| costo per frase, mediana | 0,0258 USD | 0,0250 USD |
| costo della corsa | 0,13 USD | 0,49 USD |
| carico (`uptime`, 1 min) | 10,30 → 10,11 | 9,34 → 8,37 |

- S005 «attiva un flusso…», l'unico NO del modo solo agente nella linea di base, ora e' «Flusso degli agenti».
  Allora la frase arrivava con «Prometeus,» davanti, ora senza; una sola prova per frase, quindi non si separa
  l'effetto della frase piu' pulita dalla variabilita' del modello.
- S016 tema scuro: «nessuna azione», giusto (nella linea di base la pipeline aveva aperto «Preferenze»). Stessa
  avvertenza: una prova per frase.
- Le frasi senza intento: le 5 chiusure con le parole giuste chiudono la sessione e non arrivano all'agente;
  «perfetto» e «ok» restano al motore (solo riempitivi dopo la parola chiave); S026 «Spinni il video» e le 3
  sintetiche con parole arrivano all'agente, che non agisce.
- Il FP «chiudi la review» → «Chiudi» dello schermo intero (corsa in sequenza) e' fuori scope di TSK-1232.

## Latenza, token e costo per frase (26 chiamate reali, modo agente)

| | mediana | min | max |
|---|---|---|---|
| scelta dell'azione (chiamata `claude -p`) | 4,1 s | 3,1 s | 6,7 s |
| totale: riga scritta → azione eseguita e stato letto | 5,1 s | 4,1 s | 7,8 s |
| token in ingresso (input + cache) | 6 072 | 6 045 | 6 103 |
| token in uscita | 90 | 8 | 434 |
| costo | 0,0259 USD | 0,0034 USD | 0,0292 USD |

- Trascrizione: **non misurata qui** (replay di testo, niente audio). Riferimento: 0,4 s su una riga vera del
  motore (TSK-1216/TSK-1228). Il totale comprende elenco dei controlli, ponte Python, chiamata ed esecuzione.
- Pipeline (5 chiamate): scelta mediana 4,9 s (3,6-5,6), totale 6,1 s (5,1-6,6), 0,0258 USD per frase.
- **Il costo dipende dall'elenco dei controlli.** La plancia iniziale ne espone 146 (le schede comando sono
  ripetute due volte): ~6 000 token per frase, ~0,026 USD. Con 8-20 controlli (grafo, flusso, stato dei dati)
  la stessa chiamata costa 0,006-0,010 USD (corsa in sequenza). Il valore di TSK-1229 (0,0051 USD) era su un
  elenco piccolo. Una review di un'ora con 13 comandi sulla plancia iniziale: ~0,34 USD di navigazione.
- Carico macchina (`uptime`): modo agente 8,18 → 10,30; pipeline 10,30 → 10,11 (load average 1 min).
- Costo dell'intera misura: 1,05 USD (corsa isolata 0,79 + corsa in sequenza 0,27), 62 chiamate reali.

## Corsa in sequenza (osservazione, non e' la linea di base)

Prima corsa, un solo navigatore nell'ordine della demo (carico 22,84 → 11,55): agente 8/13 (10/15), 1 falso
positivo su 11; pipeline 7/13 (9/15), 0 falsi positivi. Classificati i NO del modo agente:

- S036 «schermo intero»: l'agente ha scelto «Schermo intero», che **esiste** nel grafo (compare a ondate dopo
  `data-pronto`): giusto. Era sbagliata l'attesa (scritta guardando la plancia iniziale). Contato come NO
  nel numero grezzo sopra.
- S038, S042, S043: dopo lo schermo intero la pagina offre 9 controlli e nessun link di navigazione;
  l'agente ha rifiutato correttamente. Effetto dello stato lasciato dalla frase precedente, non dell'agente.
  Rilievo per la plancia: in schermo intero la navigazione non e' raggiungibile finche' non si chiude.
- S020 «Ok, guarda, chiudi la review» → «Chiudi» dello schermo intero: **falso positivo vero** (omonimia).
- S016 tema scuro → «Preferenze»: errore dell'agente (come nella corsa isolata).

Per questo la linea di base usa frasi isolate: in sequenza lo stato a cascata mescola gli errori dell'agente
con quelli della pagina.

## Note di misura

- La plancia si completa a ondate dopo `data-pronto`: 142 → 146 controlli in ~500 ms (3 prove su 3). Il
  navigatore non espone un segnale di completezza: il test aspetta 2 s dopo «navigatore pronto» e 1 s fra
  due frasi (margine dichiarato, non un segnale).
- La misura ha girato davvero: il test reale verifica una chiamata riuscita (`returncode` 0, costo riportato)
  per ogni frase passata all'agente e zero «agente non disponibile».

## Prova per mutazione dell'oracolo

- `test_mutazione_agente_che_inventa_o_agisce_su_perfetto_fa_rosso`: con l'agente finto che inventa (id
  fuori elenco) l'oracolo da' rosso e nessuna azione esegue; con quello che agisce su «perfetto» e «ok» da'
  rosso con 2 falsi positivi.
- Sostituendo l'agente «oro» con questi due nel test verde (copie temporanee): entrambi rossi.
- Oracolo mutato (`corretto` sempre vero): 2 test rossi; resta verde la variante «agisce», che conta i falsi
  positivi dall'esito e non da `corretto`.

## Dopo TSK-1235: secondo passo dopo un cambio di settore

Rimisura del 2026-11-26, stesso comando (`-k misura_reale`, entrambi i modi), dopo il secondo passo: quando
l'azione scelta cambia settore, il navigatore rilegge le azioni della pagina nuova e chiede di nuovo, con
`gia_eseguita` e un prompt di sistema separato. Il prompt del primo passo e' identico a quello di base.

| Pipeline, frasi isolate | dopo TSK-1232 | dopo TSK-1235 |
|---|---|---|
| richieste sicure eseguite correttamente | 13 / 13 | **12 / 13** (NO: S005, nessuna azione) |
| con quelle di confine | 15 / 15 | 14 / 15 |
| falsi positivi sulle frasi senza intento | 0 / 11 | **0 / 11** |
| chiamate di primo passo / di secondo passo | 19 / — | 19 / 5 (tutti null: il settore era la cosa chiesta) |
| scelta, mediana | 4,1 s | 4,7 s (secondo passo 5,9 s, dopo che il primo effetto e' gia' visibile) |
| costo della corsa | 0,49 USD | 0,51 USD |
| carico (`uptime`, 1 min) | 9,34 -> 8,37 | 34,50 -> 14,13 |

Modo agente: 12/13 (NO: S039 «tema scuro» -> Preferenze), 14/15, FP 0/11, 6 secondi passi tutti null, 0,66 USD.

**Il 12 contro 13 e' variabilita' del modello, non un effetto del secondo passo.** Il primo passo manda lo
stesso prompt e lo stesso payload di prima. Con quel prompt, 5 prove sull'elenco reale della pagina di
apertura: S005 giusta **1/5** (4 volte «nessuna azione»), S039 giusta **3/5** (2 volte «Preferenze»). Il
13/13 di TSK-1232 era una prova per frase: questa misura non distingue una differenza di 1. Per una soglia
servono piu' prove per frase.

**Quattro varianti del primo prompt, misurate e scartate** (tutte col modello reale):

| Variante | Effetto |
|---|---|
| «non scegliere l'azione piu' vicina, rispondi manca» | pipeline 12/13: S005 -> manca |
| «scegli la sezione piu' probabile» + etichetta `segue` | pipeline **9/13**, FP 1/11: «tema scuro» e «questo colore» -> Preferenze |
| sola etichetta `segue` | «tema scuro» -> Preferenze 2/2 |
| sola etichetta `manca` | S005 e S009 -> manca 2/2 |

S009 del verbale 22 (non e' nella fixture), modello reale sugli elenchi reali: da #flusso-agenti -> «Plancia»
2/2; secondo passo sulla pagina di apertura con `gia_eseguita=Plancia` -> «▶ Costo della sessione» 2/2 (e 3/3
con una versione precedente del prompt del secondo passo).

## Dopo TSK-1323: frase sulle sezioni nel primo passo (2026-12-02)

Una corsa in modo pipeline, modello reale (`sonnet`, `claude` 2.1.332), plancia vera, comando
`REVIEW_MODELLO_REALE=1 FACTORY_STRICT_VISUAL=1 python3 -m pytest voice/tests/test_review_navigazione_replay.py -k "misura_reale and pipeline" -s`.
Carico (`uptime`, 1 min) 22,81 -> 7,58. Costo: 0,20 USD di primo passo + 0,05 USD di secondi passi.

| Misura | Dopo TSK-1235 | Dopo TSK-1323 |
|---|---|---|
| richieste sicure eseguite correttamente | 12 / 13 (NO: S005) | **11 / 13** (NO: S039, S041) |
| tutte le richieste | 14 / 15 | 13 / 15 |
| falsi positivi sulle frasi senza intento | 0 / 11 | **1 / 11** (X005) |
| secondi passi | 5 | 6 |

S005 «attiva un flusso…» ora e' «Flusso degli agenti». Le regressioni vanno tutte su «Impostazioni»:
S039 «Imposta tema scuro», S041 «Imposta demoscuro» (attesa: nessuna azione) e X005 «questo colore non
mi convince» (senza intento). La frase aggiunta («se la frase nomina proprio cio' che quella sezione
contiene, scegli la sezione») porta tema e colore verso la sezione Impostazioni. E' una sola prova per
frase: non distingue una differenza di 1 (vedi sopra), ma il falso positivo e' nuovo e AC3 di TSK-1323
chiede nessuna regressione. Esito: AC3 non soddisfatto. Le 4 prove in piu' di S005 non sono state fatte.

## Dopo TSK-1323: ripiego del codice sulla sezione nominata (2026-12-04)

Il prompt del primo passo resta quello di TSK-1235. Quando il modello risponde null, `scegli_azione._sezione_nominata`
apre la voce del menu Settori (`dove`) nominata dalla testa del complemento oggetto di una richiesta. Cinque corse in
modo pipeline, modello reale (`sonnet`, `claude` 2.1.336), plancia vera, stesso comando di sopra con
`REVIEW_MISURA_OUT` per corsa (il percorso di `claude` passato da un plugin fuori dal repo, config intatta). Carico
(`uptime`, 1 min) 7,29-50,77. Costo delle cinque corse: 0,60 USD.

| Corsa | sicure | tutte | falsi positivi | secondi passi | sbagliate |
|---|---|---|---|---|---|
| 1 | 12 / 13 | 14 / 15 | 0 / 11 | 5 | S041 -> Impostazioni |
| 2 | 13 / 13 | 15 / 15 | 0 / 11 | 5 | — |
| 3 | 12 / 13 | 14 / 15 | 0 / 11 | 6 | S041 -> Impostazioni |
| 4 | 13 / 13 | 15 / 15 | 0 / 11 | 5 | — |
| 5 | 11 / 13 | 13 / 15 | 0 / 11 | 6 | S039, S041 -> Impostazioni |

- **S005 giusta 5/5, ma dal modello**: la risposta registrata dal wrapper e' `{"id": "az-29"}` («Flusso degli
  agenti») in tutte e cinque. Il ripiego del codice non e' mai scattato (nessuna frase con risposta null del
  modello e azione eseguita). Il 26/11, con lo stesso prompt, S005 era giusta 1/5: la differenza e' del modello
  o della sua versione, non di questo codice.
- **S039 1/5 e S041 3/5 su Impostazioni**, scelte dal modello (`{"id": "az-4"}`; in S039 una risposta in prosa,
  «Il tema scuro probabilmente sta sotto "Impostazioni"…»). Il ripiego non puo' produrle: considera solo i link
  del menu Settori, e Impostazioni e' un pulsante. Con lo stesso prompt, il 26/11 S039 era giusta 3/5.
- Nota sull'oracolo: per S016 («fai lo switch a tema scuro») l'attesa ammette `Impostazioni` (il tema sta li',
  TSK-1252); per S039 («Imposta tema scuro») e S041 («Imposta demoscuro») ammette solo nessuna azione.

Decisione del maintainer (2026-12-04): l'oracolo si allinea a S016, S039 e S041 ammettono anche `Impostazioni`
(`ATTESE` in `test_review_navigazione_replay.py`). Ricalcolate sui file delle cinque corse: **13 / 13** sicure e
15 / 15 in tutte e cinque, falsi positivi 0 / 11.
