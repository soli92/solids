# voice/review — review in ascolto continuo (EP-117)

**Stato: spike, non prodotto.** Nato il 2026-11-20 per simulare una revisione funzionale col canale
vocale, è cresciuto con EP-117 (US-447..450, US-458) ma le storie non sono chiuse e la qualità è
misurata solo in parte (§«Qualità»). Si avvia con il comando `/review-vocale`
([`.claude/commands/review-vocale.md`](../../.claude/commands/review-vocale.md)); il protocollo che
dice quando usarlo è la §8.8 di `wiki/guides/protocollo-analisi-funzionale.md`; le regole di
riservatezza sono in ADR-EP117-001.

| File | Che cosa fa |
|---|---|
| `ascolto_spike.py` | processo d'ascolto: microfono, segmentazione sui silenzi, faster-whisper, JSONL append-only; rifiuta di partire senza `--consenso` |
| `avvio.py` | cartella della trascrizione (`0700`, esclusa da Time Machine), rifiuto di un percorso dentro un repo e tracciato |
| `consenso.py` | conferma esplicita all'avvio e frase di consenso pronunciata; con esterni richiede l'informativa |
| `informativa-esterni.md` | informativa per i partecipanti esterni (INF-REVIEW-VOCALE-1, bozza fino a TSK-1230) |
| `foglio-conduzione.md` | foglio da tenere aperto durante una review col committente (TSK-1225 + TSK-1226 in una sessione) |
| `gate_parola.py` | parola chiave riconosciuta dall'audio davanti al trascrittore |
| `sessione.py`, `logica.py`, `filtro.py`, `comandi.py` | motore della sessione, parola chiave e comandi, filtro delle allucinazioni per parte di segmento |
| `parlato.py` | annunciatore: al sintetizzatore arrivano solo gli eventi in allowlist |
| `blocchi.py`, `estrattore.py`, `modello_estrattore.py`, `prompt_estrattore.py` | candidati a blocchi (ogni 5 min o a una pausa di 30 s), stato dei candidati, chiamata a `claude -p` |
| `direttive.py` | conferma, riclassifica, scarta: scrive nel verbale solo i confermati, poi cancella la trascrizione |
| `cancella.py` | cancellazione della trascrizione di una sessione e sessioni non confermate |
| `agente_nav.py`, `scegli_azione.py`, `scegli_agente.py`, `*.cjs` | navigazione vocale del prototipo in un Chromium visibile |
| `sigillo.py`, `wer.py`, `replay.py`, `misure/` | strumenti di misura: sigillo dei candidati, WER, replay della demo |

## Come si lancia

Con `/review-vocale avvia` (precondizioni, consenso e i tre processi in background), `stato`, `stop`.
A mano, dalla radice della factory:

```bash
# ambiente vocale dedicato (non tocca il Python di sistema): vedi /voice-install
~/.local/share/soli-voice/venv/bin/python -m voice.review.ascolto_spike --sessione <nome> --consenso
# con persone esterne: --esterni --informativa <riferimento>
# stop: touch ~/.local/share/soli-voice/review/<nome>.jsonl.stop
```

Comandi a voce: «prometeus, inizia la review» · «prometeus, rilievo …» · «prometeus, fine review».
Fuori sessione **niente si scrive**. La navigazione vale solo dopo la parola chiave.

## Riservatezza (ADR-EP117-001)

- **Dove**: solo testo, mai audio, in `voice_channel.review.transcript_dir`
  (default `~/.local/share/soli-voice/review/`), cartella `0700`, file `0600`. Mai nel repo.
- **Quanto**: si cancella quando i rilievi della sessione sono confermati; una sessione mai
  confermata resta finché l'operatore non esegue `python3 -m voice.review.cancella <sessione>`.
  `python3 -m voice.review.direttive --stato` la segnala. Nessuna scadenza a giorni.
