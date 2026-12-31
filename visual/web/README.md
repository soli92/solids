# visual/web — frontend of the plancia

Vite + React 19 + TypeScript + Tailwind v4 + shadcn/ui from the `@solids` registry of soli-ds 4.1.0. The bundle is
built into `../static/dist/` and **committed**: whoever only uses the plancia runs `python3 -m visual` and never needs
Node. Node 22 is needed only to develop this folder.

```bash
cd visual/web && npm ci
npm run typecheck     # tsc --noEmit
npm run build         # tsc + vite build -> ../static/dist/ (commit it)
python3 tools/lint/check-plancia-bundle.py     # the committed bundle matches the source (CI job)
```

Tailwind scans every file in this folder, this README included: after editing it, rebuild before the bundle check.

The page is served on `/`; it is the only page. Code is in English; strings shown to
people are Italian; colours and sizes come from soli-ds tokens only (no hand-written colour).

Token map for text. The `text-primary` token of soli-ds 4.1.0 measures about 6.1:1 on the page surface, under the
7:1 asked of running text, so text (buttons, links) uses `text-on-surface`; the border, the underline and the symbol may
keep a colour. The state texts `text-sd-danger-text` and `text-sd-warning-text` are read at 4.5:1 (state text), the
rest at 7:1; `tools/a11y/target-checks.mjs` measures both on every sector, light and dark. A green measure says
nothing about people using the page: nobody has tried it with assistive technology.

## Layout of `src/`

| Folder | What lives there |
|---|---|
| `components/ui/` | shadcn/ui primitives from `@solids`. Do not edit: add a feature component instead |
| `lib/` | logic without markup: `channel.ts` (data channel), `announce.ts`, `kept-ui.ts`, `keys.ts`, `age.ts`, `source-status.ts` |
| `features/` | shared building blocks used by several panels (see below) |
| `panels/<id>/index.tsx` | **one folder per panel**, found by the bundler (see «Panels») |
| `App.tsx` | the shell: header, sector list, live regions, the panels of the current sector |

## Panels

A panel is a folder `src/panels/<id>/` with an `index.tsx` that exports `panel: PanelDefinition`
(`panels/registry.ts`):

```tsx
export const panel: PanelDefinition = {
  id: "costs",              // English, kebab-case, equal to the folder name
  sector: "departments",    // a SectorId from lib/sectors.ts: overview | wiki-graph | agent-flow | data-status | departments
  order: 20,                // ascending inside the sector; leave gaps (10, 20, 30)
  title: "Costi",           // the visible heading, Italian
  Component: CostsPanel,    // ({ channel }: { channel: ChannelView }) => JSX
};
```

Panels that draw on another panel's picture do it through a small store, not by reaching into its DOM: the flows panel
writes the pages it lights and the reading path into `panels/wiki-map/overlay.ts`, and the map's drawing places them.
A selection shared by two panels is a kept value read by both (`keptId("wiki-map", "selection")`: every reader of
an id sees a change made by another).

`registry.ts` collects every `./*/index.tsx` with `import.meta.glob`: **adding a panel never edits a shared file**, so
panels written in parallel do not collide. Put the panel's own parts in its folder (`panels/costs/costs-table.tsx`);
move something to `features/` only when a second panel needs it. `App.tsx` wraps each panel in
`<section data-panel="<id>" aria-labelledby="panel-<id>">` with an `<h3>`: do not render your own panel heading.
`panels/facts/` is the reference panel (filter field, readings group, scrolling list, source and age).

### Where a panel gets its data

`useChannel()` is called once in `App` and passed down as `channel: ChannelView`. A panel never opens an
`EventSource`, never calls `fetch("/api/state")` and never polls: SSE is the normal path, `/api/state` is read by the
channel only while it is not connected (`lib/channel.ts`).

- `channel.snapshot?.panels`: the server's panels (`HeldPanel`: `key`, `title`, `source`, `observable`, `disabled`,
  `loading`, `readings[]`, plus `receivedAtMs`). `channel.snapshot` also carries `identity`, `turn`, `write`,
  `concurrency`, `voice` (untyped until a panel types what it reads: add the type in `lib/channel-types.ts`).
- `channel.status` (`connesso | riconnessione | caduto`), `channel.commandsEnabled`, `channel.reason`,
  `channel.notConnectedForS`, `channel.nowMs` (local clock, ticks every second so ages keep growing).
- `snapshot` is `null` until the first state: render the empty state, never a zero.
- Do not read the inner keys of a reading's `detail` and `value` until the renamed contract keys are final.

Commands (anything that writes or starts work) use `CommandButton` (`features/command-button.tsx`): with the channel
down it stays focusable, is `aria-disabled` and described by the reason (`#canale-ragione`); the click does nothing.
Outcomes of commands go to `reportOutcome(text, problem?)` (`lib/announce.ts`) and show in `<OutcomeLog />`
(`role="log"`, `#esito-comando`, last three kept); call `resetOutcomes()` when a new command starts.

