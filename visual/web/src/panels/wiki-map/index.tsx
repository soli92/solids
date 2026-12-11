import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { KeptDetails } from "@/features/kept-details";
import { ScrollRegion } from "@/features/scroll-region";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import { announce } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import { useKeptValue } from "@/lib/kept-ui";
import { useMediaQuery } from "@/lib/use-media-query";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { MapDialog } from "./fullscreen";
import { Drawing } from "./map-drawing";
import { mostConnected } from "./neighbours";
import { NeighbourhoodView } from "./neighbourhood";
import { useWikiMap } from "./store";
import { CandidateList, isCoarse, pagesNear, TOUCH_RADIUS_PX, type Candidates } from "./touch-pick";
import {
  FULL_VIEW, ZOOM_STEP, panView, parseView, serializeView, zoomView, clampView, type Direction, type View,
} from "./view";

const SCOPE = "wiki-map";
/** The phone form (the neighbourhood instead of the drawing): a narrow or a low window, as in the previous console. */
const PHONE_QUERY = "(max-width: 767.98px), (max-height: 767.98px)";
/** The attendance is announced to assistive technology every this many seconds (once a second would be noise). */
const WAIT_ANNOUNCE_S = 10;
/** A move of the pointer shorter than this is a touch on a page, not a drag of the drawing. */
const DRAG_THRESHOLD_PX = 8;

const BUTTON =
  "sd-type-label-large inline-flex min-h-12 min-w-12 items-center justify-center rounded-corner-full border border-outline px-4 text-on-surface state-layer focus-ring";

function readAtText(readAt: string | undefined): string {
  return readAt ? readAt.replace("T", " ").replace("Z", " UTC") : "data non dichiarata";
}

