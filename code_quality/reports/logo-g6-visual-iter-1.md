# Visual oracle: marchio «Soli» v1 in SoliDS (G6), iterazione 1

- **Verdetto: conditional** (next_action: loop). 2 major, 5 minor, 3 trivial.
- **Target**: `storybook-static/` (build del 2026-12-03 18:30, nessun sorgente più recente). Branch `feat/logo-soli-v1`, HEAD `a82ac96`.
- **Spec**: `docs/foundations/logo.mdx`, `design/logo/consegna/{README,misure,contrasti}.md`.
- **Render**: chrome-headless-shell 1255. Playwright non è installato nel progetto, quindi ho usato il browser indicato dal chiamante. I runner sono in `.factory-runners/logo-g6-*.sh`, `crop.sh`, `zoom.sh` e `sample.*`.
- **Matrice**: 375 / 768 / 1280 × light / dark su 6 storie Logo, la pagina docs, il LogoLoader (default + 3 `src`) e 3 storie Icons Soli. Il manager è catturato a 375 / 768 / 1280, chrome chiaro e scuro. Più i 12 temi del DS (storie «tutti i temi» e matrice dei deprecati). 80 PNG in `code_quality/reports/logo-g6-visual-iter-1/`, ritagli e zoom in `crops/`.
- **Check strutturati (3-bis)**: tutti `skip`. Nessun TSK, quindi nessun `visual_status` scritto. Nessuna voce aggiunta a `wiki/log.md`, che appartiene a wiki-keeper.

## Esito sulle regole del marchio (colori misurati sui pixel)

| Regola | Esito |
|---|---|
| Solo il punto della Ṡ è Verderame: `#0B8673` sul chiaro, `#2E9A86` sullo scuro | OK in tutte le forme e i temi (pixel esatti) |
| Nel lockup il punto della «i» resta neutro | OK (`#0B0F14` chiaro, `#FFFFFF` scuro) |
| Nel wordmark da solo il punto della «i» è Verderame | OK (`#0B8673` / `#2E9A86`) |
| Il corpo non è mai invisibile sui temi scuri (componenti `Logo*`) | OK: corpo 15-20:1, punto 5,07-5,84:1 su tutti i temi scuri. Zoro usa il mono bianco. **KO** per LogoLoader con `src` e per i deprecati Gold/Mono (vedi sotto) |
| Small 16/24/32 sotto 40 px | OK a 16 / 24 / 32 (nitide sulla griglia). md 20 è scalata 1,25× e risulta sfocata (minor) |
| Overflow a 375 px | Storie Logo: nessun troncamento. Docs: tabelle larghe tagliate (minor) |
| Manager chiaro / scuro (brandImage V8) | OK: chiaro corpo `#000` + punto `#0B8673`, scuro inverse `#FFF` + `#2E9A86`, punto della «i» neutro |
| Don'ts | Ogni esempio mostra davvero l'errore che descrive (brand su scuro, inverse su chiaro, Verderame, sotto il minimo, area di rispetto, ricomposizione) |

## Difetti

| # | Sev | Storia | Viewport | Tema | Difetto | Fix |
|---|---|---|---|---|---|---|
| 1 | major | `solids-ui-logo-loader--playground` con `src` = logo-mark-svg / logo-svg / logo-mark-png | tutte | dark | Corpo `#000`/`#0B0F14` su `#0C0E12` (~1,0:1): resta solo il punto, ed è `#0B8673` invece di `#2E9A86`. Il control propone un uso vietato | Mappare `src` per tema sui file `-inverse` o aggiungere le opzioni inverse. Nel JSDoc di `src`: l'immagine non segue il tema |
| 2 | major | `foundations-icons--soli-brand-set` (deprecati Gold/Mono) | tutte | dark | Corpo fisso `#0B0F14` su riquadro scuro: lockup e wordmark invisibili, si vede solo il punto. Rischio di regressione per chi usava `IconSoli*Gold` su UI scure | Storia: deprecati a colori fissi su riquadro `data-theme="light"`. Componenti: valutare Gold → `appearance="brand"`, oppure segnalarlo nella guida di migrazione |
| 3 | minor | `foundations-linee-guida-logo--docs` con chrome scuro | 1280 (tutte) | dark | Le figcaption dei Tile restano col token chiaro (~`#4B5563`) sul fondo docs `#1B1C1D`, circa 2,2:1 | figcaption `color: inherit` (+ opacity) o contenitore con `data-theme` coerente |
| 4 | minor | `foundations-logo--taglie` (LogoMark `md`) | tutte | light+dark | La small 16 è resa a 20 px (1,25×), sfocata. Idem 33-39 px con la small 32 | Small alla taglia nativa centrata nel box, o sconsigliare `md` per LogoMark |
| 5 | minor | docs | 375 | light+dark | Tabelle §1, §5, §6, §9, Compatibilità e §10 tagliate a destra, righe molto alte | Meno colonne su mobile, oppure `overflow-x:auto` con un indizio visibile |
| 6 | minor | docs | 1280 | light+dark | Il TOC indicizza solo gli h3: mostra solo «Compatibilità: nomi deprecati» | `docs.toc.headingSelector: 'h2, h3'` in `.storybook/preview.tsx` |
| 7 | minor | `soli-brand-set`, `soli-brand-theme-matrix` | tutte | light+dark | Didascalia a ~2 px dal wordmark del lockup verticale; il punto quasi tocca il bordo o il titolo. Area di rispetto invasa | Gap e padding ≥ 0,26 H |
| 8 | trivial | `foundations-logo--tutti-i-temi` | tutte | fantasy | Lo sfondo `#F0E6D2` non è fra i chiari ammessi. Il punto misura 3,63:1, quindi passa | Aggiungerlo a `contrasti.md` / §6 |
| 9 | trivial | `foundations-logo--varianti-per-tema` | 1280 | light+dark | Doppio riquadro sui Panel del tema opposto | Togliere il bordo interno o il padding della figure |
| 10 | trivial | storie a matrice | tutte | 90s-party/steampunk | Didascalie piccole o a basso contrasto (token del tema, non del marchio) | Fuori dal perimetro del logo |

## Note

- Gli zoom in `crops/` (`taglie-small-*.png`, `wm20-light.png`, `matrix-*.png`) documentano i difetti 4 e 7. I fondi dei temi e i colori misurati sono nel JSON (`color_rule_measured`).
- Il manager legge il tema da localStorage solo al caricamento. Ho catturato il chrome scuro con un profilo in cui il tema dark era già salvato.
- Nessun file modificato in `src/`, `registry/`, `docs/` o `.storybook/`. I server sulle porte 6109 e 6110 sono stati fermati.
