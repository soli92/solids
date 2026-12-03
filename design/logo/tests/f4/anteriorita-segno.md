---
title: F4 — anteriorità del segno (guida e log)
fase: F4
protocollo: .claude/skills/logo-creation-protocol.md §F4 «Anteriorità del segno»
fonte: wiki/concepts/logo-tutela-marchio-licenze.md §1-§2
immagini: design/logo/tests/f4/anteriorita-img/ (monogramma.png, wordmark.png, lockup.png)
stato: da fare — obbligatoria prima di G4
---

# Anteriorità del segno — guida passo passo e log

> **Non è consulenza legale.** Una ricerca fatta da sé non vincola l'ufficio marchi e non sostituisce un
> professionista (wiki §1). Serve a fermarsi in tempo se c'è un segno anteriore simile.

**Questa ricerca è obbligatoria prima di G4** (protocollo §F4, D1: distintività bloccante). È diversa dalla ricerca
sul **nome** «Soli» di F1, che l'autore ha saltato accettando il rischio (GAP-018): quel rischio resta aperto e
questa ricerca non lo chiude. Qui si cerca se esiste un **segno figurativo** simile a quello di B.

Nota sul percorso: il protocollo indica il log in `design/logo/tests/anteriorita-segno.md`; per tenere F4 in una
sola cartella il log è qui. Se serve, a G4 si sposta o si mette un rimando.

Tempo stimato: 1,5-2,5 ore per le tre banche dati e le tre forme.

## 1. Prima di iniziare

- Immagini da caricare (nero su bianco, PNG): `anteriorita-img/monogramma.png` (800 × 800),
  `anteriorita-img/wordmark.png` (1200 × 600), `anteriorita-img/lockup.png` (1200 × 800). Se una banca dati
  chiede JPG o un peso minore, esporta da Anteprima (macOS: File → Esporta).
- Una cartella per gli screenshot: `design/logo/tests/f4/anteriorita-img/screenshot/` (nome file:
  `<data>-<strumento>-<forma>-<n>.png`, per esempio `2026-12-10-tmview-monogramma-01.png`).
- Classi di Nizza da filtrare: **9** (software) e **42** (sviluppo software, SaaS, servizi di grafica) (wiki §1,
  [I]: diciture da validare con un professionista).
- Le interfacce cambiano: se un'etichetta qui sotto non c'è, cerca quella più vicina e scrivi nel log che cosa
  hai usato.

## 2. Codici di Vienna

I codici di Vienna classificano gli elementi figurativi. Le banche dati li usano come filtro, e la ricerca per
immagine di eSearch plus ne **suggerisce** alcuni (wiki §1). **Fonte prioritaria: i codici suggeriti dagli
strumenti**; questa tabella serve da controllo.

| Elemento di B | Livello | Codice | Stato |
|---|---|---|---|
| Lettere in forma di scrittura speciale (la S disegnata) | categoria 27 «Forme di scrittura, numeri»; divisione 27.5 «Lettere che presentano una forma speciale di scrittura» | 27.5 (27.05) | categoria e divisione abbastanza sicure; **verificare** la dicitura |
| Lettera singola / monogramma | sezione di 27.5 | 27.5.1, sezioni ausiliarie per numero di lettere | **da verificare**: non so con certezza il numero della sezione per «una lettera» né se esiste una sezione per «monogramma» |
| Lettera S in particolare | alcuni uffici (EUIPO compreso) usano suddivisioni per singola lettera | 27.5.1.x (S) | **da verificare**: non sono certo che esista né del numero |
| Lettere con segni diacritici o punti | — | — | **da verificare**: non conosco un codice specifico; probabilmente ricade in 27.5 generico |
| Punto / cerchio pieno | categoria 26 «Figure e solidi geometrici»; divisione 26.1 «Cerchi, ellissi» | 26.1 (26.01), sezione per cerchi pieni / più cerchi | divisione abbastanza sicura; **sezione da verificare** |
| «$» (lettura possibile) | categoria 24 «Stemmi, monete, emblemi, segni»: segni monetari | 24.17 (?) | **da verificare** |

Come verificare: cerca «Vienna Classification» sul sito di WIPO (pubblicazione online della classificazione,
edizione in vigore) e controlla ogni codice; oppure apri la scheda di un marchio trovato che contiene una «S»
stilizzata e leggi i codici che l'ufficio gli ha dato. Scrivi nel log i codici effettivamente usati.

## 3. Le tre banche dati

Per ognuna: tre ricerche (monogramma, wordmark, lockup). Per ogni ricerca guarda **almeno i primi 50 risultati**
dopo i filtri, e salva lo screenshot della lista e della scheda di ogni risultato che ti sembra simile.

### 3.1 eSearch plus (EUIPO, marchi UE) — da fare per primo, suggerisce i codici di Vienna

