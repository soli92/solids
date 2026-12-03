---
title: Costruzione geometrica e correzioni ottiche del marchio
source: Glyphs Learn (Drawing good paths, PostScript autohinting); Google Fonts Knowledge (glossario, sorgenti CC BY-SA su GitHub google/fonts); Material Design 1 Style/Icons; Wikipedia (Overshoot, Golden ratio); Scannerlicker (F. D. Martins); Toshi Omagari (tosche.net); Logo Histories (R. Baird); Fonts.com/MyFonts Fontology; Inkbot Design; Vistaprint; branding-toolbox; johnny-sh notes
date: 2026-12-03
type: research-report
---
# Costruzione geometrica e correzioni ottiche del marchio

## Sintesi

1. **La geometria pura non sembra geometrica.** Anche i caratteri "geometrici" applicano correzioni ottiche: overshoot, ovali al posto di cerchi perfetti, orizzontali al 90% circa dello spessore delle verticali, traverse sopra il punto medio [5]. È l'unico valore numerico sullo spessore trovato in una fonte autorevole.
2. **Overshoot: il valore dipende dalla forma.** Tondi e punte devono superare le linee di allineamento, altrimenti sembrano più piccoli [3]. Per la "O" i valori citati vanno dall'1 al 3% dell'altezza (Wikipedia, senza fonte diretta). Karow indica 3% per la O e 5% per la A [12]. Un blog di branding non citato dice 2–4% [15]. Le fonti di type design avvertono che "non c'è una risposta esatta" e che il valore dipende dalla forma e dallo spessore [13].
3. **Cerchio e quadrato di pari "peso" non hanno pari dimensione.** Nelle keyline delle icone di sistema Material il cerchio ha diametro 20dp e il quadrato lato 18dp, nella stessa area di 24dp [9]. È una correzione ottica codificata in un sistema reale: il cerchio è circa l'11% più grande del quadrato.
4. **Coerenza di spessori e raggi è una regola esplicita nei sistemi di icone.** Material 1 prescrive tratto 2dp ovunque, raggio 2dp sugli angoli esterni, angoli interni vivi e coordinate intere ("on pixel") [9].
5. **Tracciati puliti: regole primarie da Glyphs** [1]. Nodi agli estremi x/y, maniglie orizzontali o verticali dove possibile, meno nodi possibile, niente inflessioni inutili, tracciati chiusi, curvatura G2 tra curve adiacenti. Maniglie per cerchi ed ellissi intorno al 55–56%, nel type design tipicamente tra 60 e 70%.
6. **Le griglie di costruzione sono strumenti di produzione, non prove di qualità.** Storicamente servivano a comunicare proporzioni a sign maker e stampatori, prima del vettoriale [17]. Oggi sono spesso razionalizzazioni a posteriori. Vistaprint cita i casi Apple e Yahoo 2013 [16]. Inkbot: la complessità del diagramma non prova rigore strategico [14].
7. **La sezione aurea come fondamento estetico non è dimostrata.** I test di preferenza successivi a Fechner sono "al massimo inconcludenti" (Livio, via Wikipedia [18]). Devlin e Markowsky smontano gran parte delle attribuzioni storiche [18]. La "costruzione aurea" del logo Apple è indicata come smentita [16].
8. **Ink trap e assottigliamento agli incroci.** Nascono per problemi di stampa e oggi sono soprattutto stilistici. Resta però valida la compensazione ottica delle giunzioni, che altrimenti appaiono più scure: "il problema che affronta è di natura ottica" [23][4].
9. **Centratura: l'occhio decide.** Il riferimento matematico serve come base, ma va verificato otticamente nel contesto d'uso [14][24]. Non esiste una percentuale universale di correzione per i marchi asimmetrici [14].

## 1. Griglie di costruzione: quando servono e quando sono teatro

