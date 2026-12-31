---
name: review-vocale-verbale
description: Come la sessione esegue le direttive conferma, riclassifica e scarta ricevute dalla plancia durante la review vocale, e scrive nel verbale solo i rilievi confermati, in parafrasi con id del segmento e ora. Si carica con /review-vocale quando arriva una direttiva «/review-vocale» con azione conferma, riclassifica o scarta e id del rilievo.
---
# Procedura — la sessione scrive nel verbale solo i confermati

Fonti: ADR-EP117-001 (riservatezza), invarianti 1 e 7 di EP-117, `visual/catalog.py`
(`direttiva_rilievo`), `voice/review/estrattore.py` (stato dei candidati), modello del verbale
`deliverables/_template-smaf/modello-verbale-revisione.md` (sezione R2).

## Principio

Le direttive dei Rilievi (conferma, riclassifica, scarta) le esegue **la plancia**, nel proprio
processo, da un solo punto di scrittura che rifiuta un file cambiato dopo la lettura
(`voice.review.direttive.esegui`, `visual/findings_actions.py`): e' il perimetro di
ADR-EP121-001 (`wiki/decisions/` del master), che ha revocato l'invariante
«la plancia non scrive» di US-288. Questa procedura vale quando la direttiva arriva in chat, cioe'
dalla sessione: stesso comando, stesse regole. In tutti e due i casi si scrive solo dopo un gesto
umano (invarianti 1 e 7), e un candidato `proposto` non entra mai nel verbale.

## Direttive

Forma: `/review-vocale <azione> <id> [classe=<A-D>] [motivo: <testo>]`. L'id e' quello del candidato
(es. `K3`). **Non modificare a mano il file di stato ne' il verbale**: esegui la direttiva con

```bash
python3 -m voice.review.direttive "<direttiva intera>" --sessione <nome> --verbale <file del verbale>
```

(stessa logica di `voice.review.direttive.esegui`; stampa un JSON con Cn, classe, segmento, ora e
`cancellata`, oppure `rifiutato: <ragione>` con codice 2 e nulla modificato). La funzione:

| Azione | Che cosa fa |
|---|---|
| `conferma` | assegna il **Cn nuovo** (primo numero libero in R2), segna `stato: confermato` e `cn` (`estrattore.conferma`) e scrive la riga in R2 |
| `riclassifica` | come `conferma`, con la classe indicata al posto di quella proposta (la classe A-D e' una proposta, invariante 3); senza classe A-D rifiuta |
| `scarta` | segna `stato: scartato` con il `motivo` (`estrattore.scarta`); **non scrive nulla nel verbale**. Senza motivo rifiuta: chiedilo alla persona e riesegui |

Rifiuta e dillo se: l'id non e' nello stato (non inventare un candidato), il candidato e' gia' `confermato`
o `scartato`, manca la classe (candidato senza classe proposta: serve `riclassifica`), la parafrasi
manca o ripete la citazione.

Il file di stato e' `<sessione>.jsonl.estrattore.json` in `~/.local/share/soli-voice/review/`
(mai nel repo).

## La riga scritta in R2 (solo per i confermati)

Colonne del modello: `Id | Citazione | Origine (segmenti · ora) | Classe | Stato`.

- **Id**: il Cn nuovo.
- **Rilievo**: la **parafrasi** scritta dalla sessione. La frase verbatim **non** va nel verbale:
  per l'ADR (Q-012) resta solo nella trascrizione locale e nel file di stato, e sparisce con loro.
  Nella colonna della citazione si scrive la parafrasi, non il verbatim; il modello, che parla di
  citazione verbatim, qui e' superato dall'ADR.
- **Origine**: l'**id del segmento** (S0xx) e l'**ora** del segmento. Dopo la cancellazione della
  trascrizione sono l'unica traccia: non ometterli.
- **Classe**: quella confermata o riclassificata. **Stato**: `accolto` o `da precisare`.
- Prima di scrivere una classe A osservata via strumento (navigatore, canale vocale), vale
  l'invariante 20 del modello: riprodurla senza lo strumento, altrimenti la classe e' «strumento».

La parafrasi non contiene nomi di persone ne' turpiloquio riportati dal parlato.

## Gli scartati

Restano **nel file di stato locale**, con il motivo, e non vanno nel verbale ne' nel repo. Sono quelli
che la persona scarta e quelli che non passano la verifica della citazione (`scartati` dello stato,
dichiarati, non corretti: invariante 2). Un segmento incomprensibile si dichiara, non si scarta in
silenzio (invariante 6).

## Dopo

Riporta in chat: Cn assegnato, classe, segmento e ora, o il rifiuto con la ragione. Se l'esito dice
`cancellata: true` la trascrizione locale e' stata cancellata dalla funzione (nessun candidato resta
da decidere e almeno uno e' confermato; uno scartato non la trattiene): dillo. Se tutti i candidati
sono scartati la sessione resta e `/review-vocale stato` la segnala.
