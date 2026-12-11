// Structure of the report: from the composer's plan and the facts, the blocks to draw.
//
// No DOM and no network. It writes no text of its own: the facts arrive by `id` and stay as they were; frames and
// links are the plan's; the aggregates and the scope phrases are the constants of `rules.ts`. An `id` that is not
// a fact, a known aggregate or the maximum severity is an error, never an invented node.
// Imports are relative and extensionless so the module can also be run by Node as it is.

import {
  INFO_NOTE,
  agentsRunning,
  countsPerLevel,
  factDescriptor,
  isDisabled,
  maxSeverity,
  severityWord,
} from "./rules";
import type { ChannelNotice, Descriptor, Fact, FactsPayload } from "./types";

export const BY_DEPARTMENT = "per_reparto";
export const BY_SEVERITY = "per_gravita";
export const MAX_SEVERITY_ID = "gravita_massima";
/** Keys of `plan.plans`: the values of `plan.grouping` stay as the server writes them. */
const PLAN_KEY: Record<string, string> = { [BY_DEPARTMENT]: "by_department", [BY_SEVERITY]: "by_severity" };

/** The levels one can filter on: those that have a group of their own under «In testa». Broken sources all sit at the head. */
export const FILTERABLE = ["errore", "avviso", "info"];

/** The severity of a node with no level (an agent count) is `info`: the default. */
const sevOf = (severity: string | null | undefined): string => severity || "info";

/** The value of a reading, verbatim: only when scalar (a list or an object is not summed up in a number). */
const scalar = (v: unknown): boolean => (typeof v === "number" || typeof v === "string") && v !== "";

export interface ReportNode {
  id: string;
  text: string;
  sev: string;
  word: string;
  negative: boolean;
  /** A negative keeps the level it names as neutral text. */
  level: string | null;
  value: string | null;
  unit: string | null;
  source: string | null;
  ageS: number | null;
  warning: string | null;
  scope: string | null;
  aggregate: boolean;
  filterable: string | null;
  /** A capability switched off by configuration: a choice, drawn without the look of a fault. */
  disabled: boolean;
}

export interface ReportEntry {
  link: string | null;
  node: ReportNode;
}

export interface ReportBlock {
  type: string;
  frame: string | null;
  list: string | null;
  closed: boolean;
  department: string | null;
  level: string | null;
  entries: ReportEntry[];
}

export interface ReportStructure {
  grouping: string;
  filter: string | null;
  blocks: ReportBlock[];
  infoNote: string;
}

function factNode(f: Fact): ReportNode {
  const d = factDescriptor(f);
  const negative = Boolean(f.negative);
  return {
    id: d.id,
    text: d.text,
    sev: sevOf(d.severity),
    // A negative (count zero) does not carry the severity of the level it names: no severity word, the level stays
    // as neutral text (`level`).
    word: negative ? "" : d.word,
    negative,
    level: negative && f.level ? String(f.level).toLowerCase() : null,
    value: scalar(f.value) ? String(f.value) : null,
    unit: f.unit || null,
    source: f.source === undefined ? null : f.source,
    ageS: f.age_s === undefined ? null : f.age_s,
    warning: d.warning,
    scope: d.scope,
    aggregate: false,
    filterable: null,
    disabled: isDisabled(f),
  };
}

/** An aggregate of `rules.ts`: no source of its own, so no age. */
function aggregateNode(d: Descriptor): ReportNode {
  return {
    id: d.id,
    text: d.text,
    sev: sevOf(d.severity),
    word: severityWord({ severity: d.severity }),
    negative: false,
    level: null,
    value: null,
    unit: null,
    source: null,
    ageS: null,
    warning: d.warning || null,
    scope: d.scope || null,
    aggregate: true,
    // the level of a per-level count: the report can be filtered on it
    filterable: d.level && FILTERABLE.includes(d.level) ? d.level : null,
    disabled: false,
  };
}

