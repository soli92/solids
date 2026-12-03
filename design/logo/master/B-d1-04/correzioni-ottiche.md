---
title: Master B (D1-04) — correzioni ottiche
fase: F3
protocollo: .claude/skills/logo-creation-protocol.md §F3 punto 4
fonti: wiki/concepts/logo-costruzione-geometrica-vettoriale.md §2
stato: base di costruzione — valori di partenza da verificare a occhio dall'autore
created: 2026-12-03
---

# Master B — correzioni ottiche

Le fonti non danno valori normativi (`wiki/concepts/logo-costruzione-geometrica-vettoriale.md` §2). Ogni valore
qui sotto è un **punto di partenza** motivato: l'autore lo conferma o lo cambia guardando il segno, e aggiorna
questa pagina. Tutte le misure sono in unità di disegno (1 u = 40) e sono parametri espliciti in `_build.py`.

## 1. Overshoot dei tondi

| Forma | Valore | Motivo |
|---|---|---|
| O e S, sopra H e sotto la base | **10 = 0.25 u = 1.8% di H** | Un tondo che tocca la linea solo in un punto sembra più piccolo di un'asta piatta della stessa altezza. Archivo, il carattere di riferimento, usa 1.75%; le fonti indicano 1-3%. Scelto il valore del font perché il peso è simile; per un segno così pesante si potrebbe salire verso 2.5% (da provare a 200 px) |
| Punto | **+4 per lato (diametro 168 invece di 160: +5%)** | Il punto tondo sta sopra un'asta a taglio piano e accanto alla sommità piatta della L: un cerchio sembra più piccolo di un quadrato della stessa misura (Material 1: cerchio 20 contro quadrato 18, +11%). Il +5% è prudente perché il punto è già fuori misura per scelta (4/3 dell'asta): con +11% diventerebbe una palla (C8). L'overshoot si mangia 4 unità della luce, che resta 76 visibili (1.9 u) |
| Fianchi di O e S (orizzontale) | nessun overshoot | Non ci sono aste verticali allineate ai fianchi da compensare; la spaziatura (§5) assorbe la differenza |

## 2. Orizzontali contro verticali

| Tratto | Valore | Rapporto | Motivo |
|---|---|---|---|
| Braccio della L | 108 | **90%** dell'asta (120) | A parità di spessore un orizzontale sembra più spesso di un verticale (valore indicativo delle fonti per i caratteri geometrici) |
| Sommità e fondo di O e S | 108 | **86%** del fianco curvo (126) | Stesso principio. Nei tondi il contrasto è un po' più forte perché la curva alleggerisce le sommità più dei fianchi |
| Fianchi curvi di O e S | 126 | **105%** dell'asta dritta | Un tratto curvo che tocca lo spessore massimo in un solo punto sembra più sottile di un'asta dritta: si compensa |

**Nelle small** il rapporto si inverte per necessità: i verticali sono **più spessi** degli orizzontali
(16 px: 3/2; 24: 4/3; 32: 5/4). In altezza lo spazio è contato (tre orizzontali più due contropunzoni), in
larghezza no. Ispessire i verticali è la sola strada per «ispessire i tratti» senza chiudere i contropunzoni.

## 3. Giunzioni e spina

- **S**: non ha giunzioni (è un tratto solo), ma ha un punto in cui la massa si accumula, cioè la spina. È disegnata
  come **una sola curva fra due estremi**: nessun nodo nel mezzo, quindi nessuno spigolo nascosto. Lo spessore
  perpendicolare al centro è **119 = 2.98 u**, misurato dallo script come la corda più corta per il centro di
  simmetria. È il 95% del fianco curvo. Un tratto obliquo sembra più pesante di uno verticale dello stesso
  spessore, e al centro della S convergono le due pance.
  - Al primo giro la spina era di **20 unità** (maniglie lunghe e simmetriche): sembrava una S calligrafica e
    spariva a 16 px. È stata corretta allungando la maniglia esterna (160) e accorciando quella interna (64).
  - Nelle small la spina è stata calcolata nello stesso modo: 2.3 / 3.3 / 4.5 px.
- **L**: l'angolo interno fra asta e braccio è vivo. A questo peso, con braccio al 90%, a 20 px non si vede
  accumulo, quindi nessun intaglio. È un controllo per l'autore (costruzione.md §7 punto 12).
- **Punto e asta della I**: non si toccano (luce 1.9 u visibili), quindi nessuna giunzione da correggere.

## 4. Centratura ottica del monogramma (S + punto)

Il baricentro ottico di Ṡ non coincide con quello geometrico. La S è pesante e sta in basso, il punto è piccolo e
sta in alto.

| Riferimento (y verso l'alto, coordinate del wordmark) | Valore |
|---|---|
| Centro della scatola (S + punto, da −10 a 804) | 397.0 |
| Baricentro d'area (calcolato dallo script) | 336.1 |
| **Punto posto al centro del quadrato** | **366.6** (a metà fra i due) |

- Se si centra la **scatola**, la S scende e il segno sembra basso nel quadrato e nell'avatar: il punto, leggero,
  non bilancia la S.
- Se si centra il **baricentro**, il punto quasi tocca il bordo alto (margine 0.3 u) e il segno sembra appeso.
- Il valore medio dà una traslazione verticale di **113** (margine sopra 1.1 u, sotto 2.6 u). Sembra centrato
  nell'app icon e nell'avatar del foglio, ma resta un valore da confermare a occhio, anche nel cerchio a 40 px.

**In orizzontale** non serve correzione: la S è simmetrica per rotazione, quindi il suo baricentro sta sull'asse
geometrico, e il punto sta sullo stesso asse.

**Nel lockup orizzontale** non si centrano le scatole intere: il segno scivolerebbe sotto la base del wordmark.
Il corpo della S del segno e il corpo delle maiuscole condividono invece la linea mediana (7 u). La S del segno
sporge della stessa quantità sotto la base e sopra le maiuscole, e i due punti stanno sopra, ognuno sulla sua
lettera.

## 5. Spaziatura ottica (sintesi)

Le luci fra le lettere (S–O 1.8 u, O–L 2.6 u, L–I 1.5 u) non sono uguali: compensano i bianchi che le forme
portano con sé.
- I tondi hanno bianco ai lati, quindi chiedono meno luce.
- Il braccio della L apre un vuoto sopra di sé, quindi la luce L–I è la più stretta.

Dettagli e motivi in `costruzione.md` §2. Il criterio di verifica è che, guardando SOLİ capovolto o sfocato, i
bianchi fra le lettere sembrino uguali.
