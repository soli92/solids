---
title: Linee guida del marchio «Soli» v1 e integrazione nel design system (F6)
source: docs/foundations/logo.mdx (pagina Storybook «Foundations / Linee guida logo»), commit a82ac96 sul branch feat/logo-soli-v1, verifiche G6 della sessione 2026-12-03
date: 2026-12-03
type: guideline
---

# Linee guida del marchio «Soli» v1 e integrazione nel design system

Fonte primaria delle regole: `docs/foundations/logo.mdx` (Storybook, «Foundations / Linee guida logo»). Decisione di
adozione: DA-009 (`raw/2026-12-03-logo-adozione-marchio-v1.md`). File sorgente del sistema: `design/logo/consegna/`.

## Versioni

| Forma | File | Componente | Uso |
|---|---|---|---|
| Lockup orizzontale (V1) | `logo.svg` | `<Logo />` | forma primaria: README, sito, testate |
| Lockup verticale (V2) | `logo-vertical.svg` | `<Logo variant="vertical" />` | slot quadrati, social, og:image |
| Wordmark (V3) | `logo-wordmark.svg` | `<LogoWordmark />` | dove il segno è già nella vista; il punto della «i» porta l'accento |
| Monogramma (V4) | `logo-mark.svg` | `<LogoMark />` (≥ 40 px) | avatar, badge, testate compatte |
| Monogramma small (V5) | `logo-mark-16/24/32.svg` | `<LogoMark />` sotto 40 px (automatico) | favicon, icone 16-39 px |
| Mono (V6) | `*-mono.svg` | `appearance="neutral"` | stampa a un colore, sfondi colorati misurati |
| Maskable (V7) | `logo-mark-maskable.svg` | — | manifest PWA, avatar circolari |
| Lockup di prodotto (V8) | `logo-product-ds.svg` | — | Storybook e pacchetto SoliDS («Soli» + «DS» in Inter) |

Gerarchia: il lockup orizzontale è la forma primaria finché il segno da solo è poco riconosciuto; il monogramma solo
sotto 81 px di larghezza o in slot quadrati.

## Costruzione

u = 1/24 della tela del monogramma (40 unità del viewBox). Altezza x 10,5 u; S maiuscola 14,5 u; ascendente della l
15,25 u; asta 2,75 u; punto della i e spina della S 3,4 u. Lockup orizzontale: segno a 2× + luce 5 u + wordmark.
Lockup verticale: segno a 1,6× sopra il wordmark, luce 4 u. Il viewBox è stretto sull'inchiostro: l'area di rispetto
non è nel file.

## Area di rispetto e dimensioni minime

- Area di rispetto (valori scelti, non misurati da test): lockup 10 u (≈ 0,26 H), wordmark 7 u (≈ 0,45 H),
  monogramma 4 u (≈ 0,21 H). Small, favicon e app icon: margine già nella tela.
- Altezze minime (px CSS, DPR 1; costante `LOGO_MIN_SIZE`): small 16, monogramma 40, wordmark 20, lockup orizzontale
  50, lockup verticale 65, lockup di prodotto 50. Sotto 40 px `LogoMark` passa da solo alle small.
- Stampa (non testata): lockup 13,2 mm, wordmark 5,3 mm, monogramma 10,6 mm.

## Colori e sfondi

- brand: corpo `#0B0F14`, punto Verderame `#0B8673` (token `--sd-color-logo-ink`, `--sd-color-logo-accent`).
- brand su tema scuro e inverse: corpo `#FFFFFF`, punto `#2E9A86`.
- mono (`neutral`): `currentColor`.
- Colori fissi in palette base: `--sd-color-soli-brand`, `--sd-color-soli-brand-on-dark`, `--sd-color-soli-ink`.
- Nel lockup il punto della «i» resta neutro; nel wordmark da solo porta il Verderame.
- Tema Zoro: mono bianco (il punto Verderame sul verde scende a 2,82:1).
- Regola interna ≥ 3:1 per ogni elemento del segno. brand sui chiari del DS ≥ 4,01:1; inverse sugli scuri ≥ 4,50:1.
- Vietati: brand sullo scuro, inverse sul chiaro, versioni a colori sul Verderame, sui colori semantici del DS e sui
  grigi medi; foto e sfondi non uniformi senza riquadro pieno.

## Usi scorretti

Non deformare, ruotare o inclinare; non ricolorare né aggiungere un secondo accento; niente ombre, contorni, gradienti;
non ricomporre il lockup a mano; non scendere sotto i minimi né invadere l'area di rispetto; non usare la vecchia icona
con ingranaggio.

## Accessibilità

Il componente è `role="img"` con `aria-label="Soli"` (senza la parola «logo»). Dentro un link o accanto al nome scritto
è `decorative` (`aria-hidden="true"`); `label=""` equivale a `decorative`.

## Integrazione nel pacchetto (F6, commit a82ac96)

- Componenti nuovi in `@soli92/solids/icons` e nel blocco registry `solids-icons`: `Logo`, `LogoMark`, `LogoWordmark`,
  `LOGO_MIN_SIZE`; tracciati generati da `scripts/generate-logo.mjs` in `src/icons/logo-paths.ts`.