// ── The updates channel, as the browser sees it ─────────────────────────────
// The server cannot see the client's EventSource fall: the true state is the channel's. The fall becomes a fact of
// the report with its source («canale del browser») and its age (how long the channel has not been connected),
// promoted to the head with the composer's rule («every source not observable and the fall of the channel»). The
// reconnection of the start, before any message, is not a fall: the facts have just been read.
export const CHANNEL_ID = "canale:browser";
export const CHANNEL_SOURCE = "canale del browser (EventSource /api/eventi)";
const CHANNEL_VALUE: Record<string, string> = { caduto: "caduto", riconnessione: "riconnessione in corso" };
const SEVERITY_SCALE = ["info", "avviso", "errore"];

export interface ChannelState {
  state: string;
  sinceS: number;
  /** True once the channel was connected at least once: only then a reconnection is a fall. */
  everConnected: boolean;
}

export function channelToDeclare(channel: ChannelState | null | undefined): boolean {
  if (!channel || channel.state === "connesso") return false;
  return channel.state === "caduto" || channel.everConnected;
}

/**
 * The payload with the channel's fact and its promotion to the head in the two plans. Pure: it does not modify
 * `payload`. `warning` is the phrase every other fact carries while the channel is not connected.
 */
export function withChannel(payload: FactsPayload, channel: ChannelState, warning: string | null): FactsPayload {
  if (!payload || !channelToDeclare(channel)) return payload;
  const fallen = channel.state === "caduto";
  const fact: Fact = {
    id: CHANNEL_ID,
    kind: "canale",
    text: "Canale degli aggiornamenti",
    value: CHANNEL_VALUE[channel.state],
    unit: null,
    severity: fallen ? "non_osservabile" : "avviso",
    source: CHANNEL_SOURCE,
    age_s: channel.sinceS,
    data_age_s: null,
    status: channel.state,
    stale: null,
    negative: false,
  };
  const plans: FactsPayload["plan"]["plans"] = {};
  for (const [name, p] of Object.entries(payload.plan?.plans ?? {})) {
    plans[name] = {
      ...p,
      blocks: (p.blocks ?? []).map((b, i) =>
        i === 0 && b.type === "testa" ? { ...b, entries: [...(b.entries ?? []), { link: null, fact: CHANNEL_ID }] } : b,
      ),
    };
  }
  // `max_severity` follows the facts: the warning of the reconnection raises it, the `non_osservabile` of the fall
  // does not (it is off the scale, as in `maxSeverity()`).
  const declared = SEVERITY_SCALE.includes(payload.max_severity ?? "") ? (payload.max_severity as string) : "info";
  const highest =
    SEVERITY_SCALE.indexOf(fact.severity) > SEVERITY_SCALE.indexOf(declared) ? fact.severity : payload.max_severity;
  const notice: ChannelNotice = { state: channel.state, sinceS: channel.sinceS, warning, id: CHANNEL_ID };
  return {
    ...payload,
    max_severity: highest,
    facts: [...payload.facts, fact],
    unobservable: fallen ? [...(payload.unobservable ?? []), CHANNEL_ID] : payload.unobservable,
    plan: { ...payload.plan, plans },
    channelNotice: notice,
  };
}

interface PanelLike {
  key: string;
  readings?: { key?: string; available?: boolean; value?: unknown }[];
}

/**
 * The running-agent count from the reading `flusso.in_corso` of the `flusso` panel. Reading absent or not
 * available: `unreadable`, and the descriptor says «non osservabile».
 */
export function agentsFromPanels(panels: PanelLike[] | null | undefined): { agents: number | null; unreadable: boolean } {
  const panel = (panels ?? []).find((p) => p.key === "flusso");
  const reading = panel?.readings?.find((r) => r.key === "flusso.in_corso");
  if (!reading || !reading.available || !Number.isInteger(reading.value)) {
    return { agents: null, unreadable: true };
  }
  return { agents: reading.value as number, unreadable: false };
}

