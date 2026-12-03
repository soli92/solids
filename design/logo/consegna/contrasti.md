---
title: T9 — contrasto delle varianti del marchio «Soli» sugli sfondi
fase: F5, gate G5 (T9)
generato_da: design/logo/consegna/_build.py (non modificare a mano: rigenerare)
formula: WCAG 2.x, luminanza relativa sRGB; regola interna >= 3:1 per ogni elemento colorato del segno
---

# T9 — contrasto delle varianti sugli sfondi

Ogni cella è il contrasto **minimo** fra gli elementi colorati della variante (corpo e punto) e lo sfondo.
La regola interna è ≥ 3:1 per ogni elemento (WCAG esenta i loghi: è una regola nostra, `wiki/concepts/logo-linee-guida-consegna-svg-react.md` §4). Valori di `colore/contrasti.txt` per i colori e i 9 sfondi già misurati; qui si aggiungono `bg.canvas light` `#FAFBFC`, le varianti mono e inverse e gli sfondi vietati.

## Sfondi ammessi — chiari

| sfondo | brand (corpo neutro + punto Verderame) | mono positivo (currentColor = neutro) | inverse (bianco + punto on-dark) | mono negativo (currentColor = bianco) |
|---|---|---|---|---|
| `#FFFFFF` bianco / bg.elevated light | **4.50** (corpo 19.22 / punto 4.50) | **19.22** | ~~1.00~~ NO (corpo 1.00 / punto 3.45) | ~~1.00~~ NO |
| `#FAFBFC` bg.canvas light | **4.34** (corpo 18.55 / punto 4.34) | **18.55** | ~~1.04~~ NO (corpo 1.04 / punto 3.33) | ~~1.04~~ NO |
| `#F6F9FF` surface M3 light | **4.26** (corpo 18.22 / punto 4.26) | **18.22** | ~~1.05~~ NO (corpo 1.05 / punto 3.27) | ~~1.05~~ NO |
| `#F0F2F5` bg.surface light | **4.01** (corpo 17.14 / punto 4.01) | **17.14** | ~~1.12~~ NO (corpo 1.12 / punto 3.08) | ~~1.12~~ NO |

## Sfondi ammessi — temi chiari colorati del DS (brand e mono positivo)

| sfondo | brand (corpo neutro + punto Verderame) | mono positivo (currentColor = neutro) | inverse (bianco + punto on-dark) | mono negativo (currentColor = bianco) |
|---|---|---|---|---|
| `#F0E6D2` Fantasy bg.canvas | **3.63** (corpo 15.52 / punto 3.63) | **15.52** | ~~1.24~~ NO (corpo 1.24 / punto 2.79) | ~~1.24~~ NO |
| `#E4D5BC` Fantasy bg.surface | **3.11** (corpo 13.31 / punto 3.11) | **13.31** | ~~1.44~~ NO (corpo 1.44 / punto 2.39) | ~~1.44~~ NO |
| `#FAF6EE` Fantasy bg.elevated | **4.17** (corpo 17.83 / punto 4.17) | **17.83** | ~~1.08~~ NO (corpo 1.08 / punto 3.20) | ~~1.08~~ NO |

## Sfondi ammessi — scuri

| sfondo | brand (corpo neutro + punto Verderame) | mono positivo (currentColor = neutro) | inverse (bianco + punto on-dark) | mono negativo (currentColor = bianco) |
|---|---|---|---|---|
| `#111317` surface M3 dark | ~~1.03~~ NO (corpo 1.03 / punto 4.14) | ~~1.03~~ NO | **5.39** (corpo 18.59 / punto 5.39) | **18.59** |
| `#0C0E12` bg.canvas dark | ~~1.01~~ NO (corpo 1.01 / punto 4.30) | ~~1.01~~ NO | **5.59** (corpo 19.32 / punto 5.59) | **19.32** |
| `#161922` bg.surface dark | ~~1.09~~ NO (corpo 1.09 / punto 3.91) | ~~1.09~~ NO | **5.08** (corpo 17.55 / punto 5.08) | **17.55** |
| `#1E2430` bg.elevated dark | ~~1.24~~ NO (corpo 1.24 / punto 3.46) | ~~1.24~~ NO | **4.50** (corpo 15.55 / punto 4.50) | **15.55** |
| `#0B0F14` neutral #0B0F14 | ~~1.00~~ NO (corpo 1.00 / punto 4.28) | ~~1.00~~ NO | **5.57** (corpo 19.22 / punto 5.57) | **19.22** |
| `#000000` nero | ~~1.09~~ NO (corpo 1.09 / punto 4.67) | ~~1.09~~ NO | **6.08** (corpo 21.00 / punto 6.08) | **21.00** |

## Sfondi colorati e grigi medi (misurati): vietati per brand e inverse, mono solo dove supera 3:1