- **Origine storica funzionale.** Griglie, guide e disegni di costruzione risalgono agli anni '50. Servivano a comunicazione e coerenza: permettevano ai sign maker di scalare un logo "in un'epoca senza vettoriale né computer". Per le multinazionali i disegni dovevano "basarsi su numeri, non descrizioni" [17]. Esempi: Coop France (Loewy, 1966), Kawasaki Shinkin Bank (Katsui, 1972), dove raggi e proporzioni fissi rendevano la segnaletica "chiara e facile da costruire rispetto a forme organiche irregolari" [17].
- **Utilità attuale (fonti venditore/blog).** Una griglia fissa proporzioni e spaziature misurabili ma non risolve ogni decisione visiva. Va usata come riferimento, poi serve una verifica ottica [14]. Vistaprint: la griglia è "solo una delle tecniche" e "non necessaria per ogni progetto". Va tenuta solo se migliora davvero il design [16].
- **Teatro / razionalizzazione a posteriori.** Vistaprint mette in guardia dalle griglie aggiunte dopo per far sembrare ponderato un design debole. Cita la critica al "blueprint matematico" di Yahoo 2013 e il diagramma Apple, che non è stato usato per creare il logo [16]. Inkbot: sovrapporre diagrammi complessi a un logo finito "non prova rigore strategico". Indica le spirali auree decorative come strumento usato per giustificare le parcelle [14]. Khoi Vinh (Subtraction, 2017) sospetta, secondo uno snippet di ricerca, che molti loghi "a griglia" siano stati adattati alla griglia dopo. La pagina non si è aperta, quindi l'affermazione non è verificata [27].
- **Forme primitive.** Una fonte non citata elenca cerchi, quadrati, triangoli, linee e archi come primitive di costruzione. Presenta i rapporti (1:1.618, √2, √3, √5, 1:2, 2:3, 3:5) come "strumenti, non regole" [15]. Google Fonts definisce i caratteri geometrici come costruiti su cerchi, triangoli e linee rette. Aggiunge però che non sono mai interamente geometrici [5].

## 2. Rapporti e il mito della sezione aurea

- Fechner (1876) trovò una preferenza per rettangoli vicini al rapporto aureo. I tentativi successivi di verificarla sono stati "at best, inconclusive" (Livio 2002, citato da Wikipedia) [18].
- Devlin (*The Math Instinct*, 2005) sulla storia dei Greci e della sezione aurea: "sembra priva di fondamento". In un saggio del 2007: "non c'è uno straccio di prova" [18]. Markowsky, "Misconceptions about the Golden Ratio" (College Math. Journal, 1992), è citato contro le attribuzioni egizie [18]. Il PDF non è stato leggibile [22].
- Uno studio su 565 dipinti (Olariu, 1999) trova un rapporto medio dei lati di 1,34, non 1,618 [18].
- Logo Apple: la costruzione aurea/Fibonacci è stata "smentita da diversi matematici e designer" e le linee della mela "non seguono una geometria rigorosa" [16]. L'articolo Fast Company di Brownlee (2015, "Design's biggest myth") non si è aperto (403). Il contenuto riportato qui viene solo dagli snippet di ricerca [19].
- Contesto: Inkbot cita Wu (2025, PLOS ONE). Loghi simmetrici sono percepiti di qualità più alta (4,92 vs 4,19 su 7, n=132), ma il vantaggio sparisce sotto carico cognitivo elevato (n=200). Lo studio riguarda beni di largo consumo. Il paper non è stato letto direttamente [14].

## 3. Correzioni ottiche

### 3.1 Overshoot (tondi e punte)
- Definizione (Google Fonts Knowledge): è la parte di una lettera che sporge sopra o sotto le dimensioni dei glifi più piatti. Esempi: la "o" supera x-height e baseline, l'apice della "A" supera la cap height. Lo scopo è creare l'illusione che tutte le forme siano allineate. Senza overshoot "l'occhio le interpreta come più basse" [3].
- Valori: "forse dall'1% al 3% della cap o x-height è tipico per la O", frase senza citazione diretta su Wikipedia. La frase successiva cita Karow (*Digital Formats for Typefaces*, 2012, p. 26): 3% per la O, 5% per la A [12]. Branding-toolbox, senza fonti: 2–4% oltre la cap height [15].
- Glyphs: le zone di allineamento contengono gli overshoot. Come regola empirica una zona "non dovrebbe superare 25 unità" (su 1000 UPM tipici). Il default è 16 se non ci sono glifi di riferimento. Il valore è positivo sopra i bordi piatti e negativo sotto [2]. Si tratta di dimensioni di zona, non di overshoot prescritti, ma delimitano l'ordine di grandezza (circa 1,6–2,5% su 1000 UPM, calcolo mio).
- Scannerlicker (F. D. Martins): "essere matematicamente precisi non fornisce equilibrio visivo". Non c'è una risposta esatta e i valori "dipendono dalla forma". La compensazione va aumentata con lo spessore del tratto. Un tratto interno spesso fa sembrare il cerchio più piccolo. Il triangolo con base piatta va ridotto lasciando la base allineata [13].
- Material: le keyline del cerchio (Ø 20dp) e del quadrato (18dp) differiscono, così forme diverse hanno lo stesso peso percepito [9].

