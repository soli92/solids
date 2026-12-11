import { ageSeconds } from "@/lib/age";
import type { HeldPanel, Reading } from "@/lib/channel-types";
import { sourceStatus } from "@/lib/source-status";

/** What the flow shows when no reading says otherwise. */
export const EVENT_SOURCE = "registro degli eventi";
export const SCOPE_SENTENCE =
  "lanci meno terminati, letti dal registro degli eventi di questa factory (non vede altre sessioni né i loro gate)";
/** How many rows a group shows before «Mostra tutti». */
export const BLOCK = 5;

export interface FlowNode {
  id: string;
  agent?: string | null;
  status?: string | null;
  in_progress?: boolean;
  ts?: string | null;
}
export interface FlowArc {
  from: string;
  to: string;
  parent_in_log?: boolean;
  ts?: string | null;
}
export interface SessionAgent {
  task_id: string;
  agent?: string | null;
  outcome?: string;
  launched_ts?: string | null;
  finished_ts?: string | null;
  duration_seconds?: number | null;
}
export interface SessionFlow {
  session: string;
  sequence?: (string | null)[];
  agents?: SessionAgent[];
  start_ts?: string | null;
  end_ts?: string | null;
  duration_seconds?: number | null;
  outcome?: string;
  wiki_pages?: string[];
  wiki_note?: string | null;
}
export interface RunningAgent {
  task_id: string;
  agent: string;
  session?: string;
  status: "in_corso" | "senza_notizie" | "finito" | string;
  seconds?: number;
  silence_seconds?: number;
  readings?: unknown[];
}

/** One source of the flow: the server panel, the reading that carries the data and why it may be unreadable. */
export interface Source<T> {
  /** `loading`: nothing received yet; `ok`; `off` switched off by configuration; `absent` unreadable (with `reason`). */
  state: "loading" | "ok" | "off" | "absent";
  reason: string | null;
  items: T[];
  panel: HeldPanel | null;
  reading: Reading | null;
  /** Text shown while empty. */
  emptyLabel: string | null;
}

const asArray = <T,>(value: unknown): T[] => (Array.isArray(value) ? (value as T[]) : []);

function find(panels: HeldPanel[], key: string): HeldPanel | null {
  return panels.find((p) => p.key === key) ?? null;
}

/**
 * When the source cannot be read the collector returns ONE unavailable reading keyed with the panel key,
 * not one per datum: it stands for each of them, with its reason.
 */
function pick(panel: HeldPanel, key: string): Reading | null {
  const readings = panel.readings ?? [];
  return readings.find((r) => r.key === key) ?? readings.find((r) => r.key === panel.key && r.available === false) ?? null;
}

const SWITCHED_OFF = /^spenta/;

export function readSource<T>(panels: HeldPanel[], panelKey: string, readingKey: string, settled: boolean): Source<T> {
  const panel = find(panels, panelKey);
  const none = { items: [] as T[], panel, reading: null, emptyLabel: null };
  if (!panel) {
    return settled
      ? { ...none, state: "absent", reason: "la plancia non ha servito questa lettura" }
      : { ...none, state: "loading", reason: null };
  }
  if (sourceStatus(panel) === "in-lettura") return { ...none, state: "loading", reason: null };
  const reading = pick(panel, readingKey);
  const detail = (reading?.detail ?? {}) as { status?: string };
  if (panel.disabled === true || detail.status === "spenta" || SWITCHED_OFF.test(reading?.reason ?? "")) {
    return { ...none, reading, state: "off", reason: reading?.reason ?? "spenta da configurazione" };
  }
  if (!reading) return { ...none, state: panel.loading ? "loading" : "absent", reason: panel.loading ? null : "lettura assente dalla risposta" };
  if (reading.available === false) {
    return { ...none, reading, state: "absent", reason: reading.reason || "ragione non dichiarata" };
  }
  return { state: "ok", reason: null, items: asArray<T>(reading.value), panel, reading, emptyLabel: reading.empty_label ?? null };
}

export function parseTs(text: string | null | undefined): number | null {
  if (!text) return null;
  const t = Date.parse(text);
  return Number.isNaN(t) ? null : t;
}

/**
 * Age of an event: the age of the newest datum (computed by the server) plus the distance between that
 * instant and the event's own, plus the time since the message arrived. No event date, no age.
 */
export function eventAge(ts: string | null | undefined, newestMs: number | null, source: Source<unknown>, nowMs: number): number | null {
  const t = parseTs(ts);
  const declared = source.reading?.data_age_seconds;
  if (t === null || newestMs === null || typeof declared !== "number" || !source.panel) return null;
  return ageSeconds(declared + (newestMs - t) / 1000, source.panel.receivedAtMs, nowMs);
}

export function newestTs(items: { ts?: string | null }[]): number | null {
  const all = items.map((i) => parseTs(i.ts)).filter((t): t is number => t !== null);
  return all.length ? Math.max(...all) : null;
}

/** Stable DOM id for a group key (text may carry spaces and colons). */
export function slug(key: string): string {
  let hash = 0;
  for (const ch of key) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return `${key.replace(/[^\w-]/g, "_").slice(0, 40)}-${hash.toString(36)}`;
}

/** «1 min 05 s» style duration, from whole seconds. */
export function duration(seconds: number | null | undefined): string {
  if (typeof seconds !== "number") return "non osservabile";
  const s = Math.round(seconds);
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} min ${String(s % 60).padStart(2, "0")} s`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min`;
}

// The event store writes English state codes; the page writes them in Italian. A state outside the list stays as written.
const STATE_WORDS: Record<string, string> = { finished: "finito", aborted: "interrotto", blocked: "bloccato" };
export const stateWord = (status: string): string => STATE_WORDS[status] ?? status;
export const OUTCOME_WORDS: Record<string, string> = { in_corso: "in corso", finished: "finito", aborted: "interrotto" };
export const RUNNING_WORDS: Record<string, string> = { in_corso: "in corso", senza_notizie: "senza notizie", finito: "finito" };
