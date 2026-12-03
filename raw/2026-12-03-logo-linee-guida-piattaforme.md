---
title: Linee guida ufficiali di piattaforma per icone di prodotto e app icon, vincoli tecnici per il simbolo del logo
source: Apple HIG App icons (.md, change log al 28 ott 2026); Apple WWDC25 sessione 220; Apple Icon Composer; Apple Design Resources; Android Developers Adaptive icons; Google Play icon design specifications; Material Design 1 Icons (m1, non più mantenuto); Google Fonts Material Symbols guide; Material 2 e Material 3 icone (non leggibili, renderizzate lato client)
date: 2026-12-03
type: research-report
---
# Linee guida ufficiali di piattaforma per icone di prodotto e app icon, vincoli tecnici per il simbolo del logo

## Sintesi

1. **Apple (HIG, aggiornata al 28 ottobre 2026)**: la tela è un quadrato da 1024x1024 px per iOS, iPadOS, macOS e visionOS. watchOS usa 1088x1088 px, tvOS un rettangolo da 800x480 px. La maschera (angoli arrotondati o cerchio) la applica il sistema: i layer vanno consegnati quadrati e senza maschera [1].
2. **Apple, struttura a layer**: un layer di sfondo più uno o più layer in primo piano. Il sistema aggiunge gli effetti Liquid Glass (riflessi speculari, rifrazione, traslucenza). Le ombre, i bevel, i glow e le sfocature non vanno disegnati nell'artwork [1][2].
3. **Apple, aspetti**: Default, Dark, Clear light, Clear dark, Tinted light, Tinted dark. Le varianti che non fornisci le genera il sistema. Le caratteristiche principali dell'icona devono restare le stesse in tutti gli aspetti [1]. In Icon Composer le annotazioni sono Default, Dark e Mono [3].
4. **Apple, disegno**: poche forme semplici, piene e sovrapposte. Niente linee sottilissime né angoli vivi. Meglio un'illustrazione che una foto. Il testo va messo solo se essenziale; un monogramma, cioè l'iniziale del nome, è ammesso. I bordi dei layer in primo piano devono essere netti [1][2].
5. **Android (icone adattive)**: tutti i layer misurano 108x108 dp. La safe zone centrale di 66x66 dp non viene mai tagliata dalla maschera dell'OEM. Il logo deve misurare almeno 48x48 dp e non superare i 66x66 dp. I 18 dp esterni su ogni lato servono a maschera ed effetti come parallasse e pulsazione [4].
6. **Android (tema)**: un layer `monochrome` opzionale permette all'icona di colorarsi in base allo sfondo, da Android 13 (API 33). Da Android 16 QPR 2 il sistema applica il tema automaticamente alle icone che non ne hanno uno [4].
7. **Google Play**: l'asset è un PNG a 32 bit, 512x512 px, sRGB, al massimo 1024 KB, a quadrato pieno. Il raggio degli angoli (30% della dimensione) e l'ombra li applica Play. Vietati testi o grafiche che indicano classifiche, offerte o programmi Play [5].
8. **Material (icone di prodotto, m1, versione storica)**: l'icona è da 48 dp e si disegna al 400%, cioè su una griglia di 192x192 dp. Le forme keyline sono il quadrato da 152x152 dp, il cerchio da 176 dp di diametro e i rettangoli da 176x128 dp (verticale) e 128x176 dp (orizzontale). Le forme vanno tenute geometriche e mai distorte [6].
9. **Material Symbols (UI, non logo)**: quattro assi variabili. FILL 0–1, peso 100–700, grade (l'esempio di URL indica -50..200) e dimensione ottica 20–48 dp. La dimensione preferita è 24 px [7]. Servono come riferimento per allineare il simbolo del logo al tratto delle icone UI di SoliDS, non come specifica del logo.
10. **Punto in comune tra le piattaforme**: si consegna un artwork vettoriale, a tela piena, senza maschera e senza ombre proprie. Il contenuto essenziale sta in una zona centrale protetta, e serve anche una variante monocromatica. Questo vale per Apple [1], Android [4] e Play [5].

## 1. Apple Human Interface Guidelines, App icons

Fonte primaria: la variante Markdown della pagina HIG, letta per intero [1]. La pagina HTML standard non restituisce contenuto perché è renderizzata lato client. Il change log della pagina riporta: "October 28, 2026 — Added guidance for app icon format options"; "June 8, 2026 — Refined guidance for Liquid Glass"; "June 9, 2025 — Updated guidance to reflect layered icons…" [1].

### 1.1 Specifiche (tabella ufficiale) [1]

| Piattaforma | Forma di layout | Forma dopo la maschera di sistema | Dimensione di layout | Stile | Aspetti |
|---|---|---|---|---|---|
| iOS, iPadOS, macOS | Quadrato | Rettangolo arrotondato (quadrato) | 1024x1024 px | A layer | Default, dark, clear light, clear dark, tinted light, tinted dark |
| tvOS | Rettangolo (orizzontale) | Rettangolo arrotondato (rettangolare) | 800x480 px | A layer (parallasse) | N/A |
| visionOS | Quadrato | Circolare | 1024x1024 px | A layer (3D) | N/A |
| watchOS | Quadrato | Circolare | 1088x1088 px | A layer | N/A |

- "The system automatically scales your icon to produce smaller variants…" Non servono più esportazioni per ogni taglia [1].
- Spazi colore supportati: sRGB, Gray Gamma 2.2 e Display P3. Display P3 vale solo per iOS, iPadOS, macOS, tvOS e watchOS [1].
- La HIG **non** pubblica un valore numerico per il raggio degli angoli né per la griglia interna. La griglia si trova nei template di produzione di Apple Design Resources [1][8]. Anche WWDC25 parla solo di "rounder corner radius", senza numeri [2].

### 1.2 Layer e formato [1]
- iOS, iPadOS, macOS e watchOS usano un layer di sfondo e uno o più layer in primo piano, a cui il sistema applica Liquid Glass. tvOS usa da 2 a 5 layer. visionOS usa uno sfondo più 1 o 2 layer [1].
- Esistono due formati: una bitmap non a layer (PNG) oppure un file a layer di Icon Composer. Se si consegna una bitmap, il sistema prova a separare primo piano e sfondo. In quel caso applica Liquid Glass solo alle "large, simple shapes", mai a testo e linee sottili [1].
- "Prefer vector graphics… (such as SVG or PDF)". Il testo va convertito in tracciati ("convert text to outline"). Il PNG va usato per i mesh gradient e il raster [1].
- "Prefer clearly defined edges in foreground layers": niente bordi sfumati [1].
- Uno sfondo importato deve essere "full-bleed and opaque". Icon Composer offre di suo colori pieni e gradienti [1].

### 1.3 Forma e maschera [1]
- "Produce appropriately shaped, unmasked layers": i layer vanno consegnati quadrati (rettangolari per tvOS). Una maschera già applicata peggiora i riflessi speculari e rende i bordi seghettati [1].
- "Keep primary content centered to avoid truncation". Su visionOS e watchOS la maschera è circolare, quindi conta ancora di più [1].
- WWDC25: la tela resta di 1024 pixel e le grafiche circolari hanno "a designated frame in our grid and more breathing room". Su watchOS la tela da 1088 "overshoots our rounded rectangle" per facilitare il passaggio da una piattaforma all'altra [2].

### 1.4 Principi di disegno [1][2]
- "Embrace simplicity… express it in a simple, unique way with a minimal number of shapes." Lo sfondo resta semplice, a tinta piena o gradiente, e non c'è bisogno di riempire tutta la tela [1].
- "Consider basing your icon design around filled, overlapping shapes." L'esempio ufficiale preferisce le forme piene ai contorni [1].
- Il testo va incluso "only when it's essential to your experience or brand". La HIG ammette "a mnemonic like the first letter of your app's name" [1].
- "avoid extremely thin line weights and sharp corners" [1]. WWDC25 aggiunge: "sharp edges and thin lines should be avoided… rounder corners and bolder line weights" [2].
- Prospettive 3D realistiche "can compete with the material qualities", quindi sono preferibili viste frontali e piatte. "Less is more" vale anche per le sovrapposizioni traslucide [2].
- Gli sfondi funzionano meglio con gradienti morbidi dal chiaro allo scuro. Apple consiglia anche "leaning more into colored backgrounds" per distinguere meglio i diversi aspetti [2].
- Il design deve restare coerente su tutte le piattaforme supportate [1].

### 1.5 Effetti visivi [1]
- "Let the system handle blurring and other visual effects": non vanno inclusi riflessi speculari, ombre portate tra i layer, bevel, sfocature o glow [1]. WWDC25 dice la stessa cosa: "paring back any built-in static effects" [2].

### 1.6 Aspetti (appearances) [1][3]
- Gli aspetti sono Default, dark, clear e tinted. Le varianti mancanti le genera il sistema [1].
- "Keep your icon's features consistent across appearances": non si scambiano elementi tra una variante e l'altra [1].
- La variante dark parte da quella chiara, con colori complementari ed evitando immagini troppo luminose [1].
- Icon Composer annota le modalità "Default, Dark, and Mono" [3]. Gli aspetti clear e tinted della HIG derivano probabilmente dall'annotazione Mono. Questa è un'inferenza: la pagina di Icon Composer non nomina clear e tinted.
- Le icone alternative su iOS e iPadOS richiedono le proprie varianti dark, clear e tinted e passano dalla App Review [1].

### 1.7 Considerazioni per piattaforma [1]
- tvOS ha una safe zone variabile, che dipende da dimensione, profondità dei layer e movimento. Il testo va messo sopra gli altri layer [1].
- visionOS: lo sfondo non deve contenere forme che sembrano buchi o concavità [1].
- watchOS: lo sfondo non deve essere nero, va schiarito [1].

## 2. Android, icone adattive (launcher)

Fonte letta per intero, nella versione HTML e in quella `.md.txt` [4].

- Servono due layer per la versione a colori, primo piano e sfondo. Possono essere vettoriali o bitmap, "though vectors are preferred" [4].
- "Size all layers to 108x108 dp." [4]
- Safe zone: "The 66x66 safe zone depicted is the area that is never clipped by a shaped mask defined by an OEM." [4]
- "Use a logo that's at least 48x48 dp. It must not exceed 66x66 dp, because the inner 66x66 dp of the icon appears within the masked viewport." [4]
- "The outer 18 dp on each of the four sides of the layers is reserved for masking and to create visual effects such as parallax or pulsing." [4]
- "The layers must not have masks or background shadows around the outline of the icon." [4]
- La forma della maschera la decide l'OEM: può essere un cerchio, una squircle o altro [4].
- Layer `monochrome`: è un layer singolo che serve per il tema da Android 13 (API 33). Da Android 16 QPR 2 il sistema applica il tema in automatico anche alle app che non lo forniscono [4].
- `android:roundIcon` è opzionale e serve ai launcher circolari. Permette di ingrandire un po' il logo e di avere uno sfondo circolare a pieno formato [4].
- Esempio di codice: `inset` da 18 dp su ogni lato [4].
- Proporzioni ricavate dai numeri della fonte (inferenza aritmetica): 66/108 ≈ 61,1% del lato è area sicura, e il logo occupa tra il 44,4% (48/108) e il 61,1% della tela.

## 3. Google Play, icona dello store

Fonte letta per intero [5]. Si tratta di un asset diverso dall'icona del launcher.

- "Final size: 512px x 512px; Format: 32-bit PNG; Color space: sRGB; Max file size: 1024KB" [5].
- "Shape: Full square — Google Play dynamically handles masking. Radius will be equivalent to 30% of icon size." [5]
- "Shadow: None — Google Play dynamically handles shadows." Ombre e luci *all'interno* dell'artwork sono ammesse, seguendo le regole Material [5].
- Il logo si posiziona sulla griglia di keyline, "use keylines as a guideline, not a hard rule". Non va forzato a riempire tutta la tela: "Don't force drastic brand & artwork transformation to full bleed" [5].
- Adattamento del marchio: se la forma è parte essenziale del logo, il logo va messo sulle keyline. Se non ha una forma propria che lo delimita, va messo su uno sfondo a pieno formato. Meglio uno sfondo di colore del brand senza trasparenza, perché la trasparenza mostra il colore della UI di Play [5].
- Le icone in "legacy mode" vengono ridotte al 75%, cioè 512 × 0,75 = 384 px [5].
- Divieti: testo o grafica che indicano classifiche, offerte, incentivi, programmi Play o che possono ingannare l'utente [5].

## 4. Material Design, icone di prodotto (m1, versione storica)

Le pagine m2 (`m2.material.io/design/iconography/product-icons.html`) e m3 (`m3.material.io/styles/icons/...`) sono renderizzate lato client. WebFetch e curl restituiscono solo il titolo o del CSS, e web.archive.org non era raggiungibile. Per questo la fonte numerica è la pagina **m1**, letta in HTML grezzo con curl. La pagina dichiara: "Material 1 is no longer maintained. Upgrade to Material 3" [6]. Una ricerca web sui dati m2 restituisce gli stessi valori (vedi [9], solo come conferma secondaria).

### 4.1 Principi [6]
- "Product icons are the visual expression of a brand's products, services, and tools. Simple, bold, and friendly… all product icons for a given brand should be unified through concept and execution." [6]
- "Each icon is cut, folded, and lit as paper would be… sturdy, with clean folds and crisp edges. The matte-like finish…" [6]
- "Product icons should never be distorted or transformed. Elements should remain in their geometric form, and not be skewed, rotated, bowed, warped, or bent." [6]
- "Do use simple shapes for background silhouettes." [6]

### 4.2 Griglia e keyline [6]
- "Product icons are 48dp; system icons are 24dp." [6]
- "Android expects product icons to be provided at 48dp, with edges at 1dp… scale it to 400% at 192 x 192 dp (the edge becomes 4dp)." [6]
- Forme keyline: Square, height 152dp e width 152dp. Circle, diameter 176dp. Vertical rectangle, height 176dp e width 128dp. Horizontal rectangle, height 128dp e width 176dp [6].
- La geometria parte da preset standard: "circle, square, rectangle, orthogonals, and diagonals" [6].

### 4.3 Trattamento del materiale (stile m1, oggi superato) [6]
- Gli strati sono il bordo con tinta, il bordo ombreggiato, la finitura e l'ombra portata, con una sorgente di luce virtuale a 45°: "The finish layer is a result of the virtual 45º light source." [6] Il riepilogo di WebFetch riporta anche valori di opacità (20%), di offset (Y 4dp, blur 4dp) e di finitura (10%→0%). Non li ho ritrovati nel testo grezzo: probabilmente stanno in immagini o didascalie che ho estratto in modo parziale. Vanno quindi presi come **non verificati**.

### 4.4 Icone di sistema m1 (riferimento per il tratto) [6]
- Area utile di 20x20 dp con 4 dp di padding su una tela di 24 dp. In modalità densa: 16x16 dp con 2 dp di padding [6].
- "Maintain a 2dp width for all stroke instances". Raggio degli angoli esterni di 2 dp, angoli interni squadrati, terminali squadrati [6].
- Keyline di sistema (dal riepilogo WebFetch della stessa pagina): quadrato da 18x18 dp, cerchio da 20 dp, rettangoli da 20x16 e 16x20 dp [6].

## 5. Material 3 e Material Symbols

- La panoramica e la pagina "designing icons" di M3 **non sono leggibili** con gli strumenti a disposizione, perché sono renderizzate lato client [10].
- Material Symbols (Google Fonts guide, letta) [7]:
  - "three styles and four adjustable variable font axes (fill, weight, grade, and optical size)" [7].
  - FILL: 0 è il default, 1 è completamente pieno. wght: da "thin (100)" a "bold (700)". opsz: "Optical sizes range from 20dp to 48dp" [7].
  - GRAD: il testo non dà un intervallo. L'URL di esempio usa `-50..200`. Esempio d'uso: "-25 grade" per ridurre il bagliore su sfondo scuro [7].
  - Le impostazioni predefinite sono incoerenti: lo snippet di Google Fonts usa peso 400, opsz 48, grade 0, fill 0, mentre il font statico usa peso 400, opsz 24, round 50, grade 0, fill 0. La CSS indica "font-size: 24px; /* Preferred icon size */" [7].
- Rilevanza per il logo: Material Symbols è un set di icone di sistema per la UI, non uno standard per i loghi. Serve come riferimento di coerenza visiva con il resto di SoliDS (inferenza).

## Indicazioni operative per un protocollo di creazione logo

Vincoli tecnici per il **simbolo** del marchio "soli", che dovrà funzionare anche come app icon o favicon e come icona adattiva.

### Dalla fonte
1. **Tele master**: 1024x1024 px per Apple iOS, iPadOS, macOS e visionOS, 1088x1088 px per watchOS [1]. 108x108 dp per i layer adattivi Android [4]. 512x512 px PNG a 32 bit sRGB, al massimo 1024 KB, per Google Play [5].
2. **Niente maschera e niente arrotondamenti** nell'asset: la forma finale la applicano Apple, gli OEM Android e Play, che arrotonda il 30% [1][4][5].
3. **Niente ombre, bevel, glow o sfocature** nell'asset, perché sono gli effetti che applica il sistema [1][2][5].
4. **Separazione in layer**: uno sfondo pieno e opaco a tutta tela, con tinta piena o gradiente morbido, e uno o più layer in primo piano con bordi netti [1][4].
5. **Zona sicura su Android**: il simbolo sta tra 48 e 66 dp dentro la tela da 108 dp. I 18 dp di margine per lato vanno lasciati liberi da contenuti essenziali [4].
6. **Contenuto centrato**, perché la maschera può essere circolare: visionOS, watchOS, launcher Android con cerchio e `roundIcon` [1][4].
7. **Variante monocromatica**: è obbligatoria per il tema Android (layer `monochrome`) [4] e consigliata per gli aspetti Mono, Clear e Tinted di Apple [1][3]. Le caratteristiche principali del simbolo restano identiche in tutte le varianti [1].
8. **Geometria**: poche forme piene, meglio se sovrapposte. Niente linee sottilissime né angoli vivi. Prospettiva frontale [1][2]. Forme geometriche non deformate [6].
9. **Testo**: va evitato nel simbolo. Se serve, al massimo un monogramma, l'iniziale "s", convertito in tracciati [1].
10. **Formato sorgente vettoriale** (SVG o PDF) con il testo convertito in tracciati [1][4].
11. **Keyline di riferimento** su una tela di 192 (m1/Play): quadrato da 152, cerchio da 176 di diametro, rettangoli da 176x128 e 128x176. Se la forma è parte essenziale del logo, va messo sulle keyline invece che a pieno formato [5][6].
12. **Colore dello sfondo**: un colore del brand, senza trasparenza [5]. Apple consiglia sfondi colorati anziché bianco o nero puro [2], e su watchOS mai il nero [1].

### Inferenza (da validare)
- A. **Un unico master quadrato** da 1024 px con una zona sicura centrale pari a circa il 61% del lato (66/108). Il simbolo occupa circa il 44–61% del lato, così lo stesso artwork funziona su Apple con maschera circolare, su Android adattivo e su Play. Apple non pubblica la percentuale: il valore va verificato sui template ufficiali [8].
- B. **Spessore minimo del tratto**: un tratto deve restare leggibile a 48 dp, la dimensione minima del logo su Android, e nelle taglie piccole di Apple (Settings, notifiche). Una regola pratica è spessore ≥ 1/24 del lato del simbolo, cioè almeno 2 dp a 48 dp, come per le icone di sistema m1 [6]. È un'estrapolazione, non una regola per i loghi.
- C. **Prova a 16, 24, 32 e 48 px** per favicon e icone piccole. Le fonti dicono solo che i dettagli fini si perdono alle taglie piccole [1], non fissano soglie.
- D. **Coerenza con Material 3 Expressive in SoliDS**: angoli arrotondati e forme piene sono compatibili con le indicazioni Apple [1][2]. Il trattamento "carta" di m1 (luce a 45°, bordi colorati) è superato e non va adottato.
- E. **Tre deliverable minimi del simbolo**: a colori su sfondo, monocromatico su trasparente e versione "solo primo piano" per i layer adattivi e Icon Composer.

## Contraddizioni e limiti

- **Material 2 e 3 non verificati direttamente**: le pagine sono renderizzate lato client e web.archive.org non era raggiungibile. I numeri delle keyline vengono da m1, che la pagina stessa dichiara non più mantenuto [6]. Le keyline M3 per le icone di prodotto, se esistono, non sono documentate qui.
- **Valori m1 di ombra e finitura** (20%, Y 4 dp, blur 4 dp, gradiente al 10%): li riporta il riepilogo automatico ma non li ho ritrovati nel testo grezzo, quindi restano non verificati. Il riepilogo segnala anche un'incoerenza nella pagina m1 sull'opacità dell'icona attiva su sfondo chiaro (87% contro 54%) e un uso misto di px e dp nel padding [6].
- **Nomenclatura Apple non allineata**: la HIG parla di "clear" e "tinted" [1], Icon Composer di "Mono" [3], la sessione WWDC25 di "monochrome glass" [2].
- **Apple non pubblica il raggio degli angoli né le misure della griglia interna**. Sono nei template (Figma, Sketch, PS/AI), che non ho aperto [8].
- **Default di Material Symbols incoerenti**: opsz 48 nello snippet, 24 nel font statico [7].
- **Date**: la pagina HIG riporta modifiche fino al 28 ottobre 2026. La pagina di Icon Composer richiede macOS Tahoe 26.4 [3], e Design Resources elenca template "iOS 27" [8]. Le specifiche potrebbero cambiare ancora.
- **Google Play** riporta date di migrazione del 2019: la pagina è vecchia ma resta la specifica in vigore [5].
- **Tutte queste regole valgono per le app icon, non per i loghi.** Usarle come vincoli del simbolo è una scelta di progetto (inferenza): non coprono il logotipo, le versioni orizzontali né le regole d'uso del marchio.

## Fonti e metodo

Metodo: ho usato WebFetch sulle URL ufficiali, la variante `.md` per Apple HIG, `curl` più l'estrazione del testo per l'HTML grezzo m1 e WebSearch per le conferme. Ho riportato solo i numeri trovati nelle pagine ufficiali. Data di accesso per tutte le fonti: 2026-12-03.

1. https://developer.apple.com/design/human-interface-guidelines/app-icons.md è la documentazione ufficiale Apple HIG. Letta: sì, per intero tramite la variante `.md`. La versione HTML (https://developer.apple.com/design/human-interface-guidelines/app-icons) non ha restituito contenuto (letta: no).
2. https://developer.apple.com/videos/play/wwdc2025/220/ è il video ufficiale con trascrizione (WWDC25, "Say hello to the new look of app icons"). Letta: sì, la pagina con la trascrizione, tramite riepilogo di WebFetch.
3. https://developer.apple.com/icon-composer/ è la pagina prodotto ufficiale Apple. Letta: sì.
4. https://developer.android.com/develop/ui/views/launch/icon_design_adaptive è la documentazione ufficiale Android, anche nella variante `.md.txt`. Letta: sì, per intero.
5. https://developer.android.com/google-play/resources/icon-design-specifications è la documentazione ufficiale di Google Play. Letta: sì, per intero.
6. https://m1.material.io/style/icons.html è la documentazione ufficiale Material Design 1, **versione storica e non più mantenuta**. Letta: sì, tramite WebFetch e l'HTML grezzo con curl.
7. https://developers.google.com/fonts/docs/material_symbols è la documentazione ufficiale Google Fonts per Material Symbols. Letta: sì.
8. https://developer.apple.com/design/resources/ è la pagina ufficiale Apple delle risorse. Letta: sì; i template elencati non sono stati scaricati.
9. https://m2.material.io/design/iconography/product-icons.html è la documentazione ufficiale Material 2. Letta: **no**, perché è renderizzata lato client. La copia su web.archive.org non è stata raggiungibile. I valori m2 (192 dp, 152 e 176 dp) li conferma solo lo snippet di WebSearch, che è una fonte secondaria.
10. https://m3.material.io/styles/icons/overview e https://m3.material.io/styles/icons/designing-icons sono la documentazione ufficiale Material 3. Letta: **no**, perché sono renderizzate lato client e restituiscono solo il titolo.
11. https://m2.material.io/design/platform-guidance/android-icons.html è la documentazione ufficiale Material 2. Letta: **no**, perché restituisce solo il titolo.
