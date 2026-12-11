import { HEIGHT, WIDTH } from "./layout";

export interface Label {
  text: string;
  x: number;
  y: number;
  /** Leader line from the node to the label when the label could not sit next to it. */
  lead: { x1: number; y1: number; x2: number; y2: number } | null;
}

export type Box = [number, number, number, number];

const DIRECTIONS: [number, number][] = [
  [1, 0], [-1, 0], [0, -1], [0, 1], [0.7, -0.7], [0.7, 0.7], [-0.7, -0.7], [-0.7, 0.7],
];

const fits = (taken: Box[], x: number, y: number, w: number, h: number): boolean => {
  for (const o of taken) if (x < o[0] + o[2] && x + w > o[0] && y < o[1] + o[3] && y + h > o[1]) return false;
  return x >= 0 && x + w <= WIDTH && y >= 8 && y + h <= HEIGHT;
};

export const shorten = (t: string): string => (t.length > 28 ? `${t.slice(0, 27)}…` : t);

/** A label next to the node, in the first free spot among the labels already placed; `null` when none is free. */
export function placeLabel(taken: Box[], cx: number, cy: number, radius: number, text: string): Label | null {
  const w = text.length * 5.7 + 6;
  const h = 13;
  let found: { x: number; y: number; dist: number } | null = null;
  for (let dist = 0; dist <= 60 && !found; dist += 15) {
    for (const [dx, dy] of DIRECTIONS) {
      const px = cx + dx * (radius + 4 + dist);
      const py = cy + dy * (radius + 4 + dist);
      const x = dx > 0.3 ? px : dx < -0.3 ? px - w : px - w / 2;
      const y = dy > 0.3 ? py : dy < -0.3 ? py - h : py - h / 2;
      if (fits(taken, x, y, w, h)) {
        found = { x, y, dist };
        break;
      }
    }
  }
  if (!found) return null;
  taken.push([found.x, found.y, w, h]);
  const tx = found.x + w / 2;
  return {
    text,
    x: tx,
    y: found.y + h - 3,
    lead: found.dist > 0 ? { x1: cx, y1: cy, x2: tx, y2: found.y + h / 2 } : null,
  };
}