- **Chi**: solo l'operatore. Nel verbale va il rilievo in parafrasi con id del segmento e ora.
- **Che cosa esce dalla macchina**, verso Claude in cloud e solo con `REVIEW_MODELLO_REALE=1`:
  l'estrattore manda blocchi di trascrizione (al massimo 20 000 caratteri, compreso il testo
  scartato dal filtro) e, se ci sono rilievi gia' confermati, il loro id e la loro parafrasi (mai la
  citazione), per riconoscere chi li riprende; la navigazione manda la frase del comando e id, ruolo e nome di ogni azione
  della pagina. Niente audio, niente trascrizione intera, niente file del repo.
- **Non provato**: l'esclusione da iCloud.

## Qualità

| Misura | Esito |
|---|---|
| WER su testo letto (2026-11-20) | 3,15 %, limite superiore (§«Prima misura del WER») |
| WER sul parlato di una riunione vera | **non misurata** (TSK-1225) |
| resa dell'estrattore, prima prova con la sessione come estrattore | 3/3 rilievi, 3/5 candidati |
| resa dell'estrattore vero su una revisione reale | **non misurata** (TSK-1226) |

## Che cosa la simulazione ha mostrato

Fonte: `deliverables/plancia-redesign/08-sessione-revisione.md`, §«Simulazione della review in
ascolto continuo». In breve:

1. **Il filtro sul massimo di `no_speech_prob` ha scartato il rilievo vero** (16 s di parlato,
   0,979). Il filtro si applica **per parte**, con la regola di Whisper (`no_speech_prob` alto **e**
   `avg_logprob` basso).
2. **«Sottotitoli creati dalla comunità Amara.org»** è comparsa 2 volte su 2 in coda ai segmenti
   lunghi. La ferma solo la lista `ALLUCINAZIONI_NOTE`, che è una lista: una variante nuova passa.
3. **Senza audio un segmento scartato non si ritrascrive**: per questo le metriche si salvano per
   ogni parte, e il testo scartato resta nel JSONL (`testo_scartato`).
4. **Un ascolto muto sembra fermo**: per questo servono la conferma vocale e lo stato aggiornato
   anche nel silenzio.
5. **La parola chiave è stata riconosciuta 5 volte su 5**, in quattro grafie. Qui però è
   riconosciuta **nel testo**, quindi fuori sessione l'audio viene trascritto e poi buttato. Ora la
   riconosce prima della trascrizione `gate_parola.py` (openWakeWord, già nel canale).
6. **Un microfono con soppressione del rumore dà zeri esatti nel silenzio.** Il microfono si
   verifica mentre qualcuno parla.

## Che cosa NON fa ancora

- non distingue i parlanti;
- non ha misurato il WER su una riunione vera né la resa dell'estrattore vero (US-450 AC4, AC5);
- non ha un pilota con persone esterne (TSK-1227); la frase di consenso è approvata (TSK-1215, 2026-11-26);
- `say` esiste solo su macOS.

## Prima misura del WER (2026-11-20)

`python3 -m voice.review.wer ~/.local/share/soli-voice/review/wer-2026-11-20.jsonl`, sul testo
`testo_lettura_it.md` (127 parole) letto dal committente col microfono Jabra.

**La trascrizione non c'è più**: cancellata il 2026-11-26 con le altre del 20/11, perché nessuna era
confermata. Il comando qui sopra documenta come è stata fatta la misura, ma non si può più rieseguire.
Per rifarla serve una nuova lettura dello stesso testo.

| | |
|---|---|
| WER | **3,15 %**: 4 errori su 127, tutte sostituzioni, 0 cancellazioni, 0 inserimenti |
| di cui di forma | 2: «tre» → «3», «cinque» → «5» (significato identico) |
| errori veri | 2: «nodo» → «noto», «gerarchia» → «girarchia» → **1,6 %** |
| velocità | 60,6 s di audio trascritti in 19,6 s, RTF 0,32 (medium int8, CPU) |
| termini tecnici | «server sent events», «polling», «wiki», «compartimenti», «marcatori di provenienza»: tutti corretti |

**È un limite superiore, non la qualità di una riunione**: testo noto, letto con cura, una persona,
un microfono, una stanza tranquilla. Il parlato spontaneo con più persone (prove di navigazione
13:38-13:57) produce frasi fuse, interruzioni e parole chiave storpiate che questo numero non vede.
La misura che conta per US-450 AC5 è la resa dell'estrattore su una revisione vera.
