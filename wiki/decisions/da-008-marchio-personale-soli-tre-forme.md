---
id: da-008-marchio-personale-soli-tre-forme
type: decision
title: "DA-008 — Logo: marchio personale «soli» in tre forme"
status: accepted
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-decisioni-brand.md §Decisione D1 — Ambito"
  - "raw/2026-12-03-logo-decisioni-brand.md §Decisione D2 — Struttura"
  - "raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato"
context: rifacimento del logo
---

# DA-008 — Marchio personale «soli» in tre forme

## Contesto

L'autore vuole rifare il logo oggi usato da SoliDS, che coincide con il suo marchio personale. L'audit del 2026-12-03 ha rilevato problemi tecnici bloccanti (SVG ricalcati da bitmap, `viewBox` non quadrati, segno illeggibile a 16 px): [[sources/logo-audit-logo-attuale]]. La ricerca dello stesso giorno ([[logo-indice]]) lascia aperte due decisioni che le fonti non risolvono: ambito e struttura del marchio (conflitto C3 simbolo vs wordmark; GAP-026).[^src: raw/2026-12-03-logo-decisioni-brand.md §Contesto]

## Decisione D1 — Ambito

Il logo è il **marchio personale «soli»**, da usare **sempre e ovunque**: SoliDS, gli altri progetti dell'autore, profili, documentazione. Non è un logo di prodotto per SoliDS. Il requisito primario è che sia **distintivo**. Risposta dell'autore, testuale: «marchio personale da usare sempre e ovunque distintivo».[^src: raw/2026-12-03-logo-decisioni-brand.md §Decisione D1 — Ambito]

## Decisione D2 — Struttura

Il sistema comprende tutte e tre le forme proposte: (1) **wordmark** «soli» da solo; (2) **simbolo + wordmark** (lockup); (3) **monogramma** che regge da solo. Risposta dell'autore, testuale: «tutte e tre».[^src: raw/2026-12-03-logo-decisioni-brand.md §Decisione D2 — Struttura]

### Interpretazione [I] — da confermare dall'autore

Nel protocollo si è adottata un'**inferenza**, non una risposta dell'autore: il simbolo del lockup **è** il monogramma, quindi si disegna un solo segno, derivato dalla geometria del wordmark, così le tre forme sono un unico marchio. Questo mitiga l'obiezione di Rand alla «double identification». **Stato: da confermare**; se l'autore intendeva un simbolo distinto dal monogramma, D2 va rivista nella parte di costruzione.[^src: raw/2026-12-03-logo-decisioni-brand.md §Decisione D2 — Struttura] Posizioni delle fonti: [[concepts/logo-logotipo-tipografia]] §2, [[paul-rand]].

## Conseguenze

- Distintività come criterio bloccante: ricerca di anteriorità del nome prima di disegnare e del segno prima della decisione; test di riconoscimento con distrattori; lista dei cliché da evitare (GAP-018, [[logo-tutela-marchio-licenze]], [[logo-valutazione-e-test]]).
- I prodotti usano «soli» come marchio ombrello con un lockup di prodotto («soli» + nome del prodotto).
- Il conflitto **C3 si chiude per SoliDS**. Restano aperti C1 (descrittività) e gli altri, da valutare nel brief.
- La grafia «soli»/«Soli» resta aperta: GAP-023, da decidere nella fase F0 del protocollo.[^src: raw/2026-12-03-logo-decisioni-brand.md §Conseguenze]

## Protocollo adottato

Il processo è la skill `.claude/skills/logo-creation-protocol.md` (stato **draft**): 8 fasi (F0 brief, F1 ricerca, F2 esplorazione, F3 costruzione del master, F4 valutazione con persone e anteriorità del segno, F5 colore e varianti, F6 consegna, F7 governo), 6 gate (G1-G6), cartella di lavoro `design/logo/`; ogni regola cita le pagine `wiki/concepts/logo-*` ed è marcata [F] fonte, [I] inferenza o [D] decisione.[^src: raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato] Sintesi della conoscenza di base: [[logo-indice]].

## Dato di contrasto dell'oro attuale

Misurato il 2026-12-03 (formula WCAG) sull'oro attuale `#a77b00`, citato dal protocollo:

| Sfondo | Contrasto |
|---|---|
| `#ffffff` | 3,83:1 |
| `#0b0f14` | 5,01:1 |
| `#000000` | 5,48:1 |

Su bianco il valore è sotto 4,5:1 e sopra 3:1. Il logo è esente da WCAG, ma la regola interna ≥ 3:1 consigliata dai report (C12 in [[logo-indice]]) è rispettata.[^src: raw/2026-12-03-logo-decisioni-brand.md §Protocollo adottato] Stato del colore attuale: [[brand-assets]].

## Collegamenti

[[logo-indice]], [[logo-sistema-fisso-vs-flessibile]], [[concepts/logo-logotipo-tipografia]], [[sources/logo-decisioni-brand]], GAP-026 e GAP-023 in `wiki/gaps.md`.

## Aggiornamenti (v2026-12-03)

**Grafia decisa: «Soli».** Supera il punto «la grafia resta aperta» di *Conseguenze*; GAP-023 e' RISOLTO. Il marchio si scrive «Soli» (maiuscola iniziale) in wordmark, lockup e testi di brand; il monogramma e' la «S»; il nome tecnico del pacchetto (`@soli92/solids`) resta minuscolo. Motivo: i due candidati rimasti (A2-piega, B V3 «Spina») costruiscono il monogramma sulla S maiuscola. Rischio accettato: omonimia con Google Project Soli (C13), da verificare in F4. Carattere di partenza: lettere ridisegnate su unita' propria (u = 1/24 del monogramma); DM Sans e Archivo (OFL) solo come riferimento di proporzione; conferma al G3 formale.[^src: raw/2026-12-03-logo-decisioni-brand.md §Aggiornamenti (v2026-12-03)] Nelle pagine precedenti «soli» indica il nome del marchio nella grafia allora in uso.

## Aggiornamenti (v2026-12-03, adozione)

Il marchio e' stato adottato nella versione 1.0.0 (segno Ṡ «Spina», colore Verderame, F0-F5 chiuse): vedi [[da-009-adozione-marchio-soli-v1]]. L'interpretazione «un solo segno per le tre forme» e' realizzata nel sistema consegnato.[^src: raw/2026-12-03-logo-adozione-marchio-v1.md §Decisione]
