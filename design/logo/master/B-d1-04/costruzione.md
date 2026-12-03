---
title: Master B (D1-04 «SOLİ» / Ṡ) — costruzione
fase: F3 (costruzione del master)
protocollo: .claude/skills/logo-creation-protocol.md §F3
brief: design/logo/brief.md (§C struttura e personalità, §E uso di IA)
revisione di partenza: design/logo/tests/g2-revisione.md §«Candidato B»
stato: base di costruzione — NON è il master definitivo
created: 2026-12-03
---

# Master B — costruzione

> **Questa è una base di costruzione, non il master definitivo.** L'ha generata un agente IA con
> `_build.py`, da nodi definiti a mano nello script. Il brief (§E.1) chiede che il master di F3 si costruisca
> e si riveda a mano, nodo per nodo: l'autore rifinisce questi tracciati in un editor vettoriale. Le misure
> sotto sono il punto di partenza e la motivazione di ogni scelta; dove l'autore cambia un valore, aggiorna
> anche questa pagina. La verifica G3 la fa un revisore separato, non chi ha prodotto questo lavoro.

File: `wordmark.svg`, `mark.svg`, `mark-small-16.svg`, `mark-small-24.svg`, `mark-small-32.svg`,
`appicon-1024.svg`, `lockup.svg`, `lockup-verticale.svg` (in più, richiesto dal brief §C), `sheet.html`,
`sheet.png`. Rigenerazione: vedi `prompt.md`.

## 1. Unità base

**u = 1/24 del lato del monogramma = 40 unità di disegno** (monogramma 24 u = 960). Il wordmark usa la stessa u:
il monogramma è un estratto del wordmark alla stessa scala, quindi una sola griglia vale per tutte e tre le
forme. Le coordinate del master sono intere; i nodi strutturali (aste, linee di base, maiuscole, punto) cadono su
multipli di u o di 0.05 u, le correzioni ottiche (overshoot, spessori dei tondi) stanno fuori griglia e sono
dichiarate in `correzioni-ottiche.md`.

Allineamento ai token: 1 u corrisponde a 1/24 del lato come la keyline delle icone; il confronto con la scala
spacing/radius di `src/tokens/` non è stato fatto (punto aperto §7).

## 2. Misure (in u)

### Verticali

| Misura | Valore | Note |
|---|---|---|
| Linea di base | 0 | |
| Altezza delle maiuscole H | **14 u** (560) | |
| Overshoot dei tondi (S, O) | ±0.25 u (10) | sotto la base e sopra H; 1.8% di H |
| Luce H → punto | **2 u** nominali (80) | 1.9 u visibili per l'overshoot del punto |
| Punto | da 16 u a 20 u, centro a **18 u** | diametro nominale **4 u**, disegnato 4.2 u |

### Spessori

| Tratto | Valore | Rapporto |
|---|---|---|
| Asta dritta V (L, I) | **3 u** (120) | V/H = 0.214 (Archivo 700: 0.217) |
| Orizzontale dritto (braccio della L) | 2.7 u (108) | 90% di V |
| Verticale curvo (fianchi di O e S) | 3.15 u (126) | +5% su V |
| Orizzontale curvo (sommità e fondo di O e S) | 2.7 u (108) | 86% del verticale curvo |
| Spina della S (perpendicolare, al centro) | 2.98 u (119) | misurata dallo script, vedi `correzioni-ottiche.md` §3 |
| Punto | 4 u nominali | **4/3 di V**: vedi §4 |

### Larghezze (scatola del segno)

| Lettera | Larghezza | Archivo 700 (riferimento, a parità di H) |
|---|---|---|
| S | 11.7 u (468) | 12.1 u |
| O | 13.9 u (556) | 14.3 u |
| L | 8.8 u (352) | 10.1 u |
| I | 3 u (120) | 3 u |

### Spaziatura e kerning ottico (luce fra le scatole, coppia per coppia)

In maiuscolo la spaziatura decide il tono. Il wordmark ha un tracking leggermente aperto (Butterick: maiuscolo
positivo), poi kerning ottico manuale per coppia.

| Coppia | Luce | Motivo |
|---|---|---|
| S–O | **1.8 u** (72) | tondo-tondo: i bianchi ai lati di S e O sono già grandi, serve la luce minore |
| O–L | **2.6 u** (104) | tondo-dritto: l'asta della L dà un bordo pieno, quindi più luce del tondo-tondo |
| L–I | **1.5 u** (60) | il vuoto sopra il braccio della L aggiunge luce ottica; con 1.9 u (primo giro) la I si staccava dalla parola |

Larghezza totale del wordmark: 43.3 u (1732). Il wordmark non ha un secondo master di spaziatura per le taglie
sotto 24 px: a 20 px regge (foglio), ma va verificato (punto aperto §7).