### Source and age: every datum

No datum is shown without its source and its age (invariant 2). Use:

- `<SourceLine source={...} ageS={...} note={...} />` (`features/source-line.tsx`): «Fonte: X · Età: 3 min» (`humanAge` in `lib/age.ts`, the one age format: s, min, h, g); an unknown age
  prints «non osservabile», never 0.
- `panelAgeSeconds(panel, channel.nowMs)`, `readingAgeSeconds(reading, panel, channel.nowMs)` (`lib/age.ts`): `null`
  when the server declared no age.
- `sourceStatus(panel)` and `STATUS_WORD` (`lib/source-status.ts`): the one classification `ok | stantio | assente |
  spenta | in-lettura` and its word (`letto`, `stantio`, `non osservabile`, `spento`, `lettura in corso`). `spenta`
  (switched off by configuration) is a choice and is counted apart from `assente` (a fault). `sourcesSentence(panels)`
  is the counting sentence. A reading that is not available says «non osservabile» **with its reason**.
- While the channel is not connected every datum is stale: mark the item `data-stantio-canale="stantio: canale ... da N s"`
  (see `panels/facts`) and keep showing it; do not hide it and do not zero it.

### Keys and re-render: a data restart must not unmount the focused field

When the server restarts, panels go `loading` with one provisional reading and come back full. The page keeps the
focus, the typed text, the open groups and the scroll through this. Rules (`lib/keys.ts`, `lib/kept-ui.ts`):

1. **Key a list by the server's identity** (`key={panelKey(panel)}`, `key={readingKey(reading, index)}`): never by
   position, never by content (title, age, state).
2. **Render the same element in every state.** A field or a group must not move between two parents or two component
   types when the data goes from loading to loaded: change what is inside it, not where it is. A field the person types
   in is rendered whatever the data says (see the filter in `panels/facts`).
3. **Interface state the data does not know lives in the kept stores**, by an id of the form `keptId(<panel>, <thing>)`:
   - field text: `const [text, setText] = useKeptValue(keptId("costs", "filter"))` on a controlled `<input>`;
   - open groups: `<KeptDetails id={keptId("costs", "group:" + key)} summary="...">` (native `<details>`);
   - scroll: `<ScrollRegion id={keptId("costs", "scroll:" + key)} label="Costi">`. It is a Tab stop, `role="region"`
     with a name and `data-scorre` only while its content really overflows. A shrink (provisional read) does not forget
     the position;
   - focus on first appearance only (a question that shows up): `useFocusOnFirstAppearance(key, ref)`.
   These survive a re-render, a restart and a change of sector (which unmounts the sector).
4. Do not reorder keyed items that hold scroll or focus: moving a node resets what is inside it. Insert, do not shuffle.

`tests/visual/test_next_rerender.py` proves it with a focused field, an open group, a scrolled region and a data
restart, and proves its own detector sees a replaced node. A new panel with a field or a group adds a case there.

### Announcements

Two live regions are always in the page (`<Announcer />`, `role="status"`, `aria-live="polite"`, `sr-only`):

| Region | Id | Used for |
|---|---|---|
| action | `#annuncio` | the outcome of something the person did |
| sources | `#annuncio-fonti` | the state of the sources and of the connection |

`announce(message, region = "action", { flow })` (`lib/announce.ts`). Use `{ flow: true }` for anything that changes
at every read (the state of the sources): the first announcement goes out at once, the ones inside the next
`FLOW_WINDOW_MS` (15 s) are collected and go out together as the last state plus «Riassunto: N variazioni negli ultimi 15
secondi.»; an announcement equal to the one written does not count. `withdrawPending(region)` drops what is pending when
it stopped being true. Whoever acts (command outcome, change of sector) does not use `flow`.
`useChannelAnnouncements` and `useSourceAnnouncements` are already mounted in `App`: a panel does not announce the
channel or the count of absent sources again. The sector change is announced by `#annuncio-compartimento` in `App`.

## Voice navigator contract

The voice navigator (`voice/review/page_actions.cjs` for the list of actions, `voice/review/run_action.cjs` for
executing one) reads the DOM. It never reads the page source. Proven against this page by
`tests/visual/test_next_voice_contract.py` (modules used as they are, wide 1280 px and narrow 375 px). **Keep all of
this true in every panel**; running `python3 -m pytest voice/tests tests/visual/test_next_voice_contract.py -q` after a
panel is the check.

**Page-level selectors (owned by `App.tsx` and `SectorNav`; panels must not change them)**

