---
title: Board di riferimento per il marchio «soli»
date: 2026-12-03
fase: F1
---

# Board di riferimento per il marchio «soli»

Board ragionata per la fase F1, prima degli schizzi. Non contiene immagini: ogni voce ha una descrizione e un link alla fonte.

Come leggere la board:

- **Descrizione**: è una descrizione oggettiva. Viene dalla fonte citata o, dove indicato, dal codice SVG pubblicato sul sito ufficiale.
- **Cosa imparare / cosa evitare**: sono mie inferenze per «soli» e sono marcate **[I]**.
- **Fonti non lette**: quando un fatto viene solo da un risultato di ricerca o da una fonte secondaria, la voce lo dice e la sezione Fonti segna «letta: no» o «parziale».

Il brief di riferimento chiede un sistema con wordmark, lockup e monogramma autonomo. La personalità è «stabile con un accento». Gli attributi sono solido e preciso, con un accento personale e curioso. Il marchio non deve essere descrittivo ed evita i cliché tecnici.

---

## Sintesi

### Pattern ricorrenti del settore design system / librerie UI (da cui differenziarsi)

1. **Primitive geometriche come simbolo.** Radix compone il simbolo con un semicerchio, un quadrato e un cerchio [7]. Il lockup di Atlassian Design affianca al simbolo «A» una fila di forme primitive: un quadrato forato, un fiore di quattro archi, forme a rombo e quarti di cerchio [8]. Il logo di Material Design è un simbolo grigio di sola geometria, senza testo [13]. È la metafora più ovvia per un DS («i mattoncini»), quindi è rumore di fondo.
2. **Simbolo astratto + wordmark sans-serif neutro.** È lo schema di Vercel (simbolo + logotipo in Geist [3][4]), Solid (marchio + wordmark «Solid», tipografia di brand Geist [6]), Tailwind (Mark + Logotype [5]), GitHub (Invertocat + wordmark [1]) e Chakra [10]. Il wordmark in grotesk geometrico o neo-grotesk, pulito e senza tratti personali, è lo standard di settore.
3. **Forme "veloci" e gradienti.** Chakra usa un esagono a gradiente con un fulmine ricavato in negativo [10]. Ant Design usa forme a rombo con gradienti blu e rossi [11]. Solid ha una versione «with sheen», con riflesso, accanto a quella flat [6]. Gradiente, fulmine ed esagono sono marcatori tech da evitare (vedi brief).
4. **Monocromia nero/bianco come regola d'uso.** Vercel e Next.js usano solo nero o bianco, secondo lo sfondo [3]. Anche GitHub usa principalmente nero o bianco [1]. Il rigore monocromatico è credibile ma indistinguibile.
5. **Segni da "programmazione".** shadcn/ui usa due tratti diagonali paralleli con terminazione tonda, che si leggono come «//» [12]. Il simbolo di Primer è il marchio GitHub (Octicon `mark-github`) [2]. Barre, slash e parentesi rimandano al codice: è proprio il territorio «</>» che il brief esclude.

### Lezioni dai marchi personali e dalle firme (3-5)

1. **Un solo accento, motivato, basta.** La «o» rossa di Mobil ha tre ragioni dichiarate: richiama le forme circolari delle stazioni, guida la pronuncia («Mo-bil») e dà un elemento memorabile a una scritta altrimenti semplice [18]. L'accento funziona perché il resto è sobrio.
2. **L'accento può essere un segno tipografico, non un disegno.** LoveFrom firma con una virgola dopo il nome, nel carattere proprietario LoveFrom Serif. Peter Saville la descrive come l'inizio di un dialogo [20]. Una virgola è personale e "curiosa" senza essere un'illustrazione.
3. **Il monogramma può contrastare il wordmark invece di copiarlo.** Il monogramma «C&P» di DutchScot per Conran and Partners è volutamente diverso dal wordmark in maiuscolo Styrene: curvo, con una diagonale netta. Resta però una «stenografia» del wordmark, perché l'angolo della P si riflette nella composizione [23][24].
4. **Derivare il simbolo da un dettaglio della lettera.** Pentagram isola la traversa della «H» di Hyphen e la rende un'unità grafica riusabile [30]. La «G» di Google è derivata direttamente dalla «G» del logotipo, poi appesantita e corretta otticamente per le piccole dimensioni [29].
5. **La firma personale regge decenni se è semplice.** Cassandre disegna per Yves Saint Laurent, nel 1961, un monogramma di «tre semplici iniziali intrecciate» [22]. Paul Rand fissa nel 1972 l'IBM a 8 barre, rimasto essenzialmente invariato [15]. La semplicità della costruzione è ciò che dura.

