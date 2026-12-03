---
title: Logotipo, wordmark e tipografia nel logo — base di conoscenza verificata
source: Google Fonts Knowledge (lezioni di Tom Muller ed Elliot Jay Stocks, glossario; letto dal sorgente CC BY-SA su GitHub google/fonts), Butterick's Practical Typography (letterspacing, kerning, all caps), PRINT Magazine (Sagi Haviv, "When to Wordmark?"), OH no Type Co. ("Type to Logotype"), SIL OFL FAQ, MyFonts FAQ, Klim Type Foundry (Desktop Font Licence + FAQ), Pentagram (Mastercard), Google Design ("Evolving the Google Identity"), Scale brand guidelines
date: 2026-12-03
type: research-report
---

# Logotipo, wordmark e tipografia nel logo — base di conoscenza verificata

Ambito: solo la parte tipografica del logo. Copre la scelta tra font e lettering custom, la modifica di un font esistente, crenatura (kerning) e spaziatura (tracking), maiuscole e minuscole, peso, taglie ottiche, relazione tra simbolo e logotipo (lockup), conversione in tracciati, coerenza con la tipografia del prodotto e licenze dei font. Colori, forma del simbolo e altri aspetti del logo sono coperti da altri report.

Contesto SoliDS: marchio personale "soli", libreria React. Il logo attuale ha la scritta "Soli" sotto un simbolo, cioè un lockup verticale.

## Sintesi

1. **Un logotipo non è "il nome scritto in un font".** È una composizione fissa del nome: può essere un font usato con kerning custom, un font con contorni modificati, oppure lettering interamente su misura [2]. Anche dove un font esistente basta, di solito si personalizzano le lettere per ottenere qualcosa di unico e "ownable" [1].
2. **Partire da un font esistente è un approccio professionale legittimo.** Tom Muller, designer di identità, scrive di aver abbandonato l'idea che ogni logo richieda un carattere bespoke: "*how* you use type to create something unique is more important than starting with a unique typeface" [1]. OH no Type dice la stessa cosa dal lato del type designer ("type is not clip art"): il font è materia prima da modificare [13].
3. **Ogni intervento deve avere una ragione.** Secondo Sagi Haviv (Chermayeff & Geismar & Haviv), un intervento tipografico sul logotipo "has to make sense conceptually and be appropriate to the desired personality" [12]. Muller ha scartato una legatura (ligature) U-N perché rompeva l'equilibrio e "there's really no strong conceptual reason" per tenerla [1]. OH no Type definisce "lazy" l'arrotondamento casuale di pochi angoli [13].
4. **Il logo è l'unico caso in cui il kerning manuale è davvero indicato.** Per il testo corrente il kerning del font basta [3][10]. Fa eccezione il logo, dove poche lettere stanno isolate dal resto del carattere e possono richiedere "subtle and careful kerning to harmonize them" [3]. Il glossario di Google Fonts cita esplicitamente il "custom kern by the end user, such as in logo creation" [6].
5. **Il tracking dipende dalla taglia.** Alle taglie display giova un leggero tracking negativo; il testo molto piccolo e il maiuscolo vogliono tracking positivo [4][6][9]. Butterick suggerisce dal 5 al 12% in più per maiuscolo e maiuscoletto, e niente letterspacing sul minuscolo grande [9]. Lo spazio tra le lettere va stretto più in fretta di quanto cresca il corpo [4].
6. **Maiuscolo o minuscolo, e il peso, sono scelte di personalità.** Beko è passata da un maiuscolo pesante al minuscolo per sembrare più accessibile e giovane [12]. Mastercard ha reso minuscola la "c" per segnalare il passaggio dal "card" al digitale [20]. Il maiuscolo funziona per testi brevi ma va spaziato [8][11].
7. **Il logo moderno è un sistema scomponibile.** Si progettano lockup orizzontale e verticale, il simbolo da solo e il logotipo da solo, tutti coerenti [1][2][19]. Nell'esempio di Muller il lockup orizzontale è il "master logo"; il verticale e il simbolo sono più iconici [1].
8. **Il logotipo e il carattere del prodotto devono essere imparentati ma distinti.** Product Sans è stato disegnato per affiancare il logo Google nei lockup di prodotto [21]. Nel logotipo Mastercard ogni lettera contiene una porzione di cerchio, in eco al simbolo [20].
9. **Le licenze sono il vincolo più spesso sottovalutato.** La SIL OFL consente esplicitamente di creare loghi dai contorni dei glifi, e l'artwork resta di chi lo crea [14]. I font commerciali richiedono almeno una licenza Desktop [15], e l'EULA può limitare la modifica: Klim permette di convertire in tracciati e modificare "a restricted set of letters" per il logo, ma non il file del font [16][17].