function findNode(
  id: string,
  payload: FactsPayload,
  byId: Map<string, Fact>,
  aggregates: Map<string, ReportNode>,
): ReportNode {
  if (id === MAX_SEVERITY_ID) return aggregateNode(maxSeverity(payload));
  const fact = byId.get(id);
  if (fact) return factNode(fact);
  const aggregate = aggregates.get(id);
  if (aggregate) return aggregate;
  throw new Error(`il piano nomina «${id}», che non e' un fatto ne' un aggregato`);
}

function base(b: { type: string; frame?: string | null; elenco?: string | null; closed?: boolean; department?: string | null; level?: string | null }) {
  return {
    type: b.type,
    frame: b.frame || null,
    list: b.elenco || null,
    closed: Boolean(b.closed),
    department: b.department || null,
    level: b.level || null,
  };
}

export interface StructureOptions {
  grouping?: string | null;
  agents?: number | null;
  unreadable?: boolean;
  filter?: string | null;
}

/**
 * The filter (a level of FILTERABLE) only holds by severity: it removes the groups of the other levels, never the
 * head.
 */
export function buildStructure(payload: FactsPayload, options?: StructureOptions): ReportStructure {
  const plan = payload?.plan;
  if (!plan || !plan.plans) throw new Error("il piano del compositore manca dalla risposta");
  const grouping = options?.grouping || plan.grouping;
  const planBlocks = plan.plans[PLAN_KEY[grouping]]?.blocks;
  if (!planBlocks || !planBlocks.length) {
    throw new Error(`il piano non ha il raggruppamento «${grouping}»`);
  }
  const ctx = { agents: options?.agents, unreadable: Boolean(options?.unreadable) };
  const byId = new Map((payload.facts ?? []).map((f) => [f.id, f]));
  const g1 = [...countsPerLevel(payload), agentsRunning(payload, ctx.agents, ctx)].map(aggregateNode);
  // the filter by level exists only by severity: by department the counts have no button
  if (grouping !== BY_SEVERITY) g1.forEach((n) => (n.filterable = null));
  const aggregates = new Map(g1.map((n) => [n.id, n]));

  // a filter whose count is no longer there (the level vanished from the facts) does not apply
  const filter =
    grouping === BY_SEVERITY && g1.some((n) => n.filterable !== null && n.filterable === options?.filter)
      ? (options?.filter ?? null)
      : null;
  const blocks: ReportBlock[] = [];
  let withAggregates = false;
  for (const b of planBlocks) {
    if (filter && b.level && b.level !== filter) continue;
    if (b.type === "aggregati") {
      // the plan names the aggregates of the source; the page shows those of G1 in their place
      withAggregates = true;
      blocks.push({ ...base(b), entries: g1.map((node) => ({ link: null, node })) });
      continue;
    }
    blocks.push({
      ...base(b),
      entries: (b.entries ?? []).map((v) => ({
        link: v.link || null,
        node: findNode(v.fact, payload, byId, aggregates),
      })),
    });
  }
  if (!withAggregates) {
    // No aggregate in the source (for instance a broken source): G1 and G6 are said all the same, right after the
    // head and with no frame of their own.
    blocks.splice(1, 0, {
      type: "aggregati",
      frame: null,
      list: null,
      closed: false,
      department: null,
      level: null,
      entries: g1.map((node) => ({ link: null, node })),
    });
  }
  // The warning of a count stands once per text, on the first aggregate that carries it (in reading order):
  // repeating it on every count is the noise that was taken out for the channel.
  const said = new Set<string>();
  for (const b of blocks) {
    for (const entry of b.entries) {
      const n = entry.node;
      if (!n.aggregate || !n.warning) continue;
      if (said.has(n.warning)) entry.node = { ...n, warning: null };
      else said.add(n.warning);
    }
  }
  return { grouping, filter, blocks, infoNote: INFO_NOTE };
}

/** Signature of the structure without the ages: two reads with the same facts and only the age different are the same. */
export function structureSignature(structure: ReportStructure): string {
  return JSON.stringify(structure, (key, value) => (key === "ageS" ? undefined : value));
}
