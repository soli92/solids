import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { announce } from "@/lib/announce";
import { HISTORY_MAX, PER_PAGE, readNeighbours, type Neighbour, type Neighbourhood as NeighbourhoodData, type NeighboursRead } from "./neighbours";

const ARROW = { 10: "→", 1: "←", 11: "↔" } as const;
const VERB = { 10: "cita", 1: "è citata da", 11: "cita ed è citata da" } as const;

const NAV_BUTTON =
  "sd-type-label-large inline-flex min-h-12 min-w-12 items-center justify-center rounded-corner-full border border-outline px-4 text-on-surface state-layer focus-ring aria-disabled:opacity-60";

interface Geometry {
  w: number;
  h: number;
  /** Centre of each neighbour button in the canvas, in the order of the page. */
  points: [number, number][];
}

const pageText = (total: number, from: number, shown: number, page: number, pages: number): string =>
  `Vicini ${total ? `${from + 1}–${from + shown}` : "0"} di ${total} · pagina ${page + 1} di ${pages}`;

/**
 * Places the neighbours of the page on an ellipse around it. A neighbour near the horizontal axis can sit on
 * the central box when a title wraps: it is moved away vertically just enough, and the canvas grows.
 */
function arrange(canvas: HTMLElement): Geometry | null {
  if (!canvas.offsetParent) return null;
  const buttons = [...canvas.querySelectorAll<HTMLElement>("[data-near]")];
  const centre = canvas.querySelector<HTMLElement>("#wiki-map-center");
  const width = canvas.clientWidth;
  let bw = 0;
  let bh = 48;
  for (const b of buttons) {
    bw = Math.max(bw, b.offsetWidth);
    bh = Math.max(bh, b.offsetHeight);
  }
  const ch = centre ? centre.offsetHeight : 48;
  const cw = centre ? centre.offsetWidth : 48;
  const rx = Math.max(20, Math.min(width / 2 - bw / 2 - 3, 190));
  const ry = Math.max(2 * bh + 8, 96);
  const free = (ch + bh) / 2 + 4;
  const offsets = buttons.map((_, k) => {
    const angle = -Math.PI / 2 + (k * 2 * Math.PI) / Math.max(buttons.length, 1);
    const dx = rx * Math.cos(angle);
    let dy = ry * Math.sin(angle);
    if (Math.abs(dx) < (cw + bw) / 2 + 4 && Math.abs(dy) < free) dy = (dy < 0 ? -1 : 1) * free;
    return [dx, dy] as const;
  });
  const dyMax = offsets.reduce((m, o) => Math.max(m, Math.abs(o[1])), 0);
  const height = Math.max(296, 2 * ry + bh + 8, ch + 2 * bh + 24, 2 * dyMax + bh + 8);
  const round = (n: number) => Math.round(n * 10) / 10;
  return { w: width, h: height, points: offsets.map(([dx, dy]) => [round(width / 2 + dx), round(height / 2 + dy)]) };
}

const sameGeometry = (a: Geometry | null, b: Geometry): boolean =>
  !!a && a.w === b.w && a.h === b.h && a.points.length === b.points.length && a.points.every((p, i) => p[0] === b.points[i][0] && p[1] === b.points[i][1]);

export interface NeighbourhoodProps {
  /** The page to start from when nothing is selected. */
  start: string | null;
  /** The page chosen on the panel (here, or by name in the search); empty when none. */
  selectedId: string;
  /** A neighbour was chosen: the panel keeps it as the selection. */
  onSelect: (id: string) => void;
}

/**
 * The phone form of the graph: the chosen page in the middle and its direct neighbours around it, six per
 * screen, each a target of at least 48 px. It reads `/api/grafo/nodo` one step at a time and holds its own
 * centre: a new read of the map never remounts it, so a tap that lands while the map is re-read still counts.
 */