## 1. Terminologia: logo, logomark, logotipo, wordmark

- Un **logo** è "a unique combination of elements—usually graphics and type—that creates a reproducible and recognizable design". A seconda del contesto, gli elementi possono esistere anche da soli [2].
- Il **logomark** è l'elemento grafico (simbolo o icona). Il **logotipo**, chiamato anche wordmark se è una sola parola, è "a specific lockup of the brand's name" [2].
- Il logotipo può essere costruito in tre modi [2]:
  - (a) un font composto con cura, per esempio con kerning custom;
  - (b) una versione alterata del font, che "actually changes the letterforms' outlines";
  - (c) "a completely bespoke piece of lettering".
- Nell'esempio del glossario, il logotipo usato senza simbolo ha una disposizione diversa da quella del logo completo. I diacritici personalizzati restano: "this is not merely the brand name typed out in that font" [2].
- **Bespoke/custom type** è un carattere commissionato, di solito come carattere di marca e non pubblico. Può essere disegnato da zero oppure essere un adattamento di un carattere esistente. Il costo comprende il design più una licenza dedicata [8].

## 2. Quando basta il wordmark e quando serve un simbolo

- Lo studio di Haviv sviluppa un simbolo solo "when there is a compelling strategic reason to do so". Altrimenti "it is always a better idea to start with putting the emphasis on the name" [12].
- La ragione: ogni nuovo elemento visivo "has to be learned first in order to be established", e "people are generally willing to learn as little as possible" [12].
- I casi in cui Haviv giustifica un simbolo sono due: nomi lunghi (Chase) e organizzazioni con molte divisioni (Smithsonian). Un wordmark con un dettaglio distintivo, come la "O" rossa di Mobil, può bastare [12].
- Il wordmark facilita anche le ricerche di marchio. Se il cliente possiede già il nome, un nuovo logotipo di solito non richiede di registrare un elemento nuovo [12].
- Muller osserva che oggi il logomark è diventato "a vital part of any visual identity toolkit". Il logo deve funzionare come icona di app, avatar, su TV e su cartelloni, e "Gone are the days when a logo was only presented in one static lockup" [1].
- Le due posizioni non si contraddicono: Haviv parla dell'opportunità strategica, Muller delle esigenze di formato. Vedi la sezione Contraddizioni.

## 3. Scelta del carattere vs lettering custom vs modifica

### 3.1 Scegliere il carattere

- La checklist di Google Fonts Knowledge per scegliere un carattere chiede di verificare [7]:
  - personalità adatta al progetto;
  - design completo: lingue supportate, dettagli leggibili, pesi e stili, glifi alternativi, larghezze, taglie ottiche;
  - file affidabili e ben spaziati, con dati di kerning;
  - licenza appropriata.
- Per un logo bastano anche un set di glifi ridotto e un solo peso [7]. Il set ridotto "soon fall[s] apart" però se lo stesso carattere deve comporre anche il testo del prodotto [7].
- Va controllato che "I", "l" e "1" siano distinguibili (omoglifi), soprattutto nei sans serif [7]. Inferenza: per "soli" la "l" e la "i" sono adiacenti, quindi conta la loro distinzione nel carattere scelto.
- Muller raccomanda di valutare i caratteri durante tutto lo schizzo, non dopo: "Your design and type choices need to work in tandem" [1].
- Anche un dettaglio come la "a" a uno o due piani "can make all the difference" sulla percezione del marchio [1].

### 3.2 Il processo di Muller (caso LUNA 2035) [1]

1. Scrivere un brief che delimiti il lavoro.
2. Fare schizzi a mano: sono più veloci di qualsiasi app, e Muller dice di aver avuto loghi approvati sulla base del solo schizzo.
3. Fare ricerca tipografica in parallelo agli schizzi, poi restringere la rosa (nel caso: Rubik Mono One, Goldman, poi Inter Tight).
4. Vettorializzare in Illustrator, Affinity, Figma o Sketch.
5. Personalizzare poche lettere. Nel caso: "U" e "A" rese più geometriche e barra della "A" rimossa.
6. Scartare le idee che rompono l'equilibrio visivo, anche se erano belle in schizzo (la legatura U-N).
7. Integrare il simbolo nella lettera che ha più senso concettuale. Il logo completo si riduce così al marchio "A".
8. Produrre lockup orizzontali e verticali, con e senza testo di supporto, e testarli a varie taglie e su vari supporti.