### 3.2 Orizzontali vs verticali
- Google Fonts: nei geometrici le orizzontali sono "al 90% dello spessore delle verticali" e le traverse sono sopra il punto medio [5].
- johnny-sh (nota personale, senza fonti): le orizzontali appaiono più pesanti delle verticali e le diagonali stanno nel mezzo. La "O" di Century Gothic ha un leggero contrasto, con verticali più pesanti [25]. Branding-toolbox ripete il principio senza valori [15].
- Contrasto e optical size: le taglie piccole hanno meno contrasto, spaziatura più aperta e x-height più alta [6][7]. Per un marchio da usare da favicon a poster è un argomento per varianti ottiche per dimensione (inferenza).

### 3.3 Incroci, giunzioni, ink trap
- Ink trap: spazio negativo intenzionale agli incroci dei tratti, dove l'inchiostro si accumulerebbe. Oggi è spesso stilistico, ma resta utile nelle taglie piccole [4].
- Omagari: "lettere come M e W hanno molte giunzioni che possono apparire visibilmente più pesanti per la massa lì". In questi casi il problema "è di natura ottico". Le ink trap moderne sono "le grazie all'interno" [23]. Un esempio digitale è l'intaglio di Input, profondo esattamente 100 unità su UPM 1100 [23].
- Glyphs Handbook: i corner components possono aggiungere ink trap su aste e traverse. La fonte è stata letta solo tramite snippet di ricerca [26b].

### 3.4 Centratura ottica vs matematica e peso visivo
- Inkbot: "usa l'allineamento matematico come riferimento, poi valuta la centratura visiva nel contesto". Per i marchi asimmetrici "non esiste una percentuale di offset universale". "Non tentare di convertire la compensazione visiva in una formula aritmetica arbitraria" [14].
- Fonts.com/MyFonts: le forme a punta (T, A, 1) e la punteggiatura creano "buchi visivi" sui margini e vanno spostate finché non sembrano allineate. Le correzioni contano soprattutto nelle grandi dimensioni. "Nel dubbio, meno è meglio" [24].
- Direzione della correzione verticale: Google Fonts dice traverse sopra il punto medio [5]. johnny-sh scrive che il "centro ottico" preferito è "leggermente sotto" il centro geometrico [25], in conflitto con la tradizione delle traverse alte. Vedi Contraddizioni.

### 3.5 Coerenza di spessori e raggi, spazio negativo
- Material 1, icone di sistema [9]:
  - area 24dp, live area 20×20 con padding 2dp per lato;
  - tratto 2dp "ovunque" (curve, angoli, interni ed esterni), con eccezione ottica 1,5dp per icone complesse o piccole;
  - raggio 2dp sugli angoli esterni della silhouette, angoli interni vivi, tratti ≤2dp non arrotondati;
  - correzioni ottiche solo dentro le forme geometriche standard, mai distorcere o inclinare;
  - coordinate intere.
- Material 1, icone prodotto [9]: keyline quadrato 152, cerchio Ø176, rettangoli 128×176 / 176×128 su 192. Ancora una volta il cerchio è più grande del quadrato.
- Spazio negativo: le fonti trovate lo trattano tramite counter e ink trap. La dimensione del counter influenza il peso percepito [15][13]. Non è stata trovata una fonte autorevole dedicata allo spazio negativo nei loghi.

## 4. Pulizia del vettoriale

