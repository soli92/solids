## [4.3.3](https://github.com/soli92/solids/compare/v4.3.2...v4.3.3) (2026-12-14)


### Bug Fixes

* **chat:** 48px jump-to-latest button in the default variant ([#8](https://github.com/soli92/solids/issues/8)) ([990c24c](https://github.com/soli92/solids/commit/990c24c9ce47547bc8a66d55586703f4fff1d824))

## [4.3.2](https://github.com/soli92/solids/compare/v4.3.1...v4.3.2) (2026-12-14)


### Bug Fixes

* **chat:** 48px send target and a 3px focus ring on the composer ([#7](https://github.com/soli92/solids/issues/7)) ([0ef6cfd](https://github.com/soli92/solids/commit/0ef6cfdc72968b1c0243b25cc4acddbc8483825f))

## [4.3.1](https://github.com/soli92/solids/compare/v4.3.0...v4.3.1) (2026-12-14)


### Bug Fixes

* **chat:** follow under scroll anchoring, focus of the jump button, text contrast, line separators, live setting ([#6](https://github.com/soli92/solids/issues/6)) ([00d5ba6](https://github.com/soli92/solids/commit/00d5ba676e07fbcd566bd90243886eb3747503d2))

# [4.3.0](https://github.com/soli92/solids/compare/v4.2.0...v4.3.0) (2026-12-11)


### Features

* **registry:** one shadcn registry item per component ([1c9af2a](https://github.com/soli92/solids/commit/1c9af2ac5eb91caf7392a7b21c9815c02fa8d68a))

# [4.2.0](https://github.com/soli92/solids/compare/v4.1.0...v4.2.0) (2026-12-11)


### Features

* **ui:** componente Chat per chat bot e console agentiche ([78b3df6](https://github.com/soli92/solids/commit/78b3df60d92c3eae0193af747d6002eb9d0f688d))

# [4.1.0](https://github.com/soli92/solids/compare/v4.0.0...v4.1.0) (2026-12-03)


### Bug Fixes

* **brand:** correzioni G6 su deprecati, LogoLoader e pagina linee guida ([76245ba](https://github.com/soli92/solids/commit/76245baea2da50183e04b73ddbcde98a47fe8c7c)), closes [#0B0F14](https://github.com/soli92/solids/issues/0B0F14) [#0B0F14](https://github.com/soli92/solids/issues/0B0F14)
* **brand:** minor G6 — small native, reduced motion, sfondi Fantasy, docs mobile ([fcaeeb6](https://github.com/soli92/solids/commit/fcaeeb6398d7df33fe7eb7dcfa0760511ab9853f)), closes [#F0E6D2](https://github.com/soli92/solids/issues/F0E6D2) [#E4D5BC](https://github.com/soli92/solids/issues/E4D5BC) [#FAF6EE](https://github.com/soli92/solids/issues/FAF6EE)


### Features

* **brand:** marchio Soli v1 — Logo, LogoMark, LogoWordmark e asset soli-logo ([a82ac96](https://github.com/soli92/solids/commit/a82ac968366d303c13f0512573467f6117c43a40))

# [4.0.0](https://github.com/soli92/solids/compare/v3.4.0...v4.0.0) (2026-12-02)


* feat(ui)!: Material 3 Expressive sul modello shadcn (EP-007) ([2dbf4b7](https://github.com/soli92/solids/commit/2dbf4b72d39e03957354214f6eff70e6cd342724))


### BREAKING CHANGES

* cambiano altezze e default dei componenti.
- Input, Textarea e SelectTrigger sono alti 56 di default (size="sm" = 40); la prop `size`
  ora e' la variante, non l'attributo HTML numerico.
- Button: xs/sm 32, default 40, lg 56 (prima 40), nuove xl 96 e 2xl 136, prop shape round|square.
- Header di Dialog e Sheet allineati a sinistra; AlertDialogCancel e' un text button.
- Sidebar compressa a icone: 5rem (prima 3rem).
- Spinner ridisegnato (arco M3); Drawer sposta il focus nel contenuto all'apertura.
- src/components/ui e' ora un fork di shadcn: `npx shadcn add` sovrascrive le modifiche.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

# [3.4.0](https://github.com/soli92/solids/compare/v3.3.0...v3.4.0) (2026-11-27)


### Features

* **tokens:** spessori di bordo e anello di focus M3 come token ([8ef7cfe](https://github.com/soli92/solids/commit/8ef7cfe131ba7789e5f042b91292aa163987a16f))

# [3.3.0](https://github.com/soli92/solids/compare/v3.2.0...v3.3.0) (2026-11-26)


### Bug Fixes

* **tokens:** LICENSE MIT e contrasto dei colori di stato e di border-strong ([083c9a0](https://github.com/soli92/solids/commit/083c9a08ff33c450bc7d966bf0850e1b5e6281b7))


### Features

* **scaffold:** interlinee M3 ufficiali per lingua e componenti React dello scaffold ([e2a9fa3](https://github.com/soli92/solids/commit/e2a9fa386a5e70db62ed3550c593c6d22b640546))

# [3.2.0](https://github.com/soli92/solids/compare/v3.1.0...v3.2.0) (2026-11-26)


### Features

* **scaffold:** language height, drag handle dei pannelli, levitate e reflow ([1bbdc50](https://github.com/soli92/solids/commit/1bbdc501a134d7a6acece02ebe48638729c1242c))

# [3.1.0](https://github.com/soli92/solids/compare/v3.0.0...v3.1.0) (2026-11-26)


### Features

* **tokens:** scala tipografica M3, scaffold di layout e overlay sulle molle ([c0a1ee2](https://github.com/soli92/solids/commit/c0a1ee2bf295e6d68ebbbbc4686e383fdafcc220))

# [3.0.0](https://github.com/soli92/solids/compare/v2.1.0...v3.0.0) (2026-11-26)


* feat(tokens)!: default allineati a Material 3 Expressive (raggi, touch target, transizioni) ([e119b5a](https://github.com/soli92/solids/commit/e119b5ad52a36aa6261fd89b489ed5e232ed77ad))


### BREAKING CHANGES

* --sd-radius-2xl e --sd-radius-3xl passano da 20/24px fissi ai
valori corner M3 del tema (28/32px su light e dark); --sd-layout-touch-target-min
passa da 44px a 48px; .sd-transition*, .sd-link usano le molle M3 al posto di
--sd-duration-*/--sd-easing-*. Migrazione e override per tornare ai valori 2.x
nel README, sezione «Migrazione 2.x -> 3.0».

Refs: EP-002 US-003 TSK-014..017

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

# [2.1.0](https://github.com/soli92/solids/compare/v2.0.0...v2.1.0) (2026-11-26)


### Features

* **tokens:** token Material 3 Expressive additivi (spaziatura, breakpoint, corner, motion a molle) ([7d8071c](https://github.com/soli92/solids/commit/7d8071c9e0181933cb42d0b07b77d2185784f0dd))

# [2.0.0](https://github.com/soli92/solids/compare/v1.15.1...v2.0.0) (2026-11-12)


* feat(registry)!: registry per Tailwind v4, fix di motion e caso peggiore, getInitials ([c10044d](https://github.com/soli92/solids/commit/c10044d7bbef3e6f7196066134c28e2fd81bfceb))


### Bug Fixes

* **code-search:** cross-link a code-search-protocol.md (skill inesistente) → wiki-search-protocol.md §5 ([18d5966](https://github.com/soli92/solids/commit/18d596646b59cd07cc562e610812ab432ba4545a))
* **item:** caso peggiore della lista membri (overflow, avatar, badge, iniziali, BiDi) ([3ac1473](https://github.com/soli92/solids/commit/3ac1473cdc63be8f7cac215e7472a86550aa88dd))
* **motion:** easing forte unico, reduced-motion gentile, focus statico ([eaedd5f](https://github.com/soli92/solids/commit/eaedd5f89dfe93c25e345a4945d17b9aa4df182d))
* **theme:** contrasto AA del tema scuro per primary e destructive ([9c63940](https://github.com/soli92/solids/commit/9c6394011276c53230e1236cd229bd15aa225675)), closes [#3B82F6](https://github.com/soli92/solids/issues/3B82F6) [#60A5FA](https://github.com/soli92/solids/issues/60A5FA) [#93C5FD](https://github.com/soli92/solids/issues/93C5FD) [#BFDBFE](https://github.com/soli92/solids/issues/BFDBFE) [#DC2626](https://github.com/soli92/solids/issues/DC2626) [#F87171](https://github.com/soli92/solids/issues/F87171) [#0C0E12](https://github.com/soli92/solids/issues/0C0E12)


### Features

* **tailwind:** migrazione a Tailwind CSS v4 (ingresso CSS-first, preset v3 legacy) ([2ddd9b7](https://github.com/soli92/solids/commit/2ddd9b76406fcbb5f469fc53da3547e079725f7f))


### BREAKING CHANGES

* i componenti del registry (solids-ui, solids-button,
solids-utils) usano la sintassi di Tailwind CSS v4 (outline-hidden,
w-(--var), in-data-*) e richiedono tailwind-merge@^3 e tw-animate-css.
I progetti su Tailwind v3 restano sul preset legacy
(@soli92/solids/tailwind-preset) e su una versione 1.x del registry.
Il pacchetto npm e' additivo: nuovo export ./css/tailwind.css,
preset e CSS esistenti invariati.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

## [1.15.1](https://github.com/soli92/solids/compare/v1.15.0...v1.15.1) (2026-07-17)


### Bug Fixes

* **ds)+chore(factory:** bonifica repo + scaffold .claude/ adapter v2.33 ([87818cc](https://github.com/soli92/solids/commit/87818ccd33b6c6e9ca42abfca0d03e6f440a3e45))

# [1.15.0](https://github.com/soli92/solids/compare/v1.14.1...v1.15.0) (2026-06-25)


### Features

* **ci:** add submodules: true to checkout steps for soli-projects submodule ([ee62772](https://github.com/soli92/solids/commit/ee62772669bc92bff12233091cbf594251caa97b))
* **infra:** add soli-projects submodule for wiki access ([6aa01ef](https://github.com/soli92/solids/commit/6aa01efdf8f05c0d904c6e8e94f3016736618339))

## [1.14.1](https://github.com/soli92/solids/compare/v1.14.0...v1.14.1) (2026-04-29)


### Bug Fixes

* **icons:** replace Soli logo assets with corrected source files ([ebeb19a](https://github.com/soli92/solids/commit/ebeb19aa7e03f5065efa1193884fae3dab8f42e8))

# [1.14.0](https://github.com/soli92/solids/compare/v1.13.1...v1.14.0) (2026-04-29)


### Features

* **icons:** add Soli category logo pack ([7249923](https://github.com/soli92/solids/commit/7249923657fd2a2d43ac9a8b6ff08fb1da0ffd39))
* **icons:** centralize workspace brand assets and typed exports ([be9f9a2](https://github.com/soli92/solids/commit/be9f9a2f619c7fef2f3f7e77cdc74c984fa4be75))
* **storybook:** add live controls for LogoLoader story ([64fd081](https://github.com/soli92/solids/commit/64fd08101ad436c4c3e90355c3848733d31b7549))
* **storybook:** apply Soli branding and interactive loader controls ([93f9bb3](https://github.com/soli92/solids/commit/93f9bb3f94c884a36692a2d1c36179b05c7affa6))
* **ui:** add customizable LogoLoader component ([076f9ce](https://github.com/soli92/solids/commit/076f9cee1b8a146515477c595b2c2f262ae86ac2))

## [1.13.1](https://github.com/soli92/solids/compare/v1.13.0...v1.13.1) (2026-04-29)


### Bug Fixes

* **icons:** ship themed glyph artifact and remove duplicate re-export ([f00e3a1](https://github.com/soli92/solids/commit/f00e3a12f3b24c5af14e9b287a18a193c8be402d))

# [1.13.0](https://github.com/soli92/solids/compare/v1.12.0...v1.13.0) (2026-04-29)


### Features

* **icons:** export solids icons subpath for consumers ([3d782dc](https://github.com/soli92/solids/commit/3d782dc1da878163e9db2450c53d6e3b277bb2aa))

# [1.12.0](https://github.com/soli92/solids/compare/v1.11.1...v1.12.0) (2026-04-29)


### Features

* **storybook:** add themed icons gallery with theme selector and variant controls ([1b5d7e8](https://github.com/soli92/solids/commit/1b5d7e83bc6a721535c6a99a9aa9c69cd15ef303))
* **storybook:** enhance themes stories with token detail, icon preview and theme selector ([878e588](https://github.com/soli92/solids/commit/878e588bc1809eab6195e4e1980d4fc2b4293ec6))

## [1.11.1](https://github.com/soli92/solids/compare/v1.11.0...v1.11.1) (2026-04-29)


### Bug Fixes

* **icons:** correct import path and type for glyphs-themed; use SolidsIconProps ([64d105b](https://github.com/soli92/solids/commit/64d105bfcd83682c36f337c9fc31f3c52c571afd))

# [1.11.0](https://github.com/soli92/solids/compare/v1.10.0...v1.11.0) (2026-04-29)


### Bug Fixes

* **tokens:** add color.icon.* and color.bg.overlay to light theme ([91cebe7](https://github.com/soli92/solids/commit/91cebe7a11461db3a275a93970bc9adc0ed5e235))


### Features

* **icons:** export themed icon sets from index ([01b89c9](https://github.com/soli92/solids/commit/01b89c9d4f25901dde5ee682969339a222fa451a))

# [1.10.0](https://github.com/soli92/solids/compare/v1.9.0...v1.10.0) (2026-04-29)


### Features

* **icons:** add 9 theme-specific icons — fantasy, cyberpunk, 90s-party sets ([6a36570](https://github.com/soli92/solids/commit/6a36570f11629178229c43f73e2bb713ff84d189))

# [1.9.0](https://github.com/soli92/solids/compare/v1.8.0...v1.9.0) (2026-04-29)


### Features

* **storybook:** add Foundations / Themes story with all-themes showcase and single theme preview ([275429e](https://github.com/soli92/solids/commit/275429e55a1bbaad0e8109de535863ec5a8c0077))
* **tokens:** add color.icon.* and color.bg.overlay to light theme ([ff389be](https://github.com/soli92/solids/commit/ff389be14ed0fd33036103743a5f4ea28a842a01))

# [1.8.0](https://github.com/soli92/solids/compare/v1.7.0...v1.8.0) (2026-04-29)


### Features

* **icons:** add 9 themed SVG icons — Fantasy, Cyberpunk, 90s-Party sets ([55dd459](https://github.com/soli92/solids/commit/55dd45987e9636660d062662d4226ec09a1c67b6))

# [1.7.0](https://github.com/soli92/solids/compare/v1.6.0...v1.7.0) (2026-04-24)


### Features

* a11y foundations, motion tokens, fonts and token sanity tests ([ba74e95](https://github.com/soli92/solids/commit/ba74e95334e26e67f029c435fbdefdb95f30822d))

# [1.6.0](https://github.com/soli92/solids/compare/v1.5.0...v1.6.0) (2026-04-24)


### Features

* **themes:** sei palette ispirate a Ichigo, Vegeta, Zoro, Captain America, Sasuke, Inuyasha ([b1d2bf2](https://github.com/soli92/solids/commit/b1d2bf2a3ccc1ab82071aeb3cd7d6a816bd3b9e1))

# [1.5.0](https://github.com/soli92/solids/compare/v1.4.0...v1.5.0) (2026-04-08)


### Features

* steampunk theme, MD3 tokens, Storybook refresh v1.4.0 ([6005609](https://github.com/soli92/solids/commit/60056096e294bf7a75c74429da3ba015eba12b80))

# [1.4.0](https://github.com/soli92/solids/compare/v1.3.3...v1.4.0) (2026-03-26)


### Features

* **themes:** add 90s-party palette, fonts, Storybook toolbar ([bc26648](https://github.com/soli92/solids/commit/bc266489adfee951fde1a01990359cf82bd7b5e7))

## [Unreleased]

### Bug Fixes

* **icons:** include `glyphs-themed.js` in npm build output so `@soli92/solids/icons` resolves correctly in Next.js consumers.

### Features

* **icons:** export `@soli92/solids/icons` from npm package and generate ESM icon artifacts in `dist/icons` during build.
* **icons/brand:** add `soli-icon-*` React exports (mono, gold, theme-aware) and Storybook matrix covering all SoliDS themes.
* **icons/brand-assets:** centralize workspace svg/png assets under `dist/brand-assets` (raw + normalized), add typed normalized index export, and publish Soli category set (`app-icon`, `apple-touch`, `favicon`, `logo`, `symbol`) with `index.json`.
* **ui:** add `LogoLoader` and `LogoLoaderOverlay` with default Soli 4:3 theme-aware logo, optional custom svg/png source, and configurable animation/size.
* **storybook:** apply Soli branding (favicon/title/manager brand image/manifest), expose `soli-category-icons` as static assets, and add persistent realtime controls for `LogoLoader` stories via `ui-story-data` preset.

* **themes:** sei nuovi temi nominati (`captain-america`, `ichigo`, `inuyasha`, `sasuke`, `vegeta`, `zoro`) ispirati alle palette di Captain America, Ichigo (Bleach), Vegeta (Dragon Ball), Zoro (One Piece), Sasuke (Naruto), Inuyasha — JSON in `src/tokens/themes/`, `color-scheme: dark`, preset Tailwind `dark:` come gli altri temi scuri, toolbar Storybook e Google Fonts (Oswald, Rajdhani, Merriweather, Crimson Text, Bebas Neue) in `preview-head.html`.
* **a11y / UX / font:** documento **Foundations / Accessibility and Motion** (fonti W3C WCAG 2.2, MD3 Motion/Typography, Apple HIG); token `--sd-layout-touch-target-min`, `--sd-duration-emphasized`; `base.css` (`scroll-padding`, `scroll-behavior` rispettando `prefers-reduced-motion`, `text-rendering`); utility `.sd-min-touch-target`, `.sd-link`, `.sd-leading-*` da token, `.sd-transition-emphasized`; font **Inter** / **DM Sans** / **JetBrains Mono** (light/dark), **Source Serif 4** (fantasy corpo), **Space Grotesk** (cyberpunk corpo); secondo link Google Fonts in Storybook `preview-head.html`.

### Documentation

* **docs/icons:** README e Storybook Foundations/Icons aggiornati con import consumer `@soli92/solids/icons`.
* **docs:** README, AGENTS e AI_LOG allineati a brand assets centralizzati, loader componenti e Storybook branding.
* **storybook:** ordinamento sidebar (home → guide → Foundations → UI), TOC nelle pagine docs, brand **SoliDS** nel manager.
* **docs:** allineamento a sei temi (steampunk), MD3/motion, spacing con anteprime 90s-party/steampunk, radius/typography/tokens/principles/roadmap/getting-started; **shadcn-integration**: tabella colori light/dark aggiornata ed esempio **next-themes** con `themes` estesi.
* **docs:** **Foundations / Accessibility and Motion** (WCAG 2.2, MD3, HIG); **Design Principles** con rimando; **README** (tabella doc, token layout/motion, struttura `scripts/`); **AGENTS** / **AI_LOG** / **roadmap** aggiornati; **`npm run test:tokens`** documentato.
* **docs:** README sezione **App consumer** — pin **`^1.7.0`** e font Google come in **`.storybook/preview-head.html`**.

## [1.4.0](https://github.com/soli92/solids/compare/v1.3.3...v1.4.0) (2026-04-08)

### Features

* **themes:** nuovo tema **`steampunk`** (`data-theme="steampunk"`) — palette ottone/rame/cuoio, accenti vapore/teal, font Cinzel / Libre Baskerville / Courier Prime (Storybook); preset Tailwind `dark:` e `color-scheme: dark` allineati a cyberpunk/90s-party.
* **tokens:** default light/dark più vicini a **Material Design 3** (superfici tonali, raggi 8/12/16/20px, ombre a doppio livello, curve di motion `standard` / `emphasized-*` in `base.json`, focus visibile con easing).
* **tailwind-preset:** `fontFamily.heading` / `serif` da `--sd-font-heading`; utility `sd-font-heading`.
* **themes:** tema **`90s-party`** (`data-theme="90s-party"`) — palette magenta/teal/lime su viola, font Russo One / Tahoma / VT323, ombre offset + glow; preset Tailwind `dark:` e Storybook toolbar + Google Fonts in preview.
* **storybook:** toolbar e **manager** allineati ai temi scuri (`90s-party`, `steampunk`); pagine **Colors** / **index** con steampunk; script **`npm test`** (build + `build-storybook`).

## [1.3.3](https://github.com/soli92/solids/compare/v1.3.2...v1.3.3) (2026-03-24)


### Bug Fixes

* **build:** sanitize CSS custom property segments for Turbopack ([f22c134](https://github.com/soli92/solids/commit/f22c134f85ba76fd19ca7ea83396252556f7365b))


### Reverts

* erroneous 1.1.0 release (wrong semver baseline) ([9842ef6](https://github.com/soli92/solids/commit/9842ef623b73feac9adb81d2e98afe60860ddab8))

## [1.3.2](https://github.com/soli92/solids/compare/v1.3.1...v1.3.2) (2026-03-24)


### Bug Fixes

* **ui:** align Resizable with react-resizable-panels v4 ([73f8bb5](https://github.com/soli92/solids/commit/73f8bb5e6210a14bcd4310042f7533907a45c848))

## [1.3.1](https://github.com/soli92/solids/compare/v1.3.0...v1.3.1) (2026-03-24)


### Bug Fixes

* **storybook:** dedupe React in Vite to avoid production error [#130](https://github.com/soli92/solids/issues/130) ([888a5b4](https://github.com/soli92/solids/commit/888a5b46b6df9ea4cdc8a8eb76daad1dc0d7048a))

# [1.3.0](https://github.com/soli92/solids/compare/v1.2.1...v1.3.0) (2026-03-24)


### Features

* fantasy/cyberpunk themes, icon set, Storybook Pages fixes ([3997055](https://github.com/soli92/solids/commit/3997055fc1f1ba0942857347c248fa61716ba665))

## [1.2.1](https://github.com/soli92/solids/compare/v1.2.0...v1.2.1) (2026-03-24)


### Bug Fixes

* **ci:** disable GitHub issue labels for semantic-release failures ([4f9f18d](https://github.com/soli92/solids/commit/4f9f18dd81793d80267a8ca7951397532850911e))

# [1.2.0](https://github.com/soli92/solids/compare/v1.1.1...v1.2.0) (2026-03-24)


### Features

* full shadcn/ui kit, Storybook UI stories, registry solids-ui block ([2d55ae5](https://github.com/soli92/solids/commit/2d55ae5310e1106570753a234096a63ee202ecd0))

## [1.1.1](https://github.com/soli92/solids/compare/v1.1.0...v1.1.1) (2026-03-24)


### Bug Fixes

* align GitHub URLs to soli92; deploy Storybook on GitHub Release ([0faeb60](https://github.com/soli92/solids/commit/0faeb60fcfdb0b3e050e3e6e1d4e239e2ec58f0d))

# [1.1.0](https://github.com/Soli92/solids/compare/v1.0.0...v1.1.0) (2026-03-24)


### Features

* tailwind preset, shadcn registry [@solids](https://github.com/solids), Storybook button showcase ([2df67ce](https://github.com/Soli92/solids/commit/2df67ce8e1b810348775a717a0a106eac614378f))

# 1.0.0 (2026-03-24)


### Bug Fixes

* **base:** add prefers-color-scheme dark support for color-scheme property ([f055741](https://github.com/soli92/solids/commit/f0557414b2fe1da5de8e46b7708676cc054f697f))
* **ci:** pass NODE_AUTH_TOKEN for npm auth via setup-node ([9de7228](https://github.com/soli92/solids/commit/9de72289c35ba69e37e5a7eecf2dd426af63d99f))
* **ci:** upgrade Node to 22 for semantic-release compatibility ([3b0f4c0](https://github.com/soli92/solids/commit/3b0f4c04e98dfb0ab4f6e3b97445d91c6a27f083))
* **docs:** fix npm package name casing (must be lowercase) + fix import paths ([e51bd71](https://github.com/soli92/solids/commit/e51bd713618c91e0893529d2570d89663c535ed2))
* **release:** add missing semantic-release core plugins to devDependencies ([8b57869](https://github.com/soli92/solids/commit/8b57869fdd2e85a3af79cb51c5bcb435b3ad313a))
* **release:** correct semantic-release plugin order (git must be last) ([94d674b](https://github.com/soli92/solids/commit/94d674b877120fd4c25bc5a42bf771912fe49341))
* **shadcn:** complete truncated dark theme block ([f7e36d9](https://github.com/soli92/solids/commit/f7e36d99cb19c9278240830f476f8652ebcfd850))
* **tokens:** add missing overlay color in dark theme ([ba011dd](https://github.com/soli92/solids/commit/ba011ddf5d43c5e77643906a79eda069683586e7))


### Features

* add real utility classes to utilities.css ([34112a4](https://github.com/soli92/solids/commit/34112a40516f9b1c964af45cbd93aca9e30634a9))
* add shadcn.css export and update package exports ([274256f](https://github.com/soli92/solids/commit/274256fe21fded1053201d2ad8a6cfe3a50eb47e))
* **css:** add shadcn/ui compatibility layer — maps shadcn vars to SoliDS tokens ([324131b](https://github.com/soli92/solids/commit/324131b18823edcc71900d840cc3a099159eb129))
* **tokens:** complete dark theme — all semantic overrides for dark mode ([8649ce5](https://github.com/soli92/solids/commit/8649ce542afa682926d73306d31d732c4985bdca))
* **tokens:** complete light theme — all semantic overrides ([6d5f857](https://github.com/soli92/solids/commit/6d5f857581a8642da6eab5dcd30c1eb1987d8c4d))
* **tokens:** complete semantic tokens — text, bg, border, intent, interactive ([668d4b0](https://github.com/soli92/solids/commit/668d4b0b21bf98b624aa33f4a7709937a537d5d6))
* **tokens:** expand base palette — full color scale, typography, shadow, spacing ([06f1499](https://github.com/soli92/solids/commit/06f1499ccfc003d39c082590048d1484ef24f6af))
* update build script to generate shadcn.css and full CSS variables ([a483dae](https://github.com/soli92/solids/commit/a483dae64fc1ca97013dfd16124a73ad8609a2cd))