### 3.3 Modifiche tipiche a un font esistente (OH no Type) [13]

- **Angoli**: se si arrotondano, va fatto con una logica oppure su tutti ("either find some logic, or just round everything!").
- **Grazie e terminali**: modificarli rinnova una struttura nota. Spesso basta "deleting points".
- **Spaziatura e proporzioni**: il logotipo funziona come un "brick" compatto. Si stringe la spaziatura e si accorciano ascendenti e discendenti ("It's amazing how short they can become without hurting the legibility"). Nell'esempio Covik Sans Black c'è anche una maiuscola leggermente rimpicciolita.
- **Legature**: vanno usate per ridurre i vuoti, non per esibizione. L'esempio è una legatura r-a quasi invisibile.
- **Sostituzione di glifi**: le maiuscole tollerano forme alternative che restano leggibili.
- Haviv aggiunge il caso Barneys New York: tolto l'apostrofo e allineate N e Y per formare un "NY" nascosto. La spaziatura e la punteggiatura sono leve progettuali [12].
- Pentagram per Mastercard ha usato FF Mark con lettere arrotondate che "each contain a portion of the circle (even "m" and "t")", derivate dalla geometria del simbolo [20].

## 4. Crenatura (kerning) ottica manuale

- **Definizioni.** Il kerning è "the manual adjustment of the spacing between two specific glyphs". Un kerning pair è la stessa regolazione decisa dal type designer e salvata nel font. Il tracking invece agisce su tutto il testo [5].
- I font moderni usano il class kerning: le lettere con forme simili vengono regolate in gruppo [5].
- **Regola generale.** Per il testo il kerning manuale serve raramente, grazie al lavoro dei type designer [3]. Butterick: "For professional typographers, this is a mandatory skill, but for everyone else, the built-in kerning is just fine" [10]. In ogni caso il kerning del font va sempre attivato [10].
- **Eccezione logo.** Il kerning custom serve se il font non è ben spaziato, oppure "if we're creating a logo and want to ensure a particular lockup". Anche con un font ben spaziato, quando poche lettere stanno isolate "unsupported by the rest of the typeface", possono servire regolazioni "subtle and careful" [3].
- **Metrico vs ottico.** Nelle app Adobe "metrics" usa i kerning pair del font, mentre "optical" è l'auto-kerning dell'applicazione [3]. Inferenza: per un logotipo conviene partire da "metrics", che rispetta il lavoro del type designer, e correggere a mano solo le coppie che lo richiedono.
- **Allenamento.** Google Fonts consiglia il gioco Kerntype (type.method.ac): "there are no definitive rules", ma kerning buono e cattivo diventano più facili da riconoscere con la pratica [3].
- **Overshoot.** Le forme tonde e appuntite ("o", apice della "A") sporgono oltre baseline, altezza x e altezza delle maiuscole. L'obiettivo è creare "the optical illusion that all letterforms are aligned" [8]. Inferenza: lo stesso principio vale quando si allinea un simbolo tondo al logotipo (sezione 7).
- **Legature e tracking.** Il software può disattivare le legature quando si applica kerning o tracking [6]. Con tracking aperto conviene togliere le legature, perché non si può spaziare dentro un glifo legato [4].

## 5. Spaziatura (tracking) alle diverse taglie

- Il tracking "should be approached with a great deal of caution" perché va contro le intenzioni del type designer: "Track carefully or not at all" [4].
- Le tre regole di Google Fonts Knowledge [4]:
  1. tracking più aperto per maiuscolo e maiuscoletto, soprattutto a taglie piccole;
  2. mai tracking troppo largo ("Don't make the user think about the word they're reading");
  3. le taglie display beneficiano di un po' di tracking negativo, il testo molto piccolo di tracking positivo.