---

## A. Design system e librerie

Obiettivo: mappare il «rumore di fondo» visivo del settore. Le colonne «imparare» ed «evitare» sono inferenze [I].

| # | Sistema | Struttura | Forma e costruzione | Colore | Cosa imparare [I] | Cosa evitare [I] | Fonti |
|---|---|---|---|---|---|---|---|
| A1 | **GitHub / Primer** | Pittogramma (Invertocat) + wordmark. Il lockup è il default. Esistono anche lockup di prodotto. | Invertocat: silhouette della mascotte Octocat. Il wordmark è sempre «GitHub», con G e H maiuscole. Non vanno riorganizzati gli elementi né aggiunti ombre o gradienti. Primer usa come simbolo l'Octicon `mark-github`. | Bianco o nero; in pochi casi grigio o verde. | Regole d'uso chiare: un lockup di default e un simbolo da solo solo dove il brand è già noto. | Un simbolo mascotte/figurativo: per «soli» sarebbe descrittivo e fuori tono. | [1][2] |
| A2 | **Vercel / Next.js** | Simbolo + logotipo (wordmark). Next.js ha un proprio logotipo e un proprio simbolo. | Simbolo: triangolo pieno (definito «Symbol» nella pagina ufficiale). Logo ridisegnato insieme al carattere Geist per avere un linguaggio comune, con geometria più pulita e bilanciata. Area di rispetto pari all'altezza del simbolo. | Solo nero o bianco, secondo lo sfondo. | Disegnare marchio e carattere insieme dà coerenza (utile se SoliDS ha già una tipografia). | Una forma geometrica primaria (triangolo, cerchio, quadrato) come simbolo: è già presa e non è personale. | [3][4] |
| A3 | **Tailwind CSS** | Mark (simbolo) + Logotype, scaricabili separatamente. | Il simbolo è distribuito anche da solo. La pagina ufficiale non dà specifiche di costruzione; la descrizione «onda» viene solo da fonti terze non verificate. | La pagina ufficiale non specifica i colori. Il logotype esiste a colori e in bianco. | Separare mark e logotype per gli usi piccoli. | Un simbolo con metafora del nome ("vento/onda" per *Tailwind*): sarebbe descrittivo. | [5] |
| A4 | **SolidJS** | Marchio (icona) + wordmark «Solid» in lockup. Esiste anche un lockup di lancio con chip di versione. | Due stili: «with sheen» sopra i 24 px e «flat» fino a 24 px, incluse le favicon. Area di rispetto pari all'altezza del marchio. Carattere di brand: Geist e Geist Mono. | Token `--color-brand`, `brand-soft`, `brand-bright`, `accent`, `graphite` (valori live, cambiano col tema). | Varianti dichiarate per soglia di dimensione: un buon modello per il monogramma di «soli». | Nome quasi omonimo («Solid» / «soli»): rischio di confusione nel dominio React/JS (vedi `anteriorita-nome.md`). Evitare anche l'effetto «sheen». | [6] |
| A5 | **Radix UI** | Simbolo + wordmark «Radix». | Il simbolo è composto da tre primitive: un semicerchio a sinistra, un quadrato piccolo e un cerchio piccolo (verificato sul markup SVG del sito). Il wordmark è un sans-serif regolare. | `currentColor` (monocromo). | Un simbolo che dichiara la natura "primitiva" della libreria è coerente col prodotto. | Proprio questo: le primitive geometriche come metafora del DS sono il cliché di settore. | [7] |
| A6 | **Atlassian Design System** | Simbolo «A» + wordmark + fila di forme. | Il simbolo «A» è fatto da due forme acuminate, a picco. Nel lockup «Atlassian Design» il simbolo è affiancato da glifi geometrici: un quadrato con foro circolare, un fiore di quattro archi, una composizione di rombi e cerchio, un quarto di cerchio (dal markup SVG). Il refresh di brand insiste su tipografia e mixed media, «Impossible alone, Possible together». | Colore del testo via token `--ads-logo-text-color`. | Il DS come sotto-brand di un marchio madre: l'endorsement è esplicito. | Una fila di forme decorative come "alfabeto" del DS: ricade nel pattern 1 della Sintesi. | [8][9] |
| A7 | **Chakra UI** | Simbolo + wordmark «Chakra UI». | Il simbolo è un esagono arrotondato con un fulmine diagonale ricavato tra due metà a gradiente (dal markup SVG). | Gradienti verde-acqua sul simbolo, testo `currentColor`. | Il simbolo usa il negativo, cioè il fulmine ricavato tra due forme. | Esagono + fulmine + gradiente: tre cliché tech insieme. | [10] |
| A8 | **Ant Design** | Simbolo + wordmark. | Il simbolo è una composizione di forme a rombo con un elemento rosso (file SVG ufficiale, generato con Sketch). | Gradienti blu (#4285EB → #2EC7FF, #29CDFF → #0A60FF) e rosso-corallo (#FA816E → #F51D2C). | — | Gradienti multipli e simbolo composito: lontano da "solido e preciso". | [11] |
| A9 | **shadcn/ui** | Simbolo + nome in testo. | Il simbolo sono due linee diagonali parallele, con spessore 32 su viewBox 256 e terminazioni tonde (sorgente `icons.tsx` del repo ufficiale). | `currentColor`. | Riduzione estrema: due tratti, nessun ornamento. È leggibile a 16 px. | Si legge come «//», un segno di codice. È il territorio «</>» escluso dal brief. Inoltre SoliDS è basato su shadcn (memoria EP-007), quindi un segno simile sembrerebbe derivato. | [12] |
| A10 | **Material Design (Google)** | Simbolo senza testo. Il nome è composto a parte. | File «Google Material Design Logo», 2014: geometria semplice, grigio, «no linguistic content». Le pagine m3.material.io consultate non descrivono il logo. | Grigio (secondo la categoria Commons). | — | Il simbolo astratto senza legame col nome non costruisce riconoscibilità per un marchio personale. | [13][39] |
| A11 | **IBM Carbon** | Carbon non ha un marchio proprio. Usa il brand IBM (logo a 8 barre). | IBM 8-bar di Paul Rand, 1972. Le barre nere sono più spesse delle bianche per compensazione ottica (secondo la ricerca: pagina guideline non aperta). | Monocromo / blu IBM. | La compensazione ottica come principio: «preciso» significa corretto all'occhio, non al righello. | Le barre orizzontali sono ormai il segno dell'"enterprise tech". | [14][15][16] |
| A12 | **Shopify Polaris** | Nessun marchio Polaris identificato sulle pagine ufficiali consultate. Il sito usa il logo Shopify Dev Docs. | — | — | Un DS può vivere senza un logo proprio, sotto il marchio madre. | — | [17] |

**Lettura d'insieme [I]**: la combinazione dominante è un simbolo geometrico astratto, un wordmark grotesk neutro e il monocromo o un gradiente "tech". Nessuno dei sistemi analizzati ha un **accento tipografico dentro il wordmark**: l'identità sta tutta nel simbolo separato. È lo spazio libero più evidente.

---

## B. Marchi personali e firme

Marchi che funzionano come firma di una persona o di uno studio. Il materiale con case study primario su monogrammi *personali* di designer è scarso: le ricerche hanno restituito soprattutto portfolio, listicle e blog studenteschi, esclusi perché non verificabili. Le voci sotto sono firme di autori o studi documentate da fonti ufficiali o da stampa di settore.

| # | Marchio | Struttura | Descrizione | Accento | Cosa imparare [I] | Cosa evitare [I] | Fonti |
|---|---|---|---|---|---|---|---|
| B1 | **LoveFrom** (Jony Ive, Marc Newson) | Wordmark + segno di punteggiatura. | Wordmark «LoveFrom» in LoveFrom Serif, un carattere proprietario ispirato a Baskerville (studi sui punzoni e matrici originali). Identità curata da Ive, dall'art director Peter Saville, da Chris Wilson e Antonio Cavedoni. | La **virgola** dopo il nome. Nella versione animata ruota, rotola e rimbalza sulle lettere prima di fermarsi. Saville la descrive come l'inizio di un dialogo. | L'accento come **punteggiatura**: un elemento minimo che dà carattere a un nome comune. Corrisponde a «accento personale e curioso». Il segno in movimento è utile per lo schermo. | Copiare la virgola. Inoltre un carattere tutto proprietario è un investimento fuori scala per un marchio personale: meglio intervenire su 1-2 glifi. | [20][21] |
| B2 | **Yves Saint Laurent** (Cassandre, 1961) | Monogramma di iniziali. Nel tempo si affianca a un wordmark separato. | «Tre semplici iniziali intrecciate» (Y, S, L), pensate per essere eleganti e moderne come il giovane couturier. | L'intreccio stesso. | Il monogramma come firma autonoma che sopravvive al cambio del wordmark (oggi «Saint Laurent» in Helvetica maiuscolo, secondo fonti secondarie). | L'intreccio decorativo di più lettere: con «soli» (4 lettere minuscole) tende al gioiello di moda, fuori dal tono "solido e preciso". | [22] |
| B3 | **Conran and Partners** (DutchScot) | Wordmark + monogramma contrastante. | Wordmark maiuscolo in Styrene (Commercial Type), scelto per carattere e modernità. Monogramma «C&P» costruito disponendo C e P in forma di ampersand: forme curve con una diagonale netta. Palette nero e bianco. | Il monogramma è l'accento: la parte emotiva («beautiful, elegant, fluid»). | Un **sistema a due registri**: wordmark razionale e monogramma espressivo, con un legame di costruzione (l'angolo della P). DutchScot è tornata a una delle prime versioni dopo molte prove. | Separare troppo i due registri: per «soli» il brief vuole un monogramma *derivato* dal wordmark. | [23][24] |
| B4 | **Mobil** (Tom Geismar, Chermayeff & Geismar, 1964-66) | Wordmark puro. Il cavallo alato resta come elemento separato. | Scritta semplice (le influenze Helvetica/Futura citate sono secondarie e contestate), integrata nel programma di stazioni di Eliot Noyes. | La **«o» rossa**: richiamo alle forme circolari delle stazioni, guida alla pronuncia, elemento memorabile. | Il modello di riferimento per «stabile con un accento»: l'accento ha una ragione funzionale, non solo estetica. | Ripetere letteralmente la «o» colorata: «soli» contiene una «o» e la soluzione sarebbe derivativa. Inoltre una «o» isolata come monogramma ricade nel cliché «lettera nel cerchio». | [18][19] |
| B5 | **Citi** (Paula Scher, Pentagram, 1998) | Wordmark + arco. | Wordmark «citi» minuscolo con un arco rosso sopra le «t», nato da un primo schizzo. La pagina Pentagram conferma l'arco e il contesto (fusione Citicorp-Travelers, 1998). Lo schizzo su tovagliolo e il richiamo all'ombrello Travelers vengono da fonti secondarie. | L'**arco** che unisce due lettere. | Un tratto che collega lettere esistenti, invece di un simbolo aggiunto. «soli» ha due aste verticali vicine («l», «i») che potrebbero accoglierlo. | L'arco/ombrello è ormai legato a Citi. Anche i tratti di collegamento in colore acceso sono facilmente datati. | [27][28] |
| B6 | **Order** (Jesse Reed, Hamish Smyth, 2017) | Wordmark. | Studio indipendente fondato da due ex Pentagram (brand identity, editoria, segnaletica). Payoff «Everything is in order», «We make useful work that lasts». La pagina ufficiale non descrive il logo. | Non verificato: il punto finale compare solo nell'URL LinkedIn. | Il nome come manifesto di metodo: un marchio sobrio legato a un principio di lavoro. | Non usare questa voce come riferimento formale finché il logo non è verificato su fonte primaria. | [25] |
| B7 | **Edenspiekermann** | Wordmark minuscolo con segno finale. | Il nome appare come «edenspiekermann_», con un underscore finale, nel profilo aziendale (fonte non aperta, solo risultato di ricerca). La motivazione non è documentata. | L'**underscore**. | Un segno tipografico in coda al nome funziona come firma. | L'underscore è un segno da terminale/codice, cioè un cliché tecnico per un designer-sviluppatore. È da evitare per «soli». | [26] |

