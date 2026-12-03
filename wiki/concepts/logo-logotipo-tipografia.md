---
id: logo-logotipo-tipografia
type: concept
title: "Logo — logotipo, wordmark e tipografia"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-logotipo-tipografia.md"
  - "raw/2026-12-03-logo-chermayeff-geismar-haviv.md"
  - "raw/2026-12-03-logo-paul-rand-maestri.md"
  - "raw/2026-12-03-logo-ricerca-accademica-valutazione.md"
---

# Logo — logotipo, wordmark e tipografia

**[F]** = dalla fonte; **[I]** = inferenza del report. Fonte principale: [[sources/logo-logotipo-tipografia]] (pagina source omonima: i link a questa coppia usano il percorso `sources/` o `concepts/`). Per colore, forma del simbolo e altro vedi le altre pagine del tema ([[logo-indice]]). Il tipo del DS è documentato in [[foundations/typography]].

## 1. Terminologia (Google Fonts Knowledge, testo integrale)

Logo = combinazione riproducibile di elementi; logomark = elemento grafico; logotipo (o wordmark) = «a specific lockup of the brand's name», costruibile come (a) font composto con cura / kerning custom, (b) font con contorni modificati, (c) lettering su misura.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §1. Terminologia: logo, logomark, logotipo, wordmark]

## 2. Simbolo sì o no (posizioni delle fonti)

| Autore | Posizione |
|---|---|
| Haviv (CGH, PRINT 2015) | simbolo solo con «compelling strategic reason»; altrimenti accento sul nome; il wordmark facilita anche la registrazione se il cliente possiede già il nome[^src: raw/2026-12-03-logo-chermayeff-geismar-haviv.md §2. Wordmark o simbolo] |
| Muller (Google Fonts Knowledge) | oggi il logomark è «a vital part of any visual identity toolkit» per i formati (icona app, avatar) |
| Rand (NeXT) | «double identification (name plus symbol) is best avoided» (primaria) |
| Bass | difende simbolo + parola (da Woudhuysen/Design Week, **secondaria, da ricontrollare**)[^src: raw/2026-12-03-logo-paul-rand-maestri.md §Contraddizioni e limiti] |
| Airey | «A symbol isn't always necessary» (titolo 2ª ed.) |

Conciliazione proposta dal report **[I]**: Haviv parla di opportunità strategica, Muller di esigenze di formato; il simbolo è giustificato quando i formati lo richiedono.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §Contraddizioni e limiti] Per SoliDS (libreria che ha bisogno di favicon, avatar, badge del registry) il report CGH conclude che la decisione va presa **in modo esplicito, non per default**.[^src: raw/2026-12-03-logo-chermayeff-geismar-haviv.md §Indicazioni operative per un protocollo di creazione logo] Conflitto Rand/Bass: documentare quale forma è primaria.

## 3. Scelta e modifica del carattere

- Partire da un font esistente è legittimo (Muller: «how you use type… is more important than starting with a unique typeface»; OH no Type: «type is not clip art»). Le grandi identità (Google) usano caratteri propri: dipende da budget e scala.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §Sintesi]
- Checklist Google Fonts Knowledge per scegliere: personalità, completezza (lingue, pesi, taglie ottiche), file ben spaziati con kerning, licenza; distinguere «I», «l», «1» (**[I]** critico per «soli»: «l» e «i» adiacenti).[^src: raw/2026-12-03-logo-logotipo-tipografia.md §3.1 Scegliere il carattere]
- Ogni modifica deve avere una ragione concettuale (Haviv; Muller scarta una legatura U-N senza ragione forte; OH no Type: arrotondare pochi angoli a caso è «lazy»). Modifiche tipiche: angoli con logica, grazie e terminali, spaziatura stretta e blocco compatto, legature per ridurre i vuoti, glifi alternativi.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §3.3 Modifiche tipiche a un font esistente (OH no Type)]
- Rand (NeXT): lettering «simple, unmannered, and untrendy», sans che si armonizzi con quasi ogni carattere; Vignelli ammette l'eccezione del logo alla sua regola dei pochi caratteri.[^src: raw/2026-12-03-logo-paul-rand-maestri.md §2. Rand e il libretto NeXT (1986)]
- Henderson, Giese & Cote 2004 (peer-reviewed, **solo abstract + review**): sei dimensioni del carattere (elaborato, armonia, naturale, flourish, peso, compresso); il peso aumenta la prominenza, naturalezza/armonia/flourish la piacevolezza e riducono la prominenza.[^src: raw/2026-12-03-logo-ricerca-accademica-valutazione.md §7. Tipografia del logo (rilevante per un wordmark)]

