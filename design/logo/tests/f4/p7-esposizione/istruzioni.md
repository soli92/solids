---
title: F4 — P7, esposizione ripetuta (istruzioni)
fase: F4
protocollo: .claude/skills/logo-creation-protocol.md §F4 P7
durata: almeno 7 giorni consecutivi
diario: p7-diario.md
---

# P7 — 7 giorni di uso reale

Scopo: non decidere sul primo impatto. Per 7 giorni B sta nei posti dove lo vedrai davvero, poi rivaluti con la
stessa scala del giorno 1. **Non tocca il codice del repo:** niente modifiche a `src/`, `registry/`,
`.storybook/`. Tutto quello che serve è in questa cartella.

## File

| File | Dimensioni | Uso |
|---|---|---|
| `favicon.ico` | 16 + 32 px (PNG dentro l'ICO) | tab del browser; dalla small 16 e dalla small 32 |
| `favicon.svg` | vettoriale, griglia 16 | tab; nero su tema chiaro, bianco su tema scuro (`prefers-color-scheme`) |
| `apple-touch-icon.png` | 180 × 180 | icona su iPhone/iPad («Aggiungi a Home») |
| `icon-192.png`, `icon-512.png` | 192, 512 | icona Android/PWA; segno bianco su fondo nero (app icon) |
| `avatar-400.png` | 400 × 400 | avatar: il segno sta dentro il cerchio della maschera |
| `sfondo-2560x1600.png` | 2560 × 1600 | sfondo della scrivania: lockup nero al centro su bianco |
| `prova-tab.html` | — | pagina che usa le favicon, per vederle in una tab vera |

Si rigenerano tutti con `bash design/logo/tests/f4/_build_p7.sh` (dalla radice del repo).

## Dove metterli

1. **Tab del browser (giorno 0, privato).** Nel terminale:
   `cd design/logo/tests/f4/p7-esposizione && python3 -m http.server 8765`, poi apri
   `http://localhost:8765/prova-tab.html` e tienila aperta tutto il giorno fra le altre tab. Con `?t=Posta` cambi
   il titolo. Guardala con tema chiaro e scuro, e su uno schermo 1× se ne hai uno (G3 §7 punto 4 e 8: la S di
   `mark-small-16.svg` nel favicon vero).
2. **Sfondo della scrivania (giorno 0, privato):** `sfondo-2560x1600.png`. Se lo schermo ha un'altra proporzione,
   scegli «adatta» o «riempi»: il lockup resta al centro.
3. **Telefono (giorno 0, privato):** apri `prova-tab.html` dal telefono sulla stessa rete
   (`http://<IP-del-computer>:8765/prova-tab.html`) e «Aggiungi a Home»: vedrai `apple-touch-icon.png` fra le app.
4. **Avatar (GitHub, chat, npm): solo dopo l'ultimo richiamo P2 a 7 giorni**, oppure su account che i partecipanti
   non vedono. Un partecipante che vede l'avatar prima del richiamo rende il suo P2 contaminato.
   Se cambi l'avatar, annota il giorno nel diario e rimetti il vecchio a fine prova se B non passa G4.
5. **README di prova (facoltativo):** in un repo **di prova** o in una nota personale, non in questo repo. Per
   esempio `![Soli](sfondo-2560x1600.png)` in un file Markdown locale che apri ogni giorno.

## Ogni giorno

Una riga in `p7-diario.md`, a fine giornata, in meno di un minuto:

- dove l'hai visto oggi;
- **un'impressione**, scritta prima di pensarci troppo («oggi sembra un dollaro», «in tab scura sparisce», «mi
  piace il punto», «non lo noto più»);
- un difetto nuovo, se c'è.

**Giorno 1 e giorno 7**: in più, la scala 1-7 sui sei aggettivi di P4 (solido, preciso, personale, curioso,
freddo, di moda), senza guardare i voti dell'altro giorno.

## Regola di valutazione (piano §5)

Regressione se, fra giorno 1 e giorno 7: solido o preciso scendono di 2 punti o più; freddo o di moda salgono di 2
punti o più; oppure un difetto nuovo compare in 3 giorni o più. Il disagio iniziale non è un motivo di scarto
(«it's never love at first sight», protocollo §G4).

## Limiti

- L'autore è sovraesposto al segno: P7 misura l'abituazione dell'autore, non il pubblico.
- Non è verificato qui quale file (ICO o SVG) sceglie ogni browser: annotalo.
- Le icone 192/512 non hanno un manifest: servono solo da vedere, non per installare una PWA.