- Il tracking negativo "is usually not encouraged unless the type is being set at very large (i.e., display) sizes" [6].
- Per testi di dimensioni diverse è necessario *cambiare* il tracking perché sembrino uguali. Il passo cita Marcin Wichary, "type is aligned when it feels aligned": a 50px serve -30, a 500px -60, perché "Letter spacing gets tighter much faster than the font size gets bigger" [4]. La fonte originale di Wichary (Medium) non è stata aperta (403): la citazione è riportata da [4].
- **Butterick** [9]:
  - maiuscolo e maiuscoletto: +5–12% di letterspacing (in CSS da 0.05em a 0.12em), "particularly important at small sizes";
  - minuscolo: di norma niente letterspacing. Fanno eccezione il testo sotto i 9 pt, dove se ne aggiunge, e le taglie grandi come i titoli, dove lo si toglie;
  - "avoid the common error of spreading letters too far apart";
  - i valori "are not absolute limits—use your judgment".
- **Maiuscolo.** Va bene per testi più brevi di una riga e va sempre spaziato [11]. Google Fonts aggiunge che "QUIET" grande non richiede tracking, mentre "LOUD" piccolo sì [8].
- **Taglie ottiche.** Le varianti per testo piccolo hanno meno contrasto, spaziatura più aperta, x-height più alta e lettere più larghe. Le varianti display hanno spaziatura più stretta e dettagli più raffinati [7][8]. Un font variabile con asse `opsz` copre l'intervallo con continuità [7].
- Inferenza per il logo: un logotipo che deve funzionare sia grande (hero) sia piccolo (header, favicon con testo) può richiedere due master di spaziatura, uno "display" più stretto e uno "small" più aperto. È la stessa logica delle taglie ottiche, applicata al logotipo come asset. Nessuna fonte letta prescrive esplicitamente versioni del logotipo per taglia. Google dichiara solo di aver testato il proprio logotipo "exhaustively at various sizes and weights" e di aver dato al "G" più peso per le taglie piccole [21].

## 6. Maiuscole/minuscole e peso

- Il minuscolo comunica accessibilità e informalità. Beko è passata da "bulky all-caps" al minuscolo per segnalare "approachability and youth" [12]. La "c" minuscola di Mastercard segnala il passaggio al digitale e allinea i nomi dei prodotti (Masterpass) [20].
- Il maiuscolo è meno leggibile in testi lunghi perché forma un contorno rettangolare uniforme. Per parole brevi va bene, con letterspacing [11].
- Hearst ha adottato un wordmark "bold, widely spaced". Le divisioni sono composte in Garamond Italic minuscolo, quindi peso e spaziatura servono anche a costruire la gerarchia tra marca madre e sotto-marche [12].
- Il peso va scelto pensando alle taglie piccole: Google ha appesantito il "G" per questo [21]. Nell'esempio LUNA il peso è stato scelto confrontando l'intera gamma da bold a thin [1].
- Inferenza: "Soli" (maiuscola iniziale) e "soli" (tutto minuscolo) danno toni diversi. Il minuscolo è coerente con il nome del pacchetto `@soli92/solids` e con un tono personale. Con "Soli" la S è l'unica maiuscola, quindi diventa il carattere che domina la composizione. È una decisione di brand da prendere esplicitamente; le fonti non la risolvono.

## 7. Relazione simbolo–logotipo (lockup)

- Il logo va pensato scomponibile: "a successful logo is one that can be pulled apart into its single components and reconfigured in different ways without ever losing its essence and character" [1].
- Muller crea lockup orizzontali e verticali, con e senza testo di supporto. Considera l'orizzontale il "master logo" perché contiene tutto il messaggio; verticale e simbolo sono "more iconic" per oggetti e avatar [1].
- Nel glossario di Google Fonts, il logomark isolato è "suitable for use on social media avatars" [2].
- **Unità di misura derivata dal logotipo** (Scale, esempio reale di guidelines) [19]:
  - l'unità "e" è l'altezza della "e" minuscola del wordmark;
  - lo spazio di rispetto (clear space) è almeno 1e su tutti i lati;
  - nei co-branding, distanze e altezze dei divisori sono multipli di e (3e e 5e; divisori alti 2e e 3e);
  - nell'avatar il simbolo occupa il 50% del canvas;
  - simbolo e wordmark formano un lockup "fixed-proportion": l'orizzontale è il default, il verticale serve per spazi quadrati o vincolati;
  - il simbolo da solo si usa solo in casi limitati (taglie piccole, icone di sistema, avatar, favicon);
  - "every lockup needs an optical-balance check", e la composizione va centrata "with optical adjustment as needed".
