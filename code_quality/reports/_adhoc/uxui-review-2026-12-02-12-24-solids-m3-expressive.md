# UX/UI Review: SoliDS `src/` vs Material Design 3 / M3 Expressive

- Data: 2026-12-02 12:24 | Target: `src/` (statica, mode no-visual) | Rubrica: strict
- **Verdict: CONDITIONAL**
- Finding: major 7, minor 6, info 2 (totale 15)

Sintesi: il livello token (type scale, shape, motion springs, border-width, focus-indicator, breakpoint) e' allineato a M3. Il divario sta nei componenti `src/components/ui/*.tsx`, che restano shadcn stock e non consumano quei token, e nei ruoli colore.

## Finding

| ID | Sev | Titolo | rubric_ref |
|---|---|---|---|
| F-01 | major | Componenti bypassano l'anello di focus M3 a 3px (outline-hidden + ring-1/ring-2) | nielsen-1-visibility-of-system-status + ui-visual-focus-state + wcag-2.4.7/2.4.13 |
| F-02 | major | Target interattivi sotto 48dp nei componenti di default | ui-touch-target + nielsen-7-flexibility-efficiency + wcag-2.5.8 |
| F-03 | major | Ruoli colore M3 assenti: nessun surface-container-*, on-*, outline/outline-variant, tertiary, *-container | ui-color-system + nielsen-4-consistency-standards |
| F-04 | major | Nessun sistema di state layer (8/10/10/16%); hover via opacita' dello sfondo | ui-interaction-states + nielsen-1-visibility-of-system-status |
| F-05 | major | Bordo dei controlli form a 1.22:1 (light) / 1.57:1 (dark), sotto 3:1 non-text | wcag-1.4.11-non-text-contrast + ui-affordance + nielsen-6-recognition |
| F-06 | major | Contrasto insufficiente di muted-foreground / text-tertiary su superfici muted (4.02:1 e 4.31:1) | wcag-1.4.3-contrast-minimum + ui-typography-legibility |
| F-07 | major | Forma dei pulsanti e button group non conformi a M3 Expressive (shape scale/morphing, connected group) | ui-shape-and-form + nielsen-4-consistency-standards |
| F-08 | minor | Componenti M3 Expressive mancanti: FAB/extended FAB, split button, toolbar, loading indicator, navigation bar/rail, app bar | flow-coverage + nielsen-7-flexibility-efficiency |
| F-09 | minor | Le molle M3 non sono consumate dai componenti: durate/easing hardcoded | ui-motion-consistency + nielsen-4-consistency-standards |
| F-10 | minor | Scala tipografica M3 (30 stili) definita ma non usata dai componenti | ui-typography-hierarchy + nielsen-4-consistency-standards |
| F-11 | minor | Scrim, elevazione e tooltip non allineati ai ruoli M3 | ui-elevation-depth + ui-color-system |
| F-12 | minor | Tonal palettes e dynamic color assenti: palette Tailwind a 50-900, 12 temi scritti a mano | ui-color-system + flow-theming-scalability |
| F-13 | minor | Scale duplicate/ambigue di raggi e durate che convivono | nielsen-4-consistency-standards + ui-token-hygiene |
| F-14 | info | Disabled uniforme opacity-50 e mancanza di indicazione stato selezionato 'shape' su toggle/tabs | ui-interaction-states |
| F-15 | info | PUNTI DI FORZA verificati (nessuna azione): il livello token e' allineato a M3 | ui-token-system |

### F-01 (major): Componenti bypassano l'anello di focus M3 a 3px (outline-hidden + ring-1/ring-2)