- Asset canonici in `docs/brand-assets/soli-logo/` (25 SVG, PNG, favicon set con `icon.svg` chiaro/scuro), copiati in
  `dist/brand-assets/soli-logo/`.
- Consegna compatibile (release minor): i 12 `IconSoli*` e i file `soli-icon-*` restano con lo stesso nome e il disegno
  nuovo, marcati deprecati; `index.json` indica il sostituto per ogni voce. Rimozione in una futura major.
- `LogoLoader` usa `<LogoMark>`, con prop `appearance`.
- Storybook: favicon e manifest nuovi, `brandImage` del manager con il lockup di prodotto per tema (corretto anche un bug
  già presente: `brandImage` era fuori da `create()`), storie «Foundations / Logo» e pagina «Linee guida logo».
- `scripts/tokens-sanity.mjs` verifica colori fissi, contrasto ≥ 3:1 di ink e accent su canvas e surface in tutti i
  temi e la presenza degli asset in `dist`.
- Verifiche: `build`, `test:tokens`, `test:scaffold`, `registry:build`, `build-storybook` passano; `tsc` ha 17 errori
  già presenti prima del lavoro.

## Marchio e licenza (proposta, da confermare)

Il marchio «Soli» (nome, segno, wordmark, lockup) non ricade nella licenza MIT del codice: marchio riservato
dell'autore, uso consentito senza modifiche per riferirsi ai progetti Soli. «DS» è in Inter (SIL OFL 1.1). Anteriorità
non verificata (GAP-018). Resta aperta la scelta del modello di licenza (GAP-026).

## Verifiche G6 (2026-12-03)

- **Accessibilità** (axe-core 4.10.2, WCAG 2.2 AA + best practice, chiaro e scuro; scan diretto perché la capability
  `a11y` è spenta in `factory.config.yaml`): 0 violazioni sulle 8 storie del marchio. La pagina «Linee guida logo» ha
  violazioni di contrasto che vengono tutte dal tema docs di Storybook (link `#029cfd`, colori Prism dei blocchi di
  codice) e riguardano tutte le pagine MDX del DS. Pre-esistente: LogoLoader non ferma `animate-spin/pulse` con
  `prefers-reduced-motion: reduce`. Report: `code_quality/reports/_adhoc/a11y-2026-12-03-logo-soli.md`.
- **Visual oracle** (80 screenshot a 375/768/1280, chiaro e scuro, 12 temi): verdetto conditional alla prima
  iterazione. Regola del colore rispettata in tutti i temi; manager coerente. Due major corretti nello stesso branch:
  i deprecati `IconSoli*Gold` seguono ora il tema (`appearance="brand"`), perché con il corpo fisso `#0B0F14` sparivano
  sugli sfondi scuri (il vecchio simbolo oro restava visibile); la storia del LogoLoader offre i file `-inverse` per i
  temi scuri e la prop `src` documenta che un'immagine non segue il tema. Corretti anche didascalie della pagina docs
  in tema scuro, indice della pagina (h2 e h3) e spazio nei riquadri dei deprecati. Aperti (minor): `LogoMark` a 20 px
  e tra 33 e 39 px scala le small a fattori non interi (resa sfocata); tabelle della pagina docs strette a 375 px;
  lo sfondo di Fantasy `#F0E6D2` (punto 3,63:1) va aggiunto alla tabella degli sfondi ammessi. Report:
  `code_quality/reports/logo-g6-visual-iter-1.md`.
- **Da fare a mano dall'autore:** favicon in un browser reale (tab chiara e scura, 1× e 2×, Safari e Firefox), README
  su GitHub e npm dopo il merge, avatar GitHub e npm, conferma della nota di licenza del marchio.
- **GAP-019** (rifacimento degli asset del logo) si chiude: gli asset sono sostituiti nel pacchetto, in Storybook e nei
  componenti, con verifiche automatiche passate; restano come controlli manuali i punti sopra.

## Aggiornamenti (v2026-12-03, minor G6 risolti)

I quattro minor rimasti aperti dopo il visual oracle sono corretti sul branch `feat/logo-soli-v1` e verificati
(build, test, `build-storybook`, render headless, axe invariato):

- `LogoMark` sotto 40 px disegna la small alla sua taglia nativa, centrata su pixel interi (a 20 px: small 16 con
  2 px di margine); le small non vengono mai scalate di un fattore non intero.
- `LogoLoader` usa `motion-safe:animate-*`: con `prefers-reduced-motion: reduce` il monogramma resta fermo.
- Gli sfondi del tema Fantasy sono ammessi per brand e mono positivo: `#F0E6D2` 3,63:1, `#E4D5BC` 3,11:1 (poco
  margine), `#FAF6EE` 4,17:1 (punto Verderame); `design/logo/consegna/contrasti.md` rigenerato.
- La pagina «Linee guida logo» a 375 px non scorre più in orizzontale: le tabelle scorrono da sole, il codice in linea
  va a capo.

Restano solo i controlli manuali dell'autore (favicon nel browser reale, README e avatar dopo il merge, licenza).
