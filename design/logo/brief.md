---
title: Brief — marchio personale «soli»
fase: F0
protocollo: .claude/skills/logo-creation-protocol.md
decisioni: wiki/decisions/da-008-marchio-personale-soli-tre-forme.md
stato: approvato (G1, 2026-12-03) · v1.2 (grafia «Soli») · v1.3 (rifinitura delegata), 2026-12-03
created: 2026-12-03
---

# Brief — marchio personale «soli»

Questo brief è il **contratto** del progetto: davanti a un dubbio o a un feedback si torna qui, non al gusto
del momento (`wiki/concepts/logo-processo-design.md` §2). Si cambia solo con una nuova versione datata e
motivata.

## A. Anagrafica

| Voce | Valore |
|---|---|
| Marchio | «soli» |
| Proprietario e decisore | l'autore (soli92) |
| Revisore separato ai gate G3/G4 | agente `ux-ui-reviewer` (mai l'agente che ha prodotto il lavoro) + persone dei test F4 |
| Origine | sostituisce il marchio attuale, giudicato non distintivo e tecnicamente non valido (`wiki/sources/logo-audit-logo-attuale.md`) |

## B. Le quattro domande di Wheeler

1. **Chi sei?** Faccio cose diverse (design system, app, giochi, agenti), tenute insieme da un modo di lavorare.
2. **Chi deve saperlo?** Sviluppatori, designer, recruiter e clienti, utenti delle app. **Nessun pubblico
   primario**: i test F4 mescolano i profili, con almeno un tecnico e un non tecnico per ogni prova.
3. **Come lo scopriranno?**
   - favicon e tab del browser;
   - avatar GitHub, npm e social;
   - header di Storybook e README;
   - app icon dei progetti (Android, iOS, PWA).
4. **Perché dovrebbe importargli?** Il marchio fa due cose:
   - è una **firma** che tiene insieme progetti diversissimi e li riconduce a una persona;
   - è una **promessa di qualità**: quando vedi «soli» su qualcosa, sai che è fatto con cura e regge nel tempo.

## C. Progetto

### Struttura (DA-008, confermata)

Il sistema ha **tre forme e un solo segno**:

| Forma | Contenuto |
|---|---|
| Wordmark | «soli» da solo |
| Lockup | monogramma + wordmark, in versione orizzontale e verticale |
| Monogramma | da solo |

Il simbolo del lockup **è** il monogramma. Il monogramma e il wordmark condividono la stessa costruzione
(unità *u*, raggi, terminali).

### Personalità

**Stabile con un accento.** La struttura è stabile: simmetria e armonia alte, geometria rigorosa, eventuale
animazione sobria. Un **solo** dettaglio vivace fa da accento (sul modello della «O» rossa di Mobil), e deve
avere una ragione concettuale, non decorativa.

### Attributi

| Livello | Attributi | Dove si esprimono |
|---|---|---|
| **Primari** | **Solido**, **Preciso** | nella forma: costruzione geometrica, spessori coerenti, correzioni ottiche curate |
| **Accento** | **Personale**, **Curioso** | nel dettaglio vivace, nel colore (F5), nell'uso |

Conseguenza per la forma, dalla ricerca: le forme angolari comunicano durabilità, quelle tonde comfort, ma
solo se il messaggio è coerente (`wiki/concepts/logo-valutazione-e-test.md` §1, criterio 4). La base
tende quindi a forme nette e geometriche; l'accento può introdurre una curva o un'asimmetria controllata.

### Descrittività

Il marchio è **non descrittivo**: non deve dire «codice», «software» o «design system». Copre progetti
diversissimi (D1), e un segno descrittivo ne tradirebbe una parte. Questo chiude il conflitto C1 per questo
progetto.

### Grafia

**«Soli»** (v1.2, decisa dall'autore il 2026-12-03; chiude GAP-023). Maiuscola iniziale e minuscole, in tutte
e tre le forme. La «S» maiuscola porta il monogramma di entrambi i candidati F3; «SOLİ» in maiuscolo si leggeva
«SOLi» fino a 16 px. Rischio accettato e da verificare in F4: Google Project Soli usa la stessa grafia (C13).
Il nome del pacchetto npm `@soli92/solids` resta in minuscolo: è un identificatore tecnico, non il marchio.

### Origine del nome

«soli» è la **crasi di nome e cognome dell'autore**: **S** + **oli**. Il nome è una firma, non una
parola italiana: i significati «soli» = plurale di sole e di solo sono associazioni da tenere sotto controllo
(`research/misreading.md` §2), non contenuti da esprimere. È coerente con «personale» come attributo di
accento e con il marchio non descrittivo.

### Monogramma

**Origine aperta.** F2 esplora due strade, con almeno una direzione per ciascuna:

- (a) **dalle lettere di «soli»**, con una sotto-strada prioritaria offerta dalla crasi:
  - le iniziali **S·O**;
  - la giunzione fra **S** e **oli**;
  - oppure s, li, la i con il punto.
- (b) **da un'idea non letterale**, a cui poi il wordmark si adatta.

Vincolo comune: una lettera singola è debole come marchio. Serve una stilizzazione propria, che non dipenda
solo dal font (`wiki/concepts/logo-tutela-marchio-licenze.md` §2).

## D. Vincoli

| Vincolo | Dettaglio |
|---|---|
| Continuità | **Nessuna**. Si riparte da zero su forme, colore e iniziale. Resta solo il nome «soli» (DA-008). |
| Colore | Nessun colore prima di F5. L'oro `#a77b00` non è un vincolo; se riproposto, il contrasto è già noto. |
| Distintività | Criterio bloccante: anteriorità del nome in F1, anteriorità del segno in F4, falso riconoscimento basso in P3 |
| Leggibilità | Il monogramma small deve reggere 16 px (favicon) e le maschere avatar circolare e quadrata |
| App icon | Il monogramma sta nella zona sicura ≈ 61% del lato e nel cerchio maskable |
| Licenze | Font di partenza OFL o con EULA archiviata; master solo in tracciati |

### Da evitare

- **Cliché tecnici:**
  - ingranaggi;
  - circuiti, nodi e tracce PCB;
  - `</>` e `{}`;
  - cursori, terminali;
  - esagoni «stack»;
  - atomi React;
  - lettera dentro un cerchio o uno scudo;
  - gradienti viola-blu;
  - sole stilizzato.
- **Look corporate freddo**: niente aspetto da banca o assicurazione, perché è il marchio di una persona.
- **Look da startup di moda**: niente gradienti, blob, lettering tondo di tendenza.

## E. Uso di IA

Ammessa **anche con agenti che disegnano SVG** in F2 (esplorazione e varianti).

Condizioni:

1. **Il master di F3 si costruisce e si rivede a mano**, nodo per nodo. Un output IA non diventa mai il master
   così com'è.
   **v1.3 (2026-12-03, decisione dell'autore):** la rifinitura dei master A2-piega e B V3 è delegata ad agenti,
   su istruzioni scritte (`master/RIFINITURA.md`). Il contributo umano resta nelle scelte ai gate, nelle
   istruzioni e nell'approvazione finale (G4), ma non c'è un passaggio a mano nodo per nodo. **Rischio
   accettato dall'autore:** prova più debole del contributo umano ai fini della tutela
   (`wiki/concepts/logo-tutela-marchio-licenze.md` §6). Si può recuperare con una revisione a mano dopo G4.
2. Prompt, output e modifiche umane si conservano in git (`design/logo/exploration/`), per documentare il
   contributo umano (`wiki/concepts/logo-tutela-marchio-licenze.md` §6).
3. Gli output IA passano la stessa verifica di somiglianza con marchi esistenti di ogni altra direzione.
4. Per usare `prototype-generator` serve `prototyping.enabled: true` in `factory.config.yaml` (oggi `false`).
   Va acceso solo per F2, con la tua conferma.

## F. Criteri di «finito»

Valgono le soglie del protocollo (G1-G6), con **almeno 5 persone** per le prove F4. In più:

- il monogramma passa T1 (16/32 px) e T6 (blur): il marchio attuale fallisce entrambi;
- nella prova di preferenza P5 il nuovo marchio non perde contro il marchio attuale;
- dopo P7 (7 giorni d'uso reale) la direzione scelta non è peggiorata secondo la griglia di valutazione.

## G. Lettura critica (rischi del brief)

- **Quattro attributi e quattro pubblici** sono molti per un segno semplice. Il brief li risolve con la
  gerarchia primari/accento e con test misti, ma in F2 l'accento rischia di diventare il segno. Il controllo
  a G2 è: «l'accento è **uno** solo?».
- **Nessuna continuità** significa che tutto il riconoscimento attuale (poco, secondo l'audit) si azzera:
  il lockup resta la forma primaria finché il nuovo marchio non è noto (F5).
- **IA che disegna SVG** accelera l'esplorazione, ma aumenta il rischio di segni generici o simili a marchi
  esistenti. Per questo P3 (falso riconoscimento) e l'anteriorità del segno sono bloccanti.

---

**Approvazione G1:** ☑ approvato — data: 2026-12-03 — note: approvato dall'autore in sessione senza modifiche
