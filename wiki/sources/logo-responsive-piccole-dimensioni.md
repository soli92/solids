---
id: source-logo-responsive-piccole-dimensioni
type: source
title: "Sorgente — Logo responsive, scalabilità e piccole dimensioni (favicon e icone web)"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-responsive-piccole-dimensioni.md"
---

# Sorgente — Logo responsive, scalabilità e piccole dimensioni

Report di ricerca (2026-12-03) su Evil Martians («How to Favicon in 2026»), web.dev, MDN, W3C Web App Manifest (WD 2026-12-01, «not stable»), caniuse, Microsoft Learn, Cursa, Clay, Webdesignerdepot, Dribbble/Unfold, Smashing, Kottke, JustCreative, Meta. File raw: `raw/2026-12-03-logo-responsive-piccole-dimensioni.md`.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Fonti e metodo]

## Cosa dice, in breve

- Un logo responsive è un **sistema di varianti**, non un file ridimensionato.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §1. Il logo responsive come sistema di varianti]
- Fallimenti a piccola taglia: linee sottili, contropunzoni piccoli, testo, gradienti; 16 px non è 32 px ridotto (fonte a bassa autorevolezza).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §2. Semplificazione progressiva per taglie: cosa sparisce e come rimediare]
- Batteria di test (favicon 16/32, app icon 48/64/128, avatar 40/80/160, monocromo, squint, blur): unica fonte con parametri numerici è Cursa (autore e data ignoti).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §3. Test di leggibilità: 16/32/48 px, squint test, blur test]
- Dimensione minima e area di rispetto: valori esterni 24 px (Dribbble/Unfold), 16 px / 6 mm (Meta), area 2u/1u (Cursa), ¼ larghezza (Meta).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §4. Dimensione minima e area di rispetto]
- Set favicon minimo 2026 (Evil Martians): `favicon.ico` 32×32, `icon.svg` con dark mode, `apple-touch-icon.png` 180×180, `icon-192`, `icon-512`, `icon-mask` 512×512 (logo 409×409).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §6.1 Il set di Evil Martians (riferimento di settore)]
- Maskable: safe zone circolare raggio 40% (W3C normativo, WD); Chromium richiede 192 e 512; supporto SVG favicon 92,55% (caniuse 2026-12-03, Safari 26+).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Sintesi]
- Il report elenca varianti V1-V7, file tecnici, test T1-T11 e regole di definizione.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Indicazioni operative per un protocollo di creazione logo]

## Cosa è stato ingerito

Tutto in [[logo-responsive-varianti-favicon]]. I vincoli di piattaforma (Apple/Android/Play) sono in [[logo-vincoli-piattaforme]].

## Limiti dichiarati dalla sorgente

- **Apple HIG e Material product icons non letti** in questo report (pagine JavaScript); coperti dal report piattaforme ([[logo-linee-guida-piattaforme]]).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]
- Viget 429, dev.to 404, Creative Bloq troncata, PDF brand W3C oltre il limite, web.archive.org non accessibile. Sito originale responsivelogos.co.uk non letto (solo secondarie).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]
- Valori di brand guideline di W3C (60/45 px), Oxford (30%) e altri: **non verificati in pagina**, solo da riassunto di ricerca. Solo Meta verificata.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §4. Dimensione minima e area di rispetto]
- Contraddizioni tecniche: `any maskable` (web.dev add-manifest) vs sconsigliato (web.dev maskable); conteggio file Evil Martians incoerente (titolo «three», riepilogo «five», lista sei); ICO multi-taglia (MDN) vs solo 32 (Evil Martians) vs 16 disegnato a parte (GoWin); MDN non indica 192/512 (requisito Chromium, non W3C).[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]
- Nessuna fonte autorevole sull'hinting delle favicon; fonti commerciali (Clay, Dribbble, Webdesignerdepot, JustCreative): principi convergenti ma non standard.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]

## Pagine correlate

[[logo-indice]], [[logo-responsive-varianti-favicon]], [[logo-audit-logo-attuale]], `wiki/gaps.md` (GAP-021, GAP-022).