- **Estremi.** Mettere nodi sugli estremi x e y, dove la tangente è orizzontale o verticale. Spesso permette di eliminare altri punti. Evitare estremi che creano curve troppo piatte [1].
- **Maniglie.** Devono stare nel "triangolo magico" formato dai due nodi e dall'intersezione dei prolungamenti delle maniglie, senza incrociarsi. Vanno ortogonali dove il disegno lo consente. La lunghezza si misura in percentuale: circa 55–56% per cerchi ed ellissi, di solito tra poco meno di 60% e oltre 70% nel type design. Valori fuori da questo intervallo sono rari [1].
- **Pochi nodi, niente inflessioni inutili.** Lo strumento "Tidy Up Paths" rimuove nodi superflui. Le curve adiacenti devono avere curvatura continua (G2) [1].
- **Direzione e chiusura.** Contorni esterni antiorari e counter orari. I tracciati aperti vengono ignorati all'export, quindi vanno chiusi tutti [1].
- **Sovrapposizioni.** Si tengono nel sorgente e si rimuovono all'export ("Remove Overlap"). Le doppie sovrapposizioni possono lasciare piccoli spazi bianchi [1].
- **File finali** (blog, senza fonti): tracciati chiusi, nessuna sovrapposizione involontaria, tratti espansi, forme unite dove serve, niente punti orfani o tracciati vuoti, testo convertito in tracciati [15].
- **Ricalco automatico.** Nei forum Adobe gli esperti dicono che Image Trace "non è abbastanza accurato per ricalcare loghi". Produce molti nodi e angoli collegati male, e ridisegnare a mano con Penna, forme base e Pathfinder è di solito più veloce. Sono fonti aneddotiche lette solo tramite snippet [26].
- **Allineamento alla griglia di pixel.** Material chiede coordinate intere [9]. Glyphs collega gli estremi all'hinting, perché senza estremi le aste non hanno punti di aggancio [1].

## Indicazioni operative per un protocollo di creazione logo

Legenda: **[F]** dalla fonte (riferimento citato) · **[I]** inferenza mia per SoliDS, da validare.

### A. Costruzione
- [ ] [F][14][16] Se usi una griglia, deve essere uno strumento di lavoro o di consegna (scala, riproduzione, onboarding), non decorazione aggiunta dopo. Se la griglia è stata ricostruita a posteriori, va dichiarato.
- [ ] [F][18][16] Non attribuire valore estetico o "scientifico" alla sezione aurea. Rapporti semplici o razionali sono ammessi come convenzione interna, non come giustificazione.
- [ ] [F][17] La guida di costruzione consegnata esprime le misure con numeri (unità, raggi, spessori), non a parole.
- [I] Definire per "soli" un'unità base (es. un modulo di 1/24 del lato della keyline) e derivare spessori e raggi da quella. Allinearla, se possibile, alla scala spacing/radius dei token SoliDS.

### B. Correzioni ottiche (verificabili con misura)
- [ ] [F][3][12] Le forme tonde e a punta superano le linee di allineamento. Valore di partenza: tondi 1–3% dell'altezza di riferimento, punte fino a circa 5% (Karow). Il valore finale si decide a occhio [13].
- [ ] [F][9] Un cerchio deve avere lo stesso peso percepito di un quadrato: il diametro deve essere più grande del lato. Riferimento Material: 20:18, cioè circa 1,11.
- [ ] [F][5] Il tratto orizzontale deve essere più sottile del verticale per apparire uguale. Riferimento: circa 90%.
- [ ] [F][5] Una traversa che deve sembrare centrata va leggermente sopra il centro geometrico.
- [ ] [F][23][4] Assottigliare o intagliare le giunzioni dove si accumula massa (incroci, angoli interni acuti). Verificare a dimensione minima d'uso.
- [ ] [F][14][24] La centratura ottica si valuta nel contesto reale (favicon, header, avatar), non nel bounding box. Va documentato lo scostamento scelto, senza formula universale.
- [ ] [F][13] Più il tratto è spesso, più servono compensazioni. Ricontrollare le correzioni per ogni variante di peso.
- [ ] [I] Test di riduzione: renderizzare a 16, 24, 32 e 48 px e a 512 px, poi controllare le giunzioni, l'apparente allineamento e i counter che si chiudono. Se serve, prevedere una variante "small" con meno dettaglio e meno contrasto, in analogia con le optical size [6].

### C. Coerenza
- [ ] [F][9] Un solo spessore di tratto (o un insieme dichiarato) e un solo raggio esterno in tutto il marchio. Angoli interni vivi oppure regola dichiarata.
- [ ] [F][9] Le correzioni ottiche restano dentro le forme base: niente skew o distorsioni.
- [ ] [I] Raggi e spessori del marchio coerenti con quelli del design system (le icone in `registry/solids/icons/`). Da verificare con chi gestisce i token.

