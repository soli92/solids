---
id: da-009-adozione-marchio-soli-v1
type: decision
title: "DA-009 — Adozione del marchio «Soli» v1.0.0 (segno Ṡ «Spina», colore Verderame)"
status: accepted
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione"
  - "raw/2026-12-03-logo-adozione-marchio-v1.md §Rischi accettati dall'autore"
  - "raw/2026-12-03-logo-adozione-marchio-v1.md §Conseguenze"
context: rifacimento del logo, fasi F0-F5 chiuse
---

# DA-009 — Adozione del marchio «Soli» v1.0.0

## Contesto

[[da-008-marchio-personale-soli-tre-forme]] ha deciso un marchio personale in tre forme con un solo segno. Il protocollo `.claude/skills/logo-creation-protocol.md` e' stato seguito da F0 a F5 in `design/logo/`; il registro completo dei gate, con motivazioni e revisori, e' `design/logo/decisions.md`.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Contesto]

## Decisione

1. **Segno**: Ṡ, la S maiuscola del wordmark con il punto della «i» centrato sopra; candidato B V3 «Spina» (spessore della spina della S = diametro del punto). Master in `design/logo/master/B-d1-04/rifinito/`, sistema in `design/logo/consegna/`.
2. **Grafia**: «Soli»; il nome del pacchetto npm resta minuscolo. Chiude GAP-023 (gia' risolto in DA-008).
3. **Forme**: lockup orizzontale (primaria), lockup verticale, wordmark, monogramma, monogramma small (16/24/32), monocromo, maskable, lockup di prodotto («Soli» + nome del prodotto in Inter).
4. **Colore**: solo il punto della Ṡ e' colorato, il resto e' neutro. Nel lockup il punto della «i» resta neutro (un solo accento); nel wordmark da solo il punto della «i» porta il colore.
   - `--soli-brand: #0B8673` (Verderame) su sfondi chiari
   - `--soli-brand-on-dark: #2E9A86` su sfondi scuri
   - neutral `#0B0F14`, inverse `#FFFFFF`
   - contrasto (regola interna ≥ 3:1): brand ≥ 4,01:1 sui 4 sfondi chiari del DS; inverse ≥ 4,50:1 sui 6 scuri (`design/logo/consegna/contrasti.md`).
5. **Misure**: unita' u = 1/24 del lato del monogramma. Area di rispetto 10 u (lockup), 7 u (wordmark), 4 u (monogramma): valori scelti, non misurati. Altezze minime: lockup orizzontale 50 px, verticale 65 px, wordmark 20 px, monogramma 40 px, small 16 px (`design/logo/consegna/misure.md`).
6. **Consegna nel pacchetto**: compatibile. I nomi attuali (`soli-icon-*`, `IconSoli*`) restano con il disegno nuovo e sono deprecati; nomi canonici nuovi `logo*.svg` e componenti `<Logo>`, `<LogoMark>`, `<LogoWordmark>`. Release minor.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]

## Rischi accettati dall'autore

- **F4 saltata**: nessun test con persone (memorabilita', riconoscimento, preferenza contro il logo attuale, esposizione di 7 giorni); la distinzione del monogramma da una S + punto generica a 16 px non e' misurata.
- **Anteriorita' non verificata** su nome (GAP-018) e segno; da fare prima di registrare o usare commercialmente il marchio. Omonimo noto: Google Project Soli.
- **Rifinitura delegata ad agenti** (brief v1.3): contributo umano nodo per nodo non documentato; recuperabile con revisione a mano.
- **Colore nella famiglia del verde-acqua**, vicina al cliche' wellness/salute.
- `favicon.ico` su tab scura ha contrasto 1,24:1; riguarda solo i browser che non usano la favicon SVG.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Rischi accettati dall'autore]

## Conseguenze

- Il logo attuale (tracciati potrace, audit del 2026-12-03) viene sostituito in Storybook, asset del pacchetto e componenti React (fase F6).
- Va scritta la pagina «Linee guida logo» (wiki e Storybook) con la licenza del marchio: il logo non ricade nella licenza MIT del codice.
- GAP-019 si chiude a G6, dopo la verifica nei touchpoint; GAP-018 resta aperto con il rischio accettato.
- GAP-026: dimensione minima, overshoot e zona sicura hanno ora valori (`misure.md`, `master/B-d1-04/rifinito/note.md`); restano aperti il modello di licenza del marchio e la variante per tema.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Conseguenze]

## Aggiornamenti (v2026-12-03)

- **GAP-019 CHIUSO** a G6 (2026-12-03): asset sostituiti nel pacchetto, in Storybook e nei componenti (commit a82ac96); il punto «GAP-019 si chiude a G6» in §Conseguenze e' ora attuato. Controlli manuali residui: favicon in browser reale, README dopo il merge, avatar GitHub e npm, conferma della licenza.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]
- La pagina «Linee guida logo» prevista in §Conseguenze esiste: [[logo-linee-guida-soli-v1]] (licenza ancora proposta, GAP-026 aperto); fonte [[sources/logo-linee-guida-integrazione]].
- Le deprecazioni sono attuate: `IconSoli*` e `soli-icon-*` con il disegno nuovo, rimozione in una futura major.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Integrazione nel pacchetto (F6, commit a82ac96)]

## Collegamenti

[[da-008-marchio-personale-soli-tre-forme]], [[sources/logo-adozione-marchio-v1]], [[brand-assets]], [[logo-indice]], GAP-018, GAP-019, GAP-026 in `wiki/gaps.md`.
