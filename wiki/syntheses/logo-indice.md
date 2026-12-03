---
id: logo-indice
type: synthesis
title: "Logo SoliDS — indice del tema e indicazioni operative consolidate"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
  - "raw/2026-12-03-logo-chermayeff-geismar-haviv.md"
  - "raw/2026-12-03-logo-paul-rand-maestri.md"
  - "raw/2026-12-03-logo-processo-wheeler-airey.md"
  - "raw/2026-12-03-logo-bierut-pentagram-sistemi.md"
  - "raw/2026-12-03-logo-costruzione-geometria-ottica.md"
  - "raw/2026-12-03-logo-responsive-piccole-dimensioni.md"
  - "raw/2026-12-03-logo-linee-guida-piattaforme.md"
  - "raw/2026-12-03-logo-tutela-marchio.md"
  - "raw/2026-12-03-logo-logotipo-tipografia.md"
  - "raw/2026-12-03-logo-ricerca-accademica-valutazione.md"
  - "raw/2026-12-03-logo-brand-guidelines-consegna-svg.md"
---

# Logo SoliDS — indice del tema e indicazioni operative consolidate

Punto d'ingresso per chi deve **citare** la conoscenza sul logo (in particolare un futuro protocollo di creazione del logo, non definito qui). Contesto: l'autore vuole rifare il logo di SoliDS, oggi coincidente col suo marchio personale «soli».[^src: raw/2026-12-03-logo-audit-logo-attuale.md §Sintesi]

**Come leggere i marcatori.** **[F]** = indicazione che i report attribuiscono a una fonte; **[I]** = inferenza del report per SoliDS. Sono i marcatori dei report, **non** una validazione della wiki. Le pagine nuove sono `draft`. Molte citazioni dei report sono passate da strumenti di riepilogo: ricontrollare sull'originale prima di usi pubblici (GAP-021). Non è consulenza legale.

## 1. Stato attuale (dall'audit)

13 SVG ricalcati da bitmap, viewBox non quadrati, colore cablato, nessuna accessibilità SVG, illeggibili a 16 px, manifest con taglie errate, nessuna variante theme-aware; da salvare: nome «soli», iniziale S, oro `#a77b00`, struttura delle varianti. Dettaglio e rimandi: [[sources/logo-audit-logo-attuale]], [[brand-assets]].[^src: raw/2026-12-03-logo-audit-logo-attuale.md §7. Cosa salvare per il rifacimento]

## 2. Mappa delle pagine

| Tema | Concept | Sorgenti |
|---|---|---|
| Criteri di un buon logo | [[logo-criteri-buon-logo]] | [[logo-paul-rand-maestri]], [[logo-chermayeff-geismar-haviv]], [[logo-processo-wheeler-airey]], [[logo-ricerca-accademica-valutazione]] |
| Processo, gate, brief, presentazione | [[logo-processo-design]] | [[logo-processo-wheeler-airey]], [[logo-chermayeff-geismar-haviv]], [[logo-paul-rand-maestri]] |
| Costruzione geometrica, ottica, vettoriale | [[logo-costruzione-geometrica-vettoriale]] | [[logo-costruzione-geometria-ottica]] |
| Responsive, varianti, favicon, manifest | [[logo-responsive-varianti-favicon]] | [[logo-responsive-piccole-dimensioni]] |
| Vincoli di piattaforma (Apple, Android, Play, Material) | [[logo-vincoli-piattaforme]] | [[logo-linee-guida-piattaforme]] |
| Logotipo e tipografia | [[concepts/logo-logotipo-tipografia]] | [[sources/logo-logotipo-tipografia]] |
| Fisso vs flessibile | [[logo-sistema-fisso-vs-flessibile]] | [[logo-bierut-pentagram-sistemi]] |
| Linee guida d'uso, SVG/React, WCAG | [[logo-linee-guida-consegna-svg-react]] | [[logo-brand-guidelines-consegna-svg]] |
| Valutazione e test | [[logo-valutazione-e-test]] | [[logo-ricerca-accademica-valutazione]] |
| Tutela, anteriorità, licenze font/IA | [[logo-tutela-marchio-licenze]] | [[logo-tutela-marchio]] |

Entità: [[chermayeff-geismar-haviv]], [[paul-rand]], [[pentagram]], [[euipo]].

## 3. Quale pagina citare per ogni fase di un protocollo di creazione