1. Apri eSearch plus dal sito dell'EUIPO (cerca «eSearch plus EUIPO»).
2. Scegli la ricerca per **immagine** (icona della fotocamera o «Image search») e carica `monogramma.png`.
3. Annota i **codici di Vienna suggeriti** (copia nel log). Lancia la ricerca.
4. Filtra: classi di Nizza **9** e **42**; stato: marchi registrati e domande in corso (escludi quelli scaduti o
   rifiutati solo dopo averli guardati).
5. Ripeti la ricerca **con i codici di Vienna** (ricerca avanzata → «Vienna classification» / figurative elements),
   combinati con le classi 9 e 42, anche senza immagine: trova i segni che la similarità d'immagine non vede.
6. Ripeti 2-5 per `wordmark.png` e `lockup.png`.

### 3.2 TMview (oltre 50 uffici, compreso UIBM e EUIPO)

1. Apri TMview (cerca «TMview»).
2. Ricerca per immagine: carica `monogramma.png` (se l'opzione non c'è per tutti gli uffici, annota quali sono
   coperti).
3. Filtri: classi **9** e **42**; territori: Italia, UE, e gli uffici dove pensi di usare il marchio.
4. Ricerca avanzata con i **codici di Vienna** del punto 3.1.3, se TMview li offre come filtro.
5. Ripeti per wordmark e lockup.
6. **Consigliato (5 minuti, C13):** una ricerca **testuale** «SOLI» nelle classi 9 e 42, per vedere Google
   Project Soli e simili. Non sostituisce la ricerca sul nome saltata a F1 (GAP-018), ma registra il rischio C13.

### 3.3 WIPO Global Brand Database

1. Apri il Global Brand Database di WIPO (cerca «WIPO Global Brand Database»).
2. Scegli la ricerca per **immagine** («Image» / «Search by image»), carica `monogramma.png`. Se chiede il tipo di
   confronto (forma, colore, concetto), scegli **forma** e, in una seconda ricerca, **combinato**.
3. Filtri: classi di Nizza **9** e **42**; se c'è il filtro «Vienna», aggiungi i codici del punto 3.1.3.
4. Ripeti per wordmark e lockup.

## 4. Che cosa salvare per ogni risultato simile

- screenshot della scheda (immagine del marchio visibile);
- **numero** di domanda o registrazione e ufficio;
- titolare, classi, stato (registrato, in corso, scaduto), data;
- codici di Vienna del marchio trovato;
- il tuo giudizio di somiglianza: **bassa / media / alta**, con una frase sul perché (forma generale, elemento
  dominante, impressione d'insieme).

Guida al giudizio [I]: **alta** = a colpo d'occhio si potrebbe scambiare per B (S con punto sopra, peso e
proporzioni simili); **media** = stesso schema (S + punto sopra, o S con tratto centrale dominante) con differenze
che si vedono solo guardando; **bassa** = condivide solo la lettera S o solo un cerchio.

## 5. Regola di stop

**Somiglianza media o alta** con un marchio anteriore (registrato o in corso) nelle classi 9 o 42:
**STOP**. Non andare a G4: scrivi l'esito in `decisions.md` e chiedi un parere a un consulente in proprietà
industriale. Il segno non si usa in pubblico finché il parere non arriva.

## 6. Log

Data, strumento, forma, query (immagine e/o codici), filtri, quanti risultati guardati, risultati rilevanti.

| Data | Strumento | Forma | Query (immagine / codici di Vienna / testo) | Filtri (classi, territori, stato) | Risultati guardati | Simili trovati (n.) | Somiglianza massima | Screenshot |
|---|---|---|---|---|---|---|---|---|
| | eSearch plus | monogramma | | 9, 42 | | | | |
| | eSearch plus | wordmark | | 9, 42 | | | | |
| | eSearch plus | lockup | | 9, 42 | | | | |
| | eSearch plus | codici Vienna | | 9, 42 | | | | |
| | TMview | monogramma | | 9, 42 | | | | |
| | TMview | wordmark | | 9, 42 | | | | |
| | TMview | lockup | | 9, 42 | | | | |
| | TMview | testo «SOLI» (C13) | | 9, 42 | | | | |
| | WIPO GBD | monogramma | | 9, 42 | | | | |
| | WIPO GBD | wordmark | | 9, 42 | | | | |
| | WIPO GBD | lockup | | 9, 42 | | | | |

Codici di Vienna suggeriti da eSearch plus: monogramma ____ · wordmark ____ · lockup ____

### Risultati rilevanti (somiglianza media o alta, o dubbi)

| Strumento | Numero e ufficio | Titolare | Classi | Stato | Codici di Vienna | Somiglianza | Perché | Screenshot |
|---|---|---|---|---|---|---|---|---|

## 7. Esito

☐ Nessuna somiglianza media o alta: anteriorità del segno **senza conflitti** (condizione G4).
☐ Somiglianza media o alta: **STOP**, consulente. Dettaglio: ____

Data ____ · Chi ha fatto la ricerca ____ · Prossima sorveglianza (protocollo §F7: annuale) ____
