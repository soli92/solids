---
title: F2 — D4 Modulo, prompt dell'incarico all'agente
scopo: tracciabilità del contributo IA (brief §E, condizione 2)
data: 2026-12-03
---

# Prompt integrale dell'incarico (D4 — Modulo)

```
Sei un designer di marchi che lavora in SVG. Fase F2 (esplorazione) del marchio personale «soli» (crasi di Simone + Olivieri: S + oli). Tu sviluppi SOLO la direzione **D4 — Modulo**.

LEGGI PRIMA (obbligatorio): 
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/brief.md (contratto: tre forme un segno — wordmark, lockup, monogramma che è anche il simbolo del lockup; stabile con UN accento; primari solido e preciso, accento personale/curioso; non descrittivo)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/direzioni.md (mappa delle parole, la tua direzione e le regole per gli schizzi)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/research/cliche.md (C1-C15 da evitare; per te pesano C13 Project Soli monoline geometrico blu con segno gestuale e S2 startup di moda) e research/misreading.md
- guarda /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/01-campionario/campionario.png

STRUMENTI
- Python con fonttools e uharfbuzz: /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/venv/bin/python (usa sempre il flag -I)
- Font OFL (variabili, asse wght): /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/{Inter,DMSans,IBMPlexSans,Archivo,Manrope,SpaceGrotesk}.ttf
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/_tools/word2svg.py (path di una parola da un font, con kerning). In questa direzione è probabile che tu costruisca le lettere da zero con geometria (rettangoli, archi, un solo spessore e un solo raggio): va benissimo, usa i font solo come riferimento di proporzioni.
- Render PNG: ~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=W,H --screenshot=OUT.png file://IN.html
- Puoi guardare i PNG con il tool Read (immagini).

COMPITO
1. Produci in /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/02-direzioni/D4-modulo/ almeno **7 schizzi** numerati, ciascuno SVG con viewBox, nessun width/height fissi, fill="currentColor", SOLO NERO, forme piene (se usi stroke per costruire, converti in forme o documenta). Ogni schizzo = **wordmark + monogramma** dello stesso concetto (d4-NN-wordmark.svg e d4-NN-mark.svg, monogramma in viewBox quadrato), 7 concetti = 14 file. Dichiara per ogni concetto il modulo (spessore, raggio, unità di griglia) nel note.md. Tieni il tratto PESANTE (solido), non monoline sottile. L'accento è UN solo angolo/raggio diverso. Varia: spessori, rapporti, grafie, posizione dell'accento.
2. Crea sheet.html che mostra ogni concetto: wordmark a 120 px e 24 px di altezza, monogramma a 240, 48, 32 e 16 px, su fondo bianco e su fondo nero (color: white). Renderizzalo in sheet.png e GUARDALO. Fai almeno un giro di correzione e ri-renderizza.
3. Scrivi note.md: per ogni concetto una riga (cosa è, modulo, perché risponde al brief, rischi: cliché vicini, letture errate, tenuta a 16 px). Poi «Scarti» con motivazione come bisogno. Chiudi con «I 2 concetti più forti della direzione» e perché, onestamente.
4. Salva in prompt.md il testo integrale di questo incarico (tracciabilità del contributo IA, brief §E).

VINCOLI: scrivi SOLO dentro la tua cartella D4-modulo/. Non toccare altri file, niente git. Nessun colore. Esplorazione, non master. Messaggio finale: path, numero concetti, i 2 più forti in una riga ciascuno, eventuali problemi.
```

## Output prodotti

- `_gen.py` — generatore (rigenera SVG e `sheet.html`): `venv/bin/python -I _gen.py`
- `d4-01..07-wordmark.svg`, `d4-01..07-mark.svg`, `sheet.html`, `sheet.png`, `note.md`