| Fase | Pagine | Gate/esito suggerito dai report |
|---|---|---|
| Ingaggio, brief, ricerca | [[logo-processo-design]] §1-2, [[logo-tutela-marchio-licenze]] §1 (ricerca di anteriorità sul nome, in anticipo) | brief approvato prima di qualsiasi schizzo (G1) [I] |
| Esplorazione | [[logo-processo-design]] §3, [[logo-criteri-buon-logo]] | direzioni a parole, scarti motivati [I] |
| Sviluppo (monocromo, costruzione) | [[logo-costruzione-geometrica-vettoriale]], [[concepts/logo-logotipo-tipografia]], [[logo-vincoli-piattaforme]] | master vettoriale costruito, mai ricalco [F] |
| Test | [[logo-valutazione-e-test]], [[logo-responsive-varianti-favicon]] §4 | T1-T11, rubrica a 8 criteri |
| Presentazione e decisione | [[logo-processo-design]] §4-5 | decisione motivata con i criteri, non con il gusto [F] |
| Consegna e governo | [[logo-linee-guida-consegna-svg-react]], [[logo-sistema-fisso-vs-flessibile]] | S1-S9, R1-R9, ADR per ogni modifica [I] |
| Tutela | [[logo-tutela-marchio-licenze]] | log di ricerca, consulente se rischio medio/alto |

## 4. Indicazioni operative consolidate (sintesi per tema)

Ogni voce rimanda alla pagina con il dettaglio e le citazioni. Marcatore tra parentesi.

**Impostazione**
- Il logo identifica, non vende né descrive il business; il significato arriva con l'uso e con la qualità del prodotto (Rand, CGH, Bierut) **[F]** → [[logo-criteri-buon-logo]]. Valutare i criteri di successo a lungo termine come qualità della libreria, non come gradimento **[I]**.
- Scrivere un brief prima di disegnare, con decisore e criteri di «finito»; il brief arbitra il feedback **[F]**; auto-intervista scritta meglio se condotta da un secondo agente, revisore separato a G3/G4 **[I]** → [[logo-processo-design]].
- Decidere in modo esplicito wordmark/monogramma/simbolo: default il nome, simbolo solo con ragione strategica **[F]** (Haviv); SoliDS ha bisogno di icona per favicon, avatar, badge, quindi un simbolo può essere giustificato **[I]** → [[concepts/logo-logotipo-tipografia]].
- Grafia «Soli» / «soli» **[I]**: decisione aperta.

**Forma**
- Semplice, un solo tratto da ricordare, funziona in nero pieno, in negativo, a piccola taglia **[F]**; sagoma prima del colore **[F]**; nessun effetto, gradiente o ombra nella forma base **[F]** → [[logo-criteri-buon-logo]].
- Forma coerente con gli attributi desiderati (rotonda/angolare) **[F]**, naturalezza e moderata elaborazione **[F]**, da valutare con la rubrica → [[logo-valutazione-e-test]].
- Costruzione: misure numeriche; nessun valore aureo come giustificazione estetica **[F]**; correzioni ottiche misurate e documentate **[F]**; nessun ricalco automatico nel master **[F]** → [[logo-costruzione-geometrica-vettoriale]].

**Varianti e consegna**
- Sistema di varianti V1-V7 e file favicon/manifest **[F]/[I]** → [[logo-responsive-varianti-favicon]]; vincoli delle app icon **[F]**, master con zona sicura ≈ 61% **[I]** → [[logo-vincoli-piattaforme]].
- Logo FISSO, flessibilità nel sistema **[I]** → [[logo-sistema-fisso-vs-flessibile]].
- SVG master con `viewBox` quadrato, `currentColor` nella variante mono, wordmark in tracciati **[F]/[I]**; componente React con `appearance` legata ai token **[F]/[I]**; alt = nome **[F]** → [[logo-linee-guida-consegna-svg-react]].

**Tutela**
- Ricerca di anteriorità (classi 9 e 42, Vienna, ricerca per immagine) **[F]**, da fare a mano e loggare **[I]**; costi ufficiali e discordanze → [[logo-tutela-marchio-licenze]].
- Font OFL ammessi nel logo **[F]**, EULA dei font commerciali da leggere **[F]/[I]**; contributo umano documentato per l'IA **[F]/[I]**.

## 5. Conflitti e tensioni emersi nel merge dei 12 report

