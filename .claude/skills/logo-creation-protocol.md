---
name: logo-creation-protocol
description: >-
  Protocollo in 8 fasi (F0-F7) e 6 gate (G1-G6) per creare il marchio personale «soli»: brief, ricerca,
  esplorazione, costruzione del master vettoriale, test, colore e varianti, consegna SVG/React/favicon,
  governo nel tempo. Sistema a tre forme (wordmark, lockup simbolo+wordmark, monogramma autonomo).
  Ogni regola cita la wiki (syntheses/logo-indice e concepts/logo-*). Nessuna auto-valutazione ai gate.
pattern_version: "2.42"
status: draft
created: 2026-12-03
---
# Protocollo — Creazione del logo «soli»

Il protocollo che si segue quando si progetta, rifà o modifica il marchio. Dice **cosa** produrre, **in che
ordine**, **con quali criteri si passa al passo successivo** e **dove sta la fonte di ogni regola**.

Indice della conoscenza: `wiki/syntheses/logo-indice.md`. Ogni regola porta un marcatore:

| Marcatore | Significato |
|---|---|
| **[F]** | regola presa da una fonte (la pagina wiki citata riporta fonte e livello di verifica) |
| **[I]** | inferenza dei report o di questo protocollo: ragionevole, non dimostrata; si può cambiare con un ADR |
| **[D]** | decisione dell'autore (DA-008), vincolante finché un nuovo ADR non la cambia |

Le soglie numeriche marcate [I] sono **scelte di protocollo**, non valori delle fonti: servono a rendere i gate
verificabili e vanno ritarate dopo il primo ciclo.

---

## Decisioni di partenza (vincolanti) [D]

- **D1 — Ambito.** Il marchio è il **marchio personale «soli»**, usato sempre e ovunque: SoliDS, gli altri
  progetti, profili, documentazione. Non è il logo di SoliDS. Requisito primario: **distintivo**.
- **D2 — Struttura.** Sistema a **tre forme**:
  1. **Wordmark** «soli» da solo;
  2. **Lockup** simbolo + wordmark (orizzontale e verticale);
  3. **Monogramma** che regge da solo (favicon, avatar, app icon, badge).

  Interpretazione adottata [I]: il **simbolo del lockup è il monogramma**, cioè un solo segno, non due.
  Il monogramma deve essere **geometricamente derivato dal wordmark** o costruito sulla stessa griglia,
  così le tre forme sono un unico marchio. Questo riduce il rischio di «doppia identificazione» segnalato
  da Rand (`concepts/logo-logotipo-tipografia` §2).

Conseguenze di D1 per il protocollo [I]:
- I prodotti (SoliDS, Koollector, …) usano il marchio come **marchio ombrello**: lockup di prodotto
  «soli» + nome del prodotto in carattere del DS, regolato in F5. Non si disegnano loghi di prodotto in questo protocollo.
- La distintività diventa un **criterio bloccante** in G2, G4 (ricerca di anteriorità, rubrica, test di
  riconoscimento con distrattori).

---

## Ruoli e regola di non auto-valutazione

| Ruolo | Chi | Compito |
|---|---|---|
| Autore / decisore | l'autore del marchio | brief, scelte di direzione, decisione finale |
| Esecutore | l'autore, con eventuale supporto di agenti (`ui-designer`, `prototype-generator`) | produce schizzi, master, varianti, asset |
| Revisore separato | un agente diverso dall'esecutore (`ux-ui-reviewer`) **e** almeno una persona esterna ai test F4 | valuta ai gate G3 e G4 contro la rubrica |

Nel marchio personale il rischio è l'**assenza di attrito** (autore = decisore). Per questo: il brief è un
contratto verso sé stessi e il revisore ai gate G3/G4 non è chi ha prodotto l'artefatto [I]
(`concepts/logo-processo-design` §6). Coerente con l'invariante della factory «nessun auto-eval dell'output».

---

## Cartella di lavoro

Tutto il lavoro vive in `design/logo/` (fuori da `src/` e `registry/`):

```
design/logo/
├── brief.md                 F0 — brief firmato (G1)
├── research/                F1 — board di riferimento, lista dei cliché, log anteriorità del nome
├── exploration/             F2 — word map, schizzi (scansioni/foto), direzioni, log degli scarti
├── master/                  F3 — sorgenti vettoriali, griglia, note sulle correzioni ottiche
├── tests/                   F3-F4 — render di prova, risultati dei test, rubriche compilate
├── decisions.md             log dei gate (data, gate, esito, motivazione, revisore)
└── release/                 F6 — asset finali prima della copia nel pacchetto
```

