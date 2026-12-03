---
title: F5 — colore del marchio «Soli», tre proposte
fase: F5 (colore), protocollo .claude/skills/logo-creation-protocol.md §F5, Gate G5 (T9)
segno: B V3 «Spina», master design/logo/master/B-d1-04/rifinito/ (non modificato)
brief: design/logo/brief.md («stabile con un accento»; accento Personale/Curioso «nel dettaglio vivace, nel colore»)
created: 2026-12-03
stato: proposta, decide l'autore
---

# F5 — colore: tre proposte

File in questa cartella:

- `_build.py` rigenera tutto: `contrasti.txt`, `svg/`, `sheet.html`. Lo screenshot `sheet.png` (1600 × 4420) si
  fa con il comando in testa allo script.
- `contrasti.txt`: T9 completo, OKLCh, distanze OKLab dai colori del DS. Tutto calcolato con la formula WCAG 2.x
  della luminanza relativa, non a memoria.
- `svg/`: SVG di prova, **non master**. Ogni file ha due `<path>`, il corpo e il punto:
  - `<colore>-<forma>-a.svg`: modo (a), tutto nel colore;
  - `<colore>-<forma>-b.svg`: modo (b), corpo `currentColor` e punto nel colore;
  - `-b-on-dark.svg`: modo (b) con il punto nella variante per sfondo scuro;
  - `<colore>-appicon-{a,b}.svg`: app icon.
  Forme: mark, wordmark, lockup, lockup-verticale, mark-small-16/24/32.
- `sheet.html` / `sheet.png`: per ogni colore e per ogni modo ci sono lockup, wordmark, monogramma a 16/32/96 px,
  app icon e avatar circolare. Gli sfondi sono bianco, `bg.surface` light `#F0F2F5`, `bg.surface` dark `#161922` e
  nero. In fondo a ogni colore c'è una riga di collisione: il colore accanto al primary blu, al link, al badge rosso di
  notifica e ai chip danger, success e tertiary del DS.

Sfondi del T9, presi da `src/tokens/themes/{light,dark}.json` (`semantic.json` = light): `#FFFFFF`, surface M3
`#F6F9FF`, `bg.surface` `#F0F2F5`, surface M3 dark `#111317`, `bg.canvas` dark `#0C0E12`, `bg.surface` dark
`#161922`, `bg.elevated` dark `#1E2430`, `#0B0F14`, `#000000`. Lo sfondo chiaro più difficile è `#F0F2F5`, quello
scuro è `#1E2430`.

## 1. Le tre proposte

Ho fissato la luminanza relativa di tutte e tre vicino a 0,18. È il valore che rende massimo il contrasto minimo fra
lo sfondo chiaro peggiore e quello scuro peggiore. Così **un solo valore** regge su tutti gli sfondi. Le tre proposte
cambiano solo tinta e croma.

### Verderame `#0B8673` (OKLCh 0,556 0,100 178°): carattere stabile e colto

- **Motivazione.** Il verderame è la patina che il rame forma col tempo e che lo protegge: è la «promessa di qualità
  che regge nel tempo» del brief (§B.4), detta col colore. Il croma è contenuto: tiene insieme *Solido* e *Preciso* e
  lascia l'accento *Curioso* alla storia del colore e al punto.
- **Rischi.**
  - È il più lontano da tutti i colori semantici del DS: ΔE_ok 0,22 dal primary, 0,12 dal success. È però della stessa
    famiglia fredda del blu.
  - Verde acqua e petrolio sono diffusi nel wellness, nella salute e nel fintech, vicino al cliché C15. Senza sole né
    raggi il rischio resta basso.
  - Somiglia a Starbucks `#00704A` (ΔE 0,08, alimentare). È lontano da Spotify (0,17) e da Tiffany (0,27).
  - È il meno vivace dei tre: a 16 px il punto scuro su fondo scuro si nota poco (3,91:1 su `#161922`). La variante
    on-dark lo risolve.

### Cocciniglia `#CA3C8C` (OKLCh 0,587 0,193 350°): carattere personale e vivace