export function NeighbourhoodView({ start, selectedId, onSelect }: NeighbourhoodProps) {
  const [read, setRead] = useState<NeighboursRead | null>(null);
  const [page, setPage] = useState(0);
  const [history, setHistory] = useState<string[]>([]);
  const [geometry, setGeometry] = useState<Geometry | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLDivElement>(null);
  const sequence = useRef(0);
  const requested = useRef<string | null>(null);
  const current = useRef<string | null>(null);
  const focusCentre = useRef(false);
  const value: NeighbourhoodData | null = read?.kind === "ok" ? read.value : null;

  const go = useCallback(
    async (target: string, options: { keepHistory?: boolean; notify?: boolean; focus?: boolean } = {}) => {
      const { keepHistory = true, notify = true, focus = false } = options;
      const mine = ++sequence.current;
      requested.current = target;
      const result = await readNeighbours(target);
      if (mine !== sequence.current) return;
      if (result.kind !== "ok") {
        setRead(result);
        announce(`${result.kind === "spento" ? "Grafo spento" : "Grafo non osservabile"}: ${result.reason}.`);
        return;
      }
      const previous = current.current;
      if (keepHistory && previous !== null && previous !== target) setHistory((h) => [...h, previous].slice(-HISTORY_MAX));
      focusCentre.current = focus || !!root.current?.contains(document.activeElement);
      current.current = target;
      setRead(result);
      setPage(0);
      if (notify) {
        const { center, neighbours } = result.value;
        announce(
          `Pagina selezionata: ${center.title}, ${center.kind || "pagina"}. Cita ${neighbours.filter((v) => v.o).length} pagine, citata da ${neighbours.filter((v) => v.n).length}.`,
        );
      }
    },
    [],
  );

  // First read: the selection if there is one, else the most linked page. It is not a choice of the person.
  useEffect(() => {
    const first = selectedId || start;
    if (first) void go(first, { keepHistory: false, notify: false });
    return () => {
      sequence.current += 1;
    };
    // Only on mount: later changes of the selection are the next effect.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // A page chosen elsewhere (by name in the search) becomes the centre.
  useEffect(() => {
    if (selectedId && selectedId !== requested.current) void go(selectedId);
  }, [selectedId, go]);

  const neighbours = value?.neighbours ?? [];
  const pages = Math.max(1, Math.ceil(neighbours.length / PER_PAGE));
  const shownPage = Math.min(page, pages - 1);
  const from = shownPage * PER_PAGE;
  const onPage = useMemo(() => neighbours.slice(from, from + PER_PAGE), [neighbours, from]);

  useEffect(() => {
    if (focusCentre.current && value) {
      focusCentre.current = false;
      document.getElementById("wiki-map-center")?.focus();
    }
  }, [value]);

  // The canvas is measured after every change of what it holds and whenever it or a button changes size.
  useLayoutEffect(() => {
    const element = canvas.current;
    if (!element) return undefined;
    const measure = () => {
      const next = arrange(element);
      if (next) setGeometry((held) => (sameGeometry(held, next) ? held : next));
    };
    measure();
    if (typeof ResizeObserver === "undefined") return undefined;
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    element.querySelectorAll("[data-near], #wiki-map-center").forEach((e) => observer.observe(e));
    return () => observer.disconnect();
  }, [value, onPage]);

  const changePage = (delta: number) => {
    const next = shownPage + delta;
    if (next < 0 || next >= pages) return;
    setPage(next);
    announce(pageText(neighbours.length, next * PER_PAGE, neighbours.slice(next * PER_PAGE, next * PER_PAGE + PER_PAGE).length, next, pages));
  };

  const choose = (id: string) => {
    onSelect(id);
    void go(id, { focus: true });
  };

  const back = () => {
    const previous = history[history.length - 1];
    if (previous === undefined) return;
    setHistory((h) => h.slice(0, -1));
    onSelect(previous);
    void go(previous, { keepHistory: false, focus: true });
  };

  const state = read === null ? "caricamento" : read.kind !== "ok" ? read.kind : geometry ? "ok" : "disegno";

  return (
    <div ref={root} id="wiki-map-neighbourhood" data-state={state} className="flex flex-col gap-3">
      {read === null && (
        <p id="wiki-map-near-status" className="sd-type-body-medium text-on-surface">
          Lettura del vicinato in corso.
        </p>
      )}
      {read !== null && read.kind !== "ok" && (
        <p id="wiki-map-near-status" data-state={read.kind} tabIndex={-1} className="sd-type-body-medium text-on-surface">
          {read.kind === "spento" ? "Grafo spento: " : "Grafo non osservabile: "}
          {read.reason}.
        </p>
      )}
      {value && (
        <>
          <p id="wiki-map-near-legend" className="sd-type-body-small text-on-surface">
            <span aria-hidden="true">→</span> cita · <span aria-hidden="true">←</span> è citata da · <span aria-hidden="true">↔</span> entrambi. Tocca una pagina
            per portarla al centro.
          </p>
          <div
            ref={canvas}
            id="wiki-map-near-canvas"
            className="relative my-1 rounded-corner-medium border border-outline-variant bg-surface"
            style={{ height: geometry ? geometry.h : 296 }}
          >
            <svg
              aria-hidden="true"
              focusable="false"
              className="absolute inset-0 h-full w-full"
              viewBox={`0 0 ${geometry?.w ?? 1} ${geometry?.h ?? 1}`}
            >
              {geometry &&
                onPage.map((v, k) =>
                  geometry.points[k] ? (
                    <line
                      key={v.id}
                      x1={geometry.w / 2}
                      y1={geometry.h / 2}
                      x2={geometry.points[k][0]}
                      y2={geometry.points[k][1]}
                      strokeWidth={2}
                      strokeDasharray={v.o ? undefined : "6 4"}
                      className="stroke-on-surface"
                    />
                  ) : null,
                )}
            </svg>
            <div
              id="wiki-map-center"
              tabIndex={-1}
              className="absolute left-1/2 top-1/2 z-10 flex min-h-12 min-w-12 max-w-[min(7.5rem,42%)] -translate-x-1/2 -translate-y-1/2 flex-col items-center justify-center rounded-corner-medium border-4 border-on-surface bg-surface-container-high px-2 py-1 text-center text-on-surface focus-ring"
            >
              <span data-center-title className="sd-type-label-medium break-words font-bold leading-tight">
                {value.center.title}
              </span>
              <span className="sd-type-label-small break-words">{value.center.kind}</span>
            </div>
            {onPage.map((v, k) => (
              <NeighbourButton key={v.id} neighbour={v} slot={k} at={geometry?.points[k]} onChoose={choose} />
            ))}
          </div>
          <div role="group" aria-label="Pagine di vicini" className="flex flex-wrap items-center gap-2">
            <button type="button" id="wiki-map-near-prev" aria-disabled={shownPage === 0 || undefined} className={NAV_BUTTON} onClick={() => shownPage > 0 && changePage(-1)}>
              Precedenti
            </button>
            <span id="wiki-map-near-page" tabIndex={-1} className="sd-type-body-small text-on-surface">
              {pageText(neighbours.length, from, onPage.length, shownPage, pages)}
            </span>
            <button type="button" id="wiki-map-near-next" aria-disabled={shownPage >= pages - 1 || undefined} className={NAV_BUTTON} onClick={() => shownPage < pages - 1 && changePage(1)}>
              Successivi
            </button>
            <button type="button" id="wiki-map-near-back" aria-disabled={history.length === 0 || undefined} className={NAV_BUTTON} onClick={() => history.length && back()}>
              Torna alla pagina precedente
            </button>
          </div>
          {value.unresolved > 0 && (
            <p id="wiki-map-near-unresolved" className="sd-type-body-small text-on-surface">
              {value.unresolved} {value.unresolved === 1 ? "collegamento punta" : "collegamenti puntano"} a una destinazione che non esiste nel grafo: non è mostrato
              come vicino.
            </p>
          )}
        </>
      )}
    </div>
  );
}

function NeighbourButton({ neighbour, slot, at, onChoose }: { neighbour: Neighbour; slot: number; at: [number, number] | undefined; onChoose: (id: string) => void }) {
  const direction = (neighbour.o * 10 + neighbour.n) as keyof typeof ARROW;
  return (
    <button
      type="button"
      id={`wiki-map-near-${slot}`}
      data-near=""
      data-node={neighbour.id}
      data-o={neighbour.o}
      data-n={neighbour.n}
      onClick={() => onChoose(neighbour.id)}
      style={at ? { left: at[0], top: at[1] } : undefined}
      className="sd-type-label-medium absolute z-20 flex min-h-12 min-w-12 max-w-[min(8rem,40%)] -translate-x-1/2 -translate-y-1/2 items-center justify-start gap-1 rounded-corner-small border border-outline bg-surface px-2 py-1 text-on-surface state-layer focus-ring"
    >
      <span aria-hidden="true" className="font-extrabold">
        {ARROW[direction]}
      </span>
      <span className="sr-only">{VERB[direction]} </span>
      <span data-near-name className="min-w-0 break-words text-left leading-tight">
        {neighbour.title}
      </span>
    </button>
  );
}