L'integrazione in `src/`, `docs/brand-assets/`, `.storybook/` avviene **solo in F6** e solo con
approvazione esplicita dell'autore, perché CLAUDE.md vieta agli agenti di modificare la libreria senza
richiesta.

---

## F0 — Brief

**Input:** DA-008, `concepts/logo-processo-design` §2, audit (`sources/logo-audit-logo-attuale`).

**Attività**
1. Compila `design/logo/brief.md` con il template del report (blocchi A anagrafica, C progetto,
   D decisione, E linguaggio del brand, F rilettura). Per un marchio personale i blocchi su budget, agenzie
   e concorrenti si riducono a una riga [F/I] (`concepts/logo-processo-design` §2).
2. Rispondi per iscritto alle 4 domande di Wheeler: chi sei, chi deve saperlo, come lo scopriranno,
   perché dovrebbe importargli [F].
3. Scegli **2-3 attributi target** (es. «solido», «personale», «preciso»). Guideranno la forma: cerchio verso
   comfort/morbidezza, angolo verso durabilità, solo se il messaggio verbale è coerente [F]
   (`concepts/logo-valutazione-e-test` §1, criterio 4).
4. Decidi la **personalità**: stabile o eccitante. Questa scelta determina simmetria, armonia e movimento
   [F] (criteri 2 e 7).
5. Decidi la **grafia**: «soli» o «Soli» (GAP-023, `concepts/logo-logotipo-tipografia` §4). Motiva in
   una riga.
6. Elenca i **contesti d'uso reali** con dimensione minima prevista: favicon 16/32, avatar GitHub/npm,
   header Storybook, README, app icon dei progetti, stampa eventuale.
7. Scrivi i **criteri di «finito»**: le soglie di G3/G4 di questo protocollo, più eventuali soglie personali.
8. Elementi da salvare dall'attuale (audit §7): nome, iniziale S, oro `#a77b00`. Per ognuno decidi se
   tenerlo e perché. Nessun obbligo di continuità [I].

**Output:** `brief.md` con data e firma.

### Gate G1 — Brief approvato
- [ ] Tutte le sezioni compilate, nessun «TBD».
- [ ] Attributi, personalità e grafia scelti e motivati.
- [ ] Nessuno schizzo prodotto prima di G1 [I] (`syntheses/logo-indice` §3).

Esito registrato in `decisions.md`. Il brief **arbitra il feedback successivo**: davanti a un dubbio si torna
al brief, non al gusto [F] (`concepts/logo-processo-design` §2).

---

## F1 — Ricerca

**Attività**
1. **Anteriorità del nome** (prima di disegnare, GAP-018): cerca «soli» e varianti fonetiche nelle classi
   di Nizza **9** e **42** su TMview, eSearch plus, WIPO Global Brand Database e banca dati UIBM. Scrivi il
   log in `research/anteriorita-nome.md` (data, strumento, query, filtri, risultati)
   [F/I] (`concepts/logo-tutela-marchio-licenze` §1).
   - Se emergono marchi **identici o simili nelle classi 9/42**: STOP e consulente prima di proseguire
     (§8 della stessa pagina).
2. **Board di riferimento:** loghi di design system e marchi personali di sviluppatori e designer, più i
   marchi di altri «soli/sol» trovati al punto 1.
3. **Lista dei cliché da evitare** (`research/cliche.md`). È il motivo principale per cui il logo attuale non
   è distintivo (audit §6). Punto di partenza [I]:
   - ingranaggi;
   - circuiti, nodi e tracce PCB;
   - parentesi `</>` e `{}`;
   - cursori, terminali;
   - esagoni stile «stack»;
   - atomi React;
   - lettera dentro un cerchio o uno scudo;
   - gradienti viola-blu;
   - sole stilizzato (rischio letterale per «soli»).
4. **Test di misreading del nome** [F, metodo NeXT/EXIT di Rand]: elenca le letture sbagliate possibili
   («solid», «sol i», «s0li», «50li», «soil», confusione l/i/1). Dovranno essere verificate su ogni
   direzione (`concepts/logo-criteri-buon-logo` §4).

