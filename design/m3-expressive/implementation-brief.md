# EP-007 — Brief di implementazione: Material 3 Expressive sul modello shadcn

Regole comuni a tutti i gruppi di componenti. Fonti: `code_quality/reports/_adhoc/uxui-review-2026-12-02-12-24-solids-m3-expressive.md` (finding F-01..F-15), `design/m3-expressive/spec.md` e la tavola `design/m3-expressive/solids-m3-expressive.html` (riferimento visivo).

## Principio

Si tengono **nomi e API di shadcn**: file, export, `data-slot`, nomi delle varianti `cva`, props. I **valori e i comportamenti** diventano Material 3 Expressive. Chi usa `<Button variant="outline">` o `buttonVariants({ variant: "ghost" })` non deve cambiare codice. Le aggiunte (nuove varianti, size, props, componenti) sono ammesse. Le rimozioni no.

## Fondamenta già pronte (non modificarle)

`src/css/shadcn.css`, `src/css/tailwind.css`, `src/tokens/*` sono già fatti. Se ti serve qualcosa in più, scrivilo nel report finale e non toccarli.

**Colori** (utility Tailwind):

| Classi | Ruolo M3 |
|---|---|
| `bg-background` / `text-foreground` | surface / on-surface |
| `bg-card` | surface-container-low |
| `bg-popover` | surface-container |
| `bg-primary text-primary-foreground` | filled |
| `bg-secondary text-secondary-foreground` | secondary-container (tonal) |
| `bg-primary-container text-primary-container-foreground` | primary-container |
| `bg-tertiary`, `bg-tertiary-container`, `text-tertiary-container-foreground` | tertiary |
| `bg-secondary-solid text-secondary-solid-foreground` | secondary pieno |
| `bg-surface-container-lowest`, `-low`, `bg-surface-container`, `-high`, `-highest` | livelli tonali |
| `text-on-surface`, `text-on-surface-variant` (= `text-muted-foreground`) | testo |
| `border-outline` (= `border-input`) | controlli, ≥ 3:1 |
| `border-outline-variant` (= `border-border`) | solo decorativo |
| `bg-inverse text-inverse-foreground` | tooltip plain, snackbar |
| `bg-scrim/32` | scrim di modal e sheet |
| `bg-destructive`, `bg-destructive-container text-destructive-container-foreground` | error |

**Forma**: `rounded-corner-none|xs|sm|md|lg|lg-inc|xl|xl-inc|2xl|full`, che corrispondono a 0/4/8/12/16/20/28/32/48/full. Usa questa scala e non `rounded-md/lg`: quelle derivano da `--radius` e restano solo per compatibilità.

**Utility di interazione** (definite in `tailwind.css`):

- `state-layer` — overlay `currentColor`: hover 8%, focus 10%, pressed 10%, `[data-dragging]` 16%.
  - Usa `::before`.
  - Rende l'elemento `relative isolate`.
  - Sostituisce `hover:bg-x/90`, `hover:bg-accent` e simili.
  - Per gli stati aperti o selezionati usa `data-[state=open]:state-layer-hover`.
  - Se il componente usa già `::before`, mettilo su un figlio.
- `focus-ring` — anello 3px, offset 2px, colore `--ring`. Sostituisce `focus-visible:outline-hidden focus-visible:ring-*`.
- `focus-ring-inset` — stesso anello disegnato all'interno, per voci di menu, item di liste e celle.
- `state-disabled` — contenuto on-surface 38%, contenitore on-surface 12%. Per i controlli pieni. Sostituisce `disabled:opacity-50`.
- `state-disabled-content` — solo contenuto 38% e bordo 12%. Per text, ghost, outline, link e item.
- `touch-target` — area cliccabile invisibile di 48×48 attorno a un controllo più piccolo. Usa `::after` e rende l'elemento `relative`. Usala su checkbox, radio, switch, thumb dello slider, icon button < 48 e pulsanti xs/sm.
- `motion-m3` — colore e opacità sulla molla effects; forma, dimensione e posizione sulla molla spatial fast (con overshoot). Sostituisce `transition-colors`, `transition-all`, `duration-200` ed `ease-*` cablati.
- Molle esplicite, se servono:
  - curve: `ease-sd-spatial-fast`, `ease-sd-spatial`, `ease-sd-spatial-slow`, `ease-sd-effects-fast`, `ease-sd-effects`;
  - durate: `duration-(--sd-motion-spring-default-spatial-duration)` e simili.
  - Gli overlay `animate-in` / `animate-out` hanno già le molle in `tailwind.css`: **togli** `duration-200/300/500` ed `ease-*` cablati dagli overlay, altrimenti le sovrascrivono (F-09).

**Tipografia M3** (classi già esistenti in `src/css/utilities.css`):