- **Allineamento ottico.** Gli overshoot esistono perché le forme tonde sembrano più piccole se allineate matematicamente [8]. Google ha "optically refined" il cerchio del G per evitare un "overbite" [21]. Inferenza: il simbolo va allineato e dimensionato a occhio rispetto ad altezza delle maiuscole, x-height e baseline del logotipo, non solo con il bounding box.
- **Geometria condivisa.** Il logotipo Mastercard riprende il cerchio del simbolo [20]. Il G di Google deriva dal "G" del logotipo e usa la stessa griglia dell'iconografia di prodotto [21].
- I rapporti numerici precisi tra simbolo e logotipo (per esempio "simbolo = 1,2 × altezza delle maiuscole") sono apparsi solo in fonti divulgative di bassa autorevolezza, non verificate, e non sono riportati come regola. Le guidelines lette usano un'unità interna al logotipo (Scale) ma non pubblicano un rapporto universale.

## 8. Conversione in tracciati e consegna

- Muller vettorializza gli schizzi e lavora sui contorni delle lettere in Illustrator o equivalenti [1]. La modifica dei contorni ("changes the letterforms' outlines") è uno dei modi canonici di costruire un logotipo [2].
- **OFL.** È permesso creare loghi "based on their outlines", e "You remain the author and copyright holder" dell'artwork [14]. L'estrazione di font incorporati da documenti è invece "strongly discourage[d]" [14].
- **Klim (commerciale).** "You may create outline artworks based upon the Fonts" [16]. Per il logo si può "convert a restricted set of letters to outlines and modify these" ma "not modify the full font file" [17]. Sono vietati la manipolazione del font con programmi di font editing e la creazione di versioni derivate o sostitutive [16].
- **Adobe Fonts** (letto solo come estratto da motore di ricerca, pagina 403). Il testo convertito in tracciati o rasterizzato si può modificare, e l'immagine risultante si può registrare come marchio. Non si può però creare software font da quei tracciati, e il carattere in sé non diventa marchio del cliente [18].
- Inferenza operativa: il master del logotipo si consegna in tracciati (SVG/PDF), così il logo non dipende dal font installato e non distribuisce il file del font. Il font resta solo nel file sorgente di lavoro, coperto dalla licenza.

## 9. Coerenza con la tipografia del prodotto / design system

- Product Sans è nato per "complement the logo in product lockups and supporting identity materials". Il logotipo resta distinto dai nomi dei prodotti, ma i due sono imparentati per geometria [21].
- Per i caratteri secondari Google Fonts Knowledge raccomanda "a suitable balance between distinction and harmony" (Jason Santa Maria) [7].
- Muller sceglie Inter Tight per il logotipo e un monospaziato (Azeret Mono) per dati e testo di supporto, scelto perché "pairs really nicely" [1]. Inter Tight è la variante di Inter con spaziatura più stretta per l'uso display [1] (vedi anche la scheda Google Fonts citata in [1]).
- Inferenza per SoliDS: ci sono due strade. (a) Il logotipo deriva dal carattere display o heading del design system, modificato. Così logo e UI sono imparentati e il logotipo resta "ownable" grazie alle modifiche. (b) Il logotipo ha un lettering proprio e il design system lo affianca con un carattere in rapporto di "distinction and harmony". In entrambi i casi il logotipo esce dal design system come asset in tracciati, non come testo vivo.

## 10. Licenze dei font per uso nel logo

| Aspetto | OFL (es. Google Fonts) | Commerciale (MyFonts/Klim, esempi letti) |
|---|---|---|
| Uso nel logo | Sì, esplicito [14] | Licenza Desktop come minimo [15]; Klim elenca logo e logotipi tra gli usi autorizzati [16] |
| Proprietà dell'artwork | Resta all'autore, non soggetto a OFL [14] | Le opere originali create con il font non rientrano nella clausola marchi di Klim [16] |
| Modifica delle lettere nel logo | Consentita sull'artwork; i font modificati non possono usare il Reserved Font Name [14] | Klim: solo un set limitato di lettere convertite in tracciati, mai il file del font [17] |
| Clausole da cercare nell'EULA | — | MyFonts: "review the listing foundry's Desktop EULA as some restrictions may apply" [15] |
| Terzi o clienti | — | Klim: l'agenzia deve segnalare la licenza all'utente finale [16]. Adobe: il cliente che deve modificare il testo vivo ha bisogno di una propria licenza [18] |