---

## C. Monogrammi derivati dal wordmark

| # | Caso | Metodo di derivazione | Cosa imparare [I] | Cosa evitare [I] | Fonti |
|---|---|---|---|---|---|
| C1 | **Google «G»** (2015) | La G è «directly derived from the logotype G»: stessa lettera del wordmark, tratti più pesanti per la leggibilità in piccolo, griglia condivisa con le icone di prodotto, correzione ottica dell'«overbite» dove la curva incontra la traversa. | Il metodo canonico: **prendi la lettera del wordmark, poi correggila per la scala piccola** (peso, ottica, griglia). | Copiare la segmentazione a colori: dipende da una palette multicolore che «soli» non ha. | [29] |
| C2 | **Hyphen** (Pentagram) | Si isola la **traversa della H**, che somiglia a un trattino (hyphen). Diventa un'unità grafica riusabile, applicata al carattere Gza per un alfabeto stencil e usata anche nell'interfaccia (scrollbar, header). Accento verde neon usato con parsimonia. | Il simbolo nasce da un **dettaglio** della lettera, non dalla lettera intera. Diventa anche un elemento del sistema UI: rilevante per un design system. | Un alfabeto stencil intero: è fuori scala, e lo stencil ha connotazioni industriali. | [30] |
| C3 | **MIT Media Lab** (Pentagram) | Monogramma «ML» costruito su una **griglia 7×7**, ereditata dal logo del 25° anniversario di Richard The. La stessa griglia genera i glifi dei 23 gruppi di ricerca. Il sistema è sostenuto da Helvetica. | Una **griglia di costruzione unica** per wordmark e monogramma garantisce la parentela, e la griglia diventa documentazione (utile in un DS). | Un monogramma troppo modulare/pixel sembra «generato dal codice», vicino al cliché tech. | [31] |
| C4 | **Conran and Partners** (DutchScot) | Il monogramma è una «stenografia» del wordmark: le tre componenti condensano il nome e l'angolo della P si riflette nella composizione. Molte esplorazioni tipografiche, poi ritorno a una delle prime versioni. | Derivare da un **angolo o un tratto** del wordmark, non solo dalle iniziali. Le prime idee vanno conservate e rivalutate. | (vedi B3) | [23][24] |
| C5 | **Medium** (Collins, 2020) | Il wordmark è ridisegnato restando vicino al precedente: linee più morbide, spaziatura più stretta, lettere personalizzate. Il simbolo separato è un cerchio con due ellissi, la seconda più sottile, dall'ellissi «...». Il simbolo può sostituire il wordmark negli articoli. | Il simbolo **compatto** prende il posto del wordmark dove il brand deve farsi da parte: è il ruolo del monogramma autonomo di «soli» (favicon, avatar). | Un simbolo *non* derivato dal wordmark (concetto separato): il brief chiede derivazione. Le versioni 2015-2017 (Stag, poi Noe Display, PSY/OPS) sono documentate solo da fonti secondarie (la pagina medium.design è risultata non accessibile). | [33][34][35] |
| C6 | **Ludwig Seufert** (Pentagram) | Monogramma ispirato al linguaggio delle giunzioni di falegnameria, come «timbro» di qualità e precisione. È una scorciatoia per un nome difficile per i non germanofoni. La pagina non descrive la costruzione. | Il monogramma come **timbro di precisione** si lega all'attributo «preciso». La metafora (la giunzione) sta nel *modo di costruire*, non in un'immagine. | — | [32] |
| C7 | **Netflix «N»** (2016) | La N è presentata da Netflix come icona *compagna* del wordmark, non sostitutiva. Una fonte dice che è stata disegnata da zero, non estratta dal logo. L'attribuzione a Gretel è contestata. | Caso limite: se la lettera viene ridisegnata da capo serve comunque una parentela visiva (colore, piega) col wordmark. | Le fonti sono secondarie e discordanti: non usarlo come riferimento di metodo. | [37] |

