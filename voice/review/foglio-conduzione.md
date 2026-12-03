# Foglio di conduzione: review vocale col committente

Da tenere aperto durante la riunione. Una sessione copre **TSK-1226** (resa dell'estrattore vero) e
**TSK-1225** (WER su parlato reale). **Solo presenti interni**: con un esterno la sessione non si fa
(TSK-1230 rinviato). Protocollo: §8.8 di `wiki/guides/protocollo-analisi-funzionale.md`.

Legenda: 🧑 = lo fai tu · 🤖 = lo fa la sessione Claude Code di coordinamento.

## Prima (il giorno stesso, 15 minuti)

- [ ] 🧑 **Stanza, non call**: con le cuffie la voce dei colleghi in call non arriva al microfono.
      In call: altoparlanti, oppure il committente nella stessa stanza.
- [ ] 🧑 **Registratore audio a parte** pronto (QuickTime → Nuova registrazione audio), con il file
      **fuori dal repo**, in `~/.local/share/soli-voice/review/`. Serve solo al WER: lo strumento
      l'audio non lo salva.
- [ ] 🧑 **Carico basso**: chiudi le build e le altre chat pesanti. 🤖 riporta `uptime`: sopra 20 la
      trascrizione resta indietro.
- [ ] 🧑 **Elenco dei punti da rivedere** sul prototipo (5-10), senza mostrarlo allo strumento.

## Apertura (2 minuti)

1. 🧑 **Chiedi il consenso a voce**, prima di avviare. Dillo con parole tue, ma copri tre cose:
   - la riunione viene trascritta in testo su questo computer e parti del testo vanno a Claude in cloud;
   - **in più, per una misura, registro l'audio per qualche minuto: resta qui e lo cancello dopo la misura**
     (la frase dello strumento parla solo di testo, quindi questo va detto da te);
   - chiunque può dire no, adesso o in qualsiasi momento.
2. 🧑 In chat: `/review-vocale avvia`, poi rispondi «sì, confermato» quando ti chiede il consenso.
   🤖 verifica le precondizioni, avvia plancia, ascolto e navigatore (entrambi con `REVIEW_MODELLO_REALE=1`),
   e riporta PID, livello del microfono e la riga «navigatore pronto».
   - [ ] 🧑 **Verifica: nella riga «navigatore pronto» c'è `agente: sì`.** Con `agente: NON DISPONIBILE`
     i comandi passano dalla grammatica fissa e la misura della navigazione risulta peggiore del vero
     (prova del 2026-11-26, T1): non iniziare, fai riavviare il navigatore. A schermo lo stesso avviso
     resta nel sottotitolo fino alla prima frase.
3. 🧑 Avvia il registratore audio.
4. 🧑 «**prometeus, inizia la review**». Lo strumento pronuncia la frase di avviso: lascia due secondi
   perché qualcuno possa opporsi.

## Durante (20-40 minuti)

- Comandi, sempre con la parola chiave davanti:
  - «prometeus, **rilievo**: …» quando il committente dice qualcosa che va nel verbale;
  - «prometeus, vai al grafo della wiki», «prometeus, mostrami come telefono»… Dopo TSK-1232 vale
    qualunque frase di navigazione, non solo quelle della lista.
- **Non** dire «prometeus, chiudi …» per chiudere un pannello o lo schermo intero: «chiudi» seguito da
  niente o da review/sessione chiude la sessione.
- 🧑 **Segna a mano ogni volta che dici «prometeus»**, con una tacca: serve ad AC2 di TSK-1225 (quante
  volte la parola chiave è stata riconosciuta).
- 🧑 Per il WER bastano **3-5 minuti** di parlato normale; non serve parlare più piano. Annota l'ora di
  inizio e fine del tratto scelto.
- Se lo schermo sembra fermo: 🤖 `/review-vocale stato` (un microfono a 0,0 mentre qualcuno parla = muto).

## Chiusura (5 minuti), l'ordine conta

1. 🧑 «**prometeus, fine review**», poi ferma il registratore.
2. 🤖 **Sigillo dei candidati, PRIMA dell'elenco del committente.** Se il committente vede i candidati
   prima di scrivere il suo elenco, la misura è falsata senza che si veda.
3. 🧑 Chiedi al committente: «**Elenca i rilievi che hai fatto**», a parole o per iscritto, **senza
   guardare la plancia**. Scrivili tu così come li dice.
4. 🧑 Solo adesso conferma, riclassifica o scarta i candidati dalla plancia (pannello Rilievi). Nel
   verbale entrano in parafrasi. Quando non resta nulla da decidere, la trascrizione si cancella da sola.
5. 🧑 `/review-vocale stop`.

## Dopo (la misura la faccio io)

- 🤖 **TSK-1226**: abbino ogni rilievo del committente ai segmenti della trascrizione e lancio
  `sigillo.confronta`, che rifiuta di girare se il sigillo è posteriore all'elenco. Escono rilievi
  ritrovati/detti, candidati confermati/totale e citazioni scartate, scritti nella §8.8. L'abbinamento
  lo faccio io e lo dichiaro come tale.
- 🧑 **TSK-1225**: trascrivi a mano, parola per parola, i 3-5 minuti scelti. Salva il file in
  `~/.local/share/soli-voice/review/`, mai nel repo.
- 🤖 Lancio `python3 -m voice.review.wer <trascrizione> --riferimento <tuo file> --da Sxxx --a Syyy`.
  Esito e campione vanno nella §8.8 al posto della «prima misura», con le tacche della parola chiave
  contro i comandi riconosciuti.
- 🧑 Poi **cancelli l'audio e il riferimento**, come promesso ai presenti.

**Attenzione alla cancellazione automatica.** La trascrizione si cancella da sola appena tutti i
candidati sono decisi, ma al WER serve. Prima del passo 4 della chiusura, 🤖 ne copia il tratto
scelto accanto all'audio, fuori dal repo, e lo cancella insieme a lui.
