---
name: review-vocale
description: >-
  Avvia, ferma o mostra lo stato della review vocale della plancia (spike EP-117): plancia locale,
  ascolto continuo con la parola chiave «prometeus» e navigatore vocale in un Chromium visibile.
  Sottocomandi avvia | stop | stato. Lancia i tre processi in background al posto dell'utente,
  che non deve aprire un terminale. Spike, non prodotto.
argument-hint: "[avvia|stop|stato|cancella|conferma|riclassifica|scarta] [--porta 8756] [--nome demo]"
---
# /review-vocale

Lancia per l'utente i tre processi della review vocale descritti in
[`voice/review/README.md`](../../voice/review/README.md), dalla radice della factory, **in background**
(nohup), con i log in `~/.local/share/soli-voice/review/`. Default: `--porta 8756`, `--nome demo`.
Sia `L=~/.local/share/soli-voice/review` e `F=$L/<nome>.jsonl`.

Quando usarla e quando no, consenso, conservazione e che cosa esce dalla macchina: §8.8 di
[`wiki/guides/protocollo-analisi-funzionale.md`](../../wiki/guides/protocollo-analisi-funzionale.md)
e ADR-EP117-001. Spike, non prodotto: non dichiarare qualita' oltre le misure della §8.8.

## avvia (default)

1. **Precondizioni**, ciascuna verificata con un comando; se una manca, fermati e dillo:
   - opt-in: `python3 -m voice.review.avvio` esce 0; se esce 2 la review e' spenta: riporta il messaggio
     (dice di portare `voice_channel.review.enabled` a true in `factory.config.yaml`) e non avviare nulla;
   - ambiente vocale: `~/.local/share/soli-voice/venv/bin/python` esiste (altrimenti rimanda a `/voice-install`);
   - Playwright: `node_modules/playwright` esiste nella radice;
   - porta libera: `lsof -iTCP:<porta> -sTCP:LISTEN` vuoto;
   - carico: riporta `uptime`; oltre 20 avvisa che la trascrizione restera' indietro.
2. Se `$F` esiste, **chiedi** se archiviarlo (rinominalo con l'ora, senza `:`) prima di ripartire: il
   navigatore salta i segmenti gia' presenti.
2b. **Verbale della sessione** (ADR-EP121-001, TSK-1239): chiedi in chat il percorso del verbale; se non
   c'e', copialo da `deliverables/_template-smaf/modello-verbale-revisione.md` nel pacchetto indicato. Poi
   scrivi `$L/<nome>.verbale.json` = `{"verbale": "<percorso assoluto del .md>"}`. Lo scrive la sessione,
   la plancia lo legge soltanto: senza questo file i pulsanti di conferma, riclassifica e scarta del
   pannello Rilievi restano disattivati, con la ragione.
3. Avvia in quest'ordine, ognuno con `nohup ... > $L/<processo>.log 2>&1 &`:
   - plancia: `python3 -m visual --force --port <porta>`; attendi «in ascolto» nel log;
   - ascolto: `REVIEW_MODELLO_REALE=1 ~/.local/share/soli-voice/venv/bin/python -m voice.review.ascolto_spike --sessione <nome> --consenso`
     (con persone esterne anche `--esterni --informativa <riferimento>`). **Prima chiedi in chat** se i presenti
     hanno confermato di essere ascoltati e trascritti e che i testi vanno a un servizio esterno: senza
     conferma NON passare `--consenso` (la sessione non parte e non si dice nulla). La trascrizione e'
     `$F` (cartella di `voice_channel.review.transcript_dir`). L'estrazione dei rilievi parte solo con
     `REVIEW_MODELLO_REALE=1`; l'eseguibile `claude` e' `voice_channel.review.claude_bin`.
     Attendi che `$F.stato.json` esista;
   - navigatore: `REVIEW_MODELLO_REALE=1 node voice/review/naviga_prototipo.cjs --trascrizione $F --base http://127.0.0.1:<porta>/`
     (la variabile serve anche qui, come all'ascolto: senza, l'agente non parte e ogni comando passa dalla
     grammatica fissa); attendi «navigatore pronto» nel log. La riga dice se l'agente c'e':
     `· agente: sì (<modello>)`; con `agente: NON DISPONIBILE (<motivo>)` fermati e dillo, non avviare
     la review cosi'.
4. Riporta: URL, PID dei tre processi, la parte `agente:` della riga «navigatore pronto», `stato` e `livello_rms_max_dall_ultimo_segmento` da `$F.stato.json`
   (0,0 col qualcuno che parla = microfono muto), e il promemoria qui sotto.

## stop

`touch $F.stop` (l'ascolto chiude da se'), poi termina navigatore e plancia avviati da qui
(`pkill -f naviga_prototipo.cjs`, `pkill -fi "visual --force --port <porta>"`); verifica con `ps` che
non restino e riporta quanti segmenti e rilievi ha `$F` (`grep -c '"comando": "rilievo"'`).

## stato

PID vivi dei tre processi, ultime righe dei log, `$F.stato.json`, e le sessioni con rilievi non
confermati ancora sul disco: `python3 -m voice.review.direttive --stato`.

## cancella <nome>

Cancella la trascrizione di una sessione e i file che la accompagnano, solo dentro
`transcript_dir`: `python3 -m voice.review.cancella <nome>`. Prima riporta se la sessione ha
rilievi non confermati (`python3 -m voice.review.direttive --stato`) e **chiedi conferma**: dopo la
cancellazione il verbale e' l'unica traccia. Le sessioni confermate si cancellano gia' da sole.

## conferma | riclassifica | scarta

Direttive `/review-vocale <azione> <id> ...` dalla plancia: procedura `review-vocale-verbale`
(`python3 -m voice.review.direttive`).

## Promemoria per chi parla (prova sulla plancia vera, 2026-11-24)

- «prometeus, inizia la review» · «prometeus, rilievo: …» · «prometeus, fine review».
- Funzionano: «vai al flusso degli agenti», «mostrami il grafo della wiki», «apri lo stato dei dati»,
  «andiamo ai reparti», **«vai alla plancia»**, «scorri giù/su» (sulla Plancia), «mostrami come
  telefono», «apri il menu», «portatile».
- Non usare: «torna alla plancia» (diventa «indietro»), «tema scuro», «stato peggiore», «canale
  caduto» (parametri del prototipo, la plancia vera li ignora).
- Consenso: dopo «inizia la review» si trascrive tutto, su disco. Con le cuffie, la voce dei
  colleghi in call non arriva al microfono.