- Google Fonts Knowledge sulle licenze [7][8]:
  - ogni font ha una licenza, e usarlo implica accettarla;
  - le licenze desktop, web, app ed ebook spesso differiscono;
  - il prezzo per "a personal logo" può differire da quello per un grande sito.
- Le foundry rispondono di solito volentieri alle domande sulla licenza. La maggior parte dei font open source usa la SIL OFL, che ha una FAQ estesa [8].
- Il glossario precisa che non si tratta di consulenza legale [8].
- **OFL e marchi**: la OFL non concede diritti di marchio, e i marchi "work alongside the OFL" [14].

## Indicazioni operative per un protocollo di creazione logo

Legenda: **[F]** = dalla fonte (con riferimento); **[I]** = inferenza dell'autore del report.

### A. Decisioni preliminari
- [ ] **[F]** Scrivere un brief che delimiti obiettivo e personalità [1].
- [ ] **[F]** Valutare se il simbolo ha una ragione strategica oppure se basta il nome [12]. **[I]** Per SoliDS il simbolo è già esistente e serve come icona, favicon e avatar della libreria, quindi è giustificato dai formati [1].
- [ ] **[I]** Decidere esplicitamente la grafia: "Soli" o "soli". Il minuscolo segnala informalità e approccio digitale [12][20].

### B. Carattere
- [ ] **[F]** Fare schizzi a mano e ricerca tipografica in parallelo, non in sequenza [1].
- [ ] **[F]** Passare la checklist sul carattere: personalità, completezza, spaziatura e kerning dei file, licenza [7].
- [ ] **[F]** Verificare la distinzione tra "l", "i", "I" e "1" [7]. **[I]** È critica per "soli".
- [ ] **[I]** Preferire un carattere del design system, oppure uno in rapporto di "distinction and harmony" con esso [7][21].
- [ ] **[F]** Se servono più taglie, preferire caratteri con taglie ottiche o asse `opsz` [7][8].

### C. Personalizzazione
- [ ] **[F]** Ogni modifica deve avere una ragione concettuale. Niente arrotondamenti casuali né legature gratuite [12][13][1].
- [ ] **[F]** Considerare spaziatura più stretta e ascendenti/discendenti accorciati per un blocco compatto [13].
- [ ] **[F]** Valutare di far derivare dettagli delle lettere dalla geometria del simbolo, come Mastercard [20] e Google [21].
- [ ] **[F]** Scartare le idee che rompono l'equilibrio, anche se piacevano in schizzo [1].

### D. Spaziatura e kerning
- [ ] **[F]** Partire dal kerning metrico del font e correggere a mano solo le coppie del logotipo [3].
- [ ] **[F]** Alle taglie grandi stringere il tracking del minuscolo o lasciarlo a zero. Al maiuscolo aggiungere tracking (+5–12% secondo Butterick) [4][9].
- [ ] **[F]** Mai tracking troppo largo [4][9].
- [ ] **[F]** Disattivare le legature se si apre il tracking [4][6].
- [ ] **[I]** Valutare a occhio le aree bianche tra le coppie (s-o, o-l, l-i in "soli"), non le distanze numeriche [3][4].
- [ ] **[I]** Valutare due master di spaziatura (display/small) se il logotipo va usato sotto circa 24px. Va validato con test a taglia reale [4][21].

### E. Lockup simbolo–logotipo
- [ ] **[F]** Produrre almeno lockup orizzontale, lockup verticale, simbolo da solo e logotipo da solo [1][2][19].
- [ ] **[F]** Definire un'unità di misura interna al logotipo (per esempio x-height o altezza della "o") per clear space e distanze [19].
- [ ] **[F]** Fissare le proporzioni del lockup e non alterarle [19].
- [ ] **[F]** Fare un controllo di equilibrio ottico a ogni lockup [19]. **[I]** Applicare l'overshoot e la compensazione ottica del simbolo rispetto a baseline e x-height [8][21].
- [ ] **[F]** Definire quando il simbolo va da solo (taglie piccole, favicon, avatar) e quando no [19].
- [ ] **[I]** Per l'attuale "Soli sotto il simbolo" (verticale), aggiungere una variante orizzontale per header e navbar dove lo spazio verticale è scarso [1][19].