## 4. Kerning, tracking, maiuscole, peso

- Il kerning manuale è raramente necessario per il testo ma **è indicato nel logo** (poche lettere isolate); partire dai kerning metrici del font **[I]**.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §4. Crenatura (kerning) ottica manuale]
- Tracking: display = un po' negativo; maiuscolo e testo piccolo = positivo; Butterick +5-12% per maiuscolo/maiuscoletto (**non specifico per i loghi**, «not absolute»); togliere le legature se si apre il tracking.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §5. Spaziatura (tracking) alle diverse taglie]
- Maiuscolo/minuscolo = scelta di personalità (Beko, Mastercard); il peso va pensato per le taglie piccole (Google ha appesantito il «G»).[^src: raw/2026-12-03-logo-logotipo-tipografia.md §6. Maiuscole/minuscole e peso]
- **[I] Grafia «Soli» vs «soli»**: il minuscolo è coerente col pacchetto `@soli92/solids` e con un tono personale; con «Soli» la S domina. Decisione di brand non risolta dalle fonti. L'audit rileva la scritta «Soli» sotto il simbolo.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §6. Maiuscole/minuscole e peso][^src: raw/2026-12-03-logo-audit-logo-attuale.md §1. Composizione del segno]
- Due master di spaziatura (display / small) se il logotipo va sotto circa 24 px: **[I]**, nessuna fonte lo prescrive.

## 5. Lockup

Scomponibile: orizzontale (master), verticale, simbolo, logotipo; unità interna (es. altezza della «e», esempio Scale): clear space ≥ 1e, avatar con simbolo al 50% del canvas, proporzioni fisse, controllo di equilibrio ottico a ogni lockup. Nessun rapporto universale simbolo/logotipo da fonti autorevoli.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §7. Relazione simbolo–logotipo (lockup)] L'attuale è un lockup verticale; **[I]** aggiungere una variante orizzontale per header e navbar.

## 6. Coerenza con la tipografia del DS

Product Sans affianca il logo Google; geometria condivisa (Mastercard, G di Google). Due strade **[I]**: (a) logotipo derivato dal carattere display/heading del DS, modificato; (b) lettering proprio affiancato da un carattere del DS in «distinction and harmony». In entrambi i casi il logotipo esce come asset in tracciati, non come testo vivo.[^src: raw/2026-12-03-logo-logotipo-tipografia.md §9. Coerenza con la tipografia del prodotto / design system] Stack di font del DS: [[foundations/typography]] (Inter, DM Sans, JetBrains Mono per tema; Cinzel nel tema fantasy): il report logotipo **non** indica quale scegliere come base (GAP-023).

## 7. Consegna e licenze

Master in tracciati (SVG/PDF), sorgente con il font a parte **[I]**. OFL: uso nel logo permesso, artwork resta dell'autore, niente Reserved Font Name per font derivati, nessun diritto di marchio. Klim: solo un set ristretto di lettere in tracciati, mai il file del font. Adobe Fonts: **solo estratti di ricerca (403)**. Licenze commerciali: leggere l'EULA del singolo font; nulla è consulenza legale. Dettaglio: [[logo-tutela-marchio-licenze]].[^src: raw/2026-12-03-logo-logotipo-tipografia.md §10. Licenze dei font per uso nel logo]

## Pagine correlate

[[logo-indice]], [[logo-criteri-buon-logo]], [[logo-sistema-fisso-vs-flessibile]], [[logo-linee-guida-consegna-svg-react]], [[logo-tutela-marchio-licenze]].

## Aggiornamenti (v2026-12-03)

La domanda «simbolo sì o no» (§2) è decisa per SoliDS da [[da-008-marchio-personale-soli-tre-forme]]: wordmark, lockup simbolo + wordmark e monogramma, «tutte e tre» (interpretazione «simbolo = monogramma» da confermare). Carattere di partenza e grafia «soli»/«Soli» restano aperti (GAP-023).[^src: raw/2026-12-03-logo-decisioni-brand.md §Decisione D2 — Struttura]

**Aggiornamento (2026-12-03, successivo)**: GAP-023 e' RISOLTO. Grafia decisa: «Soli» (monogramma «S»; il nome del pacchetto resta minuscolo). Carattere di partenza: lettere ridisegnate su unita' propria (u = 1/24 del monogramma); DM Sans e Archivo (OFL) solo come riferimento di proporzione; conferma al G3 formale. Il punto precedente «restano aperti» e' superato. Il report non indicava il carattere (§6): la scelta e' ora una decisione di progetto, non di fonte. Vedi [[da-008-marchio-personale-soli-tre-forme]].[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)]