### D. Vettoriale (verificabile su SVG)
- [ ] [F][1] Ogni curva ha nodi sugli estremi x/y. Nessun estremo mancante su un tondo.
- [ ] [F][1] Le maniglie sono orizzontali o verticali sugli estremi e restano nel triangolo dei prolungamenti. Lunghezze dentro circa 55–75%.
- [ ] [F][1] Numero minimo di nodi. Nessuna inflessione non intenzionale. Continuità G2 tra curve adiacenti.
- [ ] [F][1] Tutti i tracciati sono chiusi. Esterni antiorari e counter orari. Sovrapposizioni rimosse nel file di consegna.
- [ ] [F][15] Tratti espansi in contorni, testo in tracciati, nessun punto orfano o tracciato vuoto.
- [ ] [F][26] Nessun ricalco automatico da bitmap nel master: il disegno si fa con nodi posizionati a mano.
- [ ] [F][9] Coordinate intere sulla griglia di riferimento per i nodi strutturali (soprattutto nelle versioni piccole).
- [ ] [I] Controllo automatizzabile in CI: script che analizza l'SVG e conta i nodi, verifica `Z` di chiusura, segnala attributi `stroke` residui e coordinate non intere nella versione small.

## Contraddizioni e limiti

- **Overshoot: valori discordanti.** Le fonti danno 1–3% (Wikipedia, senza citazione diretta), 3% O / 5% A (Karow, citato), 2–4% (blog senza fonti). Fonti autorevoli di pratica dicono "dipende dalla forma" [13][14]. Nessun valore è normativo.
- **Centro ottico: "sopra" o "sotto".** Google Fonts mette le traverse sopra il punto medio [5]. Una nota non autorevole parla di centro ottico "leggermente sotto" [25]. Le due affermazioni probabilmente descrivono cose diverse: la posizione di un elemento divisorio rispetto alla divisione in due parti percepite uguali. Una fonte primaria (Bringhurst, Tschichold) non è stata trovata.
- **Orizzontali vs verticali.** Il 90% di Google Fonts riguarda i caratteri tipografici geometrici. Non è stato verificato per i simboli non tipografici.
- **Material.** Le pagine M2/M3 sono renderizzate in JavaScript e non si sono aperte. Sono stati usati i valori di Material 1 (m1.material.io), dichiarato "non più mantenuto". Nelle M2 il padding risulta 2dp (live area 20 su 24) secondo snippet di terze parti. Le versioni divergono nei dettagli, ma il principio (cerchio più grande del quadrato) è coerente.
- **Sezione aurea.** Le fonti critiche primarie non sono state lette direttamente: Fast Company 403, Devlin MAA 403, PDF di Markowsky non disponibile, Hyperallergic dietro paywall. Le critiche sono riportate tramite Wikipedia, che cita Livio, Devlin e Markowsky. Esiste anche un dibattito opposto (Lance Hosey, HuffPost), non letto.
- **Fonti venditore.** Inkbot, Vistaprint e branding-toolbox sono blog o venditori. Branding-toolbox non cita fonti. Le loro affermazioni sono usate solo come pratica corrente.
- **Ricalco automatico.** Le evidenze vengono da forum Adobe lette tramite snippet, quindi sono aneddotiche.
- **Google Fonts Knowledge.** Le pagine web sono in JavaScript. I testi sono stati letti dai sorgenti markdown ufficiali (repo `google/fonts`, cartella `cc-by-sa/knowledge`, licenza CC BY-SA 4.0), che corrispondono alle meta description delle pagine.
- **Ambito.** Le fonti sono quasi tutte di type design o iconografia. Il trasferimento al logo è ragionevole, ma resta un'inferenza.

## Fonti e metodo

Metodo: WebSearch e WebFetch. Per le pagine in JavaScript ho usato curl ed estrazione del testo. Per Google Fonts Knowledge ho letto i sorgenti markdown su GitHub. Data di accesso per tutte le fonti: 2026-12-03.

