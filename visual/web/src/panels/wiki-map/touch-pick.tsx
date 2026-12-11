import { useEffect, useRef } from "react";
import type { Layout } from "./layout";
import type { MapNode } from "./types";

/** With a coarse pointer a touch picks the nearest page within this many screen pixels (a 44 px circle). */
export const TOUCH_RADIUS_PX = 22;
/** At most this many pages are offered when several are under the finger. */
export const MAX_CANDIDATES = 8;

/** Whether a pointer is a finger or a pen, or the device has no precise pointer at all. */
export const isCoarse = (e: { pointerType: string }): boolean =>
  e.pointerType === "touch" || e.pointerType === "pen" || window.matchMedia("(pointer: coarse)").matches;

/**
 * Pages within `radius` screen pixels of (x, y), nearest first. The position of each point comes from the
 * real transform of the SVG (view box and zoom included), not from the circle: the circles are a few pixels wide.
 */
export function pagesNear(svg: SVGSVGElement, layout: Layout, x: number, y: number, radius: number): number[] {
  const m = svg.getScreenCTM();
  if (!m) return [];
  const found: [number, number][] = [];
  for (let i = 0; i < layout.x.length; i += 1) {
    const sx = m.a * layout.x[i] + m.c * layout.y[i] + m.e;
    const sy = m.b * layout.x[i] + m.d * layout.y[i] + m.f;
    const distance = Math.hypot(sx - x, sy - y);
    if (distance <= radius) found.push([i, distance]);
  }
  return found.sort((a, b) => a[1] - b[1] || a[0] - b[0]).map((f) => f[0]);
}

/** What is under the finger: `null` when nothing was touched yet (the list is not shown). */
export type Candidates = number[] | null;

/**
 * The pages under the finger as buttons of at least 48 px, or the way out when there are none. The first
 * button takes focus when the list opens; `Esc` closes it and gives focus back to the drawing.
 */
export function CandidateList({
  candidates,
  nodes,
  onPick,
  onClose,
}: {
  candidates: Candidates;
  nodes: MapNode[];
  onPick: (index: number) => void;
  onClose: () => void;
}) {
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (candidates && candidates.length) list.current?.querySelector<HTMLButtonElement>("button")?.focus();
  }, [candidates]);
  const shown = candidates ? candidates.slice(0, MAX_CANDIDATES) : [];
  const title =
    candidates && candidates.length > MAX_CANDIDATES
      ? `${candidates.length} pagine sotto il dito: ecco le ${MAX_CANDIDATES} più vicine. Ingrandisci per vedere le altre.`
      : `${candidates?.length ?? 0} pagine sotto il dito. Scegline una.`;
  return (
    <div
      ref={list}
      id="wiki-map-candidates"
      role="group"
      aria-labelledby={candidates && candidates.length ? "wiki-map-candidates-title" : undefined}
      hidden={candidates === null}
      onKeyDown={(e) => {
        if (e.key !== "Escape") return;
        e.stopPropagation();
        onClose();
      }}
      className="flex flex-col gap-2 rounded-corner-small border border-outline-variant bg-surface-container px-3 py-2 text-on-surface"
    >
      {candidates !== null && !candidates.length && (
        <p role="status" className="sd-type-body-medium">
          Nessuna pagina sotto il dito. Ingrandisci con + e riprova, oppure cerca la pagina per nome.
        </p>
      )}
      {candidates !== null && candidates.length > 0 && (
        <>
          <p id="wiki-map-candidates-title" className="sd-type-body-medium font-bold">
            {title}
          </p>
          <ul className="flex flex-col gap-1">
            {shown.map((k) => (
              <li key={nodes[k].id}>
                <button
                  type="button"
                  data-candidate={k}
                  className="sd-type-body-medium min-h-12 w-full rounded-corner-small border border-outline px-3 text-left text-on-surface state-layer focus-ring"
                  onClick={() => onPick(k)}
                >
                  {nodes[k].title}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
