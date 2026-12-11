import { useSyncExternalStore } from "react";

/**
 * What other panels draw on top of the map: the pages a recorded flow lights while it plays, and the path of
 * reading of one agent. The map owns the SVG; the panels that own the data write their marks here by page
 * index and the drawing places them on the circles. Nothing is drawn for a page that is not on the map.
 */
export type Shape = "circle" | "square" | "diamond" | "triangle" | "hexagon";

export interface Mark {
  /** Stable key of the mark. */
  key: string;
  /** Index of the page in the nodes of the map. */
  node: number;
  shape: Shape;
  /** Radius in drawing units. */
  radius: number;
  /** The number written inside the shape (the flow number or the step). */
  label: number;
  /** Index of the colour (a flow number, modulo the palette). */
  tone: number;
  /** Fading level 1..3 for a lit page; 0 for a step of a path. */
  level: number;
}

export interface PathSegment {
  step: number;
  from: number;
  to: number;
}

export interface Overlay {
  lit: Mark[];
  path: { marks: Mark[]; segments: PathSegment[] };
}

const EMPTY: Overlay = { lit: [], path: { marks: [], segments: [] } };
let state: Overlay = EMPTY;
const listeners = new Set<() => void>();

function publish(next: Overlay): void {
  state = next;
  listeners.forEach((l) => l());
}

export const setLit = (lit: Mark[]): void => publish({ ...state, lit });
export const setPath = (path: Overlay["path"]): void => publish({ ...state, path });
export const clearOverlay = (): void => publish(EMPTY);

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};

export function useOverlay(): Overlay {
  return useSyncExternalStore(subscribe, () => state);
}