### Monogramma

| Misura | Valore |
|---|---|
| Quadrato | 24 u × 24 u |
| Asse della S e del punto | x = 12 u (asse del quadrato) |
| Traslazione della S | dx = 246, dy = 113 (vedi `correzioni-ottiche.md` §4) |
| Margini risultanti | sotto 2.6 u, sopra 1.1 u, ai lati 6.15 u |

### Lockup

| Forma | Regola |
|---|---|
| Orizzontale | segno a **1.5 ×** (la sua u vale 1.5 u del wordmark), luce **6 u** fra segno e wordmark; il corpo della S del segno e le maiuscole condividono la linea mediana (7 u) |
| Verticale | segno a **2 ×**, centrato sull'asse del wordmark, base della S del segno a **10 u** sopra la linea delle maiuscole |

L'area di rispetto non è ancora fissata; proposta di partenza: 2 u del wordmark attorno al lockup, come in
`wiki/concepts/logo-responsive-varianti-favicon.md` §5.

## 3. Carattere di partenza e ogni modifica, con la ragione

**Carattere di partenza: Archivo 700, larghezza 100 (OFL)**, quello di D1-04. È usato **solo come riferimento
di proporzioni** (rapporto asta/maiuscole, overshoot, larghezze, misurati con `fontTools`). Nessun tracciato del
font entra nei file: tutte le lettere sono ridisegnate nello script con nodi espliciti. Il brief vieta di
lasciare il font quasi intatto.

