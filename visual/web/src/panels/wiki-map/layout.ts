/**
 * Deterministic layout of the wiki map: Fruchterman-Reingold seeded on a golden-angle spiral (no random
 * number), linear cooling. Pages without a link have no force to hold them: they sit in a row at the bottom
 * so they do not widen the drawing of the linked ones.
 *
 * The computation is sliced: it works for a time budget, then yields to the event loop, so a graph of a few
 * hundred nodes never holds the main thread (and with it the data channel and the focus) for a whole
 * layout. Slicing does not change the result: the same input gives the same drawing.
 */
export const WIDTH = 1000;
export const HEIGHT = 620;
const ISOLATED_BAND = 56;
const SLICE_BUDGET_MS = 8;

export interface Layout {
  x: number[];
  y: number[];
  /** Edges leaving / entering each node: `[source, target]` pairs. */
  outgoing: number[][][];
  incoming: number[][][];
  degree: number[];
  /** Wall clock from start to end, yields included: what the person waited. */
  elapsedMs: number;
  /** Time actually spent computing, yields excluded. */
  busyMs: number;
  /** Longest stretch the main thread was held in one go. */
  longestSliceMs: number;
  slices: number;
}

const round1 = (v: number): number => Math.round(v * 10) / 10;

/** Gives the main thread back without the 4 ms clamp of nested timers. */
function yieldToEventLoop(): Promise<void> {
  return new Promise((resolve) => {
    const channel = new MessageChannel();
    channel.port1.onmessage = () => {
      channel.port1.close();
      resolve();
    };
    channel.port2.postMessage(null);
  });
}

/** Resolves `null` when `isCurrent()` turned false while the layout was running (a newer payload replaced it). */
export async function computeLayout(
  count: number,
  edges: number[][],
  isCurrent: () => boolean = () => true,
): Promise<Layout | null> {
  const started = performance.now();
  let busyMs = 0;
  let longestSliceMs = 0;
  let slices = 0;
  const outgoing: number[][][] = Array.from({ length: count }, () => []);
  const incoming: number[][][] = Array.from({ length: count }, () => []);
  for (const e of edges) {
    outgoing[e[0]].push([e[0], e[1]]);
    incoming[e[1]].push([e[0], e[1]]);
  }
  const degree = outgoing.map((out, i) => out.length + incoming[i].length);

  const linked: number[] = [];
  const isolated: number[] = [];
  for (let i = 0; i < count; i++) (degree[i] > 0 ? linked : isolated).push(i);
  const m = linked.length;
  const height = HEIGHT - (isolated.length ? ISOLATED_BAND : 0);
  const slot = new Map(linked.map((node, p) => [node, p]));
  const px = new Float64Array(m);
  const py = new Float64Array(m);
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let p = 0; p < m; p++) {
    const r = Math.sqrt((p + 0.5) / m);
    px[p] = WIDTH / 2 + r * WIDTH * 0.45 * Math.cos(p * golden);
    py[p] = height / 2 + r * height * 0.45 * Math.sin(p * golden);
  }

  if (m > 1) {
    const net = edges.filter((e) => e[0] !== e[1]).map((e) => [slot.get(e[0]) as number, slot.get(e[1]) as number]);
    const k = Math.sqrt((WIDTH * height) / m) * 1.1;
    const rounds = m <= 400 ? 250 : m <= 1200 ? 120 : 60;
    const dx = new Float64Array(m);
    const dy = new Float64Array(m);
    let round = 0;
    while (round < rounds) {
      const sliceStart = performance.now();
      do {
        const t = (WIDTH / 10) * (1 - round / rounds) + 0.5;
        dx.fill(0);
        dy.fill(0);
        for (let i = 0; i < m; i++) {
          for (let j = i + 1; j < m; j++) {
            let ex = px[i] - px[j];
            let ey = py[i] - py[j];
            let d2 = ex * ex + ey * ey;
            if (d2 < 0.01) {
              ex = ((i * 7 + j) % 5) - 2 + 0.1;
              ey = ((i + j * 3) % 5) - 2 + 0.1;
              d2 = ex * ex + ey * ey;
            }
            const f = (k * k) / d2;
            dx[i] += ex * f;
            dy[i] += ey * f;
            dx[j] -= ex * f;
            dy[j] -= ey * f;
          }
        }
        for (const [a, b] of net) {
          const ex = px[a] - px[b];
          const ey = py[a] - py[b];
          const d = Math.sqrt(ex * ex + ey * ey) || 0.1;
          const f = d / k;
          dx[a] -= ex * f;
          dy[a] -= ey * f;
          dx[b] += ex * f;
          dy[b] += ey * f;
        }
        for (let i = 0; i < m; i++) {
          dx[i] += (WIDTH / 2 - px[i]) * 0.02;
          dy[i] += (height / 2 - py[i]) * 0.02;
          const d = Math.sqrt(dx[i] * dx[i] + dy[i] * dy[i]) || 1;
          const s = Math.min(d, t) / d;
          px[i] = Math.max(8, Math.min(WIDTH - 8, px[i] + dx[i] * s));
          py[i] = Math.max(8, Math.min(height - 8, py[i] + dy[i] * s));
        }
        round += 1;
      } while (round < rounds && performance.now() - sliceStart < SLICE_BUDGET_MS);
      const sliceMs = performance.now() - sliceStart;
      busyMs += sliceMs;
      longestSliceMs = Math.max(longestSliceMs, sliceMs);
      slices += 1;
      if (round < rounds) {
        await yieldToEventLoop();
        if (!isCurrent()) return null;
      }
    }
    let x0 = Infinity;
    let x1 = -Infinity;
    let y0 = Infinity;
    let y1 = -Infinity;
    for (let i = 0; i < m; i++) {
      x0 = Math.min(x0, px[i]);
      x1 = Math.max(x1, px[i]);
      y0 = Math.min(y0, py[i]);
      y1 = Math.max(y1, py[i]);
    }
    const sx = (WIDTH - 60) / (x1 - x0 || 1);
    const sy = (height - 60) / (y1 - y0 || 1);
    for (let i = 0; i < m; i++) {
      px[i] = 30 + (px[i] - x0) * sx;
      py[i] = 30 + (py[i] - y0) * sy;
    }
  }

  const x = new Array<number>(count).fill(0);
  const y = new Array<number>(count).fill(0);
  linked.forEach((node, p) => {
    x[node] = round1(px[p]);
    y[node] = round1(py[p]);
  });
  const columns = Math.max(1, Math.floor((WIDTH - 60) / 16));
  isolated.forEach((node, p) => {
    x[node] = round1(30 + (p % columns) * 16);
    y[node] = round1(HEIGHT - ISOLATED_BAND + 20 + Math.floor(p / columns) * 16);
  });
  return { x, y, outgoing, incoming, degree, elapsedMs: performance.now() - started, busyMs, longestSliceMs, slices };
}
