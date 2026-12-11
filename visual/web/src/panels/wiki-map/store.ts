import { useEffect, useSyncExternalStore } from "react";
import type { ChannelStatus } from "@/lib/channel-types";
import { computeLayout, type Layout } from "./layout";
import type { MapPayload } from "./types";

/**
 * The wiki graph is NOT part of the SSE state: reading it costs a read of the whole corpus on the server.
 * It is fetched from `GET /api/grafo/mappa`, outside any component so it survives a change of sector
 * (which unmounts the panel) and is not read again when the panel comes back.
 *
 * When it is read:
 *   - once, when the panel first appears;
 *   - again after 5 minutes (`REREAD_MS`): the corpus changes slowly, the server also caches by fingerprint;
 *   - again when asked (`invalidate()`): the channel came back after being away, so what is shown may be old;
 *   - when the last answer was not `ok` (switched off, not observable), at most every `RETRY_MS`: the
 *     capability or the source can change, but never a tight loop.
 * Two reads never overlap. An answer equal to the one held (same status, same `read_at`, same reason) keeps
 * the layout: the drawing is not redone.
 */
export const REREAD_MS = 5 * 60 * 1000;
export const RETRY_MS = 15 * 1000;

export interface MapState {
  payload: MapPayload | null;
  /** The layout of `payload.nodes`; `null` while it is computed (or when there is nothing to draw). */
  layout: Layout | null;
  /** A read is in flight. */
  loading: boolean;
  /** Local instant the first read of this wait started (for «da N s»); 0 when not waiting. */
  waitingSinceMs: number;
  /** Local instant the held payload was received. */
  receivedAtMs: number;
}

let state: MapState = { payload: null, layout: null, loading: false, waitingSinceMs: 0, receivedAtMs: 0 };
const listeners = new Set<() => void>();
let lastAttemptMs = 0;
let invalidated = false;
let layoutKey = "";
let layoutToken = 0;
let seenConnected = false;
let away = false;

function set(next: Partial<MapState>): void {
  state = { ...state, ...next };
  listeners.forEach((l) => l());
}

const keyOf = (p: MapPayload): string => `${p.status}|${p.read_at ?? ""}|${p.reason ?? ""}`;

function failure(reason: string): MapPayload {
  return { status: "non osservabile", observable: false, reason, source: "/api/grafo/mappa" };
}

async function layOut(payload: MapPayload): Promise<void> {
  const token = ++layoutToken;
  const nodes = payload.nodes ?? [];
  const layout = await computeLayout(nodes.length, payload.edges ?? [], () => token === layoutToken);
  if (layout && token === layoutToken) set({ layout });
}

/** One read of the map. Never throws: a failure is itself an answer, «non osservabile» with its reason. */
export async function readMap(): Promise<void> {
  if (state.loading) return;
  lastAttemptMs = Date.now();
  invalidated = false;
  set({ loading: true, waitingSinceMs: state.payload ? 0 : state.waitingSinceMs || Date.now() });
  let payload: MapPayload;
  try {
    const response = await fetch("/api/grafo/mappa", { method: "GET", cache: "no-store" });
    let body: MapPayload | null = null;
    try {
      body = (await response.json()) as MapPayload;
    } catch {
      /* body is not JSON */
    }
    payload = !response.ok || !body ? failure(`la mappa non risponde (HTTP ${response.status})`) : body;
  } catch (problem) {
    payload = failure(`la mappa non è raggiungibile: ${problem instanceof Error ? problem.message : String(problem)}`);
  }
  const key = keyOf(payload);
  const drawable = payload.status === "ok" && Array.isArray(payload.nodes);
  const same = key === layoutKey;
  const nextPayload = drawable || payload.status !== "ok" ? payload : failure("la risposta non porta le pagine");
  if (!same) layoutKey = key;
  set({
    payload: nextPayload,
    layout: same ? state.layout : null,
    loading: false,
    waitingSinceMs: 0,
    receivedAtMs: Date.now(),
  });
  if (!same && drawable) void layOut(payload);
}

/** Marks what is held as possibly old: the next check reads again. */
export function invalidate(): void {
  invalidated = true;
}

/** Decides whether to read now. Cheap: called at every tick of the local clock. */
export function readIfDue(nowMs: number): void {
  if (state.loading) return;
  const since = nowMs - lastAttemptMs;
  const p = state.payload;
  if (!p || invalidated || since >= (p.status === "ok" ? REREAD_MS : RETRY_MS)) void readMap();
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};

/**
 * The map, read once and again as described above. `nowMs` is the local clock of the channel (ticks once a
 * second); a channel that comes back after being away invalidates what is held.
 */
export function useWikiMap(nowMs: number, channelStatus: ChannelStatus): MapState {
  const snapshot = useSyncExternalStore(subscribe, () => state);
  useEffect(() => {
    if (channelStatus === "connesso") {
      // The first connection is not a return: only coming back after having been connected invalidates.
      if (seenConnected && away) invalidate();
      seenConnected = true;
      away = false;
    } else if (seenConnected) {
      away = true;
    }
  }, [channelStatus]);
  useEffect(() => {
    readIfDue(nowMs);
  }, [nowMs]);
  return snapshot;
}
