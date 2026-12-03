# Prompt dell'incarico (D3 — Crasi S·oli)

Testo integrale dell'incarico dato all'agente IA (tracciabilità del contributo IA, brief §E). Data: 2026-12-03.

---

Sei un designer di marchi che lavora in SVG. Fase F2 (esplorazione) del marchio personale «soli» (crasi di Simone + Olivieri: S + oli). Tu sviluppi SOLO la direzione **D3 — Crasi S·oli**.

LEGGI PRIMA (obbligatorio): 
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/brief.md (contratto: tre forme un segno — wordmark, lockup, monogramma che è anche il simbolo del lockup; stabile con UN accento; primari solido e preciso, accento personale/curioso; non descrittivo)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/direzioni.md (mappa delle parole, la tua direzione e le regole per gli schizzi)
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/research/cliche.md (C1-C15 da evitare, attenzione speciale a C7 lettera nel cerchio, C10 accento sulla o, C12 S a gradoni) e research/misreading.md (letture errate da prevenire)
- guarda /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/01-campionario/campionario.png

STRUMENTI
- Python con fonttools e uharfbuzz: /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/venv/bin/python (usa sempre il flag -I)
- Font OFL (variabili, asse wght): /private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/{Inter,DMSans,IBMPlexSans,Archivo,Manrope,SpaceGrotesk}.ttf
- /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/_tools/word2svg.py: `word_path(font, text, {"wght":700}, tracking)` restituisce il path SVG della parola con kerning (vedi docstring). Puoi importarlo (sys.path) o usarlo da CLI con --path-only. Per modificare singole lettere puoi anche generare lettera per lettera e comporre, o disegnare a mano path tuoi.
- Render PNG: ~/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=W,H --screenshot=OUT.png file://IN.html
- Puoi guardare i PNG con il tool Read (immagini).

COMPITO
1. Produci in /Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/exploration/02-direzioni/D3-crasi/ almeno **7 schizzi** numerati, ciascuno un file SVG con viewBox, nessun width/height fissi, fill="currentColor", SOLO NERO, niente stroke residui se possibile (preferisci forme piene). Ogni schizzo = **wordmark + monogramma** dello stesso concetto (due file d3-NN-wordmark.svg e d3-NN-mark.svg, monogramma in viewBox quadrato), così i 7 concetti valgono 14 file. Esplora come la giunzione S + oli si vede (differenza di peso/taglio, continuità fra S e o, S che genera la O nel monogramma S·O) SENZA spezzare la lettura di «soli». Varia in modo significativo: almeno 2 caratteri di partenza diversi, grafie diverse. Le modifiche alle lettere devono avere una ragione concettuale.
2. Crea sheet.html che mostra ogni concetto: wordmark a 120 px e 24 px di altezza, monogramma a 240, 48, 32 e 16 px, su fondo bianco e su fondo nero (con color: white). Renderizzalo in sheet.png e GUARDALO. Fai almeno un giro di correzione sugli schizzi deboli e ri-renderizza.
3. Scrivi note.md: per ogni concetto una riga (cosa è, perché risponde al brief, rischi: cliché vicini, letture errate possibili, tenuta a 16 px). Poi «Scarti»: ogni idea scartata durante il lavoro con una riga di motivazione formulata come bisogno («needs, not wants»). Chiudi con «I 2 concetti più forti della direzione» e perché, onestamente (non sei il revisore finale).
4. Salva in prompt.md il testo integrale di questo incarico (tracciabilità del contributo IA, brief §E).

VINCOLI: scrivi SOLO dentro la tua cartella D3-crasi/. Non toccare altri file, niente git. Nessun colore. Gli schizzi sono esplorazione, non master. Messaggio finale: path, numero concetti, i 2 più forti in una riga ciascuno, eventuali problemi.
