---
title: Logo responsive, scalabilità e piccole dimensioni (favicon e icone web)
source: Evil Martians "How to Favicon in 2026"; web.dev (maskable icon, add manifest); MDN (manifest icons, rel, link); W3C Web App Manifest WD 2026-12-01; caniuse link-icon-svg; Microsoft Learn (app icon design e construction); Cursa (scalability checks); Clay; Webdesignerdepot; Dribbble/Unfold; Smashing Magazine; Kottke (Joe Harrison); JustCreative; Meta brand resources; GoWin Tools
date: 2026-12-03
type: research-report
---

# Logo responsive, scalabilità e piccole dimensioni (favicon e icone web)

## Sintesi

1. Un logo responsive è un **sistema di varianti**, non un unico file ridimensionato: man mano che lo spazio cala si tolgono elementi (tagline, wordmark, dettagli) fino a un nucleo minimo riconoscibile (es. la "D" di Disney, lo swoosh Nike) [10][11][12][13][14].
2. Per le piccole taglie le cause di fallimento ricorrenti sono **linee sottili, contropunzoni piccoli, spazi interni stretti, testo, gradienti**. Le correzioni: tratti più spessi o convertiti in campiture, contropunzoni allargati, meno dettagli interni, colori piatti [9][12][13][17].
3. I test da superare sono espliciti in [9]: taglie 16/32 (favicon), 48/64/128 (app icon), 40/80/160 in maschera circolare e quadrata (avatar), test monocromatico, **squint test** a 80–160 px e **blur test** a 32/64/128 px.
4. La **dimensione minima** si fissa empiricamente: la taglia più piccola che passa i test, più un margine; il lockup completo ha un minimo più alto del simbolo [9]. Dribbble/Unfold usa 24 px come soglia sotto cui il logo principale non va usato [12]; Meta fissa 16 px di larghezza per il logo Facebook in digitale [18].
5. L'**area di rispetto** si definisce con un'unità presa dal logo stesso (non in pixel fissi): Cursa propone 2u attorno al marchio e 1u tra simbolo e wordmark [9]; Meta usa ¼ della larghezza del logo [18].
6. Set favicon minimo moderno (Evil Martians, 2026): `favicon.ico` 32×32, `icon.svg` (con dark mode via `prefers-color-scheme`), `apple-touch-icon.png` 180×180 (logo 140×140), `icon-192.png`, `icon-512.png`, `icon-mask.png` 512×512 (logo 409×409) [1].
7. Le icone **maskable** hanno una safe zone circolare con raggio pari al **40%** della dimensione dell'icona (W3C, normativo) [7]; web.dev la descrive come cerchio centrale di raggio 40% della larghezza, con il 10% esterno ritagliabile [2].
8. Chromium richiede almeno icone manifest **192×192 e 512×512** [3]. MDN non fissa taglie, ma raccomanda `sizes` esatti per i raster e `any` per SVG [4].
9. Il supporto SVG favicon è salito a **92,55%** globale, con Safari supportato dalla 26.0 in poi (caniuse, dati letti il 2026-12-03) [8]; il dato del 72% riportato da Evil Martians è superato [1].
10. Contraddizione tecnica da gestire: web.dev "add manifest" suggerisce `"purpose": "any maskable"` [3], mentre web.dev "maskable icon" lo sconsiglia, perché l'icona usata come `any` risulta rimpicciolita dal padding [2]. Per il protocollo: file separati.

## 1. Il logo responsive come sistema di varianti

