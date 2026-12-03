---
title: Master B (D1-04) giro 2 — prompt e rigenerazione
fase: F3
created: 2026-12-03
---

# Prompt del secondo giro

Testo del compito, come è stato dato all'agente:

> Repo /Users/simone.olivieri/Documents/Personal/Repos/solids, in italiano. Logo del marchio personale «soli» (crasi Simone + Olivieri), protocollo `.claude/skills/logo-creation-protocol.md` §F3, brief `design/logo/brief.md` (personalità «stabile con un accento», Solido + Preciso, accento Personale/Curioso; da evitare corporate freddo e startup di moda; §E: produci basi di costruzione, non master; il master lo rifinisce a mano l'autore).
>
> Candidato B = D1-04 «SOLİ» / Ṡ: il punto è l'unico accento; il monogramma Ṡ è la S del wordmark con il punto della I. Base attuale in `design/logo/master/B-d1-04/` (leggi `costruzione.md`, `correzioni-ottiche.md`, `_build.py`, `sheet.png`). La pre-revisione G3 `design/logo/tests/g3-prerevisione.md` (leggi tutto, specie i finding su B e §7) dice:
> - la S non è abbastanza propria: quasi una grottesca con terminali verticali; a 16/32 px non si distingue da una S Helvetica con punto (C11 in `design/logo/research/cliche.md`). Condizione: la S deve guadagnare un tratto riconoscibile ed essere ritestata contro la S Helvetica con punto;
> - «SOLİ» maiuscolo pesante tende al corporate freddo (S1) e a 20 px si legge «SOLi»;
> - terminali a becco con punta a 22° in (686,383) e (274,751); small 16 con punto ottagonale e mezzo pixel fuori centro;
> - `costruzione.md` §6 dichiara y 248-818 per l'app icon, i file danno y 206-776.
>
> Compito: secondo giro in `design/logo/master/B-d1-04/giro2/` (non modificare i file del primo giro).
> 1. 2-3 varianti della S con un tratto proprio che abbia una ragione concettuale legata al brief (precisione, solidità, la crasi S+oli, il punto) e che regga a 16 px, mantenendo un solo accento (il punto) — il tratto della S non deve diventare un secondo accento in competizione. Esempi da valutare, non obbligatori: terminali con taglio in un angolo costante legato al punto; spina con spessore o asse costruiti sul diametro del punto; contropunzoni geometrici; terminale basso che si allinea al punto.
> 2. 2 prove del wordmark meno fredde: per esempio «SOLİ» con peso/larghezza/spaziatura riviste, e «Soli» (maiuscola + minuscole, i con punto uguale a quello del monogramma, mark Ṡ che resta derivato). Verifica «SOLi» e M1-M8 di `design/logo/research/misreading.md`.
> 3. Correggi i becchi a 22°, la small 16 (punto non ottagonale, centratura), e la discrepanza dell'app icon.
>
> Per la variante che proponi: wordmark, mark 24 u, small 16/24/32 a coordinate intere, appicon-1024, lockup. Per le altre basta wordmark + mark + small 16.
> Documenta in `giro2/costruzione.md` (misure in u, ragioni, differenze dal giro 1, rischi residui), `giro2/prompt.md` (questo prompt), `giro2/_build.py` riproducibile, `giro2/sheet.html` + `sheet.png` con confronto affiancato giro 1 vs varianti a 16/24/32/48/96 px, nero su bianco e bianco su nero, più una riga con «Helvetica/Arial S + punto» come distrattore. Guarda davvero il PNG e correggi.
>
> Strumenti: venv con fonttools, uharfbuzz, skia-pathops; Chromium headless per lo screenshot. Solo nero. Ogni SVG: un path `fill="currentColor"`, nessuno stroke/mask/clipPath, sovrapposizioni rimosse, nodi sugli estremi. Niente commit, niente modifiche fuori da `giro2/`. Risposta finale breve: varianti, quale proponi e perché, se il problema «S generica» è risolto, grafia proposta, cosa resta all'autore. Elenca anche i path esatti dei mark-small-16 e wordmark di ogni variante (servono per il kit di lettura).

## Rigenerazione

Dalla cartella `giro2/` (servono `skia-pathops` e `fontTools`; il primo giro deve esistere nella cartella superiore,
perché il foglio ne legge gli SVG per il confronto):

```sh
<venv>/bin/python -I _build.py      # SVG, lint.txt, sheet.html
chrome-headless-shell --headless --disable-gpu --hide-scrollbars --window-size=1600,2900 \
  --screenshot="$PWD/sheet.png" "file://$PWD/sheet.html"
```

`_build.py --no-sheet` scrive solo SVG e `lint.txt`. La variante proposta è la costante `PROPOSTA` in `_build.py`:
cambiandola, il foglio e i file completi (small 24/32, app icon, lockup, SOLİ) seguono quella variante, purché
esista la sua tabella `SMALL_*` per 24 e 32 px.

## Come si è arrivati alla base (giri interni)

1. Prima stesura: V1 «Asse» proposta. Il foglio mostrava V1 come la S più distinta dal distrattore, ma anche come la
   meno leggibile come S (si legge «ʂ», «¿» rovesciato) e con un gesto forte quanto il punto: due accenti. Proposta
   spostata su V3.
2. V3: spina misurata dallo script a 185 unità (troppo pesante, «pennellata»). Ricerca sui parametri `ksp`/`kspi`:
   147 unità, uguale al diametro disegnato del punto (146).
3. V1: larghezza 460 → 480 e maniglia della sommità 150 → 170, perché la pancia alta era troppo corta.
4. V2 small 16: l'arrotondamento dell'arco a 40° dava contorni rotti (40 coordinate non intere): riscritta a mano con
   taglio a 45° esatti.
5. V3 small 16: con `ksp = 5` la spina si autointersecava (coordinate non intere dopo l'unione): `ksp = 4`, spina 2.7 px.
6. V1 small 16: maniglia nulla (`kli = 0`) che faceva una punta nel contropunzone basso: `kli = 1`.
7. Foglio: icone piccole grigie (ereditavano il colore della didascalia), etichette del wordmark tagliate. Corretti.
