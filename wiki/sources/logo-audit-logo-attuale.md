---
id: source-logo-audit-logo-attuale
type: source
title: "Sorgente — Audit tecnico del logo attuale soli / SoliDS (03/12/2026)"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
---

# Sorgente — Audit tecnico del logo attuale soli / SoliDS

Report di ricerca (`type: research-report`, 2026-12-03) basato su ispezione diretta dei file in `docs/brand-assets/` e dei punti d'uso nel repo, con render di prova a 16 e 32 px. File raw: `raw/2026-12-03-logo-audit-logo-attuale.md`. È l'**unico** dei 12 report sul logo che riguarda lo stato del repo; gli altri 11 sono ricerca esterna.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §Fonti e metodo]

## Cosa dice, in breve

- Il logo attuale è il marchio personale dell'autore ("soli"), usato anche come logo di SoliDS.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §Sintesi]
- Tutti i 13 SVG (8 in `soli-icons/`, 5 in `soli-category-icons/`) sono ricalchi automatici da bitmap (firma tipo potrace), non vettoriali costruiti.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale]
- Nessun `viewBox` è quadrato (logo 229×240, favicon 220×210, symbol 219×211, app-icon 223×240, apple-touch 221×249); le varianti "4x3" non sono 4:3; `width`/`height` in `pt`; colore fisso (`#000000` o `#a77b00`); nessun `<title>` né `role="img"`.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale]
- Segno composto da 7 elementi visivi sovrapposti (quadrato, rombo, diagonali, ingranaggio, "S" in cerchio, tracce da circuito, scritta "Soli").[^src: raw/2026-12-03-logo-audit-logo-attuale.md §1. Composizione del segno]
- A 16 px il segno è una macchia grigia; a 32 px la "S" si intuisce appena; il favicon è lo stesso disegno completo ridotto.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §3. Leggibilità alle piccole dimensioni]
- Il web manifest di Storybook dichiara taglie errate (favicon 32x32 vs 220×210 reale; app-icon e apple-touch 120x120 vs 223×240 e 221×249), non ha icone 192/512 né `maskable`, ha `theme_color` `#2563EB` estraneo all'oro `#a77b00`.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §5. Incoerenze del web manifest]
- Nessuna variante del logo è theme-aware: `glyphs-themed.tsx` esporta icone dei temi (Fantasy, Cyberpunk, Party), non il logo. L'affermazione della pagina wiki `brand-assets` va corretta (fatto in [[brand-assets]], sezione Aggiornamenti).[^src: raw/2026-12-03-logo-audit-logo-attuale.md §5. Incoerenze del web manifest]
- Da salvare: nome "soli" e iniziale S (possibile monogramma), oro `#a77b00` (da verificare contro token e contrasto), struttura delle varianti da rifare con dimensioni corrette.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §7. Cosa salvare per il rifacimento]

## Punti d'uso nel repo (da audit)

`.storybook/manager.ts:35` (`brandImage`), `.storybook/manager-head.html`, `.storybook/preview-head.html`, `soli-storybook.webmanifest`, `src/stories/ui/logo-loader.stories.tsx:3-5`, `scripts/build.mjs:241-246` (copia in `dist/brand-assets/`).[^src: raw/2026-12-03-logo-audit-logo-attuale.md §4. Punti d'uso nel repo]

## Cosa è stato ingerito

Tutto, perché è un audit del repo. Distribuzione: stato e correzioni in [[brand-assets]]; sintesi in [[logo-indice]] (sezione «Stato attuale»); i criteri contro cui l'audit si misura sono nelle pagine tematiche [[logo-criteri-buon-logo]], [[logo-costruzione-geometrica-vettoriale]], [[logo-responsive-varianti-favicon]], [[logo-linee-guida-consegna-svg-react]].

## Limiti dichiarati dalla sorgente

- Il giudizio sulla distintività ("ingranaggio + circuito + lettera iniziale è iconografia comune nel settore tech") è **opinione dell'autore dell'audit, da verificare con ricerca di anteriorità**.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §6. Valutazione rispetto ai criteri professionali (anticipazione)]
- Le prove a 16/32 px sono ispezione visiva su un PNG ridotto con `sips`, non test strutturati.[^src: raw/2026-12-03-logo-audit-logo-attuale.md §Fonti e metodo]
- Le misure sono quelle del 03/12/2026: non rilette dal keeper contro i file (nessun accesso a `docs/brand-assets/` in questo ingest oltre al raw).

## Pagine correlate

[[brand-assets]], [[icon-system]], [[logo-indice]], `wiki/gaps.md` (GAP-018, GAP-019).