- **Definizione.** Dribbble/Unfold: un logo responsive ha elementi che variano leggermente per dispositivo o dimensione dello schermo, senza indebolire l'identità [12]. Webdesignerdepot: ridimensionare non basta; ogni contesto può richiedere una versione ridisegnata senza gli elementi superflui [11].
- **Il progetto di Joe Harrison (Responsive Logos, 2014–2015).** I loghi di Coca-Cola, Nike, Disney e Levi's perdono dettaglio e si astraggono al restringersi della finestra. Alla larghezza minima resta solo il nucleo: la "D" di Disney, lo swoosh Nike, la stella rossa Heineken, cioè "the bare minimum you need to render the logo recognizable" [14]. JustCreative descrive la sequenza Disney: castello + nome → "Walt Disney" → "Disney" → "D" [15]. Il sito originale responsivelogos.co.uk non è stato letto direttamente (solo fonti secondarie).
- **Livelli di variante.**
  - Clay li organizza per dispositivo. Desktop: logo completo (marchio + testo). Tablet: logo compresso, senza tagline o con forma astratta. Mobile: marchio molto semplificato o logo abbreviato [10].
  - Dribbble/Unfold, caso Testmo, ne elenca cinque: mono colore, full color orizzontale, small size semplificato, scala di grigi, verticale (stacked) per formati quadrati e social. Aggiunge varianti opzionali, come la versione tonda [12].
  - Smashing (2016): il percorso implicito negli esempi è logo completo → marchio semplificato + wordmark pulito → solo icona (Twitter = l'uccellino) [13].
- **Tecniche di riduzione** (JustCreative) [15]:
  - riempire i contorni, appiattire i gradienti, ammorbidire le forme fini, ispessire i tratti sottili;
  - togliere un elemento alla volta, partendo dal testo piccolo;
  - togliere il wordmark se il marchio è abbastanza distintivo (HubSpot, Domino's);
  - togliere il marchio se è troppo intricato (Pizza Express);
  - astrarre le immagini (Jaguar);
  - impilare in verticale.
- **Principi trasversali** (Webdesignerdepot) [11]:
  - partire da un concetto centrale, un singolo elemento che regge da solo;
  - usare la grafica vettoriale e componenti modulari;
  - preferire colori pieni o bicromie ai gradienti, e testare sia a colori sia in monocromia;
  - sfruttare lo spazio negativo;
  - mantenere coerenza di colori e forme tra le varianti (es. la "G" di Google).
- **Casi storici di semplificazione dovuta al mobile** [13]:
  - Facebook ha tolto la linea blu dalla "f" (2013);
  - Spotify ha eliminato le onde, che si perdevano a piccole dimensioni;
  - Google è passato dal serif sottile al sans serif con icona "G", perché il tratto sottile non scalava.
- **Dark mode come variante obbligata.** Clay ha creato per Snapchat una versione con fantasma bianco su nero, perché il bianco su giallo non era visibile in dark mode [10]. Le linee guida di brand responsive devono coprire scaling, versioni alternative, spaziature e dark mode [10].

## 2. Semplificazione progressiva per taglie: cosa sparisce e come rimediare

- **Linee sottili.** A piccole taglie spariscono. Correzione: aumentare lo spessore o convertire i tratti in forme piene [9]. Dribbble/Unfold: togliere linee e forme di dettaglio, mantenendo il concetto [12]. Microsoft: evitare gli estremi tra forme spesse e sottili, perché una silhouette bilanciata scala meglio [17].
- **Contropunzoni e spazi interni.** Quelli piccoli si chiudono. Correzione: allargarli, aprire le aperture, ridurre il dettaglio interno; allargare gli spazi troppo stretti [9].
- **Testo.** Microsoft sconsiglia la tipografia nelle icone, da usare solo se essenziale [17]. Per un logo personale il monogramma è l'eccezione tipica: è un'inferenza, non una regola delle fonti.
- **Numero di forme.** "Use as few shapes with as few corners as possible", più al massimo due metafore (meglio una) [17].
- **Colore.** Minimizzare gradienti, sovrapposizioni con opacità e tinte, per evitare complessità nello scaling [17]. Togliere i colori non necessari nella variante piccola [12].
- **16 px non è 32 px ridotto.** Secondo GoWin Tools (blog a bassa autorevolezza) "what works at 32 pixels does not necessarily work at 16"; ogni taglia ICO andrebbe ottimizzata a parte [19]. Evil Martians suggerisce di aggiungere un layer 16×16 al `.ico` solo se il 32×32 si ridimensiona male [1].
- **Microsoft, verifica del contrasto** [17]:
  - almeno metà dell'icona deve avere contrasto ≥ 3.0:1 sia su tema chiaro sia su tema scuro;
  - il giallo non passa mai su tema chiaro, i rossi sono difficili su tema scuro.

## 3. Test di leggibilità: 16/32/48 px, squint test, blur test

Il protocollo di test più dettagliato trovato è il Lab di Cursa [9] (fonte didattica, autore e data non indicati).

- **Preparazione.** Logo centrato in frame per ogni taglia. Esportare PNG a 1× e 2× (o 3×) e guardarli al 100% di zoom.
- **Test A, favicon.** 16×16 e 32×32. La silhouette si legge subito; contropunzoni e piccoli spazi non si riempiono.
- **Test B, app icon.** 48, 64 e 128 px, in quadrato e quadrato arrotondato. Bordi netti, centratura ottica, nessuna dipendenza da linee sottilissime (hairline).
- **Test C, avatar social.** 40, 80 e 160 px, in maschera circolare e quadrata, su fondo chiaro e scuro. Il marchio sopravvive al ritaglio.
- **Test D, grande formato.** Prova a circa 1 m, o stampa A4 vista da qualche passo. Curve morbide, giunzioni coerenti, spazio negativo bilanciato.
- **Test monocromatico.** Nero pieno su bianco e bianco pieno su scuro, senza gradienti né trasparenze. Va fatto alle taglie piccole e a 300–600 px.
- **Squint test.** Visione a 80–160 px di larghezza, poi allontanarsi o socchiudere gli occhi: silhouette e spazio negativo principale restano identificabili.
- **Blur test.** Sfocatura leggera a 32, 64 e 128 px, confrontata con l'originale. Il riconoscimento deve poggiare sulla struttura, non sui dettagli.
- **Ciclo di revisione.** Rifare prima i test falliti, poi l'intera checklist. Ricondurre il sintomo alla causa: spessore, spazi interni o eccesso di dettaglio.

Altre fonti sui test:
- Smashing: il test a piccole dimensioni deve essere un passo standard del lavoro di logo [13].
- Clay: test su dispositivi reali e display retina, più verifica del contrasto [10].
- Search result (non verificato in pagina): "view the actual 16px output", cioè guardare l'output reale a 16 px e non un file grande rimpicciolito [ricerca, fonte wildandfreetools non letta].

## 4. Dimensione minima e area di rispetto

- **Metodo (Cursa)** [9]:
  - trovare la taglia più piccola a cui il marchio primario passa i test e fissare il minimo un po' sopra, come margine;
  - fissare un minimo separato e più alto per il lockup completo;
  - definire una soglia "micro-mark", tipicamente sotto i 40–64 px o dove il dettaglio fine non si riproduce, sotto la quale si passa alla variante semplificata.
  - La fonte usa solo segnaposto (X px / Y mm), senza valori fissi.
- **Valori concreti trovati:**
  - Dribbble/Unfold: logo principale mai sotto **24 px** [12].
  - Meta: logo Facebook minimo **16 px** di larghezza in digitale e **6 mm** in stampa [18].
- **Area di rispetto:**
  - Cursa: un'unità *u* derivata dal logo (spessore del tratto, uno spazio interno, un elemento geometrico); **2u** di margine attorno al marchio; nel lockup 2u di margine esterno e **1u** tra simbolo e wordmark. Le versioni micro possono richiedere più spazio [9].
  - Meta: clear space = larghezza del logo ÷ 4, valido in ogni applicazione [18].
- **Pattern ricorrente** (da risultati di ricerca, guide non aperte singolarmente tranne Meta): l'area di rispetto si misura con un'unità interna al logo, cioè altezza, larghezza o altezza di una lettera, non in pixel fissi. Esempi citati, **non verificati in pagina**: W3C minimo 60 px per il logo e 45 px per il simbolo; Oxford, zona di esclusione pari al 30% dell'altezza.

## 5. Allineamento ai pixel (hinting) per le taglie piccole

- **Fonte autorevole disponibile: Microsoft.** Le icone sono costruite su una **griglia 48×48**, allineandovi le caratteristiche distintive. Gli angoli arrotondati usano raggio 2 px sulle curve esterne e 1 px su quelle interne, a 48×48. Ombre e valori vanno resi a 48×48 e poi scalati [17].
- **Windows e le taglie esatte.** Windows cerca prima la taglia esatta, altrimenti prende quella superiore e la riduce. Più taglie fornite significano più match "pixel-perfect". Minimo per le app: 16, 24, 32, 48 e 256 px, così Windows riduce sempre e non ingrandisce mai [16].
- **Hinting manuale (GoWin Tools, blog).** Si spostano curve, linee e bordi sui confini dei pixel per evitare la sfocatura da anti-aliasing. Si lavora in 1:1 sulla griglia, oppure 2:1 o 4:1 per le uscite 2× e 4×. L'anti-aliasing va usato in modo selettivo. Le icone 16 px fatte a mano superano quelle generate in automatico [19]. Fonte di bassa autorevolezza: va trattata come pratica comune, non come standard.
- **Fonti non lette.** Apple HIG "App icons" e Material Design "Product icons" non si sono caricati (pagine renderizzate via JavaScript). Le loro indicazioni su griglie e keyline **non sono incluse**.

## 6. Parte tecnica web: set di favicon minimo moderno

### 6.1 Il set di Evil Martians (riferimento di settore)

L'articolo, noto con lo slug "how-to-favicon-in-2021", oggi è intitolato "How to Favicon in 2026: Three files that fit most needs". Autore Andrey Sitnik, pubblicato il 2026-01-21 [1].

| File | Dimensione | Note dalla fonte [1] |
|---|---|---|
| `favicon.ico` | 32×32 | servito a `/favicon.ico`, senza hash di cache; layer 16×16 opzionale se il 32 si riduce male |
| `icon.svg` | quadrato, vettoriale | dark mode con `<style>@media (prefers-color-scheme: dark)` |
| `apple-touch-icon.png` | 180×180 | logo 140×140 su canvas 180, circa 20 px di padding, sfondo pieno |
| `icon-192.png` | 192×192 | manifest |
| `icon-512.png` | 512×512 | manifest |
| `icon-mask.png` | 512×512 | maskable, logo 409×409, safe zone circolare; verifica con maskable.app |

HTML consigliato [1]:
```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
```

Altre note della fonte [1]:
- `sizes="32x32"` sull'ICO aggira un bug di Chrome che sceglierebbe l'ICO invece dell'SVG. Nel 2023 ha sostituito il precedente `sizes="any"`.
- `rel="shortcut icon"` non è valido.
- Il mask-icon di Safari non serve più da Safari 12.
- Le tile di Windows non sono più necessarie.
- Il link al manifest serve solo per le PWA.
- Incoerenza interna: il riepilogo parla di "five icons and one JSON file", ma la lista contiene sei immagini; il titolo dice "three files".

Dark mode nell'SVG [1]: un blocco `<style>` con `@media (prefers-color-scheme: dark) { .a { fill: #f0f0f0 } }` e una classe sul path. Per loghi in bianco e nero si invertono nero e bianco.

### 6.2 Standard e documentazione (MDN, W3C)

- **`rel="icon"`** (MDN) [5]:
  - con più `<link rel="icon">` il browser sceglie tramite `media`, `type` e `sizes`; a parità vince l'ultimo; se il formato non è supportato passa al successivo;
  - `shortcut` "is non-conforming, ignored and web authors must not use it anymore";
  - `apple-touch-icon` è un valore **non standard**; iOS non usa `rel=icon` né `sizes` per le Web Clip.
- **`sizes`** (MDN `<link>`) [6]:
  - `any` per i formati vettoriali (`image/svg+xml`), oppure una lista `WxH`;
  - ICO e ICNS possono contenere più taglie; ICO ha il supporto cross-browser migliore;
  - "Usually, it is sufficient to provide a large image, such as 192x192, and let the browser scale it down";
  - i browser richiedono `/favicon.ico` in automatico e i dispositivi Apple `/apple-touch-icon.png`, ma i link espliciti proteggono da cambi di convenzione.
- **Manifest `icons`** (MDN, ultima modifica 2025-06-23, "Limited availability") [4]:
  - solo `src` è obbligatorio;
  - `sizes` esatti raccomandati per i raster, `any` per SVG;
  - `type` consigliato, perché evita il MIME sniffing;
  - valori di `purpose`: `any` (default), `maskable`, `monochrome` (il browser scarta il colore e usa solo l'alpha come maschera);
  - le parole chiave non riconosciute sono ignorate;
  - il caricamento delle icone è soggetto alla CSP `img-src`.
- **W3C Web App Manifest** (Working Draft del 2026-12-01, "not stable") [7]:
  - la safe zone è "a circle with center point in the center of the icon and with a radius of 2/5 (40%) of the icon size", calcolata sul lato minore;
  - lo user agent "MUST NOT make any pixel within the safe zone transparent";
  - per `monochrome` lo user agent usa solo l'alpha, con un colore a sua scelta.

### 6.3 web.dev (Google)

- **Maskable icon** (Thomas Steiner, Tiger Oakes) [2]:
  - contenuto importante in un cerchio centrale di raggio 40% della larghezza;
  - il 10% esterno può essere ritagliato;
  - l'immagine deve essere opaca e con padding;
  - `any` su Android viene ridimensionato su fondo bianco, `maskable` toglie il fondo bianco;
  - strumenti di verifica: Chrome DevTools > Application > Icons "Show only the minimum safe area for maskable icons", poi maskable.app ed editor;
  - **sconsiglia** di usare la stessa icona come `any` e `maskable`, perché il padding rimpicciolisce il contenuto: le icone `any` vanno disegnate come favicon, con trasparenza e senza padding extra.
- **Add manifest** [3]:
  - per Chromium servono **almeno 192×192 e 512×512**; ogni icona con `src`, `sizes` e `type`;
  - incrementi di 48dp se si vuole scalare in proprio, per risultati pixel-perfect;
  - le icone SVG sono supportate da Chromium, ma restano "congelate" allo stato dell'installazione; serve sempre un fallback raster;
  - lo splash screen Chrome usa name, `background_color` e icone: 192 e 512 bastano.

### 6.4 Supporto SVG favicon

- caniuse "link-icon-svg", letto il 2026-12-03: **92,55%** globale. Safari desktop e iOS **non** supportati fino alla 18.7, **supportati dalla 26.0** [8].
- Ne segue che l'ICO 32 resta il fallback necessario, mentre l'SVG con dark mode è ormai la favicon effettiva per la grande maggioranza degli utenti (inferenza dai dati).

## Indicazioni operative per un protocollo di creazione logo

### A. Varianti del sistema logo da produrre

| # | Variante | Uso | Origine |
|---|---|---|---|
| V1 | Lockup completo orizzontale (simbolo + wordmark "soli" + eventuale descrittore) | header Storybook, README, documentazione | dalla fonte: livello "full/desktop" [10][12][13] |
| V2 | Lockup verticale (stacked) | formati quadrati, social, og:image | dalla fonte [11][12][15] |
| V3 | Simbolo/marchio da solo | header compatti, mobile, avatar | dalla fonte [10][13][14] |
| V4 | Monogramma/micro-mark semplificato (ridisegnato, non ridotto) | favicon 16/32, maschere piccole | dalla fonte [9][12][19]; uso del monogramma per un marchio personale = **inferenza** |
| V5 | Monocromo positivo (nero) e negativo (bianco) di V1–V4 | stampa, `purpose: monochrome`, fondi colorati | dalla fonte [4][9][12][17] |
| V6 | Variante dark mode | `prefers-color-scheme`, Storybook dark | dalla fonte [1][10][17] |
| V7 | Variante maskable (simbolo nel cerchio di raggio 40%, sfondo pieno) | icona PWA Android | dalla fonte [2][7] |

### B. File tecnici web da produrre

| File | Taglia | Contenuto | Origine |
|---|---|---|---|
| `favicon.ico` | 32×32 (+16×16 se serve) | V4 | dalla fonte [1] |
| `icon.svg` | vettoriale, `sizes="any"` | V4 con `@media (prefers-color-scheme: dark)` | dalla fonte [1][6] |
| `apple-touch-icon.png` | 180×180, logo 140×140, sfondo pieno | V3/V4 | dalla fonte [1] |
| `icon-192.png` | 192×192, `purpose` any | V3/V4 trasparente | dalla fonte [1][3] |
| `icon-512.png` | 512×512, `purpose` any | V3/V4 trasparente | dalla fonte [1][3] |
| `icon-mask.png` | 512×512, logo ≤ 409×409, opaco | V7, `purpose: maskable` (file separato) | dalla fonte [1][2][7] |
| `icon-monochrome.png` / SVG | 512 o `any` | V5 solo alpha, `purpose: monochrome` | dalla fonte [4][7]; opportunità per SoliDS = **inferenza** |
| Manifest | solo se Storybook o sito diventano installabili | | dalla fonte [1]: il manifest serve solo alle PWA |

Nota per SoliDS (**inferenza**): Storybook su GitHub Pages e README npm non sono PWA. Il minimo indispensabile è quindi `favicon.ico` + `icon.svg` + `apple-touch-icon.png`; 192, 512 e maskable servono solo se si aggiunge un manifest.

### C. Test da superare (gate del protocollo)

| Test | Criterio di passaggio | Origine |
|---|---|---|
| T1 Favicon 16 e 32 px al 100% di zoom | silhouette immediata, contropunzoni aperti | dalla fonte [9] |
| T2 App icon 48/64/128 in quadrato e quadrato arrotondato | bordi netti, centratura ottica, niente hairline | dalla fonte [9] |
| T3 Avatar 40/80/160 in maschera circolare e quadrata, fondo chiaro e scuro | marchio integro dopo il ritaglio | dalla fonte [9] |
| T4 Monocromo pieno (nero su bianco, bianco su scuro) | riconoscibile senza colore | dalla fonte [9][11] |
| T5 Squint test a 80–160 px | silhouette e spazio negativo identificabili | dalla fonte [9] |
| T6 Blur test a 32/64/128 px | riconoscibilità affidata alla struttura | dalla fonte [9] |
| T7 Grande formato (1 m o A4 a distanza) | curve, giunzioni e spazio negativo puliti | dalla fonte [9] |
| T8 Safe zone maskable | nulla di essenziale fuori dal cerchio di raggio 40%; verifica con DevTools e maskable.app | dalla fonte [2][7] |
| T9 Contrasto su tema chiaro e scuro | ≥ 3.0:1 su almeno metà dell'icona | dalla fonte, ma è la regola Microsoft per le app icon [17]; applicarla al logo SoliDS = **inferenza** |
| T10 Output reale renderizzato nel browser (tab chiara e scura) | favicon SVG giusta in dark mode; ICO scelto solo dove serve | **inferenza** basata su [1][5][8] |
| T11 Allineamento ai pixel della variante 16/32 | bordi orizzontali e verticali su pixel interi, senza mezze tinte sui bordi principali | pratica da [19] (blog); griglia di Microsoft [17]; applicazione all'SVG = **inferenza** |

### D. Regole di definizione (da mettere nelle brand guideline SoliDS)

- **Dimensione minima:** taglia più piccola che passa T1–T6, più un margine; un minimo per V1 e uno, più basso, per V3. Sotto la soglia micro si passa a V4 [9]. Valori di riferimento esterni: 24 px [12], 16 px [18]. Per SoliDS il valore va misurato, non copiato (**inferenza**).
- **Area di rispetto:** unità *u* interna al logo; 2u attorno, 1u simbolo–wordmark [9]. In alternativa ¼ della larghezza [18].
- **Costruzione:** pochi shape e pochi angoli [17]; niente gradienti nelle varianti piccole [11][17]; tratti convertiti in campiture per V4 [9][15].

## Contraddizioni e limiti

- **`any maskable` sì o no.** web.dev "add manifest" lo suggerisce [3]; web.dev "maskable icon" lo sconsiglia [2]; Evil Martians usa file separati [1]. Scelta prudente: file separati.
- **Safe zone.** W3C: raggio 40% del lato minore [7]. Evil Martians: logo 409×409 su 512, cioè circa l'80% del lato, coerente con un diametro di 0,8 [1]. web.dev aggiunge "10% esterno ritagliabile" [2]. Le tre descrizioni sono compatibili.
- **Supporto SVG favicon.** 72% secondo Evil Martians (dato datato) contro 92,55% secondo caniuse al 2026-12-03, con Safari 26+ [1][8].
- **Conteggio file di Evil Martians.** Il titolo dice "three files", il riepilogo "five icons and one JSON", la lista ha sei immagini [1]. Il set minimo dipende dal fatto che il sito sia o no una PWA.
- **ICO a più taglie.** MDN valorizza l'ICO multi-taglia [6]; Evil Martians consiglia un solo 32×32, con il 16 opzionale [1]; GoWin sostiene che il 16 vada disegnato a parte [19].
- **MDN e le taglie manifest.** MDN non indica 192/512 [4]: è un requisito Chromium documentato da web.dev [3], non uno standard W3C.
- **Squint e blur test.** L'unica fonte con parametri numerici è Cursa, di autore e data ignoti [9]. È una pratica diffusa, ma la fonte è didattica e non autorevole.
- **Hinting.** Nessuna fonte autorevole letta sull'hinting delle favicon. Microsoft dà la griglia 48 per le app icon [17]; il resto viene da un blog [19].
- **Fonti non raggiungibili:**
  - Viget: HTTP 429 a ogni tentativo;
  - dev.to/alphashark: 404;
  - Creative Bloq (M. Flarup, 2020): contenuto troncato, letti solo titolo e indice;
  - Apple HIG e Material product icons: pagine JS, nessun contenuto;
  - PDF brand W3C: oltre il limite di dimensione;
  - web.archive.org: non accessibile allo strumento.
- **Dati non verificati in pagina.** I valori di brand guideline di W3C, Oxford, Google Season of Docs e altri vengono solo da un riassunto di ricerca e sono segnalati come tali. Solo Meta è stato verificato [18].
- **Bias delle fonti.** Clay, Dribbble/Unfold, Webdesignerdepot e JustCreative sono agenzie o blog con interessi commerciali. I loro principi convergono, ma non sono standard.

## Fonti e metodo

Metodo: WebFetch sulle pagine indicate e su fonti autorevoli aggiuntive (W3C, MDN, caniuse, Microsoft Learn), WebSearch per trovare le fonti mancanti. Data di accesso per tutte: 2026-12-03.

1. https://evilmartians.com/chronicles/how-to-favicon-in-2021-six-files-that-fit-most-needs. Blog tecnico di riferimento (Evil Martians, A. Sitnik); oggi intitolato "How to Favicon in 2026", pubblicato 2026-01-21. Letta: sì.
2. https://web.dev/articles/maskable-icon. Documentazione Google (T. Steiner, T. Oakes). Letta: sì.
3. https://web.dev/articles/add-manifest. Documentazione Google. Letta: sì.
4. https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Manifest/Reference/icons. MDN, modificata 2025-06-23. Letta: sì.
5. https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/rel. MDN. Letta: sì.
6. https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/link. MDN. Letta: sì.
7. https://www.w3.org/TR/appmanifest/. Standard W3C, Working Draft 2026-12-01. Letta: sì (sezioni 2.1–2.4).
8. https://caniuse.com/link-icon-svg. Dati di compatibilità. Letta: sì.
9. https://cursa.app/en/page/logo-design-foundations-scalability-and-legibility-checks. Corso online, autore e data non indicati. Letta: sì.
10. https://clay.global/blog/responsive-logo-design. Blog di agenzia (D. Nuykina), 2025-06-16, aggiornato 2026-03-06. Letta: sì.
11. https://webdesignerdepot.com/everything-you-need-to-know-about-responsive-logo-design. Blog (M. Walton), 2023-12-27. Letta: sì.
12. https://dribbble.com/stories/2020/10/20/responsive-logo-design-process. Blog (B. Oberemok, Unfold), 2020-10-20. Letta: sì.
13. https://www.smashingmagazine.com/2016/04/logo-design-responsive-websites/. Rivista di settore (J. Tarr), 2016-04-14. Letta: sì.
14. https://kottke.org/15/01/responsive-logos-and-abstraction-in-design. Blog, 2015-01-12, sul progetto di Joe Harrison. Letta: sì.
15. https://justcreative.com/the-designers-guide-to-responsive-logos/. Blog (J. Cass), 2023-04-24. Letta: sì.
16. https://learn.microsoft.com/en-us/windows/apps/design/style/iconography/app-icon-construction. Documentazione Microsoft, 2026-07/08. Letta: sì.
17. https://learn.microsoft.com/en-us/windows/apps/design/style/iconography/app-icon-design. Documentazione Microsoft. Letta: sì.
18. https://www.meta.com/brand/resources/facebook/logo/. Brand guideline ufficiale Meta. Letta: sì.
19. https://gowintools.pages.dev/blog/16x16-favicon-story/. Blog, bassa autorevolezza, senza autore né data. Letta: sì.
20. https://www.viget.com/articles/responsive-logos-part-1-tips-for-adapting-logos-for-small-screens. Blog di agenzia. Letta: **no** (HTTP 429, tre tentativi).
21. https://dev.to/alphashark/what-makes-a-logo-work-at-16x16-pixels-c4i. Blog. Letta: **no** (HTTP 404).
22. https://creativebloq.com/illustrator/create-perfect-favicon-12112760. Rivista (M. Flarup, 2020-01-22). Letta: **parziale**, solo titolo e indice (contenuto troncato).
23. https://developer.apple.com/design/human-interface-guidelines/app-icons. Documentazione Apple. Letta: **no** (pagina JS senza contenuto).
24. https://m2.material.io/design/iconography/product-icons.html. Documentazione Google Material. Letta: **no** (pagina JS senza contenuto).
25. https://www.w3.org/cms-uploads/w3c-brand-standards-2025-10.pdf. Brand guideline W3C. Letta: **no** (oltre il limite di dimensione); i valori citati in §4 vengono da un riassunto di ricerca.
