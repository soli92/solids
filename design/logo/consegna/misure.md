---
title: Misure del marchio «Soli» — unità, area di rispetto, dimensioni minime, gerarchia d'uso
fase: F5, gate G5 (protocollo .claude/skills/logo-creation-protocol.md §F5.5-§F5.7)
fonti: master/B-d1-04/rifinito/note.md, tests/g3-revisione.md (T1-T11), consegna/_build.py (costanti MIN_PX, CLEAR_U)
created: 2026-12-03
---

# Misure del marchio «Soli»

Legenda: [F] misurato (test o tracciati); [I] scelta o stima mia, da confermare. I valori in px sono px CSS a DPR 1.

## 1. Unità u

**u = 40 unità di disegno = 1/24 della tela del master del monogramma (960)** [F, `note.md`]. Tutti i file
consegnati sono in unità del master a scala 1×, quindi in ogni file u = 40 unità del viewBox. Fa eccezione solo il
segno dentro i lockup, disegnato a 2× (orizzontale) e 1,6× (verticale): le misure in u del lockup si riferiscono al
wordmark.

Riferimenti nel disegno [F]: altezza x piatta 10,5 u (420); maiuscola S 14,5 u; ascendente della l 15,25 u; asta
2,75 u; punto della i 3,4 u (136); spina della S 3,4 u.

| File | viewBox | in u | u a una data altezza H |
|---|---|---|---|
| `logo.svg` (V1) | 2451 × 1526 | 61,3 × 38,2 | H / 38,2 |
| `logo-vertical.svg` (V2) | 1315 × 2004 | 32,9 × 50,1 | H / 50,1 |
| `logo-wordmark.svg` (V3) | 1315 × 623 | 32,9 × 15,6 | H / 15,6 |
| `logo-mark.svg` (V4) | 763 × 763 | 19,1 × 19,1 | H / 19,1 |
| `logo-product-ds.svg` (V8) | 3368 × 1526 | 84,2 × 38,2 | H / 38,2 |
| `logo-mark-16/24/32.svg` (V5) | 16 / 24 / 32 | griglia di pixel, non in u | — |

Il monogramma consegnato ha il viewBox **stretto sull'inchiostro** (S2: tocca i lati alto e basso), ottenuto
traslando il master di (−98, −73). La tela 960 del master resta il riferimento per la posizione ottica nelle icone
(apple-touch, 192/512, maskable).

Costruzione dei lockup [F, `note.md` §8]: V1 segno 2× + luce **5 u** + wordmark, segno centrato sul corpo del
wordmark; V2 segno 1,6× sopra il wordmark, luce **4 u**; V8 = V1 invariato + luce **5 u** dal punto della i + «DS».

## 2. Area di rispetto [I]

T1-T6 misurano la leggibilità, non l'isolamento: nessun test fissa l'area di rispetto, quindi i valori sono una
scelta [I], ancorata a misure interne del segno. Lo spazio vuoto attorno al viewBox, su tutti i lati:

| Forma | Area di rispetto | Ancoraggio | Alla dimensione minima |
|---|---|---|---|
| Lockup V1, V2, V8 | **10 u** | ≈ altezza x del wordmark (10,5 u); il doppio della luce interna segno-wordmark (5 u), così il lockup resta un blocco | 13 px (V1 a 50 px), 13 px (V2 a 65 px) |
| Wordmark V3 | **7 u** | ≈ 2 punti della i (2 × 3,4 u) | 9 px (a 20 px) |
| Monogramma V4 | **4 u** | > il punto della Ṡ (3,4 u) | 8 px (a 40 px) |
| Small V5, favicon, app icon | nessuna nel file | il margine è dentro la tela (16/24/32 px; apple-touch 140/180; maskable ≤ 40% di raggio) | — |

Regola pratica: nessun altro elemento (testo, bordo, altro logo) dentro l'area; il bordo di un contenitore può
toccarla. Il disegno è in `sheet.png` §5.

## 3. Dimensioni minime

Metodo (Cursa, wiki `logo-responsive-varianti-favicon` §5): la taglia più piccola che passa i test, più un margine.

| Forma | Minimo (altezza) | Larghezza a quel minimo | Da dove viene |
|---|---|---|---|
| **Small V5** (`logo-mark-16.svg`) | **16 px** | 16 px | [F] T1, T10, T11 passano a 16 px (G3). Riserva B-M1: a 16 px la distinzione da una S + punto generica è corta. Usare 16/24/32 alla loro taglia esatta o a multipli interi |
| **Monogramma V4** (`logo-mark.svg`) | **40 px** | 40 px | [F] T3 avatar a 40 px passa (G3). Sotto i 40 px: le small (V5). La soglia micro-mark 40-64 px è di Cursa [I come soglia] |
| **Wordmark V3** | **20 px** | 43 px | [F] passa a 16 px (G3, `tests/g3/wm-B.png`: «legge Soli senza ambiguità»); + margine 25% [I]. A 20 px u = 1,3 px |
| **Lockup V1** | **50 px** | 81 px | derivato [I]: il wordmark interno (620/1526 dell'altezza) resta ≥ 20 px. G3 lo ha visto leggibile a 28 px (riserva B-M2: due punti), ma a 28 px il wordmark interno è 11 px, sotto il minimo del wordmark |
| **Lockup verticale V2** | **65 px** | 43 px | derivato [I]: wordmark interno ≥ 20 px (623/2004 dell'altezza) |
| **Lockup di prodotto V8** | **50 px** | 110 px | come V1; «DS» è allora alto 14 px [I] |

Stampa [I, non testata]: conversione a 96 px/in come punto di partenza (1 px = 0,265 mm): wordmark 5,3 mm, lockup
13,2 mm, monogramma 10,6 mm d'altezza. Da verificare con una prova di stampa.

## 4. Gerarchia d'uso (§F5.5)

1. **Lockup V1** (`logo.svg`): forma primaria finché il riconoscimento del segno è basso (Bierut, regola 5 [I]).
   Testate di README, sito, Storybook, documenti. Se lo spazio è quadrato o verticale: **V2** (`logo-vertical.svg`,
   social, og:image).
2. **Lockup di prodotto V8** (`logo-product-ds.svg`): dove il contesto è il prodotto (Storybook di SoliDS, pacchetto
   npm). Il nome di prodotto si aggiunge sempre a destra del lockup V1, mai al monogramma da solo, con Inter e le
   regole di §1. Altri prodotti: stesso schema, nome nel carattere del DS.
3. **Monogramma V4** (`logo-mark.svg`): solo dove lo spazio lo impone (larghezza < 81 px o slot quadrato): avatar,
   badge, app icon, testata compatta. Sotto 40 px: **V5** small.
4. **Wordmark V3** (`logo-wordmark.svg`): dove il segno compare già nella stessa vista (favicon accanto alla testata,
   app icon sopra il nome) e nelle firme. Nel wordmark da solo il punto della i porta l'accento Verderame (un solo
   punto, quindi un solo accento).
5. **Mono V6**: stampa a un colore, incisioni, `purpose: monochrome`, e su sfondi colorati dove brand e inverse non
   passano T9 (vedi `contrasti.md`).
6. **Maskable V7**: solo manifest PWA e avatar circolari.

Colore (decisions.md, F5): solo il punto della Ṡ è colorato; nel lockup il punto della i resta neutro. Sul chiaro
corpo `#0B0F14` (o `currentColor`) e punto `--soli-brand #0B8673`; sullo scuro corpo `#FFFFFF` e punto
`--soli-brand-on-dark #2E9A86`.