function WikiMapPanel({ channel }: { channel: ChannelView }) {
  const { nowMs, status: channelStatus } = channel;
  const map = useWikiMap(nowMs, channelStatus);
  const { payload, layout } = map;
  const [viewText, setViewText] = useKeptValue(keptId(SCOPE, "view"));
  const [selectedId, setSelectedId] = useKeptValue(keptId(SCOPE, "selection"));
  const [query, setQuery] = useKeptValue(keptId(SCOPE, "search"));
  const [hover, setHover] = useState<number | null>(null);
  const [candidates, setCandidates] = useState<Candidates>(null);
  const phone = useMediaQuery(PHONE_QUERY);
  const phoneRef = useRef(phone);
  phoneRef.current = phone;

  const nodes = useMemo(() => (payload?.status === "ok" ? (payload.nodes ?? []) : []), [payload]);
  const edges = useMemo(() => (payload?.status === "ok" ? (payload.edges ?? []) : []), [payload]);
  const indexById = useMemo(() => new Map(nodes.map((n, i) => [n.id, i])), [nodes]);
  const selected = selectedId ? (indexById.get(selectedId) ?? null) : null;
  const focus = hover ?? selected;
  const view = useMemo(() => parseView(viewText), [viewText]);
  const viewRef = useRef<View>(view);
  viewRef.current = view;
  const ready = payload?.status === "ok" && layout !== null && layout.x.length === nodes.length;
  // The phone form needs the pages, not the layout: a new read of the map never takes it away from under a finger.
  const nearReady = phone && payload?.status === "ok" && nodes.length > 0;
  const mapReady = ready && !phone;
  const shown = phone ? nearReady : ready;
  const startPage = useMemo(() => mostConnected(nodes, edges), [nodes, edges]);

  const setView = useCallback((next: View) => setViewText(serializeView(next)), [setViewText]);

  const select = useCallback(
    (index: number) => {
      const node = nodes[index];
      if (!node) return;
      setHover(null);
      setCandidates(null);
      setSelectedId(node.id);
      // The phone form says what it reads from the server; only the drawing speaks here.
      if (layout && !phoneRef.current) {
        announce(
          `Pagina selezionata: ${node.title}, ${node.type ?? "pagina"}. Cita ${layout.outgoing[index].length} pagine, citata da ${layout.incoming[index].length}.`,
        );
      }
    },
    [nodes, layout, setSelectedId],
  );

  // Pointer: hover highlights, a short press selects, a long drag pans. Listeners on the window while dragging.
  const area = useRef<HTMLDivElement | null>(null);
  // The drawing area moves into the dialog and back: listeners follow the element, not the first mount.
  const [areaEl, setAreaEl] = useState<HTMLDivElement | null>(null);
  const setArea = useCallback((node: HTMLDivElement | null) => {
    area.current = node;
    setAreaEl(node);
  }, []);
  const [fullscreen, setFullscreen] = useState(false);
  const fullscreenButton = useRef<HTMLButtonElement | null>(null);
  const drag = useRef<{ x: number; y: number; view: View; k: number; moved: boolean } | null>(null);
  const selectRef = useRef(select);
  selectRef.current = select;
  const layoutRef = useRef(layout);
  layoutRef.current = layout;
  // Fingers on the screen: a second one makes the gesture a pinch, never a tap on a page.
  const fingers = useRef(new Set<number>());
  const multiTouch = useRef(false);
  useEffect(() => {
    const onDown = (e: PointerEvent) => {
      fingers.current.add(e.pointerId);
      if (fingers.current.size > 1) multiTouch.current = true;
    };
    const release = (e: PointerEvent) => {
      fingers.current.delete(e.pointerId);
      if (fingers.current.size === 0) multiTouch.current = false;
    };
    window.addEventListener("pointerdown", onDown, true);
    window.addEventListener("pointercancel", release);
    return () => {
      window.removeEventListener("pointerdown", onDown, true);
      window.removeEventListener("pointercancel", release);
    };
  }, []);
  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      const d = drag.current;
      if (!d) return;
      const dx = e.clientX - d.x;
      const dy = e.clientY - d.y;
      if (!d.moved && Math.hypot(dx, dy) > DRAG_THRESHOLD_PX) {
        d.moved = true;
        setHover(null);
      }
      if (d.moved) setViewText(serializeView(clampView({ ...d.view, x: d.view.x - dx * d.k, y: d.view.y - dy * d.k })));
    };
    const onUp = (e: PointerEvent) => {
      const d = drag.current;
      drag.current = null;
      const multi = multiTouch.current;
      fingers.current.delete(e.pointerId);
      if (fingers.current.size === 0) multiTouch.current = false;
      if (!d || d.moved) return;
      if (isCoarse(e)) {
        // A finger covers many circles: the nearest page within 22 px, or a list of buttons when several are there.
        const svg = document.getElementById("wiki-map-svg") as SVGSVGElement | null;
        const current = layoutRef.current;
        if (!svg || !current || !svg.contains(e.target as Node | null)) return;
        setCandidates(null);
        if (multi) return;
        const near = pagesNear(svg, current, e.clientX, e.clientY, TOUCH_RADIUS_PX);
        if (near.length === 1) selectRef.current(near[0]);
        else setCandidates(near);
        return;
      }
      const hit = (e.target as Element | null)?.closest?.("#wiki-map-svg [data-i]");
      if (hit) selectRef.current(Number(hit.getAttribute("data-i")));
    };
    const onCancel = () => {
      drag.current = null;
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onCancel);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onCancel);
    };
  }, [setViewText]);

  // Zoom with the wheel only while Ctrl/Cmd is held (a plain wheel keeps scrolling the page); needs a non-passive listener.
  useEffect(() => {
    const element = areaEl;
    if (!element) return;
    const onWheel = (e: WheelEvent) => {
      if (!(e.ctrlKey || e.metaKey)) return;
      e.preventDefault();
      const svg = element.querySelector("svg");
      if (!svg) return;
      const rect = svg.getBoundingClientRect();
      const v = viewRef.current;
      setViewText(
        serializeView(
          zoomView(v, e.deltaY < 0 ? ZOOM_STEP : 1 / ZOOM_STEP, v.x + ((e.clientX - rect.left) / rect.width) * v.w, v.y + ((e.clientY - rect.top) / rect.height) * v.h),
        ),
      );
    };
    // After a touch the browser synthesises mouse events on the touched point: with the list already open (and
    // focus moved) they would land on another page. The drawing does not want them.
    const onTouchEnd = (e: TouchEvent) => {
      if (e.cancelable) e.preventDefault();
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    element.addEventListener("touchend", onTouchEnd, { passive: false });
    return () => {
      element.removeEventListener("wheel", onWheel);
      element.removeEventListener("touchend", onTouchEnd);
    };
  }, [setViewText, areaEl]);

  const onAreaKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.target !== e.currentTarget || e.metaKey || e.ctrlKey || e.altKey) return;
    const arrows: Record<string, Direction> = { ArrowLeft: "l", ArrowRight: "r", ArrowUp: "u", ArrowDown: "d" };
    if (e.key === "+" || e.key === "=") setView(zoomView(view, ZOOM_STEP));
    else if (e.key === "-") setView(zoomView(view, 1 / ZOOM_STEP));
    else if (e.key === "0") setView(FULL_VIEW);
    else if (arrows[e.key]) setView(panView(view, arrows[e.key]));
    else return;
    e.preventDefault();
  };

  const onPointerOver = (e: React.PointerEvent) => {
    const hit = (e.target as Element).closest?.("[data-i]");
    if (!hit || drag.current || e.pointerType === "touch") return;
    const i = Number(hit.getAttribute("data-i"));
    setHover((current) => (current === i ? current : i));
  };
  const onPointerOut = (e: React.PointerEvent) => {
    if ((e.target as Element).closest?.("[data-i]")) setHover(null);
  };
  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button > 0) return;
    const rect = (e.currentTarget as HTMLElement).querySelector("svg")?.getBoundingClientRect();
    if (!rect) return;
    drag.current = { x: e.clientX, y: e.clientY, view: viewRef.current, k: viewRef.current.w / rect.width, moved: false };
  };

  // What the map says about itself.
  const waitingS = map.waitingSinceMs ? Math.max(0, Math.floor((nowMs - map.waitingSinceMs) / 1000)) : 0;
  const waiting = payload === null;
  const stateName = waiting
    ? "caricamento"
    : payload.status === "spento"
      ? "spento"
      : payload.status !== "ok"
        ? "non-osservabile"
        : shown
          ? "ok"
          : "disposizione";
  const tens = Math.floor(waitingS / WAIT_ANNOUNCE_S);
  const staleNote = channel.commandsEnabled
    ? null
    : `stantio: canale ${channelStatus === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const ageS = payload ? ageSeconds(payload.read_age_s, map.receivedAtMs, nowMs) : null;
  const counts = payload?.counts;
  const results = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return [];
    const found: number[] = [];
    nodes.forEach((n, i) => {
      if (n.title.toLowerCase().includes(needle) || n.id.toLowerCase().includes(needle)) found.push(i);
    });
    return found;
  }, [query, nodes]);

  const caption = (() => {
    if (focus === null || !layout || !nodes[focus]) {
      return "Passa sopra una pagina o toccala per vedere i suoi collegamenti. Da tastiera: cerca la pagina per nome qui sotto.";
    }
    const n = nodes[focus];
    return `${hover !== null ? "Sopra" : "Selezionata"}: ${n.title} · ${n.type ?? "pagina"} · cita ${layout.outgoing[focus].length} (linea piena), citata da ${layout.incoming[focus].length} (tratteggiata).`;
  })();

  const mapBody = (
    <>
        <div role="group" aria-label="Vista del disegno" className="flex flex-wrap gap-2">
          {(
            [
              ["l", "←", "Sposta a sinistra"],
              ["u", "↑", "Sposta in alto"],
              ["d", "↓", "Sposta in basso"],
              ["r", "→", "Sposta a destra"],
            ] as const
          ).map(([direction, glyph, name]) => (
            <button key={direction} type="button" id={`wiki-map-pan-${direction}`} aria-label={name} className={BUTTON} onClick={() => setView(panView(view, direction))}>
              {glyph}
            </button>
          ))}
          <button type="button" id="wiki-map-zoom-in" aria-label="Ingrandisci" className={BUTTON} onClick={() => setView(zoomView(view, ZOOM_STEP))}>
            +
          </button>
          <button type="button" id="wiki-map-zoom-out" aria-label="Riduci" className={BUTTON} onClick={() => setView(zoomView(view, 1 / ZOOM_STEP))}>
            −
          </button>
          <button type="button" id="wiki-map-zoom-reset" className={BUTTON} onClick={() => setView(FULL_VIEW)}>
            Vista intera
          </button>
        </div>
        <figure aria-label="Disegno del grafo della wiki" className="m-0 flex flex-col gap-2">
          <div
            ref={setArea}
            id="wiki-map-area"
            tabIndex={0}
            role="group"
            aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown + - 0"
            aria-label="Disegno: frecce per spostare, + e − per lo zoom, 0 per la vista intera"
            className="rounded-corner-small focus-ring"
            onKeyDown={onAreaKeyDown}
            onPointerOver={onPointerOver}
            onPointerOut={onPointerOut}
            onPointerDown={onPointerDown}
          >
            {mapReady && layout ? (
              <Drawing nodes={nodes} edges={edges} layout={layout} focus={focus} view={serializeView(view)} className={fullscreen ? "max-h-[calc(100dvh-14rem)]" : undefined} />
            ) : null}
          </div>
          <CandidateList
            candidates={candidates}
            nodes={nodes}
            onPick={(k) => {
              select(k);
              area.current?.focus();
            }}
            onClose={() => {
              setCandidates(null);
              area.current?.focus();
            }}
          />
          <figcaption id="wiki-map-caption" className="sd-type-body-small text-on-surface-variant">
            {caption}
          </figcaption>
        </figure>
    </>
  );

  return (
    <div
      id="wiki-map"
      data-state={stateName}
      data-selected={selectedId || undefined}
      data-stantio-canale={staleNote ?? undefined}
      data-layout-ms={layout ? layout.elapsedMs.toFixed(1) : undefined}
      data-layout-busy-ms={layout ? layout.busyMs.toFixed(1) : undefined}
      data-layout-longest-slice-ms={layout ? layout.longestSliceMs.toFixed(1) : undefined}
      className="flex flex-col gap-3"
    >
      <p className="sd-type-body-medium text-on-surface-variant">
        Un punto per pagina, una linea per collegamento. Scegli una pagina, anche cercandola per nome.
      </p>

      {/* One status box in every state: it changes what is inside, never where it is. */}
      <div
        id="wiki-map-status"
        role="status"
        aria-live="polite"
        data-attesa-s={waiting ? waitingS : undefined}
        hidden={stateName === "ok"}
        className={`rounded-corner-medium border border-outline-variant bg-surface-container px-4 py-3 text-on-surface ${stateName === "spento" ? "border-dashed" : ""}`}
      >
        {stateName === "caricamento" && (
          <>
            <strong className="sd-type-title-small">Lettura del grafo della wiki in corso</strong>{" "}
            <span className="sd-type-body-medium">
              il server legge le pagine e i collegamenti della wiki; alla prima apertura richiede più tempo.
            </span>{" "}
            <span aria-hidden="true" data-attesa-eta className="sd-type-body-medium">
              · da {waitingS} s
            </span>
            <span className="sr-only" data-attesa-annuncio>
              {tens > 0 ? `Ancora in lettura, da ${tens * WAIT_ANNOUNCE_S} secondi.` : ""}
            </span>
          </>
        )}
        {stateName === "disposizione" && <strong className="sd-type-title-small">Disposizione della mappa in corso.</strong>}
        {stateName === "spento" && (
          <>
            <strong className="sd-type-title-small">Grafo spento.</strong>{" "}
            <span className="sd-type-body-medium">
              {payload?.reason || "grafo_conoscenza.enabled: false"}. È una scelta della configurazione, non un guasto.
            </span>
          </>
        )}
        {stateName === "non-osservabile" && (
          <>
            <strong className="sd-type-title-small">Non osservabile.</strong>{" "}
            <span className="sd-type-body-medium">
              {payload?.reason || "motivo non dichiarato"}. Nessuna mappa: l&apos;assenza di pagine qui non vuol dire «nessuna pagina».
            </span>
          </>
        )}
      </div>

      <div hidden={!mapReady} className="flex flex-col gap-3">
        <div>
          <button
            ref={fullscreenButton}
            type="button"
            id="wiki-map-fullscreen"
            aria-pressed={fullscreen}
            aria-haspopup="dialog"
            className={BUTTON}
            onClick={() => setFullscreen(true)}
          >
            Schermo intero
          </button>
        </div>
        {fullscreen ? null : mapBody}
        <MapDialog open={fullscreen} onOpenChange={setFullscreen} trigger={fullscreenButton}>
          {fullscreen ? mapBody : null}
        </MapDialog>
      </div>

      {nearReady && <NeighbourhoodView start={startPage} selectedId={selectedId} onSelect={setSelectedId} />}

      {/* The search field is rendered whatever the data says: a restart never unmounts it. */}
      <form role="search" onSubmit={(e) => e.preventDefault()} className="flex flex-col gap-2">
        <label htmlFor="wiki-map-search" className="sd-type-body-small text-on-surface-variant">
          Cerca una pagina per nome
        </label>
        <input
          id="wiki-map-search"
          type="search"
          autoComplete="off"
          aria-describedby="wiki-map-search-status"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          className="sd-type-body-large min-h-12 w-full max-w-md rounded-corner-small border border-outline bg-surface px-4 text-on-surface focus-ring"
        />
        <p id="wiki-map-search-status" role="status" className="sd-type-body-small text-on-surface-variant">
          {!query.trim() ? "" : results.length ? `${results.length} pagine trovate, tutte elencate.` : "Nessuna pagina trovata."}
        </p>
        <ScrollRegion id={keptId(SCOPE, "scroll:results")} label="Pagine trovate" className="max-h-56">
          <ul aria-label="Pagine trovate" className="flex flex-col gap-1">
            {results.map((i) => (
              <li key={nodes[i].id} className="flex flex-wrap items-center gap-x-2">
                <button
                  type="button"
                  id={`wiki-map-page-${i}`}
                  data-w-node={i}
                  className="sd-type-body-medium min-h-12 rounded-corner-small px-3 text-left text-on-surface state-layer focus-ring"
                  onClick={() => select(i)}
                >
                  {nodes[i].title}
                </button>
                <span className="sd-type-body-small text-on-surface-variant">{nodes[i].id}</span>
              </li>
            ))}
          </ul>
        </ScrollRegion>
      </form>

      {/* Source and age of the graph, in every state, with what was not drawn. */}
      <div id="wiki-map-source" className="flex flex-col gap-1">
        {shown && counts ? (
          <p id="wiki-map-counts" className="sd-type-body-medium font-semibold text-on-surface">
            {counts.pages} pagine e {counts.links} collegamenti letti il {readAtText(payload?.read_at)}. Non disegnati:{" "}
            {counts.not_drawn?.unresolved ?? 0} collegamenti non risolti, {counts.not_drawn?.outside_wiki ?? 0} verso pagine fuori dalla wiki.
          </p>
        ) : null}
        <SourceLine
          source={payload?.source ?? (waiting ? "grafo della conoscenza (in lettura)" : undefined)}
          ageS={ageS}
          note={[payload?.status === "spento" ? "capability spenta" : null, staleNote].filter(Boolean).join(" · ") || null}
        />
      </div>

      <KeptDetails id={keptId(SCOPE, "legend")} summary="Legenda del disegno" className="rounded-corner-small border border-outline-variant px-3">
        <ul className="sd-type-body-small flex flex-col gap-2 pb-2 text-on-surface">
          <li>
            <strong>pagina</strong>: punto, più grande se più collegata
          </li>
          <li>
            <strong>collegamento</strong> fra due pagine della wiki
          </li>
          <li>
            <strong>cita</strong>: linea piena dalla pagina scelta
          </li>
          <li>
            <strong>è citata da</strong>: linea tratteggiata verso la pagina scelta
          </li>
        </ul>
      </KeptDetails>
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "wiki-map",
  sector: "wiki-graph",
  order: 10,
  title: "Mappa della wiki",
  Component: WikiMapPanel,
};