| # | Tema | Posizioni | Stato |
|---|---|---|---|
| C1 | **Descrittività vs «il logo non descrive»** | accademico: i loghi descrittivi aiutano i brand nuovi (abstract) vs Rand, Airey, Haviv | non riconciliato; effetto letto solo da abstract |
| C2 | **Sezione aurea** | preferenza per la proporzione aurea (Pittard via review, secondaria) vs «non dimostrata» (Wikipedia, blog) | non riconciliato, nessuna fonte primaria letta |
| C3 | **Simbolo vs wordmark / doppia identificazione** | Haviv (nome di default), Rand (evita name+symbol), Bass (simbolo+parola), Muller (logomark vitale) | conciliazione [I] per formati; decisione per SoliDS aperta |
| C4 | **Appropriatezza** | Rand (non sempre) vs Vignelli e CGH (necessaria) | conciliazione [I] |
| C5 | **Complessità** | maestri (semplicità) vs «moderatamente elaborato»; Miceli vs van Grinsven & Das | compatibili se «elaborato» = ricchezza di idea; secondo punto aperto |
| C6 | **Astratto vs figurativo** | Henderson/Machado (naturale preferito) vs CGH (scelta strategica) | non riconciliato |
| C7 | **Numero di proposte / schizzi al decisore** | Rand 1, Airey 2-4, Believe in ≤ 3, CGH senza numero, Hische arte finale; schizzi sì (Airey) / no (CGH, Hische) | nessun numero canonico |
| C8 | **«Rand presentava una sola soluzione»** | letta in Heller (secondaria con citazioni primarie) nel report Rand; dichiarata «non verificata, non usata» nel report Wheeler/Airey | discrepanza di stato di verifica tra report: stessa tesi, due valutazioni; la wiki la segna come secondaria |
| C9 | **Dark mode / variante per tema** | `icon.svg` con `prefers-color-scheme` (Evil Martians) vs «scegli la variante per lo sfondo, non per il tema del browser» (Vercel) vs negativo con disegno distinto (IBM) vs `currentColor` | coesistono per superfici diverse (favicon / asset esportato / componente), non esplicitato dai report |
| C10 | **Dimensione minima** | Airey ~1 pollice; Meta 16 px; Dribbble 24 px; Shopify 80 px; Atlassian 280 px (lockup) | oggetti diversi, nessun valore da copiare: misurare |
| C11 | **Safe zone** | Android 66/108 ≈ 61% (quadrata) vs maskable web 40% di raggio (80% di diametro) | superfici diverse; per un master unico vale il più stretto (derivazione aritmetica) |
| C12 | **Contrasto** | WCAG esenta i loghi vs regola interna ≥ 3:1 (GitHub, IBM; Microsoft per le app icon) | regola interna consigliata [I] |
| C13 | **Centro ottico** | traverse sopra il centro (Google Fonts) vs «leggermente sotto» (nota non autorevole) | probabilmente cose diverse |
| C14 | **Wordmark e registrabilità** | Haviv (il wordmark può bastare) vs EUIPO (parola descrittiva in font standard non registrabile) | compatibili; distintività di «soli» non valutata |
| C15 | **`any maskable`** | web.dev «add manifest» sì, «maskable icon» no | file separati (scelta prudente) |
| C16 | **Correzione ottica vs token** | `currentColor` banale per il tema scuro vs disegno `inverse` distinto | tensione dichiarata, decisione aperta |
| C17 | **Date e numeri** | Chase 1955/1960/1961; Mobil 1964/1965; saggio Rand 1990/1991; incarico NeXT 1986/1988; libretto 20/circa 100 pagine; MIT 2011 | non citare come certe |

Conflitti tra la wiki e i report: l'affermazione di [[brand-assets]] sulle versioni theme-aware è **smentita dall'audit** (corretta nella sezione Aggiornamenti).

## 6. Lacune aperte

GAP-018 (anteriorità non eseguita), GAP-019 (rifacimento asset), GAP-020 (fonti primarie non lette), GAP-021 (citazioni da riverificare), GAP-022 (specifiche piattaforma non verificate), GAP-023 (carattere di partenza e grafia), GAP-024 (evidenza accademica parziale), GAP-025 (tutela: IA, marchio di fatto, EULA, policy fork), GAP-026 (decisioni di progetto che le fonti non risolvono). Vedi `wiki/gaps.md`.

## 7. Cosa NON è in questa wiki

