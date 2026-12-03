---
title: Decisioni di brand per il nuovo logo «soli» e adozione del protocollo di creazione
source: decisioni dell'autore espresse in sessione il 2026-12-03, dopo l'ingest dei report sul logo
date: 2026-12-03
type: decision-record
---

# Decisioni di brand per il nuovo logo «soli»

## Contesto

L'autore vuole rifare il logo oggi usato da SoliDS, che coincide con il suo marchio personale. L'audit del
2026-12-03 (`raw/2026-12-03-logo-audit-logo-attuale.md`) ha rilevato problemi tecnici bloccanti: SVG ricalcati da
bitmap, viewBox non quadrati, segno illeggibile a 16 px. La ricerca dello stesso giorno (11 report
`raw/2026-12-03-logo-*.md`, sintesi in `wiki/syntheses/logo-indice.md`) lascia aperte due decisioni che le fonti
non risolvono: l'ambito del marchio e la sua struttura (conflitto C3 simbolo vs wordmark; GAP-026).

## Decisione D1 — Ambito

Il logo è il **marchio personale «soli»**, da usare **sempre e ovunque**: SoliDS, gli altri progetti dell'autore,
profili, documentazione. Non è un logo di prodotto per SoliDS. Il requisito primario è che sia **distintivo**.

Risposta dell'autore, testuale: «marchio personale da usare sempre e ovunque distintivo».

## Decisione D2 — Struttura

Il sistema comprende **tutte e tre le forme** proposte:

1. **wordmark** «soli» da solo;
2. **simbolo + wordmark** (lockup);
3. **monogramma** che regge da solo.

Risposta dell'autore, testuale: «tutte e tre».

Interpretazione adottata nel protocollo (inferenza, da confermare dall'autore): il simbolo del lockup **è** il
monogramma, quindi si disegna un solo segno. Il monogramma è derivato dalla geometria del wordmark, così le tre
forme sono un unico marchio. Questo mitiga l'obiezione di Rand alla «double identification».

## Conseguenze

- Distintività come criterio bloccante: ricerca di anteriorità del nome prima di disegnare e del segno prima
  della decisione; test di riconoscimento con distrattori; lista dei cliché da evitare.
- I prodotti usano «soli» come marchio ombrello con un lockup di prodotto («soli» + nome del prodotto).
- Il conflitto C3 si chiude per SoliDS. Restano aperti C1 (descrittività) e gli altri, da valutare nel brief.
- La grafia «soli»/«Soli» (GAP-023) resta aperta: si decide nella fase F0 del protocollo.

## Protocollo adottato

Il processo di creazione è definito nella skill `.claude/skills/logo-creation-protocol.md`, con stato draft.
Ha 8 fasi (F0 brief, F1 ricerca, F2 esplorazione, F3 costruzione del master, F4 valutazione con persone e
anteriorità del segno, F5 colore e varianti, F6 consegna, F7 governo) e 6 gate (G1-G6). La cartella di lavoro
è `design/logo/`. Ogni regola cita le pagine `wiki/concepts/logo-*` ed è marcata [F] fonte, [I] inferenza
o [D] decisione.

Dato misurato il 2026-12-03 e citato dal protocollo: l'oro attuale `#a77b00` ha questi rapporti di contrasto
(formula WCAG):

| Sfondo | Contrasto |
|---|---|
| `#ffffff` | 3,83:1 |
| `#0b0f14` | 5,01:1 |
| `#000000` | 5,48:1 |

## Aggiornamenti (v2026-12-03)

**Grafia del marchio: «Soli».** Decisa dall'autore il 2026-12-03, a valle di F3 del protocollo.
- Si scrive «Soli» (maiuscola iniziale e minuscole) in wordmark, lockup e testi di brand. Il monogramma è la «S».
- Motivo: i due candidati rimasti (A2-piega, B V3 «Spina») costruiscono il monogramma sulla S maiuscola; la prova
  in maiuscolo «SOLİ» si leggeva «SOLi» fino a 16 px (`design/logo/master/B-d1-04/giro2/costruzione.md` §3).
- Rischio accettato: Google Project Soli usa la stessa grafia (cliché C13); si verifica in F4.
- Il nome tecnico del pacchetto (`@soli92/solids`) resta in minuscolo.
- Carattere di partenza: nei master le lettere sono ridisegnate su un'unità propria (u = 1/24 del monogramma);
  DM Sans (A) e Archivo (B), entrambi OFL, sono serviti come riferimento di proporzione
  (`design/logo/master/*/giro2/costruzione.md`). La conferma che nessun tracciato di font resti nei master si fa
  al G3 formale.
- Chiude GAP-023 (grafia e carattere di partenza). Registro dei gate: `design/logo/decisions.md`.