1. https://glyphsapp.com/learn/drawing-good-paths. Tutorial ufficiale Glyphs (primaria, type design). Letta: sì.
2. https://glyphsapp.com/learn/hinting-postscript-autohinting. Tutorial ufficiale Glyphs. Letta: sì.
3. https://fonts.google.com/knowledge/glossary/overshoot, testo letto da https://raw.githubusercontent.com/google/fonts/main/cc-by-sa/knowledge/glossary/terms/overshoot/content.md. Glossario Google Fonts (autorevole). Letta: sì (sorgente).
4. https://fonts.google.com/knowledge/glossary/ink_trap (sorgente GitHub …/terms/ink_trap/content.md). Glossario Google Fonts. Letta: sì (sorgente).
5. https://fonts.google.com/knowledge/glossary/geometric (sorgente GitHub …/terms/geometric/content.md). Glossario Google Fonts. Letta: sì.
6. https://fonts.google.com/knowledge/glossary/optical_sizes (sorgente GitHub). Glossario Google Fonts. Letta: sì.
7. https://fonts.google.com/knowledge/glossary/contrast (sorgente GitHub). Glossario Google Fonts. Letta: sì.
8. https://fonts.google.com/knowledge/glossary/oblique (sorgente GitHub). Glossario Google Fonts. Letta: sì.
9. https://m1.material.io/style/icons.html. Material Design 1, linee guida Google (primaria, deprecata). Letta: sì.
10. https://m2.material.io/design/iconography/system-icons.html. Material Design 2. Letta: no (solo JavaScript, anche via curl).
11. https://m3.material.io/styles/icons/designing-icons. Material Design 3. Letta: no (solo JavaScript).
12. https://en.wikipedia.org/wiki/Overshoot_(typography). Enciclopedia (cita Karow 2012). Letta: sì.
13. https://scannerlicker.net/writings/2014/09/03/the-art-of-eyeballing-part-3-overshooting/. Blog di un type designer (F. D. Martins). Letta: sì.
14. https://inkbotdesign.com/designing-logos-grid-system/. Blog di un'agenzia (venditore). Letta: sì.
15. https://branding-toolbox.pages.dev/topics/logo-design/logo-construction. Sito divulgativo senza fonti. Letta: sì.
16. https://www.vistaprint.com/hub/logo-grid-system-construction-guides. Blog di un venditore. Letta: sì.
17. https://www.logohistories.com/p/logo-construction-in-1970s. Richard Baird, Logo Histories, 12/10/2023 (storico/curatoriale). Letta: sì.
18. https://en.wikipedia.org/wiki/Golden_ratio. Enciclopedia (cita Livio, Devlin, Markowsky, Olariu). Letta: sì (in due parti).
19. https://www.fastcompany.com/3044877/the-golden-ratio-designs-biggest-myth. J. Brownlee, 2015 (giornalismo). Letta: no (403; solo snippet di ricerca).
20. https://www.maa.org/external_archive/devlin/devlin_05_07.html. K. Devlin, MAA 2007. Letta: no (403).
21. https://hyperallergic.com/does-the-golden-ratio-not-measure-up. Letta: no (paywall, solo standfirst).
22. Markowsky 1992, PDF archiviato su webarchive.lib.cuhk.edu.hk. Letta: no (il link restituisce HTML).
23. https://tosche.net/blog/ink-traps-and-pals. Toshi Omagari, type designer, 3/4/2021. Letta: sì.
24. https://www.myfonts.com/pages/fontscom-learning-fontology-level-2-display-typography-visual-alignment. Fonts.com Fontology (didattica di una fonderia). Letta: sì.
25. https://johnny-sh.pages.dev/notes/typography/balancing-shapes. Note personali senza fonti (debole). Letta: sì.
26. https://community.adobe.com/t5/illustrator/more-tracing-problems-with-hand-drawn-art/m-p/8698102 e thread correlati. Forum (aneddotico). Letta: no (solo snippet). [26b] https://handbook.glyphsapp.com/components/corner/. Letta: no (solo snippet).
27. https://subtraction.com/2017/01/30/designing-logos-with-grids/. Khoi Vinh, 2017. Letta: no (errore SSL; solo snippet).
28. https://fonts.google.com/knowledge/glossary/* (pagine web). Lette solo le meta description; il testo completo è stato letto dai sorgenti (vedi 3–8).
