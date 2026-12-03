# Informativa per i partecipanti esterni — revisione con ascolto vocale

**Versione**: INF-REVIEW-VOCALE-1 · **Stato: BOZZA, non utilizzabile.** Scritta il 2026-11-26
(Q-013). I campi tra parentesi quadre li compila e li valida l'ufficio privacy (TSK-1230); finché
non sono compilati, una review con persone esterne non si avvia (TSK-1227 ne dipende).

Con esterni l'avvio richiede `--esterni --informativa INF-REVIEW-VOCALE-1`: il riferimento dice
quale testo è stato dato. Se il testo cambia, cambia il numero di versione.

Ogni affermazione qui sotto corrisponde a un comportamento del codice (`voice/review/README.md`
§«Riservatezza», ADR-EP117-001). Chi modifica lo strumento in modo che una frase non sia più vera
aggiorna questa informativa e ne alza la versione.

---

**Che cosa succede.** Durante questa revisione uno strumento sul computer di chi conduce ascolta la
riunione e la trascrive in testo. Serve a raccogliere i rilievi sul prodotto in esame e a eseguire
comandi a voce sul prototipo.

**Che cosa viene registrato.** Solo testo, mai l'audio. L'ascolto attivo comincia con la frase
«prometeus, inizia la review» e finisce con «prometeus, fine review»: prima e dopo non si scrive
niente. Lo strumento non distingue chi parla e non associa le frasi alle persone.

**Dove resta.** La trascrizione sta solo sul computer di chi conduce, in una cartella leggibile solo
da quell'utente ed esclusa dai backup di Time Machine. Non finisce in alcun archivio condiviso.

**Che cosa esce dal computer.** Per proporre i rilievi, parti della trascrizione (al massimo 20 000
caratteri per volta) vengono inviate a Claude, un servizio di Anthropic in cloud. Per eseguire i
comandi a voce vengono inviati il testo del comando e i nomi dei pulsanti della pagina. Non vengono
inviati l'audio né la trascrizione intera in un colpo solo. Che cosa conserva il fornitore dipende
dalle sue condizioni di servizio: [riferimento alle condizioni e sede del trattamento — da compilare].

**Quanto dura.** La trascrizione si cancella quando chi conduce conferma i rilievi. Nel verbale
della revisione restano solo i rilievi confermati, riscritti in parafrasi e senza nomi. Se la
sessione non viene confermata, la trascrizione resta finché chi conduce non la cancella.

**I suoi diritti.** Può non partecipare all'ascolto: lo dica prima dell'avvio o in qualsiasi
momento, e l'ascolto si ferma. Può chiedere che la trascrizione sia cancellata subito.

**Titolare e contatti.** [Titolare del trattamento, base giuridica, eventuale trasferimento fuori
dall'Unione europea, referente privacy — da compilare con l'ufficio privacy.]

---

**Non promesso, di proposito**: l'esclusione dai backup iCloud (non provata, README
§«Riservatezza»).