### F. Consegna
- [ ] **[F]** Testare il logotipo a varie taglie e pesi in contesti reali [1][21].
- [ ] **[I]** Consegnare il master in tracciati (SVG ottimizzato e PDF/EPS), senza testo vivo, e tenere il file sorgente con il font a parte.
- [ ] **[F]** Archiviare la licenza del font e verificare che l'EULA copra logo, outline e modifica [7][15][16][17]. Se il font è OFL, non usare il Reserved Font Name per un eventuale font derivato [14].
- [ ] **[I]** Documentare nella wiki SoliDS: carattere di partenza, modifiche fatte, valori di kerning e tracking, unità del lockup, licenza.

## Contraddizioni e limiti

- **Simbolo sì o no.** Haviv consiglia di partire dal nome e di aggiungere un simbolo solo con una ragione strategica [12]. Muller sostiene che oggi il logomark è "vital" per via dei formati digitali [1]. Le due posizioni si conciliano: il simbolo è giustificato quando i formati (icone, avatar) lo richiedono.
- **Bespoke vs font esistente.** Muller ha cambiato idea a favore del font esistente modificato [1]. Le grandi identità (Google [21]) usano caratteri propri. La scelta dipende da budget e scala, e nessuna fonte la presenta come regola assoluta.
- **Kerning "rarely required".** La regola vale per il testo. Per il logo le stesse fonti indicano l'eccezione [3][6]. Non è una contraddizione, ma il titolo può trarre in inganno.
- **Valori numerici.** Il 5–12% di Butterick vale per maiuscolo e maiuscoletto nel testo, non specificamente per i loghi, e l'autore stesso lo dice "not absolute" [9]. Nessuna fonte autorevole letta dà un rapporto dimensionale universale tra simbolo e logotipo. Le guidelines lette (Scale) sono specifiche del proprio marchio [19].
- **Licenze.** Sono stati letti solo l'EULA di Klim, le FAQ di MyFonts e la FAQ OFL. Le altre foundry possono avere clausole diverse, alcune più restrittive sui marchi. Le informazioni Adobe vengono solo da estratti di ricerca (pagina 403). Niente di questo report è consulenza legale [8].
- **Pagine non lette.**
  - CreativePro "Designing logos" e "Kerning: A Master Class": 403.
  - Medium "Typography is Impossible" di Wichary: 403, citato solo tramite [4].
  - Adobe Fonts FAQ: 403.
  - Fonts In Use e Typewolf: non consultati per limiti di tempo.
  - Le pagine di Google Fonts Knowledge sono renderizzate in JavaScript e WebFetch non ne leggeva il corpo. Il testo è stato letto dal sorgente ufficiale CC BY-SA nel repository GitHub `google/fonts` (`cc-by-sa/knowledge/...`), che è la stessa fonte pubblicata.
- **Date.** La pagina Google "Evolving the Google Identity" letta non riporta autore né data. La data del rebrand (2015) è nota ma non verificata sulla pagina.
- **Tracciabilità.** Le informazioni dalle pagine sono state estratte tramite un modello di sintesi (WebFetch). Le citazioni tra virgolette sono quelle restituite come testuali, salvo Google Fonts Knowledge, letta in testo integrale.

## Fonti e metodo

Metodo: WebSearch per individuare le fonti e WebFetch per leggerle. Google Fonts Knowledge è stata scaricata con curl dal sorgente su GitHub e letta integralmente. Data di accesso per tutte le fonti: 2026-12-03.