| sfondo | brand (corpo neutro + punto Verderame) | mono positivo (currentColor = neutro) | inverse (bianco + punto on-dark) | mono negativo (currentColor = bianco) |
|---|---|---|---|---|
| `#0B8673` brand Verderame | ~~1.00~~ NO (corpo 4.28 / punto 1.00) | **4.28** | ~~1.30~~ NO (corpo 4.50 / punto 1.30) | **4.50** |
| `#2E9A86` brand on-dark | ~~1.30~~ NO (corpo 5.57 / punto 1.30) | **5.57** | ~~1.00~~ NO (corpo 3.45 / punto 1.00) | **3.45** |
| `#2563EB` primary / link light | ~~1.15~~ NO (corpo 3.72 / punto 1.15) | **3.72** | ~~1.50~~ NO (corpo 5.17 / punto 1.50) | **5.17** |
| `#1C55D0` primary M3 light | ~~1.43~~ NO (corpo 2.98 / punto 1.43) | ~~2.98~~ NO | ~~1.87~~ NO (corpo 6.44 / punto 1.87) | **6.44** |
| `#60A5FA` primary dark | ~~1.77~~ NO (corpo 7.56 / punto 1.77) | **7.56** | ~~1.36~~ NO (corpo 2.54 / punto 1.36) | ~~2.54~~ NO |
| `#DC2626` danger | ~~1.07~~ NO (corpo 3.98 / punto 1.07) | **3.98** | ~~1.40~~ NO (corpo 4.83 / punto 1.40) | **4.83** |
| `#16A34A` success | ~~1.36~~ NO (corpo 5.83 / punto 1.36) | **5.83** | ~~1.05~~ NO (corpo 3.30 / punto 1.05) | **3.30** |
| `#D97706` warning | ~~1.41~~ NO (corpo 6.03 / punto 1.41) | **6.03** | ~~1.08~~ NO (corpo 3.19 / punto 1.08) | **3.19** |
| `#838993` border.strong light | ~~1.28~~ NO (corpo 5.46 / punto 1.28) | **5.46** | ~~1.02~~ NO (corpo 3.52 / punto 1.02) | **3.52** |
| `#727781` outline M3 | ~~1.00~~ NO (corpo 4.28 / punto 1.00) | **4.28** | ~~1.30~~ NO (corpo 4.50 / punto 1.30) | **4.50** |
| `#4B5563` text.secondary light | ~~1.68~~ NO (corpo 2.54 / punto 1.68) | ~~2.54~~ NO | ~~2.19~~ NO (corpo 7.56 / punto 2.19) | **7.56** |

## Esito per variante (sfondi d'uso)

| variante | sfondi d'uso | min | sfondo peggiore | esito |
|---|---|---|---|---|
| brand (corpo neutro + punto Verderame) | chiari (4) | 4.01 | `#F0F2F5` | OK |
| mono positivo (currentColor = neutro) | chiari (4) | 17.14 | `#F0F2F5` | OK |
| inverse (bianco + punto on-dark) | scuri (6) | 4.50 | `#1E2430` | OK |
| mono negativo (currentColor = bianco) | scuri (6) | 15.55 | `#1E2430` | OK |

## Icone a fondo pieno (favicon set, V7)

| coppia | contrasto | esito |
|---|---|---|
| S bianca su fondo `#0B0F14` (apple-touch, 192, 512, maskable) | 19.22 | OK |
| punto on-dark `#2E9A86` su fondo `#0B0F14` | 5.57 | OK |
| favicon chiaro: S `#0B0F14` su tab bianca | 19.22 | OK |
| favicon chiaro: punto `#0B8673` su tab bianca | 4.50 | OK |
| favicon chiaro: punto `#0B8673` su tab `#F0F2F5` | 4.01 | OK |
| favicon scuro: S bianca su tab `#1E2430` | 15.55 | OK |
| favicon scuro: punto `#2E9A86` su tab `#1E2430` | 4.50 | OK |
| favicon.ico (nessun tema): S `#0B0F14` su tab scura `#1E2430` | 1.24 | NO |
| favicon.ico (nessun tema): punto `#0B8673` su tab scura `#1E2430` | 3.46 | OK |

## Regole che ne seguono

- **brand** e **mono positivo** solo sui 4 sfondi chiari ammessi e sui 3 del tema Fantasy (minimo 3,11 sulla surface `#E4D5BC`: ammesso, ma con poco margine); **inverse** e **mono negativo** solo sui 6 scuri ammessi.
- Il punto on-dark `#2E9A86` sui chiari supera 3:1 (3,08-3,45) ma non è una variante: sul chiaro si usa sempre `#0B8673`.
- **Vietato**: brand sullo scuro (il corpo neutro sparisce), inverse sul chiaro, qualunque variante a colori su `#0B8673`/`#2E9A86` (il punto sparisce: 1,00-1,3), sui colori semantici del DS (primary, danger, success, warning) e sui grigi medi. Su uno sfondo colorato non in tabella si usa il **mono** che supera 3:1 (bianco o neutro), dopo averlo misurato.
- Foto e sfondi non uniformi: non misurabili con un solo valore. Solo dentro un riquadro pieno ammesso, con l'area di rispetto (misure.md).
- `favicon.ico` non conosce il tema: sulle tab scure il corpo `#0B0F14` va sotto 3:1. È il fallback dei browser senza favicon SVG (caniuse 92,55% con SVG, wiki §7); i browser recenti usano `icon.svg`.
