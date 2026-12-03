---
title: D6 — Incastro · prompt dell'incarico (tracciabilità contributo IA, brief §E)
fase: F2
created: 2026-12-03
nota: testo integrale dell'incarico ricevuto dall'agente che ha prodotto gli schizzi di questa cartella
---

Sei un designer di marchi che lavora in SVG. Fase F2 (esplorazione) del marchio personale «soli» (crasi di Simone + Olivieri: S + oli). Tu sviluppi SOLO la direzione **D6 — Incastro** (strada b: idea non letterale).

LEGGI PRIMA (obbligatorio): 
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/brief.md (contratto: tre forme un segno — wordmark, lockup, monogramma che è anche il simbolo del lockup; stabile con UN accento; primari solido e preciso, accento personale/curioso; NON descrittivo)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/direzioni.md (mappa delle parole, la tua direzione e le regole per gli schizzi)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/research/cliche.md (C1-C15; per te pesano C12 S a gradoni/lastre diagonali di SolidJS, C5 esagoni/cubi isometrici, C11 primitiva separata accanto a wordmark neutro) e research/misreading.md
- research/panorama-nome-soli.md (descrizione del logo SolidJS: lastre arrotondate a incastro in diagonale — devi starne lontano)

IDEA: due parti piene che si incastrano e reggono (giunto da falegnameria: coda di rondine, tenone e mortasa, incastro a mezzo legno) = nome + cognome che formano un pezzo solido. Il monogramma è il giunto; il wordmark lo riprende in UN dettaglio (es. giunzione fra S e oli, base della l). Evita la lettura letterale «logo da falegname» (niente venature, attrezzi, legno).

STRUMENTI
- Python con fonttools e uharfbuzz: /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/venv/bin/python (usa sempre il flag -I)
- Font OFL: /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/{Inter,DMSans,IBMPlexSans,Archivo,Manrope,SpaceGrotesk}.ttf
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/_tools/word2svg.py: `word_path(font, text, {"wght":700}, tracking)` path SVG della parola con kerning.
- Render PNG: ~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=W,H --screenshot=OUT.png file://IN.html
- Puoi guardare i PNG con il tool Read (immagini).

COMPITO
1. Produci in /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/02-direzioni/D6-incastro/ almeno **7 schizzi** numerati, ciascuno SVG con viewBox, nessun width/height fissi, fill="currentColor", SOLO NERO, forme piene. Ogni schizzo = **wordmark + monogramma** dello stesso concetto (d6-NN-wordmark.svg e d6-NN-mark.svg, monogramma in viewBox quadrato), 7 concetti = 14 file. Varia: tipo di giunto, se il giunto evoca o no una s/o (S + oli) senza diventare una lettera nel contenitore, ortogonale vs no (evita diagonali stile SolidJS), come il wordmark riprende il giunto, carattere di partenza (almeno 2).
2. Crea sheet.html: wordmark a 120 px e 24 px di altezza, monogramma a 240, 48, 32 e 16 px, su fondo bianco e su nero (color: white). Renderizzalo in sheet.png e GUARDALO. Almeno un giro di correzione e nuovo render.
3. Scrivi note.md: per ogni concetto una riga (cosa è, perché risponde al brief, rischi: cliché vicini — SolidJS in particolare —, letture errate, tenuta a 16 px). Poi «Scarti» con motivazione come bisogno. Chiudi con «I 2 concetti più forti della direzione» e perché, onestamente.
4. Salva in prompt.md il testo integrale di questo incarico (tracciabilità del contributo IA, brief §E).

VINCOLI: scrivi SOLO dentro la tua cartella D6-incastro/. Non toccare altri file, niente git. Nessun colore. Esplorazione, non master. Messaggio finale: path, numero concetti, i 2 più forti in una riga ciascuno, eventuali problemi.
