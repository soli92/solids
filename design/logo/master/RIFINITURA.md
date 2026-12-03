---
title: F3 — rifinitura a mano dei master A2-piega e B V3
fase: F3 → G3 formale
protocollo: .claude/skills/logo-creation-protocol.md §F3, brief §E
created: 2026-12-03
---

# Rifinitura a mano — istruzioni per l'autore

Il brief (§E) chiede che il master sia **costruito e rivisto a mano, nodo per nodo**: le basi degli agenti
non diventano master così come sono. Questa pagina dice da dove partire, cosa correggere e dove salvare.

## 1. Da dove si parte

| Candidato | Base | Documento con le misure |
|---|---|---|
| **A2-piega** | `A-d5-05/giro2/A2-piega/` | `A-d5-05/giro2/costruzione.md` |
| **B V3 «Spina»** | `B-d1-04/giro2/v3-spina-*.svg` | `B-d1-04/giro2/costruzione.md` |

Apri il `mark.svg` e il `wordmark.svg` in un editor vettoriale (Figma, Illustrator, Glyphs, Inkscape). Le
misure sono in *u* = 1/24 del lato del monogramma (A: 1 u = 10 unità; B: 1 u = 40 unità).

## 2. Cosa correggere

### A2-piega
1. **Flessi della spina**: nelle cubiche N3b→N4, N4→N5, N10→N11, N11→N12 la curvatura cambia segno prima
   del nodo di flesso. Allinea la maniglia lontana alla tangente 3:4, oppure togli N4 e N11.
2. **Spalla sopra il taglio** (N3b→N4): a 96 px si vede un piccolo labbro.
3. **Controforma bassa** (N11→N12→N13): salto di curvatura residuo in N12.
4. **Piega e estremo cieco del taglio**: spigoli; estremo perpendicolare o verticale.
5. **Small 16/24/32**: pixel per pixel su un monitor 1×.
6. **Lockup**: oggi è «S Soli», con la S doppia. Decidi se tenerlo o usare il wordmark da solo.

### B V3 «Spina»
1. **Spina**: continuità con le pance, senza «pancia» nel mezzo. Valuta anche se il contrasto (centro
   pesante, pance leggere) è troppo calligrafico: il brief vuole **solido**. Se lo è, ispessisci le pance.
2. **Terminali**: bocca aperta così, o chiusa di 0,25-0,5 u.
3. **Sommità della S**: maniglia lunga e piatta, non deve sembrare un braccio dritto.
4. **Punto**: prova 3,25 e 3,75 u, tenendo spina = punto.
5. **Wordmark «Soli»**: luci 1,3 / 1,65 / 2,1 u, da rivedere capovolte e sfocate; la «o» forse un poco più
   stretta.
6. **Small 16/24/32**: pixel per pixel; a 16 px il punto tocca il bordo alto.
7. **Lockup**: due punti a due scale; se disturba, segno a 2× o wordmark da solo.

Dettagli: `A-d5-05/giro2/costruzione.md` §7, `B-d1-04/giro2/costruzione.md` §10,
`../tests/g3-prerevisione.md` §7.

## 3. Decisione aperta: la grafia (GAP-023)

Entrambi i candidati propongono **«Soli»**. Il rischio è C13: Google Project Soli usa la stessa grafia.
Si verifica in F4. Se sei d'accordo, la grafia «Soli» chiude GAP-023 per tutto il sistema.

## 4. Regole per l'esportazione

- Un solo `<path fill="currentColor">` per file, senza stroke, mask, clipPath, gruppi o trasformazioni.
- Testo convertito in tracciati, sovrapposizioni unite, tracciati chiusi.
- Nodi sugli estremi, maniglie orizzontali o verticali dove possibile.
- Coordinate intere (nelle small: intere sulla griglia dei pixel).
- viewBox quadrato per il mark (A: 0 0 240 240; B: come la base), senza width e height.

## 5. Dove salvare

| Candidato | Cartella |
|---|---|
| A2-piega | `A-d5-05/rifinito/` |
| B V3 | `B-d1-04/rifinito/` |

Usa gli stessi nomi di file della base: `wordmark.svg`, `mark.svg`, `mark-small-16/24/32.svg`,
`appicon-1024.svg`, `lockup.svg`. Aggiungi anche due righe in `rifinito/note.md`: cosa hai cambiato e perché.
Il contributo umano documentato serve anche per la tutela del marchio (brief §E).

## 6. Dopo

1. Lint automatico dei file rifiniti, poi rigenerazione di app icon e lockup se cambia la S.
2. **G3 formale**: revisore separato, batteria T1-T11 e griglia di Rand sui master rifiniti.
3. **F4**: test con ≥ 5 persone nuove (P1-P8), ricerca di anteriorità del segno, 7 giorni d'uso reale.
