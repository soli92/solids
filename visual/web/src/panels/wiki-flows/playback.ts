import type { SessionFlow } from "@/panels/agent-flow/reading";

/** Playback length on screen, whatever the recorded time. */
export const PLAYBACK_MS = 16000;
export const TICK_MS = 120;
/** A flow list shows its last flows; «Mostra tutti» shows the rest. */
export const VISIBLE_FLOWS = 8;

export interface PageRead {
  page: string;
  ts?: string | null;
}

export interface FlowAgent {
  task_id?: string;
  agent?: string | null;
  launched_ts?: string | null;
  finished_ts?: string | null;
  wiki_pages?: string[];
  readings?: PageRead[];
}

/** A recorded flow as the event store gives it (agents may name their own pages). */
export interface Flow extends Omit<SessionFlow, "agents"> {
  agents?: FlowAgent[];
  wiki_pages?: string[];
}

export interface Touch {
  flow: number;
  node: number;
  /** Seconds from the start of the playback clock. */
  t: number;
}

export interface Timeline {
  touches: Touch[];
  /** Length of the recorded time on the playback clock, in seconds. */
  length: number;
  /** A page stays lit this many seconds after its last touch. */
  window: number;
  /** Pages the flows name that the map does not draw. */
  notOnMap: number;
}

export interface Lit {
  flow: number;
  node: number;
  /** Fading level: 3 just touched, 1 about to go out. */
  level: number;
}

const seconds = (ts: string | null | undefined): number => (ts ? Date.parse(ts) / 1000 : Number.NaN);

/**
 * The touches of the flows on the pages of the map. A flow lights a page only if it names it: the collector says
 * the pages per flow, not per agent, so the touches fall at the start and at the end of the flow; when an agent
 * declares its own pages they count at its launch and at its end. The clock starts a moment BEFORE the first
 * event, so nothing is lit at the start.
 */
export function buildTimeline(flows: Flow[], nodeIds: string[]): Timeline {
  const index = new Map(nodeIds.map((id, i) => [id, i]));
  const times: number[] = [];
  for (const f of flows) {
    for (const a of f.agents ?? []) {
      for (const ts of [a.launched_ts, a.finished_ts]) {
        const t = seconds(ts);
        if (!Number.isNaN(t)) times.push(t);
      }
    }
  }
  const first = times.length ? Math.min(...times) : 0;
  const recorded = times.length ? Math.max(...times) - first : 0;
  const zero = first - Math.max(1, recorded * 0.02);
  const length = Math.max(1, recorded + (first - zero));
  const touches: Touch[] = [];
  let notOnMap = 0;
  flows.forEach((f, flow) => {
    const named = new Set(f.wiki_pages ?? []);
    named.forEach((p) => {
      if (!index.has(p)) notOnMap += 1;
    });
    const touch = (ts: string | null | undefined, pages: string[]) => {
      const t = seconds(ts);
      if (Number.isNaN(t)) return;
      for (const p of pages) if (index.has(p)) touches.push({ flow, node: index.get(p)!, t: t - zero });
    };
    const own = (f.agents ?? []).filter((a) => Array.isArray(a.wiki_pages));
    if (own.length) {
      for (const a of own) {
        touch(a.launched_ts, a.wiki_pages!);
        touch(a.finished_ts, a.wiki_pages!);
      }
    } else {
      touch(f.start_ts, [...named]);
      touch(f.end_ts, [...named]);
    }
  });
  touches.sort((a, b) => a.t - b.t);
  return { touches, length, window: length / 3, notOnMap };
}

/** The pages lit at playback time `at`: per flow and page, the last touch inside the window. */
export function litAt(timeline: Timeline, at: number): Lit[] {
  const last = new Map<string, { flow: number; node: number; age: number }>();
  for (const t of timeline.touches) {
    if (t.t > at || at - t.t >= timeline.window) continue;
    last.set(`${t.flow}:${t.node}`, { flow: t.flow, node: t.node, age: at - t.t });
  }
  return [...last.values()].map((r) => ({
    flow: r.flow,
    node: r.node,
    level: r.age < timeline.window / 3 ? 3 : r.age < (timeline.window * 2) / 3 ? 2 : 1,
  }));
}

export function playbackDuration(s: number | null | undefined): string {
  if (s === null || s === undefined) return "in corso";
  if (s < 60) return `${Math.round(s * 10) / 10} s`;
  if (s < 3600) return `${Math.round(s / 6) / 10} min`;
  return `${Math.round(s / 360) / 10} h`;
}