- **Motivazione.** È l'accento più acceso e il più «personale»: il punto si vede subito anche a 16 px. Il nome viene
  dal carminio di cocciniglia, un pigmento ricavato da un insetto. È una curiosità vera e non descrittiva.
- **Rischi.**
  - **Deutsche Telekom / T-Mobile**: magenta `#E20074`, ΔE 0,06. Per quanto ne so Telekom ha registrato il magenta come
    marchio di colore e lo difende anche fuori dalle telecomunicazioni. Il punto è **da verificare** su TMview prima
    di adottarlo, soprattutto nelle classi 9 e 42, che sono le nostre.
  - Somiglia a Dribbble `#EA4C89` (ΔE 0,07) e a Flickr (0,10).
  - Il rosa-magenta piatto è vicino all'estetica «startup di moda» e beauty che il brief vuole evitare.
  - Distanze dal DS: danger 0,13, tertiary viola 0,19, primary 0,29.

### Vermiglio `#D8432A` (OKLCh 0,594 0,190 32°): l'accento puro, alla Mobil

- **Motivazione.** È la lettura più diretta del modello del brief (la «O» rossa di Mobil): un punto rosso-arancio
  su un segno nero.
- **Rischi (bloccanti per me).**
  - **È di fatto il `danger` del DS**: ΔE_ok 0,035 da `#DC2626`, cioè lo stesso colore a occhio.
  - **Un punto rosso in alto su un avatar si legge come un badge di notifica**. Si vede nella riga di collisione del
    foglio.
  - Tira verso l'arancio solare (C8/C15).
  - Mobil (ΔE 0,05) e Coca-Cola (0,06) sono rossi notissimi.

## 2. T9: contrasto WCAG misurato (≥ 3:1 su ogni sfondo ammesso)

| Colore | hex | #FFFFFF | #F6F9FF | #F0F2F5 | #111317 | #0C0E12 | #161922 | #1E2430 | #0B0F14 | #000000 | **min** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Verderame | `#0B8673` | 4,50 | 4,26 | 4,01 | 4,14 | 4,30 | 3,91 | 3,46 | 4,28 | 4,67 | **3,46** |
| Cocciniglia | `#CA3C8C` | 4,63 | 4,39 | 4,13 | 4,02 | 4,17 | 3,79 | 3,36 | 4,15 | 4,54 | **3,36** |
| Vermiglio | `#D8432A` | 4,42 | 4,19 | 3,94 | 4,21 | 4,37 | 3,98 | 3,52 | 4,35 | 4,76 | **3,52** |
| *Oro attuale (confronto)* | `#A77B00` | 3,83 | 3,64 | 3,42 | 4,85 | 5,04 | 4,58 | 4,06 | 5,01 | 5,48 | *3,42* |
| Verderame on-dark | `#2E9A86` | (3,45) | (3,27) | (3,08) | 5,39 | 5,59 | 5,08 | 4,50 | 5,57 | 6,08 | **4,50** sugli scuri |
| Cocciniglia on-dark | `#E455A2` | (3,43) | (3,25) | (3,06) | 5,42 | 5,63 | 5,12 | 4,53 | 5,60 | 6,12 | **4,53** sugli scuri |
| Vermiglio on-dark | `#EE583E` | (3,44) | (3,26) | (3,07) | 5,40 | 5,61 | 5,10 | 4,52 | 5,58 | 6,10 | **4,52** sugli scuri |

- Tutti e tre passano T9 con **un solo valore** su tutti e nove gli sfondi. Il margine minimo è sul
  `bg.elevated` dark `#1E2430` (3,36-3,52).
- La **coppia** non è obbligatoria. La propongo per il modo (b) sullo scuro: il punto è piccolo e a 16 px un contrasto
  appena sopra 3:1 si percepisce poco. Le varianti on-dark hanno la stessa tinta e lo stesso croma OKLCh, con la
  luminanza alzata fino a ≥ 4,5:1 sul peggiore sfondo scuro. Sul chiaro restano sopra 3:1, ma al limite: lì non vanno
  usate.
