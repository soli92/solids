---
id: logo-linee-guida-soli-v1
type: concept
title: "Linee guida logo — marchio «Soli» v1 e integrazione nel design system"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-linee-guida-e-integrazione.md"
---

# Linee guida logo — marchio «Soli» v1

Regole d'uso del marchio «Soli» v1.0.0 e sua integrazione in SoliDS (fase F6). La fonte primaria delle regole e' la pagina Storybook «Foundations / Linee guida logo» (`docs/foundations/logo.mdx`); questa pagina ne e' la sintesi in wiki. Decisione di adozione: [[da-009-adozione-marchio-soli-v1]], che sviluppa [[da-008-marchio-personale-soli-tre-forme]]. Contesto: [[brand-assets]], [[logo-indice]], [[sources/logo-linee-guida-integrazione]].[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Linee guida del marchio «Soli» v1 e integrazione nel design system]

## Versioni

| Forma | File | Componente | Uso |
|---|---|---|---|
| Lockup orizzontale (V1) | `logo.svg` | `<Logo />` | forma primaria: README, sito, testate |
| Lockup verticale (V2) | `logo-vertical.svg` | `<Logo variant="vertical" />` | slot quadrati, social, og:image |
| Wordmark (V3) | `logo-wordmark.svg` | `<LogoWordmark />` | dove il segno e' gia' nella vista; il punto della «i» porta l'accento |
| Monogramma (V4) | `logo-mark.svg` | `<LogoMark />` (≥ 40 px) | avatar, badge, testate compatte |
| Monogramma small (V5) | `logo-mark-16/24/32.svg` | `<LogoMark />` sotto 40 px (automatico) | favicon, icone 16-39 px |
| Mono (V6) | `*-mono.svg` | `appearance="neutral"` | stampa a un colore, sfondi colorati misurati |
| Maskable (V7) | `logo-mark-maskable.svg` | — | manifest PWA, avatar circolari |
| Lockup di prodotto (V8) | `logo-product-ds.svg` | — | Storybook e pacchetto SoliDS («Soli» + «DS» in Inter) |

Gerarchia: il lockup orizzontale e' la forma primaria finche' il segno da solo e' poco riconosciuto; il monogramma solo sotto 81 px di larghezza o in slot quadrati.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Versioni]

## Costruzione

u = 1/24 della tela del monogramma (40 unita' del viewBox). Altezza x 10,5 u; S maiuscola 14,5 u; ascendente della l 15,25 u; asta 2,75 u; punto della i e spina della S 3,4 u. Lockup orizzontale: segno a 2× + luce 5 u + wordmark. Lockup verticale: segno a 1,6× sopra il wordmark, luce 4 u. Il viewBox e' stretto sull'inchiostro: l'area di rispetto non e' nel file.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Costruzione]

## Area di rispetto e dimensioni minime

- Area di rispetto (valori scelti, non misurati da test): lockup 10 u (≈ 0,26 H), wordmark 7 u (≈ 0,45 H), monogramma 4 u (≈ 0,21 H). Small, favicon e app icon: margine gia' nella tela.
- Altezze minime (px CSS, DPR 1; costante `LOGO_MIN_SIZE`): small 16, monogramma 40, wordmark 20, lockup orizzontale 50, lockup verticale 65, lockup di prodotto 50. Sotto 40 px `LogoMark` passa da solo alle small.
- Stampa (non testata): lockup 13,2 mm, wordmark 5,3 mm, monogramma 10,6 mm.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Area di rispetto e dimensioni minime]

## Colori e sfondi

- brand: corpo `#0B0F14`, punto Verderame `#0B8673` (token `--sd-color-logo-ink`, `--sd-color-logo-accent`).
- brand su tema scuro e inverse: corpo `#FFFFFF`, punto `#2E9A86`.
- mono (`neutral`): `currentColor`.
- Colori fissi in palette base: `--sd-color-soli-brand`, `--sd-color-soli-brand-on-dark`, `--sd-color-soli-ink`.
- Nel lockup il punto della «i» resta neutro; nel wordmark da solo porta il Verderame.
- Tema Zoro: mono bianco (il punto Verderame sul verde scende a 2,82:1).
- Regola interna ≥ 3:1 per ogni elemento del segno. brand sui chiari del DS ≥ 4,01:1; inverse sugli scuri ≥ 4,50:1.
- Vietati: brand sullo scuro, inverse sul chiaro, versioni a colori sul Verderame, sui colori semantici del DS e sui grigi medi; foto e sfondi non uniformi senza riquadro pieno.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Colori e sfondi]

Lacuna segnalata dalle verifiche G6: lo sfondo di Fantasy `#F0E6D2` (punto 3,63:1) va aggiunto alla tabella degli sfondi ammessi.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]

## Usi scorretti

Non deformare, ruotare o inclinare; non ricolorare ne' aggiungere un secondo accento; niente ombre, contorni, gradienti; non ricomporre il lockup a mano; non scendere sotto i minimi ne' invadere l'area di rispetto; non usare la vecchia icona con ingranaggio.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Usi scorretti]

## Accessibilita'

Il componente e' `role="img"` con `aria-label="Soli"` (senza la parola «logo»). Dentro un link o accanto al nome scritto e' `decorative` (`aria-hidden="true"`); `label=""` equivale a `decorative`.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Accessibilità]