**Output:** `research/` completo. Nessun gate formale; F2 non parte se il punto 1 ha dato uno STOP.

---

## F2 — Esplorazione

**Regole**
- Prima a parole: word map da attributi e brief, poi **schizzi a mano**, poi digitale [F]
  (`concepts/logo-processo-design` §3).
- **Solo bianco e nero**: nessun colore fino a F5 («Work in black first», «sagoma prima del colore») [F].
- Esplora molto, presenta poco [F]. Soglie di protocollo [I]:
  - ≥ 5 direzioni concettuali distinte descritte a parole;
  - ≥ 40 schizzi in totale;
  - per ogni direzione, il wordmark e il monogramma esplorati **insieme** (D2).
- Ogni direzione scartata ha **una riga di motivazione** nel log degli scarti, scritta come bisogno e non come
  gusto: «needs, not wants, ideas, not type styles» [F] (`concepts/logo-processo-design` §3).
- **Carattere di partenza** per il wordmark: confronta almeno 3 candidati, tra cui il carattere
  heading del DS (`--sd-font-heading`, vedi `foundations/typography`) e almeno un OFL. Per ciascuno
  verifica la distinzione l/i/1, il kerning metrico e la licenza [F] (`concepts/logo-logotipo-tipografia` §3,
  §7). Ogni modifica alle lettere deve avere una ragione concettuale [F].
- **Uso di IA generativa:** solo come esplorazione. Il master si disegna a mano (F3). Conserva prompt,
  output e modifiche umane nella cronologia git per documentare il contributo umano [F/I]
  (`concepts/logo-tutela-marchio-licenze` §6).

### Gate G2 — Scelta delle direzioni
Si portano avanti **2-3 direzioni** [F: nessun numero canonico, Airey 2-4; scelta di protocollo 2-3].
Ognuna deve superare:
- [ ] **Test del racconto**: descrivibile in una frase da chi l'ha vista una volta [F, Haviv].
- [ ] **Nessun cliché** della lista F1 come idea portante.
- [ ] **Misreading**: nessuna lettura errata della lista F1 in 3 persone su 3 [I].
- [ ] **Funziona in nero pieno** e il monogramma resta riconoscibile in uno schizzo a ~1 cm [F, Airey
      «circa un pollice»].
- [ ] **Coerenza con 2+ attributi del brief**, motivata per iscritto.

---

## F3 — Costruzione del master

**Regole di costruzione** (`concepts/logo-costruzione-geometrica-vettoriale`):
1. **Nessun ricalco automatico** nel master: nodi posizionati a mano [F].
2. **Unità base *u*** dichiarata (es. 1/24 del lato del monogramma). Spessori, raggi e spazi sono multipli di *u*,
   allineati dove possibile alla scala radius/spacing dei token [I].
3. Se si usa una griglia, è uno strumento di lavoro **consegnato con misure numeriche**. Se è ricostruita
   dopo, va dichiarato. **Nessuna giustificazione «aurea»** [F].