| Lettera | Modifica rispetto ad Archivo | Ragione concettuale |
|---|---|---|
| **S** | **ridisegnata da zero**: simmetrica per rotazione di 180° (la metà bassa è la metà alta ruotata), terminali tagliati in **verticale** (Archivo: in orizzontale), spina come **una sola curva** fra due estremi, 12 nodi | *Stabile*: la simmetria per rotazione è l'equilibrio che una S può avere senza diventare speculare; il punto, sull'asse di rotazione, ne fa il centro. *Non freddo*: i tagli verticali tengono aperta la bocca della S (i grotteschi «da banca» la chiudono con tagli orizzontali) e la tengono leggibile a 16 px. *Preciso*: pochi nodi, tutti sugli estremi o sui tagli. È la S del marchio, non quella di un font: il monogramma non è più «una S con un puntino» presa da un carattere |
| **O** | ovale quasi tondo, 13.9 × 14.5 u (Archivo: più largo che alto), maniglie 0.60 (esterno) e 0.58 (interno), cioè appena squadrato | *Contro il corporate freddo*: il maiuscolo largo e squadrato è la cifra dei loghi bancari. Una O tonda e un po' stretta scalda il blocco maiuscolo senza diventare «lettering tondo di tendenza» (S2). Non porta accenti (C10) |
| **L** | ridotta da 10.1 u a 8.8 u di larghezza; braccio 2.7 u (90% dell'asta) | Il braccio lungo lasciava un vuoto fra L e I che spezzava la parola in «SOL İ». Più corto, la I resta attaccata alla parola |
| **I** | asta piena di 3 u **con il punto** | È il concetto D1-04: il dettaglio personale (la i di «oli») sopravvive al maiuscolo. Risolve M6: la I puntata non si confonde con la L (SOIL, SOLL) |
| **Punto** | tondo, diametro 4 u (4/3 dell'asta), luce 2 u, centrato sull'asse della I | Vedi §4: proporzione e posizione sono la parte proprietaria del segno |

Grafia di `wordmark.svg`: **SOLİ**. Il carattere Unicode equivalente è U+0130 (İ maiuscola con punto, turco).

## 4. Le correzioni della revisione G2, una per una

1. **Distintività da costruire nel disegno (G2.6).** Tre leve, tutte nel disegno e non nel font.
   - **S propria**: vedi §3, è il cambiamento più grande.
   - **Proporzione del punto**: il punto è **più grosso dell'asta** (4 u contro 3 u). Nei caratteri il punto della
     i e i diacritici sono uguali o più piccoli dell'asta. Qui il punto pesa come un elemento del segno: è l'unico
     accento, quindi è l'unica cosa fuori misura. Non arriva alla scala di D1-07 (punto grande quanto il contropunzone),
     che faceva leggere palla o sole (C8).
   - **Posizione del punto**: nel monogramma il punto sta **sull'asse di rotazione della S**. Il segno ha così due
     simmetrie che si incontrano nello stesso asse: rotazione per la S e asse verticale per il punto. Ṡ in un font
     mette il punto dove capita l'accento della lettera; qui la posizione è una conseguenza della costruzione.
2. **Il punto del mark è lo stesso della I.** Dichiarato: **il monogramma è un estratto del wordmark**. È la S
   del wordmark più il punto della I, con la stessa u, lo stesso diametro (4 u + overshoot) e la stessa luce dalla
   linea delle maiuscole (2 u). Lo script lo garantisce: `mark_raw()` usa le stesse funzioni `glyph_S` e `dot` del
   wordmark, con le stesse costanti `D`, `G`, `DOT_CY`. Nel lockup la regola tiene: i due punti sono lo stesso oggetto
   a due scale.
3. **«SOLi» misto e «İ» turca.**
   - **İ turca**: in turco «SOLİ» è il maiuscolo corretto di «soli», perché il maiuscolo di «i» è «İ» (mentre «SOLI»
     senza punto si leggerebbe «solı»). Per un lettore turco quindi il wordmark si legge giusto. Nessun significato
     turco problematico emerso, ma non è stato verificato da un madrelingua (punto aperto).
   - **«SOLi» misto**: il rischio resta, e il punto più grosso dell'asta lo **aumenta** (a 20 px la I puntata ricorda una
     «i» minuscola alta). Lo tengo per scelta: la lettura «SOLi» non è una lettura errata del nome (resta «soli»), e
     dice proprio che la i porta il dettaglio personale. La leva per ridurlo esiste: punto = V (3 u) e luce 1.5 u, che
     però avvicina il punto alla scala di un accento e peggiora la lettura «s accentata» a 16 px. Va misurato in F4,
     con la domanda «è maiuscolo o misto?».
   - **GAP-023**: la grafia maiuscola **SOLİ** chiuderebbe GAP-023 per tutto il sistema (wordmark, lockup; il
     monogramma è già una maiuscola). **Proposta, non decisione**: decide l'autore. Il nome del pacchetto
     `@soli92/solids` resta minuscolo nel codice, il marchio è un'immagine.
4. **Archivo maiuscolo largo e «corporate freddo» (G2.2/S1).** Le contromisure sono tutte nel disegno: lettere più
   strette del font (S −3%, O −3%, L −13%); O quasi tonda invece che larga; bocca della S aperta dai tagli verticali;
   punto tondo e più grosso dell'asta come unico elemento morbido; spaziatura aperta. Il peso resta alto (V/H = 0.21)
   perché il brief vuole «solido» e la tenuta a 16 px. Il rischio non è eliminato: un blocco di 4 maiuscole pesanti
   resta istituzionale. Va giudicato in F4 (P2 attributi) e dall'autore a occhio.
5. **Gesto di D1-05 (terminale che diventa punto).** **Non usato.** Nel wordmark darebbe due punti (terminale della S
   e punto della I): due accenti, contro T3. Nel monogramma il punto sarebbe un pezzo della S e non il punto della I,
   quindi il segno non sarebbe più un estratto del wordmark (correzione 2). Il test di lettura non ha dato un
   vantaggio a D1-05 su D1-04 (entrambi letti «s» a 32 px). Resta come riserva se F4 boccia la distintività di Ṡ.

### La lettura «s accentata» a 16 px

Il test G2 (P1) ha letto il monogramma a 16 px come «s accentata»: il punto si legge come diacritico. **Lo accetto e
lo governo col disegno, senza contrastarlo.** Una S con un punto sopra è proprio il concetto (Ṡ), e la lettura non
è nella tabella M1-M8. Il disegno deve evitare solo che il punto sembri un accento *direzionale* (acuto o grave),
cioè un'altra lettera. Per questo il punto:
- è tondo, quindi senza direzione;
- sta esattamente sull'asse;
- è più grosso dell'asta (un accento tipografico è più piccolo);
- è staccato con una luce di circa metà del suo diametro (1 px a 16, 2 px a 24 e 32).

Aumentare ancora la luce a 16 px non si può senza rimpicciolire la S. La domanda per F4 diventa: «la S con il punto
sembra una lettera accentata qualsiasi o un segno?».

## 5. Varianti small (ridisegnate, non ridotte)

Stessa topologia della S master (12 nodi, simmetria per rotazione, tagli verticali), parametri rifatti a mano per
ogni griglia di pixel. Tutte le coordinate, maniglie comprese, sono intere.

| Taglia | S (l × a) | Verticali / orizzontali | Spina | Punto | Luce | Posizione |
|---|---|---|---|---|---|---|
| 16 | 9 × 10 px | 3 / 2 px | 2.3 px | 3 px, angoli smussati a 45° (ottagono) | 1 px | S x 3-12, punto x 6-9: asse a 7.5, mezzo pixel a sinistra del centro |
| 24 | 12 × 14 px | 4 / 3 px | 3.3 px | 4 px, tondo (maniglia 1) | 2 px | centrato su x = 12 |
| 32 | 16 × 20 px | 5 / 4 px | 4.5 px | 6 px, tondo (maniglia 2) | 2 px | centrato su x = 16 |

- **Tratti ispessiti**: i verticali curvi passano da 3.15 u in scala (2.1 / 3.2 / 4.2 px) a 3 / 4 / 5 px. Gli
  orizzontali restano su pixel interi (2 / 3 / 4), perché in altezza lo spazio è contato: tre orizzontali più due
  contropunzoni in 10 px.
- **Bocca aperta**: il terminale è più corto che nel master (taglio a 1 px dal bordo destro), così il contropunzone
  alto resta aperto a destra.
- **16 px fuori centro di mezzo pixel**: un punto di 3 px e una S di 9 px hanno l'asse a mezzo pixel. Si sceglie il
  pixel intero (nitidezza) invece del centro esatto (sfocatura su due colonne).
- Il punto a 16 px è un ottagono: con nodi interi un cerchio di 3 px non si può disegnare, e a 16 px l'ottagono si
  rasterizza come un punto tondo (foglio, raster ×8).

## 6. App icon e avatar

`appicon-1024.svg` è un fondo pieno con il segno **in negativo**: un solo tracciato, fondo meno segno. Il colore del
fondo arriva in F5. Il segno è il monogramma a 0.70 × e mantiene la posizione ottica del monogramma.

- Scatola del segno: x 348-676, y 248-818 (in pixel dell'SVG). La zona sicura 61% va da 199.7 a 824.3, quindi il
  segno ci sta, con 6 px di margine in alto.
- Distanza massima dal centro: 306 px, contro i 409.6 px del cerchio maskable (raggio 40%). Il segno sta nel cerchio.
- Spessore minimo: spina 0.70 × 119 = 83 px, cioè 1/12 del lato. Il protocollo chiede almeno 1/24.

Le coordinate scalate sono arrotondate all'intero (errore ≤ 0.5 px su 1024). Nel foglio l'avatar circolare è
provato con l'icona piena e con il segno positivo, a 40, 80 e 160 px.

## 7. Cosa l'autore deve rivedere a mano

Nodi e punti, in ordine di priorità.

1. **S, terminali (nodi A/B e A'/B')**: taglio verticale a x = 11 u, lungo 2.7 u. Le maniglie `tA` e `vB` sono a
   occhio: controllare che il terminale non «cada» e che lo spessore vicino al taglio sia uguale a quello della
   sommità. Va deciso se il taglio resta verticale puro o se va inclinato di pochi gradi.
2. **S, angolo alto-sinistro del contropunzone** (L_i → I_t, maniglie 44 e 66): è il punto più squadrato della S.
   Va ammorbidito senza stringere il contropunzone.
3. **S, spina** (L_o → R_i', maniglie 160 e 64, asimmetriche): la continuità all'attacco con le pance è G1 per
   costruzione (maniglie verticali allineate), quella G2 va controllata a occhio con il pettine di curvatura.
4. **S, sommità a x = 230** (6 unità a sinistra del centro): serve a equilibrare la pancia alta con il terminale.
   Confermare con il monogramma visto da solo a 96 px.
5. **Posizione verticale del monogramma** (dy = 113): il margine sopra il punto è 1.1 u, quello sotto la S 2.6 u.
   È un compromesso fra centro della scatola e baricentro (`correzioni-ottiche.md` §4): decidere guardando il
   quadrato a 96 px e l'avatar.
6. **O**: maniglie 0.60 e 0.58. Valutare se la O deve restare così tonda (calore) o stringersi ancora.
7. **L–I**: luce 1.5 u e braccio 8.8 u. Controllare SOLİ a 20 px: la I non deve staccarsi.
8. **Punto**: diametro 4 u + 0.1 u per lato. È la decisione più identitaria: provare 3.5 u e 4.5 u prima di
   fissarlo, anche per la lettura «SOLi».
9. **Small 16**: terminale di 2 px, punto ottagonale, asse a mezzo pixel. Rivedere pixel per pixel su un monitor 1×.
10. **Small, maniglie a lunghezza zero** (`k_li = 0` nelle small): qualche curva ha una maniglia ritratta. È
    ammesso, ma l'editor potrebbe segnalarlo.
11. **App icon e lockup**: le coordinate scalate (0.70 ×, 1.5 ×, 2 ×) sono arrotondate. Ricontrollare i nodi dopo
    la rifinitura della S, perché derivano dal monogramma.
12. **Giunzione interna della L**: angolo vivo senza intaglio. Valutare un piccolo assottigliamento se a 20 px
    l'angolo «impasta».

Punti aperti, oltre ai nodi:
- allineamento di u alla scala spacing/radius dei token;
- un secondo master di spaziatura per il wordmark sotto 24 px;
- lettura turca da confermare con un madrelingua;
- area di rispetto del lockup;
- GAP-023 (grafia), che decide l'autore.