Verifica G6 (axe-core 4.10.2, WCAG 2.2 AA, chiaro e scuro): 0 violazioni sulle 8 storie del marchio. Le violazioni di contrasto della pagina «Linee guida logo» vengono dal tema docs di Storybook e riguardano tutte le pagine MDX del DS. Pre-esistente: `LogoLoader` non ferma `animate-spin/pulse` con `prefers-reduced-motion: reduce`.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]

## Uso nel codice e compatibilita' con i deprecati

- Componenti nuovi in `@soli92/solids/icons` e nel blocco registry `solids-icons`: `Logo`, `LogoMark`, `LogoWordmark`, `LOGO_MIN_SIZE`; tracciati generati da `scripts/generate-logo.mjs` in `src/icons/logo-paths.ts`.
- Asset canonici in `docs/brand-assets/soli-logo/` (25 SVG, PNG, favicon set con `icon.svg` chiaro/scuro), copiati in `dist/brand-assets/soli-logo/`.
- Consegna compatibile (release minor): i 12 `IconSoli*` e i file `soli-icon-*` restano con lo stesso nome e il disegno nuovo, marcati deprecati; `index.json` indica il sostituto per ogni voce. Rimozione in una futura major.
- `LogoLoader` usa `<LogoMark>`, con prop `appearance`.
- Storybook: favicon e manifest nuovi, `brandImage` del manager con il lockup di prodotto per tema (corretto anche un bug preesistente: `brandImage` era fuori da `create()`), storie «Foundations / Logo» e pagina «Linee guida logo».
- `scripts/tokens-sanity.mjs` verifica colori fissi, contrasto ≥ 3:1 di ink e accent su canvas e surface in tutti i temi e la presenza degli asset in `dist`.
- Verifiche: `build`, `test:tokens`, `test:scaffold`, `registry:build`, `build-storybook` passano; `tsc` ha 17 errori preesistenti.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Integrazione nel pacchetto (F6, commit a82ac96)]

Esito del visual oracle G6 (80 screenshot, 12 temi): conditional alla prima iterazione; due major corretti nello stesso branch (i deprecati `IconSoli*Gold` seguono il tema con `appearance="brand"`; la storia di `LogoLoader` offre i file `-inverse` per i temi scuri e la prop `src` documenta che un'immagine non segue il tema). Aperti (minor): `LogoMark` a 20 px e tra 33 e 39 px scala le small a fattori non interi (resa sfocata); tabelle della pagina docs strette a 375 px.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]

## Marchio e licenza (proposta, da confermare)

Il marchio «Soli» (nome, segno, wordmark, lockup) non ricade nella licenza MIT del codice: marchio riservato dell'autore, uso consentito senza modifiche per riferirsi ai progetti Soli. «DS» e' in Inter (SIL OFL 1.1). Anteriorita' non verificata (GAP-018). La scelta del modello di licenza resta aperta (GAP-026). Non e' consulenza legale; vedi [[logo-tutela-marchio-licenze]].[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Marchio e licenza (proposta, da confermare)]

## Controlli manuali residui

Da fare a mano dall'autore: favicon in un browser reale (tab chiara e scura, 1× e 2×, Safari e Firefox), README su GitHub e npm dopo il merge, avatar GitHub e npm, conferma della nota di licenza del marchio.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Verifiche G6 (2026-12-03)]

## Aggiornamenti (v2026-12-03, minor G6)

Superato: i quattro minor indicati sopra come aperti (lacuna dello sfondo Fantasy, `LogoMark` sfocato a 20 px e 33-39 px, tabelle a 375 px, `LogoLoader` e `prefers-reduced-motion`) sono risolti sul branch `feat/logo-soli-v1` e verificati dalla fonte (build, test, `build-storybook`, render headless, axe invariato).[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]

- **Small alla taglia nativa**: sotto 40 px `LogoMark` disegna la small alla sua taglia nativa, centrata su pixel interi (a 20 px: small 16 con 2 px di margine). Le small non vengono mai scalate di un fattore non intero.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]
- **Sfondi ammessi del tema Fantasy** (brand e mono positivo): `#F0E6D2` 3,63:1, `#E4D5BC` 3,11:1 (poco margine), `#FAF6EE` 4,17:1 (punto Verderame). `design/logo/consegna/contrasti.md` e' rigenerato.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]
- **`LogoLoader`**: usa `motion-safe:animate-*`; con `prefers-reduced-motion: reduce` il monogramma resta fermo (superato il «pre-esistente» della sezione Accessibilita').[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]
- **Pagina «Linee guida logo» a 375 px**: non scorre piu' in orizzontale; le tabelle scorrono da sole e il codice in linea va a capo.[^src: raw/2026-12-03-logo-linee-guida-e-integrazione.md §Aggiornamenti (v2026-12-03, minor G6 risolti)]

Restano solo i controlli manuali dell'autore (favicon nel browser reale, README e avatar dopo il merge, licenza).

## Collegamenti

[[da-009-adozione-marchio-soli-v1]], [[da-008-marchio-personale-soli-tre-forme]], [[brand-assets]], [[logo-indice]], [[sources/logo-linee-guida-integrazione]], GAP-019 (chiuso), GAP-018 e GAP-026 in `wiki/gaps.md`.