1. Tom Muller, "From type to logotype", Google Fonts Knowledge (revisione di Emma Price). https://fonts.google.com/knowledge/using_type/from_type_to_logotype — sorgente letto: https://github.com/google/fonts/tree/main/cc-by-sa/knowledge/modules/using_type/lessons/from_type_to_logotype — fonte autorevole (Google Fonts, autore designer di identità). Letta: sì.
2. Google Fonts Knowledge, glossario "Logo, logomark & logotype". https://fonts.google.com/knowledge/glossary/logo_logomark_logotype (sorgente GitHub `cc-by-sa/knowledge/glossary/terms/logo_logomark_logotype`) — autorevole. Letta: sì.
3. Elliot Jay Stocks, "Manual kerning is rarely required", Google Fonts Knowledge (revisori tra cui Bram Stein, John Boardley). https://fonts.google.com/knowledge/using_type/manual_kerning_is_rarely_required — autorevole. Letta: sì (sorgente GitHub).
4. Elliot Jay Stocks, "Track carefully or not at all", Google Fonts Knowledge (revisori tra cui David Brezina, Yves Peters). https://fonts.google.com/knowledge/using_type/track_carefully_or_not_at_all — autorevole. Letta: sì (sorgente GitHub).
5. Google Fonts Knowledge, glossario "Kerning & kerning pairs". https://fonts.google.com/knowledge/glossary/kerning_kerning_pairs — autorevole. Letta: sì (sorgente GitHub).
6. Google Fonts Knowledge, glossario "Tracking, or letter-spacing". https://fonts.google.com/knowledge/glossary/tracking_letter_spacing — autorevole. Letta: sì (sorgente GitHub).
7. Google Fonts Knowledge, "A checklist for choosing type". https://fonts.google.com/knowledge/choosing_type/a_checklist_for_choosing_type — autorevole. Letta: sì (sorgente GitHub).
8. Google Fonts Knowledge, glossario: "Optical sizes", "Display", "All caps", "Overshoot", "Bespoke/custom type", "Licensing". https://fonts.google.com/knowledge/glossary/ (voci `optical_sizes`, `display`, `all_caps`, `overshoot`, `bespoke_custom_type`, `licensing`) — autorevole. Lette: sì (sorgente GitHub).
9. Matthew Butterick, "Letterspacing", Butterick's Practical Typography. https://practicaltypography.com/letterspacing.html — autorevole (tipografo e autore riconosciuto). Letta: sì.
10. Matthew Butterick, "Kerning". https://practicaltypography.com/kerning.html — autorevole. Letta: sì.
11. Matthew Butterick, "All caps". https://practicaltypography.com/all-caps.html — autorevole. Letta: sì.
12. Sagi Haviv, "When to Wordmark?", PRINT Magazine, 14/05/2015. https://www.printmag.com/post/when-to-wordmark-2 — autorevole (partner di Chermayeff & Geismar & Haviv). Letta: sì.
13. OH no Type Co. (James Edmondson), "Type to Logotype: Simple Type Customizations for Branding", 13/03/2019. https://ohnotype.co/blog/type-to-logotype — type foundry indipendente riconosciuta; contiene anche promozione dei propri font. Letta: sì. La pagina non mostra la firma; l'attribuzione a Edmondson è del sito della foundry.
14. SIL Open Font License — OFL-FAQ. https://openfontlicense.org/ofl-faq/ — fonte primaria sulla licenza. Letta: sì.
15. MyFonts (Monotype), Help/FAQ, sezione Licensing > Logo. https://www.myfonts.com/pages/faq?id=408 — rivenditore (fonte primaria per la propria licenza). Letta: sì.
16. Klim Type Foundry, "Desktop Font Licence Agreement" (agg. 9/12/2024 secondo l'estratto di ricerca). https://klim.co.nz/licences/desktop-fonts/ — foundry, fonte primaria. Letta: sì.
17. Klim Type Foundry, FAQs. https://klim.co.nz/faqs/ — foundry, fonte primaria. Letta: sì.
18. Adobe, "Font licensing FAQs" (Adobe Fonts). https://helpx.adobe.com/fonts/web/font-licensing/font-licensing.html — fonte primaria, ma la pagina ha restituito 403. Letta: **no** (solo estratti dai risultati di ricerca).
19. Scale AI, Brand guidelines — Logo. https://brand.scale.com/logo — esempio reale di linee guida di marca, non normativo. Letta: sì.
20. Pentagram, "Mastercard" (case study). https://www.pentagram.com/work/mastercard — studio autorevole. Letta: sì.
21. Google Design, "Evolving the Google Identity". https://design.google/library/evolving-google-identity — fonte primaria (Google); autore e data non riportati nella pagina. Letta: sì.

Fonti tentate ma non lette (403 o non aperte):
- https://creativepro.com/designing-logos/ (403)
- https://creativepro.com/kerning-master-class/ (403)
- https://medium.engineering/typography-is-impossible-5872b0c7f891 (403)
- Fonts In Use e Typewolf (non consultati)
- le pagine renderizzate di fonts.google.com/knowledge (corpo non estraibile con WebFetch, sostituite dal sorgente GitHub)
- brand guide universitarie (Warwick, LMU) e tutorial divulgativi visti solo come estratti di ricerca, non usati come fonte