- **rubric_ref**: nielsen-1-visibility-of-system-status + ui-visual-focus-state + wcag-2.4.7/2.4.13
- **Evidenza**: src/components/ui/button.tsx:8; input.tsx:11; checkbox.tsx:14; slider.tsx:21; radio-group.tsx:29; textarea.tsx:12; toggle.tsx:10; resizable.tsx:25 (ring-1); switch.tsx:12; badge.tsx:7; tabs.tsx:30,45; dialog.tsx:47; sheet.tsx:67 (ring-2 + offset); vs src/css/base.css:62-66
- **Gap M3**: md.sys.state.focus-indicator thickness 3dp / outer-offset 2dp: il token (base.json focus-indicator, 3.4.0) e' applicato solo dal :focus-visible globale, ma i componenti lo disattivano con focus-visible:outline-hidden e disegnano un ring Tailwind da 1-2px, con ring-offset-2 solo su alcuni. Il fix EP-006 non raggiunge i componenti.
- **Nota**: Verificato in sorgente (statico), non in render.

### F-02 (major): Target interattivi sotto 48dp nei componenti di default

- **rubric_ref**: ui-touch-target + nielsen-7-flexibility-efficiency + wcag-2.5.8
- **Evidenza**: src/components/ui/button.tsx:24-27 (h-9/h-8/h-10/icon 36px); input.tsx:11 (h-9); checkbox.tsx:14 e radio-group.tsx:29 (h-4 w-4); switch.tsx:12 (h-5 w-9); slider.tsx:21 (thumb h-4 w-4); toggle.tsx:19-21 (h-8/9/10); sidebar.tsx:282,533-534,733 (h-7/h-8); tabs.tsx:15 (h-9)
- **Gap M3**: M3 target size 48dp (e componenti Expressive XS32/S40/M56/L96/XL136 con target esteso): il token --sd-layout-touch-target-min e la utility .sd-min-touch-target (utilities.css:212,335) esistono ma nessun componente li usa (grep touch-target su components/ = 0).
- **Nota**: Su desktop 36px e' accettabile (WCAG 2.5.8 AA = 24px); gap rispetto a M3, non violazione WCAG.

### F-03 (major): Ruoli colore M3 assenti: nessun surface-container-*, on-*, outline/outline-variant, tertiary, *-container

- **rubric_ref**: ui-color-system + nielsen-4-consistency-standards
- **Evidenza**: src/tokens/semantic.json:5-70 (color.text/bg/border/primary/secondary/muted/accent); src/tokens/themes/light.json:3-60; dark.json; grep surface-container|on-surface|outline-variant|primary-container su src/css e src/tokens = 0 risultati
- **Gap M3**: M3 color roles: manca surface-container-lowest..highest, on-surface/on-surface-variant, outline/outline-variant, tertiary(+container), primary/secondary-container, inverse-*, scrim, shadow. Modello shadcn (background/card/muted/accent) mappato su bg.canvas/surface/elevated. Differenza canvas/surface/elevated: 1.08:1 e 1.12:1 (gerarchia tonale quasi invisibile).
- **Nota**: Scelta dichiarata: 'brand primary blue per parita' shadcn' (semantic.json:2). Vedi OQ-1.

### F-04 (major): Nessun sistema di state layer (8/10/10/16%); hover via opacita' dello sfondo

- **rubric_ref**: ui-interaction-states + nielsen-1-visibility-of-system-status
- **Evidenza**: src/components/ui/button.tsx:13-20 (hover:bg-primary/90, /80, hover:bg-accent); badge.tsx:12-16 (/80); button.tsx:8 (disabled:opacity-50); grep 'state-layer' in src = 0; nessun active:/pressed in button.tsx/toggle.tsx
- **Gap M3**: M3 state layers: overlay on-colore con opacita' hover 8%, focus 10%, pressed 10%, dragged 16%; disabled = contenuto 38% / contenitore 12%. Qui: hover = primary/90 (10% di trasparenza, direzione opposta e tonalita' variabile), pressed e dragged assenti, disabled uniforme 50%.
- **Nota**: Token bg.hover/active (semantic.json:25-26) esistono ma non sono state layer e non sono usati dai componenti sampled.

### F-05 (major): Bordo dei controlli form a 1.22:1 (light) / 1.57:1 (dark), sotto 3:1 non-text

