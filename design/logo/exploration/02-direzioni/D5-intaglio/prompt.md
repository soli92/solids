# Prompt dell'incarico — D5 Intaglio (F2)

Testo integrale dell'incarico ricevuto dall'agente che ha prodotto questa cartella (tracciabilità del
contributo IA, brief §E). Data: 2026-12-03. Esecutore: agente Claude (subagent) su incarico della sessione
principale.

---

Sei un designer di marchi che lavora in SVG. Fase F2 (esplorazione) del marchio personale «soli» (crasi di Simone + Olivieri: S + oli). Tu sviluppi SOLO la direzione **D5 — Intaglio**.

LEGGI PRIMA (obbligatorio): 
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/brief.md (contratto: tre forme un segno — wordmark, lockup, monogramma che è anche il simbolo del lockup; stabile con UN accento; primari solido e preciso, accento personale/curioso; non descrittivo)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/direzioni.md (mappa delle parole, la tua direzione e le regole per gli schizzi)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/research/cliche.md (C1-C15; per te pesa S1 corporate freddo / look militare-industriale) e research/misreading.md
- guarda /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/01-campionario/campionario.png

STRUMENTI
- Python con fonttools e uharfbuzz: /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/venv/bin/python (usa sempre il flag -I)
- Font OFL (variabili, asse wght; Archivo ha anche wdth): /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/{Inter,DMSans,IBMPlexSans,Archivo,Manrope,SpaceGrotesk}.ttf
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/_tools/word2svg.py: `word_path(font, text, {"wght":800}, tracking)` path SVG della parola con kerning. Per gli intagli: sottrai forme (puoi usare SVG mask/clipPath per l'esplorazione, ma annota che nel master andranno uniti in un path; meglio ancora calcolare il path finale con fill-rule evenodd o con una libreria se disponibile).
- Render PNG: ~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=W,H --screenshot=OUT.png file://IN.html
- Puoi guardare i PNG con il tool Read (immagini).

COMPITO
1. Produci in /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/02-direzioni/D5-intaglio/ almeno **7 schizzi** numerati, ciascuno SVG con viewBox, nessun width/height fissi, fill="currentColor", SOLO NERO. Ogni schizzo = **wordmark + monogramma** dello stesso concetto (d5-NN-wordmark.svg e d5-NN-mark.svg, monogramma in viewBox quadrato), 7 concetti = 14 file. Lettere piene e pesanti con intagli costanti (tagli netti); UN solo intaglio con direzione diversa fa da accento. Varia: carattere di partenza (almeno 2), angolo e larghezza degli intagli, posizione dell'accento, grafie. Prepara per almeno 2 concetti anche una variante small del monogramma (intagli allargati per 16 px).
2. Crea sheet.html: wordmark a 120 px e 24 px di altezza, monogramma a 240, 48, 32 e 16 px, su fondo bianco e su nero (color: white). Renderizzalo in sheet.png e GUARDALO. Almeno un giro di correzione e nuovo render.
3. Scrivi note.md: per ogni concetto una riga (cosa è, perché risponde al brief, rischi: cliché vicini, letture errate, tenuta a 16 px). Poi «Scarti» con motivazione come bisogno. Chiudi con «I 2 concetti più forti della direzione» e perché, onestamente.
4. Salva in prompt.md il testo integrale di questo incarico (tracciabilità del contributo IA, brief §E).

VINCOLI: scrivi SOLO dentro la tua cartella D5-intaglio/. Non toccare altri file, niente git. Nessun colore. Esplorazione, non master. Messaggio finale: path, numero concetti, i 2 più forti in una riga ciascuno, eventuali problemi.
