# UX/UI Review iter 2: SoliDS M3 Expressive su Storybook (render reale)

- Data: 2026-12-02 14:32 | Target: http://localhost:6107 (build statica) | Modalita: visual, Chromium headless via CDP | Rubrica: strict
- Temi verificati: light, dark, cyberpunk, fantasy (tutte le 99 story m3+ui per contrasti/target; 12 temi per contrasto testo/anello)
- **Verdict: CONDITIONAL**
- Stato F-01..F-15: 10 risolti, 4 parziali, 0 aperti, 1 confermato (strength)
- Nuovi finding: major 1, minor 8, info 4

Sintesi: l implementazione EP-007 regge al render: anello 3px, state layer 8/10%, ruoli colore, forme morph, nuovi componenti e overlay funzionano nei temi controllati. Il difetto principale è nuovo: il testo primary non raggiunge AA in 4 temi nominati, e il controllo automatico dei temi (m3-roles --check) non lo vede.

## Stato dei finding iter 1

| ID | Sev iter1 | Stato | Evidenza |
|---|---|---|---|
| F-01 | major | **risolto** | Ring 3px solid, offset 2px (inset -3px su tabs) presente su 114/114 elementi focalizzabili campionati con Tab (8 story x 4 temi); nessun outline-hidden/ring-1/2 residuo su button/input/checkbox/switch/slider/radio/tabs/toggle (grep src/components/ui, restano solo popover/hover-card/command contenitori non focalizzabili e calendar.tsx:111 ring-1 decorativo oggi). Contrasto anello vs canvas >= 3.04:1 in 12 temi. (actions--buttons, form--controls, navigation-surfaces--tabbing (focus.mjs)) |
| F-02 | major | **parziale** | Area di tocco 48 via ::after (touch-target) su button/checkbox/radio/switch/slider: gli audit non segnalano piu target < 48 per questi. Restano sotto 48 senza estensione: tab segmented 28px, trigger menubar 40px, text field sm 40/38px, azione snackbar 24px (vedi N-06). WCAG 2.5.8 (24px) rispettato. (navigation-surfaces--tabbing, overlays--menubars, form--text-fields, form--composites) |
| F-03 | major | **risolto** | Ruoli M3 presenti e consumati: dialog = surface-container-high (229,232,238 light), sheet surface-container-low, menu surface-container, tooltip inverse (46,48,53), scrim, outline/outline-variant, tertiary/secondary-container (FAB colori), error-container (alert). Tutti renderizzati in light/dark/cyberpunk/fantasy. (overlays--dialogs, actions--fabs, navigation-surfaces--alerts) |
| F-04 | major | **risolto** | State layer misurato sul render: ::before opacity hover 0.08, pressed 0.10 (button default/secondary/elevated/outline/ghost); dropdown item evidenziato 0.08 + ring; disabled = contenuto 38% / contenitore 12% (nessun opacity-50 residuo: grep = 0). (actions--buttons (inter3.mjs), overlays--dropdown-menus) |
| F-05 | major | **risolto** | Bordo controlli = ruolo outline: 4.26:1 vs canvas light, 5.88 dark, 4.48 cyberpunk, 4.11 fantasy; campi outlined 5.4:1 sul pannello; minimo tra i 12 temi 4.11 vs background e 3.67 vs surface-container. Checkbox/radio/switch border-2 outline. (form--text-fields, form--controls (audit_fn.js non-text)) |
| F-06 | major | **risolto** | Audit contrasto testo calcolato dal render su 99 story x light/dark/cyberpunk: 0 fallimenti su testo non disabilitato (muted/on-surface-variant 8.03:1 su surface-container light, 9.61 dark). ATTENZIONE: la stessa classe di difetto persiste per il testo primary in 4 temi nominati (N-01). (tutte le story m3 + ui) |
| F-07 | major | **risolto** | 5+ taglie (xs 32, sm 32, default 40, lg 56, xl 96, 2xl 136), forma round/square per taglia, morph premuto (misurato: 9999px -> 8px) e selezionato (aria-pressed true = 12px), connected button group, toggle, split button, toggle group. Caveat: nel demo aria-pressed la variante pressed/non pressed differisce solo per raggio (N-11). (actions--buttons, actions--connected-button-group, actions--toggles, actions--split-buttons) |
| F-08 | minor | **risolto** | FAB (sm/default/lg, extended, 6 colori), split button, floating/docked toolbar, loading indicator (morph), navigation bar (stacked/horizontal) e rail (collapsed/expanded), progress wavy + circular wavy: tutti renderizzati e animati (wavy indeterminate: 4 animazioni attive, indicatore in movimento in 8 frame). App bar/FAB menu/carousel: fuori scope proposto (OQ-2 ancora da confermare). (actions--fabs, actions--toolbars, navigation-surfaces--nav-bar-and-rail, progress--*) |
| F-09 | minor | **risolto** | Componenti usano duration-(--sd-motion-spring-*) / ease-sd-spatial|effects (sidebar.tsx:235-450, toast.tsx:26) e utility motion-m3; nessun duration-200/300 hardcoded residuo in ui/*.tsx (solo input-otp caret blink). Loop di caricamento continuano sotto prefers-reduced-motion (N-10, info). (grep src/components/ui; progress--*) |
| F-10 | minor | **risolto** | sd-type-* applicato a tutti i componenti con testo (button label-large, dialog headline, tooltip body-small, ecc.); i file senza sd-type non hanno testo proprio (checkbox, switch, spinner...). (grep -c sd-type src/components/ui) |
| F-11 | minor | **parziale** | Scrim 32% misurato (oklab(0 0 0/.32)) su dialog/sheet/drawer; tooltip = inverse-surface; card elevated/filled tonale, filled button senza ombra. Snackbar: il componente DS sonner.tsx è inverse-surface ma Storybook rende il Sonner grezzo (nero/bianco, raggio 8): non verificabile visivamente (N-03). (overlays--dialogs, overlays--snackbars, overlays--tooltips) |
| F-12 | minor | **parziale** | Ruoli per 12 temi generati da scripts/m3-roles.mjs (light/dark da spec, temi nominati derivati e nudged AA). Resta: palette approssimate OKLCH, non HCT; nessun dynamic color da seed per l utente; e il check passa (--check OK) mentre 4 temi falliscono primary-come-testo (N-01: TEXT_PAIRS m3-roles.mjs:91-98 non include primary su surface-*). (scripts/m3-roles.mjs; themes (themes.mjs)) |
| F-13 | minor | **parziale** | Scala --sd-corner-* usata dai componenti, ma convive con --radius-lg/md/sm calc(var(--radius)-...) (tailwind.css:126-128) e i temi nominati sovrascrivono le forme (dialog cyberpunk 11px mentre la story dichiara "raggio 28", N-12). Nessun altro cambio verificato. (overlays--dialogs (cyberpunk), src/css/tailwind.css) |
| F-14 | info | **risolto** | Disabled a due livelli (content 38 / container 12) visibile su button, switch, checkbox, slider, split button; stato selezionato con morph di forma su toggle e indicatore su tabs. Eccezione: input-group disabled (N-04). (form--controls, actions--toggles, navigation-surfaces--tabbing) |
| F-15 | info | **confermato** | Livello token invariato e coerente (strength). (-) |

## Nuovi finding

| ID | Sev | Titolo | rubric_ref |
|---|---|---|---|
| N-01 | major | Testo primary sotto AA in 4 temi nominati (fantasy 4.11, captain-america 3.70, vegeta 3.42, inuyasha 3.04) | wcag-1.4.3-contrast-minimum + ui-color-system |
| N-02 | minor | Story solids-ui-toast--statico non renderizza: "Toast must be used within ToastProvider" | nielsen-9-error-recovery + flow-coverage |
| N-03 | minor | Storybook rende il Sonner grezzo, non il Toaster DS: snackbar bianco/nero, raggio 8, azione 24px, non tematizzato | ui-color-system + ui-token-hygiene + ui-touch-target |
| N-04 | minor | Input group disabled mantiene il bordo outline a piena intensita | ui-interaction-states |
| N-05 | minor | Il Drawer non sposta il focus nel contenuto all apertura (dialog e sheet si) | wcag-2.4.3-focus-order + nielsen-1-visibility-of-system-status |
| N-06 | minor | Target sotto 48dp senza estensione dell area di tocco su tab segmented, menubar, text field sm, azione snackbar | ui-touch-target + wcag-2.5.8 |
| N-07 | minor | Controlli senza nome accessibile: input del Command, thumb dello slider disabilitato | wcag-4.1.2-name-role-value |
| N-08 | minor | Radio in errore e selezionato torna blu invece del colore errore (checkbox error on resta rosso) | nielsen-4-consistency-standards + ui-interaction-states |
| N-09 | minor | Icone semanticamente errate nelle story degli alert (home per info, ingranaggio per errore) | nielsen-2-match-real-world + wcag-1.4.1-use-of-color |
| N-10 | info | Animazioni di caricamento continuano con prefers-reduced-motion: reduce | ui-motion-consistency + wcag-2.3.3 |
| N-11 | info | Demo aria-pressed: stato pressed/non pressed distinto solo dal raggio | ui-interaction-states + wcag-1.4.1 |
| N-12 | info | I temi nominati sovrascrivono la scala forme e a volte aggiungono artefatti: dialog cyberpunk 11px, split button ghost con alone | ui-token-hygiene + ui-shape-and-form |
| N-13 | info | Input file nativo non stilizzato ("Choose File No file chosen") nei text field | ui-visual-consistency + nielsen-4-consistency-standards |

### N-01 (major): Testo primary sotto AA in 4 temi nominati (fantasy 4.11, captain-america 3.70, vegeta 3.42, inuyasha 3.04)

- **rubric_ref**: wcag-1.4.3-contrast-minimum + ui-color-system
- **Evidenza**: Bottoni outline/ghost/link/elevated, label tab selezionata, trigger menubar e azioni card usano text-primary 14px: fantasy outline 4.11:1 (#8B6914 su 240,230,210), elevated 3.88, menubar 3.67, card filled 3.24; captain-america 3.70 (elevated 3.44); vegeta 3.42 (3.19); inuyasha 3.04 (elevated 2.82). 33-37 occorrenze per tema su 5 story. light/dark/cyberpunk/90s/steampunk/ichigo/sasuke/zoro: 0. Causa: scripts/m3-roles.mjs:91-98 TEXT_PAIRS non contiene [primary, surface-*] e --check riporta OK.
- **Screenshot/fonte**: m3-actions--buttons__fantasy.png; navigation-surfaces--cards__fantasy.png; themes.mjs; audit_fantasy.json (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Aggiungere le coppie primary-su-surface-* a TEXT_PAIRS (nudge o ruolo "primary-text") e rigenerare i temi.

### N-02 (minor): Story solids-ui-toast--statico non renderizza: "Toast must be used within ToastProvider"

- **rubric_ref**: nielsen-9-error-recovery + flow-coverage
- **Evidenza**: Pagina di errore Storybook in light/dark/fantasy; l esempio documentato del componente Toast è inutilizzabile. src/stories/ui/toast.stories.tsx:3.
- **Screenshot/fonte**: ui_toast__light.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Avvolgere la story in ToastProvider (e ToastViewport) nel decorator.

### N-03 (minor): Storybook rende il Sonner grezzo, non il Toaster DS: snackbar bianco/nero, raggio 8, azione 24px, non tematizzato

- **rubric_ref**: ui-color-system + ui-token-hygiene + ui-touch-target
- **Evidenza**: .storybook/preview.tsx:7,139 monta Toaster da "sonner" (theme solo light/dark): bg rgb(0,0,0) in dark e cyberpunk, rgb(255,255,255) in fantasy, raggio 8px, bottone "Annulla" 24px. src/components/ui/sonner.tsx (inverse-surface, corner-xs) non viene mai renderizzato, quindi non verificato.
- **Screenshot/fonte**: i_snackbar_light.png; i_sonner_dark.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Usare il Toaster di src/components/ui/sonner.tsx nel decorator/story e riverificare.

### N-04 (minor): Input group disabled mantiene il bordo outline a piena intensita

- **rubric_ref**: ui-interaction-states
- **Evidenza**: Nel blocco "disabled" di Input group il bordo resta rgb outline (light e fantasy) mentre text field/textarea/select disabilitati hanno bordo attenuato 12%. src/components/ui/input-group.tsx:11 gestisce solo il testo.
- **Screenshot/fonte**: form--composites__light.png; form--composites__fantasy.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Applicare border-on-surface/12 al gruppo quando il controllo è disabled.

### N-05 (minor): Il Drawer non sposta il focus nel contenuto all apertura (dialog e sheet si)

- **rubric_ref**: wcag-2.4.3-focus-order + nielsen-1-visibility-of-system-status
- **Evidenza**: Dopo apertura da mouse e da tastiera document.activeElement resta il trigger "Drawer" (1.2s dopo); il primo Tab entra in "Conferma". Dialog/alert dialog/sheet portano il focus dentro (Annulla / Close).
- **Screenshot/fonte**: i_bottom-drawerDrawer.png (CDP inter3.mjs) (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Impostare focus iniziale sul contenuto/handle del drawer (onOpenAutoFocus).

### N-06 (minor): Target sotto 48dp senza estensione dell area di tocco su tab segmented, menubar, text field sm, azione snackbar

- **rubric_ref**: ui-touch-target + wcag-2.5.8
- **Evidenza**: tab segmented 88x28/76x28; menubar trigger 40px (File 48x40, Modifica 83x40); input sm 282x40 e input-group sm 209x38; combobox sm 40; azione toast 24px. Gli stessi tipi con touch-target (button/checkbox/switch) sono a 48.
- **Screenshot/fonte**: navigation-surfaces--tabbing, overlays--menubars, form--text-fields (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Applicare l utility touch-target (::after 48) o la policy di densità OQ-4 documentata.

### N-07 (minor): Controlli senza nome accessibile: input del Command, thumb dello slider disabilitato

- **rubric_ref**: wcag-4.1.2-name-role-value
- **Evidenza**: Scan DOM: INPUT combobox (command.tsx:47, story command-palette e ui-command--ricerca) senza aria-label/label; SPAN slider disabilitato in form--controls senza nome. Nelle playground fab e switch icon-only senza label (story).
- **Screenshot/fonte**: solids-m3-overlays--command-palette; solids-m3-form--controls (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Dare aria-label di default a CommandInput e al thumb dello slider; label nelle story.

### N-08 (minor): Radio in errore e selezionato torna blu invece del colore errore (checkbox error on resta rosso)

- **rubric_ref**: nielsen-4-consistency-standards + ui-interaction-states
- **Evidenza**: "Errore B" ha bordo e punto primary, "Errore A" bordo rosso; il checkbox "Error on" è rosso.
- **Screenshot/fonte**: form--controls__light.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Propagare aria-invalid al cerchio e al punto del radio selezionato.

### N-09 (minor): Icone semanticamente errate nelle story degli alert (home per info, ingranaggio per errore)

- **rubric_ref**: nielsen-2-match-real-world + wcag-1.4.1-use-of-color
- **Evidenza**: Variante errore distinguibile quasi solo dal colore: icona settings, titolo "Errore".
- **Screenshot/fonte**: navigation-surfaces--alerts__light.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Usare icone info / alert-circle nelle story e come default.

### N-10 (info): Animazioni di caricamento continuano con prefers-reduced-motion: reduce

- **rubric_ref**: ui-motion-consistency + wcag-2.3.3
- **Evidenza**: getAnimations: 5 animazioni running nei loading indicator e 2 nel progress indeterminato con reduce attivo (base.css toglie solo l overshoot).
- **Screenshot/fonte**: CDP inter3.mjs (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Sostituire morph/rotazione con pulse a bassa ampiezza o stato statico con reduce.

### N-11 (info): Demo aria-pressed: stato pressed/non pressed distinto solo dal raggio

- **rubric_ref**: ui-interaction-states + wcag-1.4.1
- **Evidenza**: "Attivo" 12px e "Non attivo" 9999px hanno stesso background primary.
- **Screenshot/fonte**: actions--buttons__light.png (ultima sezione) (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Nel demo usare toggle tonal/outline per lo stato off, o documentare che il cue è la forma.

### N-12 (info): I temi nominati sovrascrivono la scala forme e a volte aggiungono artefatti: dialog cyberpunk 11px, split button ghost con alone

- **rubric_ref**: ui-token-hygiene + ui-shape-and-form
- **Evidenza**: Story dialog dichiara "raggio 28": cyberpunk renderizza 11px; split button ghost cyberpunk mostra alone sfocato attorno alla variante testo.
- **Screenshot/fonte**: i_dialog_cyberpunk.png; actions--split-buttons__cyberpunk.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Decidere se i temi possono ridefinire --sd-corner-* e allineare testo story.

### N-13 (info): Input file nativo non stilizzato ("Choose File No file chosen") nei text field

- **rubric_ref**: ui-visual-consistency + nielsen-4-consistency-standards
- **Evidenza**: Etichetta in inglese di sistema, font diverso, nessuno state layer.
- **Screenshot/fonte**: form--text-fields__light.png (cartella uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/)
- **Fix suggerito**: Stilizzare ::file-selector-button o fornire un FileInput DS.

## Richiamo a11y (controlli mirati, run_a11y_scan non eseguito)

- Contrasto testo calcolato sul render (fg/bg composti con alpha): 0 fallimenti non-disabilitati in light/dark/cyberpunk; fantasy, captain-america, vegeta, inuyasha falliscono su text-primary (N-01).
- Anello di focus: 3px/offset 2px su 114/114 elementi sampled; contrasto anello vs canvas 3.04..10.91 nei 12 temi.
- Contrasto non-text controlli: outline 4.11..8.03 vs background nei 12 temi.
- Target: ok a 48 con ::after per button/checkbox/radio/switch/slider; eccezioni N-06. Nomi accessibili: N-07. Focus management overlay: dialog/sheet ok, drawer N-05. Reduced motion: N-10.

## Domande aperte

- OQ-1: la modalità di tema (colori testo = primary) deve garantire AA per tutti i 12 temi o solo light/dark? Determina se N-01 è bloccante.
- OQ-2 (ripresa): app bar / FAB menu restano fuori scope? F-08 è risolto solo rispetto allo scope proposto.
- OQ-3: policy densità desktop (-2 su pointer fine) confermata? Decide se N-06 è difetto o scelta.
- OQ-4: i temi nominati possono ridefinire la shape scale (N-12)?
- OQ-5: nel menu, stato evidenziato (8% + ring) vs selezionato (container): da validare con utenti su low-vision.

## Limiti

- Storybook statico buildato alle 12:59; i sorgenti hanno modifiche non committate: la valutazione è sul render servito, sorgenti letti per root cause.
- Hover/pressed misurati su button; non su ogni componente. Temi 90s-party, steampunk, ichigo, sasuke, zoro, captain-america, vegeta, inuyasha solo per contrasto/anello, non visivamente.
- Animazioni valutate con CDP in tempo reale; nessuna misura di timing delle molle.
- Script riutilizzabili in uxui-review-2026-12-02-14-32-solids-m3-storybook-iter2/ (cdp.mjs, audit_fn.js, focus.mjs, audit.mjs).