- **rubric_ref**: wcag-1.4.11-non-text-contrast + ui-affordance + nielsen-6-recognition
- **Evidenza**: src/css/shadcn.css:51,102,151 (--input = border-default); src/components/ui/input.tsx:11 (border-input); light.json:24 (border.default #E2E5EA su canvas #FAFBFC = 1.22:1); dark.json border.default #2E3545 su #0C0E12 = 1.57:1; border.strong #838993 = 3.4:1 non usato dai controlli
- **Gap M3**: M3 outline role (md.sys.color.outline, ~3:1+) per text field outlined/checkbox/switch track; outline-variant solo per divisori. Input, textarea, select, checkbox usano il ruolo 'variant' per il contorno del controllo.
- **Nota**: Contrasti calcolati da hex (richiamo a11y statico, vedi sezione a11y). GAP-014 ha corretto border-strong ma non ha rimappato --input.

### F-06 (major): Contrasto insufficiente di muted-foreground / text-tertiary su superfici muted (4.02:1 e 4.31:1)

- **rubric_ref**: wcag-1.4.3-contrast-minimum + ui-typography-legibility
- **Evidenza**: src/tokens/themes/light.json:7 (text.tertiary #6B7280 su bg.surface #F0F2F5 = 4.31:1); light.json muted.foreground #6B7280 su muted.default #E8EAEF = 4.02:1; semantic.json:8; usato come testo piccolo (placeholder/description) in input.tsx:11 (placeholder:text-muted-foreground), body-small 12px
- **Gap M3**: M3 on-surface-variant e' costruito per >= 4.5:1 (tono 30/60 con delta tonale >= 50) su ogni surface-container. #6B7280 e' tono ~50: ok solo su canvas (4.67:1).
- **Nota**: Oggettivo, calcolato WCAG. Dark ok (6.91:1).

### F-07 (major): Forma dei pulsanti e button group non conformi a M3 Expressive (shape scale/morphing, connected group)

- **rubric_ref**: ui-shape-and-form + nielsen-4-consistency-standards
- **Evidenza**: src/components/ui/button.tsx:8,25-26 (rounded-md fisso, 3 size: h-8/h-9/h-10); src/components/ui/button-group.tsx:13-14 (appiattisce i raggi interni e border-l-0); src/css/tailwind.css:97-99 (--radius-md = radius-2px); assenza di variante toggle/selected shape
- **Gap M3**: M3 Expressive buttons: 5 size (XS-XL), shape round (full) o square (corner per size), shape morphing su pressed/selected, toggle button; connected button group con raggi interni small/4dp e morph del selezionato; standard button group con overflow. Nessuno di questi presente.
- **Nota**: Valutazione statica; stories button/button-group non lette in dettaglio.

### F-08 (minor): Componenti M3 Expressive mancanti: FAB/extended FAB, split button, toolbar, loading indicator, navigation bar/rail, app bar

- **rubric_ref**: flow-coverage + nielsen-7-flexibility-efficiency
- **Evidenza**: src/components/ui/ (nessun file fab/split-button/toolbar/navigation-bar/rail/app-bar; sidebar.tsx e navigation-menu.tsx sono shadcn); spinner.tsx:10 (size-4 animate-spin); progress.tsx:15 (h-2 flat, bg-primary/20)
- **Gap M3**: M3 Expressive 2025: FAB menu/extended FAB, split button, floating toolbar, loading indicator (shape morphing), progress wavy; navigation bar/rail per compact/medium. Layout scaffold esiste (scaffold.tsx + utilities.css).
- **Nota**: Copertura, non difetto: il DS dichiara parita' shadcn; priorita' da decidere (OQ-2). Wiki: web risulta 'Unavailable' per molte varianti Expressive.

### F-09 (minor): Le molle M3 non sono consumate dai componenti: durate/easing hardcoded

- **rubric_ref**: ui-motion-consistency + nielsen-4-consistency-standards
- **Evidenza**: src/components/ui/dialog.tsx:41 (duration-200); sheet.tsx:34 (ease-[cubic-bezier(0.32,0.72,0,1)] + duration-200/300); sidebar.tsx:450,733 (duration-200 ease-[...]); button.tsx:8, tabs.tsx:30, switch.tsx:12 (transition-colors/transform con timing Tailwind di default); vs tailwind.css:116-132,198-224
- **Gap M3**: M3 motion: spatial spring per posizione/dimensione/forma, effects spring per colore/opacita', scelta fast/default/slow per dimensione dell'elemento. Gli overlay animate-in/out usano le molle (tailwind.css:198-224) ma le classi duration-*/ease-* dei componenti hanno priorita' per design e le annullano; i colori di button/tabs/switch non usano --ease-sd-effects-*.
- **Nota**: Piu' di cosmesi: dichiarazione 'GAP-006/011 chiusi' vera per le utility .sd-*, solo parziale per i componenti.

### F-10 (minor): Scala tipografica M3 (30 stili) definita ma non usata dai componenti

- **rubric_ref**: ui-typography-hierarchy + nielsen-4-consistency-standards
- **Evidenza**: src/tokens/base.json:typescale (15+15 stili); src/components/ui/*.tsx: grep 'sd-type|typescale' = 0; button.tsx:8 (text-sm font-medium); badge.tsx:7 (text-xs font-semibold); card.tsx:38 (font-semibold leading-none tracking-tight); tabs.tsx:30
- **Gap M3**: M3 type scale: label-large (14/20, w500, tracking .1sp) per button, label-medium per badge, title-large/medium per card title, headline per dialog title; emphasized per selected/active. Ora i componenti usano scale Tailwind (text-sm/xs, semibold 600 non presente in M3).

### F-11 (minor): Scrim, elevazione e tooltip non allineati ai ruoli M3

- **rubric_ref**: ui-elevation-depth + ui-color-system
- **Evidenza**: src/components/ui/dialog.tsx:24, sheet.tsx:24, alert-dialog.tsx:21, drawer.tsx:29 (bg-black/80, token bg.overlay 0.45 inutilizzato); card.tsx:12 (shadow + bg-card, nessun tint tonale); button.tsx:13 (shadow su filled); tooltip.tsx:21 (bg-primary)
- **Gap M3**: M3 scrim = on-surface/scrim 32%; elevazione tonale (surface-container level 0-5, ombra solo dove necessario; filled button senza ombra); plain tooltip = inverse-surface/inverse-on-surface, rich tooltip = surface-container.

### F-12 (minor): Tonal palettes e dynamic color assenti: palette Tailwind a 50-900, 12 temi scritti a mano

- **rubric_ref**: ui-color-system + flow-theming-scalability
- **Evidenza**: src/tokens/base.json:2-60 (gray/blue/green/amber/red/violet 50-900, nessuna scala tonale 0-100); src/tokens/themes/*.json (12 file, ~3KB ciascuno, valori hex fissi); scripts non generano da seed
- **Gap M3**: M3 tonal palettes (HCT, toni 0-100 per key colors primary/secondary/tertiary/neutral/neutral-variant/error), dynamic color da seed, contrast levels. La coerenza di contrasto per tema (F-06) e' a carico manuale.
- **Nota**: Vedi OQ-1.

### F-13 (minor): Scale duplicate/ambigue di raggi e durate che convivono

- **rubric_ref**: nielsen-4-consistency-standards + ui-token-hygiene
- **Evidenza**: src/tokens/base.json:98-107 (radius sm 4 / md 8) vs semantic.json:radius (sm 8 / md 12) vs tailwind.css:97-99 (radius-md = calc(--radius - 2px)); base.json duration (150/200/300/450/350) e easing legacy accanto a motion.* ; base.json language-height deprecato
- **Gap M3**: M3 shape scale unica (none/XS 4/S 8/M 12/L 16/L-inc 20/XL 28/XL-inc 32/XXL 48/full): --sd-corner-* (semantic.json:corner) e' quella corretta ma convive con radius-* a significato diverso per nome uguale (sm = 4 o 8 px).

### F-14 (info): Disabled uniforme opacity-50 e mancanza di indicazione stato selezionato 'shape' su toggle/tabs

- **rubric_ref**: ui-interaction-states
- **Evidenza**: src/components/ui/button.tsx:8; checkbox.tsx:14; input.tsx:11; tabs.tsx:30; toggle.tsx:10
- **Gap M3**: M3 disabled: contenuto on-surface 38%, contenitore on-surface 12% (due livelli distinti, non opacita' sull'intero componente); active indicator di tabs M3 con indicatore dedicato.
- **Nota**: Dettaglio da trattare insieme a F-04.

### F-15 (info): PUNTI DI FORZA verificati (nessuna azione): il livello token e' allineato a M3

- **rubric_ref**: ui-token-system
- **Evidenza**: src/tokens/base.json:typescale, motion.expressive/standard, border-width (1/2/3px), focus-indicator (3px/2px), layout.touch-target-min 48px, breakpoint 600/840/1200/1600, measurement space0-900; semantic.json:corner (10 gradi) e motion.spring; src/css/base.css:62-66 e 78-125 (focus globale + reduced motion senza overshoot)
- **Gap M3**: Conforme: type scale 15+15, shape scale, molle spatial/effects fast/default/slow, border-width EP-005/006, focus-indicator, breakpoint e measurement. Il divario e' tra token e componenti, non nei token.
- **Nota**: Stato reale EP-005/EP-006: i token spessore bordo e focus-indicator ESISTONO e sono usati da base.css:62 e utilities.css (.sd-border*); NON sono usati da src/components/ui/*.tsx (border/border-2 Tailwind, ring-1/2).

## Richiamo a11y (statico)

- Modalita': static a11y recall (run_a11y_scan non eseguito: richiede target servito/build; review statica del path src/).
- Contrasti calcolati da hex (WCAG relative luminance): focus light #2563EB su canvas 4.99:1 ok; focus dark #60A5FA su #0C0E12 7.6:1 ok; primary/white 5.17:1 ok; dark primary fg 7.6:1 ok; intent-text success 7.67:1 ok; text.tertiary su canvas 4.67:1 ok ma su surface 4.31:1 FAIL; muted-foreground su muted 4.02:1 FAIL (F-06); border.default su canvas 1.22:1 e dark 1.57:1 FAIL non-text 3:1 (F-05); border.strong 3.4:1 ok.
- Focus ring: token 3px/2px conforme a WCAG 2.4.13 se applicato, ma i componenti usano ring 1-2px (F-01).
- Target size: WCAG 2.5.8 (24px) rispettato; M3 48dp no (F-02). Reduced motion: gestito in base.css (positivo).

## Domande aperte

- OQ-1: il DS vuole davvero adottare i color roles M3 (surface-container, on-*, outline, tertiary, tonal palettes/dynamic color) o restare sul modello semantico shadcn dichiarato in semantic.json:2? Determina se F-03/F-12 sono difetti o scelta dichiarata.
- OQ-2: componenti Expressive mancanti (F-08): quali sono in scope per il web? La wiki indica molte varianti 'Unavailable' su Web; serve decisione del maintainer.
- OQ-3: i componenti in src/components/ui sono volutamente la copia fedele del registry shadcn (parita' di aggiornamento) o devono consumare i token --sd-*? Cambia la strategia di fix di F-01/F-02/F-04/F-09/F-10.
- OQ-4: target 48dp (F-02) anche su desktop/pointer fine? M3 ammette densita' (-1..-3) su desktop; serve policy di density.
- OQ-5: render non eseguito (no build/URL): richiesta verifica visiva in Storybook per F-01, F-05, F-07 prima della chiusura.

## Limiti

- Nessuno screenshot: nessuna evidenza visiva, tutti i finding derivano da sorgente (ADR-063 §C, mode no-visual dichiarata dal chiamante)
- src/stories/ non analizzato in profondita' (solo elenco); componenti campionati: button, button-group, card, input, tabs, switch, slider, checkbox, radio-group, dialog, sheet, sidebar, tooltip, progress, spinner, badge, toggle, alert-dialog, drawer (grep su tutti i ui/*.tsx)
