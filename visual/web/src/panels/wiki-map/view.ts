import { HEIGHT, WIDTH } from "./layout";

/** The visible window on the drawing, in drawing units (what the SVG `viewBox` says). */
export interface View {
  x: number;
  y: number;
  w: number;
  h: number;
}

export const FULL_VIEW: View = { x: 0, y: 0, w: WIDTH, h: HEIGHT };
export const ZOOM_STEP = 1.25;
const PAN_STEP = 0.2; // a move is 20 % of the visible width
const MIN_WIDTH = 160;

const round1 = (n: number): number => Math.round(n * 10) / 10;

/** Keeps the window inside the drawing and at the proportions of the drawing. */
export function clampView(v: View): View {
  const w = Math.max(MIN_WIDTH, Math.min(WIDTH, v.w));
  const h = w * (HEIGHT / WIDTH);
  return {
    x: round1(Math.max(0, Math.min(WIDTH - w, v.x))),
    y: round1(Math.max(0, Math.min(HEIGHT - h, v.y))),
    w: round1(w),
    h: round1(h),
  };
}

/** Zoom by `factor` around a point (the centre when none is given). */
export function zoomView(v: View, factor: number, cx = v.x + v.w / 2, cy = v.y + v.h / 2): View {
  const w = Math.max(MIN_WIDTH, Math.min(WIDTH, v.w / factor));
  const k = w / v.w;
  return clampView({ x: cx - (cx - v.x) * k, y: cy - (cy - v.y) * k, w, h: v.h });
}

export type Direction = "l" | "r" | "u" | "d";

export function panView(v: View, direction: Direction): View {
  const step = v.w * PAN_STEP;
  const dx = direction === "l" ? -step : direction === "r" ? step : 0;
  const dy = direction === "u" ? -step : direction === "d" ? step : 0;
  return clampView({ ...v, x: v.x + dx, y: v.y + dy });
}

export const serializeView = (v: View): string => `${v.x} ${v.y} ${v.w} ${v.h}`;

/** The kept text of a view, or the whole drawing when there is none (or it is not four numbers). */
export function parseView(text: string): View {
  const parts = text.split(" ").map(Number);
  if (parts.length !== 4 || parts.some((n) => !Number.isFinite(n))) return FULL_VIEW;
  return clampView({ x: parts[0], y: parts[1], w: parts[2], h: parts[3] });
}