Nessun protocollo di creazione del logo, nessun nuovo asset, nessuna ricerca di anteriorità, nessuna decisione di brand. Le pagine documentano ciò che i report dicono, con i loro limiti. `wiki/purpose.md` descrive il meta-framework, non SoliDS: non applicato come contesto (come già nell'ingest del 2026-11-26).

*Parzialmente superato: vedi «Aggiornamenti (v2026-12-03)» qui sotto (protocollo e decisioni di ambito/struttura ora esistono).*

## Aggiornamenti (v2026-12-03)

Registro di decisione [[sources/logo-decisioni-brand]] e [[da-008-marchio-personale-soli-tre-forme]].

- **C3 chiuso per SoliDS.** L'autore ha deciso: marchio personale «soli» da usare sempre e ovunque, distintivo (D1), con tre forme, wordmark, lockup simbolo + wordmark e monogramma (D2: «tutte e tre»). L'interpretazione «simbolo = monogramma» è **inferenza da confermare**.[^src: raw/2026-12-03-logo-decisioni-brand.md §Decisione D2 — Struttura] Nella tabella di §5 la riga C3 («decisione per SoliDS aperta») va letta come chiusa da DA-008; C1 e gli altri conflitti restano aperti.
- **Il protocollo ora esiste**: `.claude/skills/logo-creation-protocol.md`, stato **draft**, 8 fasi (F0-F7), gate G1-G6, cartella di lavoro `design/logo/`.[^src: raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato] Correzione di §7: la frase «Nessun protocollo di creazione del logo» e «nessuna decisione di brand» non vale più. Restano veri: nessun nuovo asset e nessuna ricerca di anteriorità (GAP-018, GAP-019).
- **Il §3 («Quale pagina citare per ogni fase di un protocollo di creazione»)** descrive ora la base di citazione del protocollo esistente, non un protocollo futuro.
- **GAP-026**: risolto in parte (ambito e struttura); grafia «soli»/«Soli» ancora aperta in GAP-023.
- **GAP-023 RISOLTO (2026-12-03, successivo)**: grafia decisa «Soli» (monogramma «S»; il nome del pacchetto resta minuscolo); carattere di partenza: lettere ridisegnate su unità propria, DM Sans e Archivo (OFL) solo come riferimento, conferma al G3 formale. Supera il punto precedente.[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)]
- **Dato di contrasto** dell'oro attuale `#a77b00`: 3,83:1 su bianco, 5,01:1 su `#0b0f14`, 5,48:1 su nero (misura 2026-12-03, formula WCAG): [[da-008-marchio-personale-soli-tre-forme]].[^src: raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato]

## Aggiornamenti (v2026-12-03, stato del progetto)

- **F5 chiusa, F6 in corso.** Marchio «Soli» v1.0.0 adottato (segno Ṡ «Spina», colore Verderame): [[da-009-adozione-marchio-soli-v1]], [[sources/logo-adozione-marchio-v1]]. F4 e' stata saltata con rischio accettato.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Rischi accettati dall'autore]
- Correzione di §7: ora esistono un marchio e un sistema di asset in `design/logo/consegna/` (non ancora integrati nel pacchetto). Resta vero che la ricerca di anteriorita' non e' stata eseguita (GAP-018).
- GAP-019 si chiude a G6; GAP-026 ha ora valori per dimensione minima, overshoot, zona sicura, restano licenza e variante per tema.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Conseguenze]

## Aggiornamenti (v2026-12-03, F6 e G6)

- **F6 integrata, GAP-019 CHIUSO** (2026-12-03). Il marchio e' nel pacchetto, in Storybook e nei componenti (commit a82ac96): correzione di §6 (GAP-019 non e' piu' aperto) e di §7 e dell'aggiornamento precedente («non ancora integrati nel pacchetto»). Resta vero che la ricerca di anteriorita' non e' stata eseguita (GAP-018).[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]
- **Pagina operativa**: [[logo-linee-guida-soli-v1]] (versioni, costruzione, area di rispetto, minimi, colori, usi scorretti, accessibilita', codice, licenza); fonte [[sources/logo-linee-guida-integrazione]]; decisione [[da-009-adozione-marchio-soli-v1]].
- **GAP-026**: la variante per tema e' una regola applicata (brand / inverse / mono su Zoro); resta aperto il modello di licenza del marchio (proposta da confermare).[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Marchio e licenza (proposta, da confermare)]
- Controlli manuali residui: favicon in browser reale, README dopo il merge, avatar, conferma della licenza.