| What | Selector / attribute | Read by |
|---|---|---|
| page ready | `html[data-pronto]`, raised only when the sectors have their starting content (never earlier) | both modules, every oracle |
| channel | `html[data-canale]` = `connesso\|riconnessione\|caduto`; `html[data-comandi]` = `attivi\|disattivati`; `html[data-canale-pronto]` | oracles |
| current sector | exactly **one** `section[data-comp-id]:not([hidden])`, whose `data-comp-id` is the sector fragment (`panoramica`, `grafo-wiki`, `flusso-agenti`, `stato-dati`, `reparti`) | `elenca` (`compartimento`), `esegui` (effect `compartimento`) |
| sector links | container `#menu`; each link `a[data-nav="<fragment>"]` with `href="#<fragment>"`; the current one has `aria-current="page"` | `elenca` (key `nav:<fragment>`), `esegui` |
| drawer button | `#nav-btn` (narrow only, below 64 rem) with `aria-expanded` and an **always present** `aria-controls="menu"` | `elenca`, `esegui` |
| close the drawer | a button named «Chiudi i settori», inside the open drawer | listed only while open |

Do not put `data-comp-id` on anything else, and do not nest a second element with `id="menu"` or `id="nav-btn"`.

**What makes a control an action.** `elenca` takes the browser's accessibility tree, so an action is any visible,
non-`inert`, non-hidden node whose role is one of `button, link, tab, switch, checkbox, radio, textbox, searchbox,
combobox, slider, spinbutton, menuitem(checkbox|radio), option` or a `<summary>` (listed as `button`). The name is the
accessible name. Consequences for panels:

- Every control has an accessible name (visible text, `aria-label` or label). An icon-only button needs `aria-label`.
  A control without a name is listed with an empty name and cannot be asked for.
- Use native elements: `<button>`, `<a href>`, `<input>`, `<details><summary>`, and Radix primitives (which carry the
  right roles). A `div` with `onClick` is invisible to the navigator.
- A control you do not want listed is hidden the standard way (`hidden`, `display:none`, `inert`, a closed `<details>`):
  the list reflects what a person can reach now. Nothing inside a closed `<details>` is listed.
- **ids are stable for the session and come from position, never from text**: the key is the element `id`, else
  `data-nav`, else the path among siblings. So give an `id` to a control whose position can change (a list that
  reorders), and keep the control's place in the tree stable across loading/loaded (same rule as «Keys»). Names may
  carry live data (a count in a summary): that is allowed, the id does not depend on it.
- Anything a panel makes openable by `aria-controls` should point at an element that exists whenever the control is
  shown; `esegui` reads `aria-controls` to report the effect `dettaglio` (the title of the controlled region changed,
  taken from `aria-labelledby` or the first heading). An `aria-controls` must never be empty or invalid as an id.
- Typing: a `textbox`/`searchbox` is filled with `fill()`; the effect is read from the field's `value`.

**How the effect of an action is measured** (`snapshot` in `run_action.cjs`), so the page must change one of these
when an action works, and must **not** change them by itself:

- `hash`, window size, scroll position (the max `scrollTop` of any element);
- the sector (`data-comp-id`);
- the state of visible `[aria-expanded]`, `[aria-pressed]`, `[aria-checked]`, `[aria-selected]`, `[aria-current]`, `details`
  (`open`), `input`, `textarea`, `select` (`value`). Elements inside `[hidden]` are ignored;
- text content is **not** compared (live data would make every action look effective), so a toggle must expose its
  state through one of the attributes above (never only through a colour or a class).

A panel must not change these on its own between two reads (an auto-scroll, a value reset, a group that opens itself
at every data message) or every action will be read as having an effect, or the page will never be seen as stable.

**Known difference from the old page.** At narrow width the sector links exist only while the drawer is open (Radix
unmounts the closed drawer), so the navigator offers «Settori» first and the sectors after it (two steps). The old page
listed the sectors under «Settori» at once (`dove: "nel menu Settori"`); that path stays in the navigator but this page
does not use it. `aria-controls="menu"` on `#nav-btn` is what keeps `esegui` from throwing in the closed state.

## Tests

Browser tests are Playwright (`node_modules` of the main checkout, symlinked into a worktree), in `tests/visual/`:
`test_next_shell.py`, `test_next_channel.py`, `test_next_rerender.py`, `test_next_voice_contract.py`, and one per ported panel
(`test_next_wiki_map.py`, `test_next_wiki_neighbourhood.py`: the phone form of the graph and the touch on its drawing; `test_next_wiki_lists.py`: the page lists and the «Schermo intero» dialog; `test_next_wiki_flows.py`: the flows, their playback on the map and the reading path). No `sleep`: wait for
an attribute, a request, a count, or a rendered frame. The data channel can be replaced by a controllable
`EventSource` (see `next_rerender_browser.mjs`) so a scenario is exactly what it emits. `/api/state` is routed in
those tests to a fixed payload, so the real server's panels never mix in. The strict full suite is run after merge:
`FACTORY_STRICT_VISUAL=1 python3 tools/tests/suite.py --capability plancia` and `python3 -m pytest voice/tests -q`.