- Contenitori (modo a): il bianco sul colore pieno vale 4,50 (verderame), 4,63 (cocciniglia), 4,42 (vermiglio) e 3,83
  (oro).
- Segno neutro (modo b): `#0B0F14` su `#F0F2F5` vale 17,1. Il bianco su `#1E2430` vale 15,6.

## 3. Come si usa il colore nel segno: (a) o (b)

- **(a) Tutto il segno nel colore.** Il segno è più riconoscibile come «macchia di colore», ma il colore smette di
  essere un accento e diventa il marchio intero. Il contrasto del segno scende da 15-19:1 a 3,4-4,7:1, quindi la S a
  16 px perde nitidezza, soprattutto sullo scuro (foglio, colonna `#161922`). Contraddice «stabile con un accento».
- **(b) Segno neutro, solo il punto nel colore.**
  - La struttura resta nera o bianca, cioè solida e precisa con il contrasto massimo.
  - L'unico dettaglio vivace è il punto, che è già l'accento concettuale del segno (Ṡ). È esattamente il modello Mobil
    del brief.
  - Nel lockup si colora **solo il punto del segno**, mentre il punto della «i» resta neutro: un solo accento. Nel
    wordmark da solo l'accento passa al punto della «i».
  - A 16 px il punto è di circa 4 × 4 px. Si vede su tutti gli sfondi (contrasto ≥ 3,4:1), ma su una macchia così
    piccola le tinte fredde e scure si leggono meno (verderame sullo scuro). Per questo serve la variante on-dark.
  - Nell'app icon e nell'avatar in (b) il fondo è neutro, la S è neutra opposta e il punto è nel colore.

Per tutti e tre i colori (b) è il modo più coerente con il brief. (a) resta utile solo come campitura (app icon o
avatar a fondo pieno), se l'autore la vuole.

## 4. Raccomandazione

**Verderame `#0B8673`, modo (b)**, con la variante on-dark `#2E9A86` per il punto sugli sfondi scuri.

1. È l'unico dei tre che **non collide con un colore semantico del DS**: ΔE ≥ 0,12 da tutti e 0,22 dal primary.
   - Vermiglio = danger.
   - Cocciniglia sta fra danger e tertiary e ha il rischio Telekom.
2. Non tocca il cliché solare (C8/C15): il verde è il complementare del giallo-arancio del «sole».
3. Ha una ragione concettuale e non decorativa: patina del tempo = qualità che regge (brief §B.4).
4. In (b) il punto verderame su segno nero dà «stabile con un accento» senza leggersi come notifica o errore.

**Alternativa**, se l'autore vuole un accento più vivace: Cocciniglia (b), **solo dopo** la verifica in TMview dei
marchi di colore magenta nelle classi 9 e 42.

**Sconsigliato**: Vermiglio, per la collisione con `danger` e la lettura come badge.

Contro l'oro attuale, il verderame:
- ha più contrasto sul chiaro (4,01 contro 3,42 su `#F0F2F5`);
- ne ha meno sullo scuro (3,46 contro 4,06 su `#1E2430`): la variante on-dark copre la differenza;
- esce dalla famiglia giallo-sole.

### Token proposti

```css
:root {
  --soli-brand: #0B8673;          /* verderame: punto del segno su sfondi chiari; campitura app icon/avatar (a) */
  --soli-brand-on-dark: #2E9A86;  /* stessa tinta OKLCh 178°, punto del segno su sfondi scuri (>= 4,5:1) */
  --soli-neutral: #0B0F14;        /* corpo del segno su chiaro */
  --soli-inverse: #FFFFFF;        /* corpo del segno su scuro */
}
```

## 5. Da fare prima del G5 (non fatto qui)

- Guardare i colori su schermi reali e alla luce del giorno: il foglio è un render sRGB.
- Ricerca in TMview dei marchi di colore, con i codici di Vienna per i colori, per il colore scelto.
- Matrice V1-V8 e varianti `brand` / `neutral` / `inverse` dal master, con il punto come path separato.
- I valori hex dei marchi noti citati qui sopra sono indicativi, da fonti pubbliche, e non li ho verificati in questa
  fase.