### Note di metodo (sintesi della sezione C) [I]

1. **Partire dal wordmark, non dal simbolo.** Google, Conran e Hyphen derivano il simbolo da un elemento già presente nel logotipo. Per «soli» il wordmark va fissato prima e il monogramma estratto dopo.
2. **Il monogramma va ricorretto, non solo ritagliato.** Google appesantisce i tratti e corregge l'ottica per la scala piccola. IBM ispessisce le barre nere per compensazione ottica [16]. Il monogramma di «soli» richiede una versione disegnata per 16-32 px, non un ritaglio.
3. **Una griglia o un angolo comune è il "DNA".** Lo sono la griglia 7×7 per MIT Media Lab e l'angolo della P per Conran. Va scelto un parametro di costruzione (angolo di taglio, raggio, spessore) e documentato.
4. **Derivare da un dettaglio, non dall'iniziale nel cerchio.** La traversa della H e l'angolo della P sono dettagli. La «s» dentro un cerchio è il cliché escluso dal brief.
5. **Conservare le prime idee.** DutchScot è tornata a una delle prime versioni: in F2 conviene archiviare tutti gli schizzi.

---

## Spazio libero: dove «soli» può differenziarsi [I]

Tutto questo paragrafo è inferenza [I].

- **[I] Accento *dentro* il wordmark, non simbolo accanto.** Nessun DS analizzato mette l'identità in un dettaglio tipografico del nome. Tutti usano un simbolo separato (sezione A). Un wordmark «soli» con un solo accento interno sarebbe già distinto dal settore.
- **[I] Il punto della «i» come candidato naturale.** «soli» in minuscolo ha un solo segno diacritico: il punto della «i». Un accento lì (forma, posizione, colore o taglio) segue la logica Mobil/LoveFrom: un solo elemento, motivato, in una scritta sobria. Rischio: il punto colorato è molto usato. Serve una forma specifica (non un cerchio pieno colorato) o una ragione di costruzione (es. il punto ripete l'angolo di taglio della «s»).
- **[I] La coppia «li» come luogo di un legame.** Le due aste verticali vicine permettono un legame, una legatura o una traversa condivisa (logica Citi/Hyphen) senza aggiungere simboli. Va verificata la leggibilità: «li» rischia di leggersi «u» o «h» se legato male (vedi `misreading.md`).
- **[I] La «o» va trattata con cautela.** È l'accento più ovvio (Mobil), quindi derivativo. Isolata come monogramma diventa «lettera nel cerchio», cliché esplicitamente escluso.
- **[I] Monogramma derivato da un dettaglio, non dall'iniziale.** Il monogramma autonomo può nascere dall'accento stesso (il segno della «i», il legame «li», un taglio della «s»), come la traversa di Hyphen. Così wordmark e monogramma condividono il DNA senza che il monogramma sia «una s in un quadrato».
- **[I] Monocromo + un solo colore d'accento.** Il settore oscilla tra monocromo puro (Vercel, GitHub) e gradienti (Chakra, Ant). Un sistema monocromo con un solo colore riservato all'accento (logica Mobil, Hyphen con il verde neon «usato con parsimonia») sta nel mezzo, è riconoscibile ed evita i gradienti.
- **[I] Wordmark con un minimo di carattere umano.** Il settore usa grotesk neutri (Geist, sans regolari). Un minimo intervento su 1-2 glifi (terminali, taglio, contrasto leggero) dà la parte «personale e curiosa» senza perdere «solido e preciso». È lo spazio tra il Geist di Vercel e il Baskerville rivisitato di LoveFrom.
- **[I] Distanza da Solid e shadcn.** Due tratti diagonali (shadcn), sheen o colori Solid e l'abbreviazione «Solid» vanno evitati: SoliDS è costruito su shadcn e ha un nome vicino a SolidJS, quindi ogni somiglianza sembrerebbe derivata.
- **[I] La griglia come documentazione.** Per un designer-sviluppatore con un DS, pubblicare la griglia e i parametri di costruzione (logica MIT Media Lab) è coerente con «preciso» e diventa contenuto del DS stesso.

---

## Fonti

Data di accesso per tutte: 2026-12-03. «Letta: sì» = pagina aperta e letta (o markup SVG/sorgente letto). «Parziale» = pagina aperta ma contenuto incompleto (paywall, testo troncato, nessuna descrizione del logo). «No» = citata solo da risultato di ricerca o non accessibile.

1. https://brand.github.com/foundations/logo — letta: sì
2. https://primer.style/ — letta: sì (markup Octicon `mark-github`)
3. https://vercel.com/geist/brands — letta: sì
4. https://basement.studio/post/scaling-vercel-years-of-building-refining-and-elevating — letta: sì
5. https://tailwindcss.com/brand — letta: sì
6. https://www.solidjs.com/media — letta: sì
7. https://www.radix-ui.com — letta: sì (markup SVG del logo)
8. https://atlassian.design — letta: sì (markup SVG del lockup)
9. https://www.atlassian.com/blog/announcements/our-journey-to-a-reimagined-visual-system — letta: sì (non descrive il logo)
10. https://chakra-ui.com — letta: sì (markup SVG del logo)
11. https://ant.design e https://gw.alipayobjects.com/zos/rmsportal/KDpgvguMpGfqaHPjicRK.svg — letta: parziale (SVG ufficiale, prime righe)
12. https://raw.githubusercontent.com/shadcn-ui/ui/main/apps/v4/components/icons.tsx — letta: sì (sorgente del logo)
13. https://commons.wikimedia.org/wiki/File:Google_Material_Design_Logo.svg — letta: sì (solo metadati)
14. https://carbondesignsystem.com/ — letta: sì (nessun logo Carbon proprio)
15. https://www.ibm.com/history/logo — letta: no (risultato di ricerca)
16. https://ibm.com/design/language/ibm-logos/8-bar — letta: no (risultato di ricerca; l'URL alternativo https://www.ibm.com/design/language/logos/8-bar/ ha dato 404)
17. https://polaris-react.shopify.com — letta: sì (nessun marchio Polaris identificato)
18. https://www.logodesignlove.com/mobil-logo — letta: sì
19. https://www.logohistories.com/p/mobil-logo-history-1966-tom-geismar — letta: parziale (paywall)
20. https://wallpaper.com/design/jony-ive-and-marc-newson-lovefrom-unveils-official-website — letta: sì
21. https://www.wallpaper.com/design-interiors/corporate-design-branding/lovefrom-serif-a-modern-interpretation-of-baskerville-created-by-jony-ives-lovefrom — letta: no (risultato di ricerca)
22. https://museeyslparis.com/en/biography/cassandre — letta: sì
23. https://the-brandidentity.com/project/dutchscot-create-an-ingenious-identity-for-the-iconic-architecture-practice-conran-and-partners — letta: sì
24. https://www.typeroom.eu/dutchscot-x-conran-and-partners-typographic-bespoke-monogram — letta: sì
25. https://order.design/profile — letta: sì (non descrive il logo)
26. https://webcf.waybackmachine.org/web/20241005102304/https://downloads.contentful.com/o06ozhx2fo52/4PFnzoDbaEecU2UkgWiGuo/6d0999e712540da462134d172f7be621/ES_Company-Profile_EN_161122.pdf — letta: no (risultato di ricerca)
27. https://pentagram.com/work/citibank/story — letta: sì (conferma l'arco, non lo schizzo)
28. https://www.creativebloq.com/features/paula-scher-logo-sketches — letta: parziale (testo troncato)
29. https://design.google/library/evolving-google-identity/ — letta: sì
30. https://pentagram.com/work/hyphen/story — letta: sì
31. https://pentagram.com/work/mit-media-lab/story — letta: sì
32. https://pentagram.com/work/ludwig-seufert/story — letta: sì
33. https://www.itsnicethat.com/news/collins-medium-rebrand-graphic-design-191020 — letta: sì
34. https://medium.design/about-mediums-new-ish-logo-458885b2d8ab — letta: no (HTTP 403)
35. https://fontsinuse.com/uses/18899/medium-com-2017 — letta: no (risultato di ricerca)
36. https://raggededge.com/work/wise/ — letta: no (risultato di ricerca; Wise «fast flag» rafforzato come icona autonoma, 2023. Non inserito in tabella perché non verificato)
37. https://gretelny.com/netflix — letta: no (risultato di ricerca; le fonti secondarie sono discordanti)
38. https://www.cghnyc.com/work/mobil — letta: no (HTTP 404)
39. https://m3.material.io — letta: sì (nessuna descrizione del logo)
