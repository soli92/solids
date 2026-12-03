---
title: Adozione del marchio «Soli» v1.0.0 (segno Ṡ «Spina», colore Verderame)
source: registro dei gate design/logo/decisions.md e decisioni dell'autore in sessione, 2026-12-03
date: 2026-12-03
type: decision-record
---

# Adozione del marchio «Soli» v1.0.0

## Contesto

DA-008 ha deciso un marchio personale in tre forme con un solo segno. Il protocollo
`.claude/skills/logo-creation-protocol.md` è stato seguito da F0 a F5 nella cartella `design/logo/`. Il registro
completo dei gate, con motivazioni e revisori, è `design/logo/decisions.md`.

## Decisione

1. **Segno:** Ṡ, la S maiuscola del wordmark con il punto della «i» centrato sopra. È il candidato B V3 «Spina»:
   lo spessore della spina della S è uguale al diametro del punto. Master in
   `design/logo/master/B-d1-04/rifinito/`, sistema in `design/logo/consegna/`.
2. **Grafia:** «Soli» (maiuscola iniziale e minuscole). Il nome del pacchetto npm resta minuscolo. Chiude GAP-023.
3. **Forme:** lockup orizzontale (forma primaria), lockup verticale, wordmark da solo, monogramma, monogramma small
   (16/24/32), monocromo, maskable, lockup di prodotto («Soli» + nome del prodotto in Inter).
4. **Colore:** solo il punto della Ṡ è colorato; il resto del segno è neutro. Nel lockup il punto della «i» resta
   neutro (un solo accento); nel wordmark da solo il punto della «i» porta il colore.
   - `--soli-brand: #0B8673` (Verderame) sugli sfondi chiari;
   - `--soli-brand-on-dark: #2E9A86` sugli sfondi scuri;
   - neutral `#0B0F14`, inverse `#FFFFFF`.
   - Contrasto (regola interna ≥ 3:1): brand ≥ 4,01:1 sui 4 sfondi chiari del DS; inverse ≥ 4,50:1 sui 6 scuri
     (`design/logo/consegna/contrasti.md`).
5. **Misure:** unità u = 1/24 del lato del monogramma. Area di rispetto: 10 u per i lockup, 7 u per il wordmark,
   4 u per il monogramma (valori scelti, non misurati). Dimensioni minime in altezza: lockup orizzontale 50 px,
   lockup verticale 65 px, wordmark 20 px, monogramma 40 px, small 16 px (`design/logo/consegna/misure.md`).
6. **Consegna nel pacchetto:** compatibile. I nomi attuali (`soli-icon-*`, componenti `IconSoli*`) restano con il
   disegno nuovo e sono deprecati; i nomi canonici nuovi sono `logo*.svg` e i componenti `<Logo>`, `<LogoMark>`,
   `<LogoWordmark>`. Release minor.

## Rischi accettati dall'autore

- **F4 saltata:** nessun test con persone (memorabilità, riconoscimento, preferenza contro il logo attuale,
  esposizione di 7 giorni). La distinzione del monogramma da una S + punto generica a 16 px non è misurata.
- **Anteriorità non verificata** né sul nome (GAP-018) né sul segno. Va fatta prima di registrare il marchio o di
  usarlo commercialmente. Omonimo noto: Google Project Soli (stessa grafia).
- **Rifinitura delegata ad agenti** (brief v1.3): il contributo umano nodo per nodo non è documentato; recuperabile
  con una revisione a mano.
- **Colore nella famiglia del verde-acqua**, vicina al cliché wellness/salute.
- `favicon.ico` su tab scura ha contrasto basso (1,24:1); riguarda solo i browser che non usano la favicon SVG.

## Conseguenze

- Il logo attuale (tracciati potrace, audit del 2026-12-03) viene sostituito in Storybook, negli asset del
  pacchetto e nei componenti React (fase F6 del protocollo).
- Va scritta la pagina «Linee guida logo» (wiki e Storybook) con la licenza del marchio: il logo non ricade nella
  licenza MIT del codice.
- GAP-019 (rifacimento degli asset) si chiude a G6, dopo la verifica nei touchpoint.
- La parte di GAP-026 su dimensione minima, overshoot e zona sicura ha ora valori numerici (`misure.md`,
  `master/B-d1-04/rifinito/note.md`); restano aperte la scelta del modello di licenza del marchio e la variante per
  tema.