4. **Correzioni ottiche documentate** in `master/correzioni-ottiche.md`:
   - overshoot dei tondi (nessun valore normativo: partire dall'1-3% e decidere a occhio);
   - orizzontali più sottili delle verticali (circa 90%);
   - giunzioni assottigliate;
   - centratura ottica verificata nel contesto [F, valori indicativi].
5. **Vettoriale pulito**:
   - nodi sugli estremi;
   - maniglie orizzontali o verticali;
   - pochi nodi, continuità G2;
   - tracciati chiusi, esterni antiorari e interni orari;
   - sovrapposizioni rimosse;
   - testo in tracciati [F, Glyphs].
6. **Monogramma derivato dal wordmark** (stessa *u*, stessi raggi e terminali) [D2/I].
7. **Variante small ridisegnata**, non ridotta, per 16/24/32 px: tratti ispessiti, contropunzoni aperti,
   coordinate intere [F] (`concepts/logo-responsive-varianti-favicon` §2, §6).
8. **Vincoli app icon** per il monogramma [I da F]:
   - master quadrato 1024;
   - segno dentro la zona sicura ≈ 61% del lato (Android 66/108), con prova anche nel cerchio maskable (raggio 40%);
   - spessore minimo ≥ 1/24 del lato del simbolo;
   - niente ombre, smussi o gradienti (`concepts/logo-vincoli-piattaforme`).
9. **Wordmark**: kerning ottico manuale; se il wordmark scende sotto ~24 px, valuta un secondo master di
   spaziatura [I] (`concepts/logo-logotipo-tipografia` §4).

### Gate G3 — Verifica tecnica (revisore separato)
Batteria T1-T11 (`concepts/logo-responsive-varianti-favicon` §4), eseguita **per ognuna delle 2-3
direzioni**, in nero:

| Test | Criterio di superamento [I] |
|---|---|
| T1 favicon 16/32 al 100% | il monogramma si riconosce tra 4 distrattori del lab |
| T2 app icon 48/64/128, quadrato e arrotondato | nessun dettaglio tagliato, segno dentro la zona sicura |
| T3 avatar 40/80/160 in maschera circolare e quadrata, fondo chiaro e scuro | forma intatta in entrambe le maschere |
| T4 monocromo pieno | nessuna informazione affidata a sfumature |
| T5 squint 80-160 px | la sagoma resta riconoscibile |
| T6 blur 32/64/128 | nessuna «macchia»: il logo attuale fallisce questo test (audit §3) |
| T7 grande formato | nessun difetto di curva o di nodo visibile |
| T8 safe zone maskable | il segno sta nel cerchio di raggio 40% |
| T10 browser reale, tab chiara e scura | leggibile in entrambe |
| T11 pixel 16/32 | tratti verticali e orizzontali allineati alla griglia dei pixel |
| Lint vettoriale | nodi sugli estremi, path chiusi, nessuno `stroke` residuo, coordinate intere nella small |

T9 (contrasto) si fa in F5, quando c'è il colore. Più la **griglia dei 7 criteri di Rand** con punteggio 1-3
e motivazione [F griglia, I punteggio] (`concepts/logo-criteri-buon-logo` §4).

Passa la direzione con tutti i test superati e nessun criterio di Rand a 1. Esito in `decisions.md`.

---

## F4 — Valutazione con persone e anteriorità del segno

Per le direzioni rimaste dopo G3 (`concepts/logo-valutazione-e-test` §2). Con pochi partecipanti i risultati
danno **un'indicazione, non una statistica** [F].

| # | Test | Protocollo [F metodo / I soglie] |
|---|---|---|
| P1 | Descrivere o scarabocchiare | Mostra una volta per 5 s; dopo 10 min la persona lo descrive o lo disegna. ≥ 5 persone. Passa se l'idea centrale compare in ≥ 4/5 |
| P2 | Riproduzione a memoria a 24 h e 7 giorni | Punteggio sulle caratteristiche predefinite; confidenza chiesta **dopo** il disegno. Passa se l'idea centrale compare nella maggioranza |
| P3 | Riconoscimento a scelta forzata | Il logo tra 4-8 varianti che alterano un tratto ciascuna, in ordine casuale. Misura anche il **falso riconoscimento** con distrattori generici: deve restare basso, altrimenti il segno è generico |
| P4 | 5 secondi | Memory dump più domanda attitudinale 1-7 sugli attributi del brief. ≥ 5 persone |
| P5 | Preference | 2-4 opzioni (le direzioni più il **logo attuale come controllo**), stessa rifinitura, ordine casuale, domanda mirata sugli attributi. Una variante vince sopra il **70%** con campioni piccoli |
| P6 | Coerenza con il messaggio | Ogni direzione abbinata a due headline («solido» / «morbido»): l'abbinamento atteso deve prevalere |
| P7 | Esposizione ripetuta | Usa la candidata per **≥ 7 giorni** in contesti reali (favicon locale, README di prova, sfondo). Rivaluta dopo: non decidere sul primo impatto [F] |
| P8 | Rubrica a 8 criteri accademici (1-5) | Compilata dal revisore separato |

**Anteriorità del segno** (obbligatoria per D1, prima di G4) [F/I] (`concepts/logo-tutela-marchio-licenze` §1):
1. Ricerca per immagine su TMview, eSearch plus e WIPO, per monogramma, wordmark e lockup.
2. Leggi i codici di Vienna suggeriti e rifiltra con le classi 9 e 42.
3. Registra il log in `tests/anteriorita-segno.md`.
4. Somiglianza **media o alta** con un marchio anteriore: STOP, consulente.

### Gate G4 — Decisione (revisore separato + autore)
- [ ] P1, P3 superati (distintività e memorabilità: requisiti bloccanti per D1).
- [ ] P5 non perso contro il logo attuale.
- [ ] P7 completato, nessuna regressione dopo l'esposizione.
- [ ] Rubrica P8: nessun criterio ≤ 2; media ≥ 3,5 [I].
- [ ] Anteriorità del segno senza conflitti.
- [ ] Decisione **motivata contro brief e criteri**, non contro il gusto [F]. «It's never love at first
      sight» [F]: il disagio iniziale non è un motivo di scarto.

Output: **una** direzione scelta, con la motivazione in `decisions.md`.

---

## F5 — Colore, varianti e lockup

1. **Colore dopo la forma** [F]. Il colore del marchio è un token: definisci `--soli-brand` con valore e
   motivazione. Riferimento attuale: `#a77b00` ha contrasto 3,83:1 su `#ffffff`, 5,01:1 su `#0b0f14`,
   5,48:1 su `#000000` (misurato il 2026-12-03).
2. **Regola di contrasto interna ≥ 3:1** su ogni sfondo ammesso, anche se WCAG esenta i loghi [I]
   (`concepts/logo-linee-guida-consegna-svg-react` §4). Questo è T9.
3. **Varianti colore:** `brand` / `neutral` (nero) / `inverse` (bianco) [F, Atlassian]. Se il negativo
   chiede correzioni ottiche (irradiazione), disegna l'**inverse come disegno distinto** [F, IBM], non come
   ricolorazione.
4. **Matrice delle varianti** [F/I] (`concepts/logo-responsive-varianti-favicon` §3):

| ID | Variante | Forma D2 | Uso principale |
|---|---|---|---|
| V1 | Lockup orizzontale | lockup | header Storybook, README, siti |
| V2 | Lockup verticale | lockup | quadrati, social, og:image |
| V3 | Wordmark da solo | wordmark | contesti in cui il simbolo è già presente o non serve, firme |
| V4 | Monogramma | monogramma | avatar, app icon, badge |
| V5 | Monogramma small | monogramma ridisegnato | favicon 16/32 |
| V6 | Monocromo positivo/negativo | tutte | stampa, `purpose: monochrome` |
| V7 | Maskable | monogramma | icona PWA, se esiste un manifest |
| V8 | Lockup di prodotto | lockup + nome prodotto | «soli» + «DS», «soli» + altri progetti [I da D1] |

5. **Gerarchia d'uso** [I, Bierut regola 5]: il **lockup è la forma primaria** finché il riconoscimento è
   basso; il monogramma da solo dove lo spazio lo impone; il wordmark da solo dove il simbolo sarebbe ridondante.
6. **Area di rispetto e dimensioni minime** in unità *u* (o altezza della x del wordmark), **misurate con i test
   T1-T6**, non copiate da altri brand [F metodo, I valore]. Minimo separato per lockup, wordmark e monogramma.
7. **Lockup di prodotto (V8)**: nome del prodotto nel carattere del DS, allineato alla x del wordmark, distanza in
   *u*. Il lockup non modifica la geometria del marchio [I].

### Gate G5 — Sistema congelato
- [ ] T9 superato per ogni coppia variante × sfondo ammesso.
- [ ] V1-V8 prodotte dal master (nessuna ridisegnata a mano libera, tranne V5 e l'eventuale inverse,
      dichiarate).
- [ ] Misure (u, area di rispetto, minimi) scritte in numeri.
- [ ] **ADR** di adozione del marchio v1.0.0 scritto (via raw → wiki-keeper, `wiki/decisions/`).

---

## F6 — Consegna

Richiede l'**approvazione esplicita dell'autore** per toccare `src/`, `docs/brand-assets/`, `.storybook/`.

1. **SVG** secondo S1-S9 (`concepts/logo-linee-guida-consegna-svg-react` §5):
   - `viewBox` sempre presente, senza `width`/`height` in pt;
   - monogramma in viewBox quadrato;
   - mono con `fill="currentColor"`;
   - brand con `var(--soli-logo-…, #hex)`;
   - niente `<text>`;
   - SVGO v4 `preset-default`.

   Nomi dei file: `logo.svg`, `logo-mark.svg`, `logo-wordmark.svg`, `logo-mono.svg`, `logo-inverse.svg`
   (+ PNG).
2. **Accessibilità**:
   - `role="img"` + nome accessibile, alt = nome («soli»), senza la parola «logo»;
   - se è un link, il nome descrive la destinazione;
   - se è decorativo, `aria-hidden` [F].
3. **Componente React** secondo R1-R9 (`concepts/logo-linee-guida-consegna-svg-react` §6):
   - `<Logo>`, `<LogoMark>`, `<LogoWordmark>`;
   - `appearance: 'brand' | 'neutral' | 'inverse'` legata ai token;
   - `size` sulla scala delle icone SoliDS;
   - `label` / `decorative`;
   - generati con SVGR;
   - storie per variante × tema × taglia, più una storia «Don'ts».
4. **Favicon set** (`concepts/logo-responsive-varianti-favicon` §7):
   - `favicon.ico` 32;
   - `icon.svg` con `prefers-color-scheme`;
   - `apple-touch-icon.png` 180 (logo 140);
   - se c'è un manifest: 192, 512 e `maskable` **in file separato**.

   Correggi `soli-storybook.webmanifest`: taglie reali e `theme_color` coerente col marchio (audit §5).
5. **Sostituzione degli asset attuali**:
   - `docs/brand-assets/soli-icons/` e `soli-category-icons/`;
   - `brandImage` in `.storybook/manager.ts`;
   - `manager-head.html`, `preview-head.html`;
   - `logo-loader.stories.tsx`;
   - copia in `scripts/build.mjs`.

   Cambia l'API pubblica degli asset del pacchetto, quindi va trattata come **breaking change** e annotata nel CHANGELOG [I]
   (`concepts/logo-sistema-fisso-vs-flessibile` §5, regola 4).
6. **Pagina «Linee guida logo»** (wiki + Storybook), indice in 11 voci (§2 della pagina consegna):
   - versioni, costruzione, area di rispetto, dimensioni minime;
   - varianti colore, sfondi ammessi, usi scorretti;
   - accessibilità, uso nel codice, download;
   - **marchio e licenza**: il logo non ricade nella licenza MIT del codice; scegli il modello Mozilla/LF
     (marchio riservato) o Rust (CC-BY + policy) [F/I].
7. **Font**: il master contiene solo tracciati. Archivia in `design/logo/master/` la licenza (OFL o EULA) del
   carattere di partenza [F/I].

### Gate G6 — Verifica nei touchpoint
- [ ] Favicon verificata nel browser (tab chiara/scura), Storybook (manager e preview), README GitHub e npm,
      avatar GitHub/npm.
- [ ] `/a11y` sulla storia del componente: nessuna violazione.
- [ ] `/visual-oracle` sulle storie del logo: verdetto `pass`.
- [ ] Nessun riferimento residuo ai vecchi file (`grep soli-icon-`).
- [ ] Gap GAP-019 chiuso con rimando all'ADR.

---

## F7 — Governo nel tempo

- Il marchio è **fisso**: geometria unica, set chiuso di varianti, colore via token. La flessibilità vive nel
  sistema intorno (pattern, header, badge), derivato dalla geometria ma subordinato [I]
  (`concepts/logo-sistema-fisso-vs-flessibile` §5).
- **Ogni modifica alla geometria = nuovo ADR + major** degli asset; i ritocchi devono essere tali da «non
  disturbare l'immagine» [F, Rand/Vignelli]. Non si cambia per cambiare [F].
- Dopo il lancio non si torna indietro alla prima critica [F, Bierut].
- **Sorveglianza annuale** dell'anteriorità (stessa query di F1/F4, log aggiornato) [F/I].
- Decisione sulla **registrazione** (UIBM circa 177-183 € per classi 9+42; EUIPO 900 €) da prendere con un
  consulente, fuori da questo protocollo (`concepts/logo-tutela-marchio-licenze` §3, §8).

---

## Lacune che limitano il protocollo

| Gap | Effetto sul protocollo |
|---|---|
| GAP-018 | F1 punto 1 e F4 anteriorità sono manuali: il protocollo non può automatizzarle |
| GAP-020/021 | alcune regole [F] poggiano su fonti secondarie o citazioni da riverificare |
| GAP-022 | i vincoli Apple (raggio, griglia) vanno verificati sui template ufficiali prima di F3.8 |
| GAP-023 | la scelta della grafia e del carattere è demandata a F0/F2 |
| GAP-024 | le soglie di F4 sono indicative, non statistiche |
| GAP-025 | IA, marchio di fatto, EULA, policy per i fork: serve un consulente se rilevanti |