- Prima di usarle, verifica il nome esatto con `grep -n "sd-type" src/css/utilities.css`.
- Classi: `sd-type-label-large`, `-label-medium`, `-label-small`, `-title-large|medium|small`, `-body-*`, `-headline-*`, `-display-*` e le varianti emphasized.
- Usale per i testi dei componenti (F-10):
  - label-large per pulsanti e tab;
  - label-medium per badge e chip;
  - title-* per i titoli di card e dialog (headline-small per il dialog);
  - body-medium per i testi di supporto.
- Se una classe tipografica entra in conflitto con un'utility `text-*` di colore, i colori restano con `text-*`.

## Regole M3 da applicare

1. **Focus** (F-01): ogni elemento interattivo ha `focus-ring` (o `focus-ring-inset`). Niente `outline-hidden` / `ring-1` / `ring-2`.
2. **Target 48dp** (F-02): l'area interattiva è ≥ 48×48 (con `touch-target` se l'elemento visibile è più piccolo). Altezze visibili M3:
   - text field 56;
   - pulsante S 40 (default), XS 32, M 56;
   - chip 32;
   - voce di menu 48;
   - voce di lista 56;
   - tab 48.
3. **State layer** (F-04): hover, focus e pressed passano per `state-layer`, non per opacità o cambi di sfondo. Il selezionato si indica anche con forma o indicatore, non solo con il colore (F-14).
4. **Disabled** (F-14): `state-disabled` o `state-disabled-content`. Mai `disabled:opacity-50`. Lascia `disabled:pointer-events-none` dove c'era.
5. **Contrasto**: testi su superfici con `on-surface` / `on-surface-variant`; bordi dei controlli `border-outline` (input, checkbox, radio, switch, outlined button); `border-border` solo per divisori e card outlined.
6. **Elevazione** (F-11): elevazione tonale (livello di surface-container); ombre solo per FAB, menu/popover, elevated button/card, toolbar flottante.
   - Scrim al 32%: `bg-scrim/32` invece di `bg-black/80`.
   - Contenitori:
     - dialog: surface-container-high, `rounded-corner-xl` (28);
     - menu: surface-container, `rounded-corner-xs`;
     - sheet laterale: surface-container-low, `rounded-corner-lg` sul lato interno;
     - tooltip plain: `bg-inverse text-inverse-foreground`, `rounded-corner-xs`;
     - rich tooltip / hover card: surface-container.
7. **Motion** (F-09): `motion-m3` o molle esplicite; mai `duration-*` / `ease-*` numerici cablati.
8. **Forma come stato** (F-07): dove M3 lo prevede (pulsanti, toggle, FAB, connected group), la forma cambia su pressed (`active:`) e su selezione (`aria-pressed` / `data-[state=on]`), animata da `motion-m3`.
9. **Accessibilità**:
   - ruoli, `aria-*` e nomi accessibili corretti;
   - nessuna informazione affidata solo al colore;
   - `prefers-reduced-motion` è già gestito globalmente in `base.css`.

## Cosa puoi toccare

- Solo i file del tuo gruppo in `src/components/ui/`, più i nuovi file che il tuo gruppo deve creare.
- Una story scritta a mano per il gruppo in `src/stories/m3/<gruppo>.stories.tsx`, con titolo `SoliDS/M3/<Gruppo>`. Deve mostrare varianti, size, stati e disabled dei componenti del gruppo, in griglia.
- **Non** toccare:
  - `scripts/ui-story-data.mjs` e `src/stories/ui/*`, che sono generati;
  - `tailwind.css`, `shadcn.css`, i token e i file degli altri gruppi;
  - `registry/`.
- Se una nuova variante o size merita un preset Playground, scrivilo nel report.
- Un nuovo componente segue lo stile shadcn:
  - function component;
  - `data-slot`;
  - `cn()`;
  - `cva` per le varianti;
  - export nominati in fondo (`export { X, xVariants }`);
  - nessuna dipendenza npm nuova, a meno che non sia già in `package.json`.

## Verifica (obbligatoria prima del report)

```sh
export PATH=~/.nvm/versions/node/v22.22.2/bin:$PATH
npx tsc --noEmit -p .            # nessun errore nei tuoi file
```

Non lanciare `build-storybook`, `registry:sync` o `git commit`: li fa la sessione principale alla fine.

## Report finale

Includi:
- i file modificati e creati;
- per ogni componente, cosa è cambiato e quale finding risolve;
- i preset Playground suggeriti;
- le eventuali necessità sulle fondamenta;
- cosa non hai potuto fare e perché.

## Baseline tsc (prima di EP-007)

`npx tsc --noEmit -p .` ha già 14 errori preesistenti, solo in story file:

- `src/stories/icons.stories.tsx`
- `src/stories/themes.stories.tsx`
- `src/stories/ui/{badge,button,checkbox,label,logo-loader,switch}.stories.tsx`

Il criterio è: **nessun errore nuovo** in `src/components/ui/*` e nelle tue story.
