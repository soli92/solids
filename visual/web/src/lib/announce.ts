/**
 * Live-region announcements. Every state transition goes through here, without moving focus, and only
 * CHANGES are announced.
 *
 * Two live regions, so one announcement never overwrites the other before it is read:
 *   - `action`:  the outcome of something the person did (a command, a channel switched on or off);
 *   - `sources`: the state of the sources and of the connection.
 *
 * A FLOW (the state of the sources changes at every read, and in a burst - the server has just restarted -
 * they go from "reading" to "not observable" one after the other) does not get one announcement per step:
 * the first goes out at once, those that arrive within `FLOW_WINDOW_MS` are collected and go out together
 * when the window ends, as one message: the last state, with the number of changes. An announcement equal to
 * the one already written does not count. Whoever acts (command outcome, change of sector) is not a flow:
 * it speaks at once.
 */
export type Region = "action" | "sources";

export const FLOW_WINDOW_MS = 15000;

/** Ids of the live regions in the page (read by tests and by assistive technology). */
export const REGION_IDS: Record<Region, string> = { action: "annuncio", sources: "annuncio-fonti" };

export interface OutcomeEntry {
  id: number;
  text: string;
  problem: boolean;
}

export interface AnnounceState {
  regions: Record<Region, string>;
  /** The last three outcomes of commands: a visible log next to the commands. */
  outcomes: OutcomeEntry[];
}

interface Flow {
  writtenMs: number;
  pending: string[];
  timer: ReturnType<typeof setTimeout> | null;
}

let state: AnnounceState = { regions: { action: "", sources: "" }, outcomes: [] };
const listeners = new Set<() => void>();
const flows = new Map<Region, Flow>();
let outcomeSeq = 0;

function update(next: AnnounceState): void {
  state = next;
  listeners.forEach((listener) => listener());
}

export const announceStore = {
  subscribe(listener: () => void): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
  getState: (): AnnounceState => state,
};

function write(region: Region, message: string): void {
  if (state.regions[region] === message) return;
  update({ ...state, regions: { ...state.regions, [region]: message } });
}

export function announce(message: string, region: Region = "action", options: { flow?: boolean } = {}): void {
  if (options.flow) announceFlow(message, region);
  else write(region, message);
}

/** What was pending is no longer true (the source came back): withdraw it, saying it later would be false. */
export function withdrawPending(region: Region): void {
  const flow = flows.get(region);
  if (flow) flow.pending.length = 0;
}

function announceFlow(message: string, region: Region): void {
  const flow = flows.get(region) ?? { writtenMs: -Infinity, pending: [], timer: null };
  flows.set(region, flow);
  const now = Date.now();
  if (flow.timer === null && now - flow.writtenMs >= FLOW_WINDOW_MS) {
    flow.writtenMs = now;
    write(region, message);
    return;
  }
  if (flow.pending[flow.pending.length - 1] !== message) flow.pending.push(message);
  if (flow.timer !== null) return;
  flow.timer = setTimeout(() => {
    flow.timer = null;
    const pending = flow.pending.splice(0);
    const last = pending[pending.length - 1];
    if (last === undefined || last === state.regions[region]) return;
    flow.writtenMs = Date.now();
    write(
      region,
      pending.length > 1
        ? `${last} Riassunto: ${pending.length} variazioni negli ultimi ${FLOW_WINDOW_MS / 1000} secondi.`
        : last,
    );
  }, Math.max(0, FLOW_WINDOW_MS - (now - flow.writtenMs)));
}

/** A command starts a new outcome: what the log said about the previous work must not look like this one's. */
export function resetOutcomes(): void {
  update({ ...state, outcomes: [] });
}

/** Adds an outcome (the last three stay); an identical consecutive one is not repeated. */
export function reportOutcome(text: string, problem = false): void {
  const last = state.outcomes[state.outcomes.length - 1];
  if (last && last.text === text) return;
  outcomeSeq += 1;
  update({ ...state, outcomes: [...state.outcomes, { id: outcomeSeq, text, problem }].slice(-3) });
}
