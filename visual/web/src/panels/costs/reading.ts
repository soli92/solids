import type { HeldPanel, Reading } from "@/lib/channel-types";
import { sourceStatus } from "@/lib/source-status";

/** Older than this many seconds a cost reading is flagged as stale, near the figures that age. */
export const STALE_AFTER_S = 90;

export type Period = "session" | "daily" | "weekly";

/** The `detail` of a period reading of the cost alert. Every key may be missing: nothing is assumed. */
export interface PeriodDetail {
  exact_cost?: number;
  threshold_usd?: number;
  ratio?: number;
  breached?: boolean;
  action?: string;
}

export interface PeriodReading {
  period: Period;
  value: number | null;
  detail: PeriodDetail;
}

export interface Unreadable {
  /** `assente` is a fault («non osservabile»), `spenta` a choice, `in-lettura` a read still in flight. */
  status: "assente" | "spenta" | "in-lettura";
  reason: string;
}

export interface Thresholds {
  unreadable: Unreadable | null;
  periods: PeriodReading[];
  /** Notices not yet taken in charge; `null` when the reading is not there (never 0 for «unknown»). */
  pending: number | null;
}

export interface Consumption {
  unreadable: Unreadable | null;
  input?: number;
  output?: number;
  cacheSavingsUsd?: number;
  costUsd?: number;
}

export interface NamedCost {
  key: string;
  name: string;
  cost: number | null;
}

export interface Attribution {
  unreadable: Unreadable | null;
  period: string;
  events: number;
  total: number | null;
  unattributedTsk: number;
  unattributedDepartment: number;
  byTsk: NamedCost[];
  byEpic: NamedCost[];
  byDepartment: NamedCost[];
  reasons: { tsk?: string; epic?: string; department?: string };
  truncated: boolean;
  withoutCost: number;
  /** Age of the data the reading was built from, which is older than the reading itself. */
  dataAgeS: number | null;
  readingAgeS: number | null;
  source: string | undefined;
}

export interface Detail {
  unreadable: Unreadable | null;
  models: { model: string; cost: number | null; estimated: boolean }[];
  sessions: { title: string | null; cost: number | null }[];
}

export interface CostsReading {
  thresholds: Thresholds;
  consumption: Consumption;
  attribution: Attribution | null;
  detail: Detail | null;
  notes: string[];
  reliability: { value: string; reason: string } | null;
  /** Declared ages (seconds) of each source; `null` when no reading of it carries one. */
  ageS: { thresholds: number | null; tokens: number | null };
  sources: { thresholds: string | undefined; tokens: string | undefined };
  /** True when neither the thresholds nor the token count can be read: no figure to show at all. */
  noFigure: boolean;
  /** The panels the reading came from, for the local age (`receivedAtMs`). */
  panels: { alert: HeldPanel | undefined; tokens: HeldPanel | undefined };
}

const NOT_IN_READING = "la fonte non è nella lettura della plancia";
const ATTRIBUTION_KEY = "cost_alert.attribuzione";

function num(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" ? (value as Record<string, unknown>) : {};
}

function asArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.map(asRecord) : [];
}

function unreadableOf(panel: HeldPanel | undefined, fallback: string): Unreadable {
  if (!panel) return { status: "assente", reason: NOT_IN_READING };
  const status = sourceStatus(panel) === "in-lettura" ? "in-lettura" : "assente";
  const failed = (panel.readings ?? []).find((r) => r.available === false);
  return { status, reason: failed?.reason || fallback };
}

function minAge(readings: Reading[]): number | null {
  const ages = readings.map((r) => r.age_seconds).filter((a): a is number => typeof a === "number");
  return ages.length ? Math.min(...ages) : null;
}

function readAttribution(readings: Reading[]): Attribution | null {
  const reading = readings.find((r) => r.key === ATTRIBUTION_KEY);
  if (!reading) return null;
  const base: Attribution = {
    unreadable: null, period: "", events: 0, total: null, unattributedTsk: 0, unattributedDepartment: 0, byTsk: [],
    byEpic: [], byDepartment: [], reasons: {}, truncated: false, withoutCost: 0, dataAgeS: null, readingAgeS: null,
    source: reading.source,
  };
  if (reading.available === false) {
    return { ...base, unreadable: { status: "assente", reason: reading.reason || "ragione non dichiarata" } };
  }
  const d = asRecord(reading.detail);
  const reasons = asRecord(d.reasons);
  const text = (v: unknown) => (typeof v === "string" ? v : undefined);
  const named = (rows: Record<string, unknown>[], key: string, label: (row: Record<string, unknown>) => string): NamedCost[] =>
    rows.map((row) => ({ key: String(row[key]), name: label(row), cost: num(row.cost) }));
  return {
    ...base,
    period: String(d.period ?? ""),
    events: num(d.events) ?? 0,
    total: num(d.total),
    unattributedTsk: num(d.unattributed_tsk) ?? 0,
    unattributedDepartment: num(d.unattributed_department) ?? 0,
    byTsk: named(asArray(d.by_tsk), "id", (r) => String(r.id)),
    byEpic: named(asArray(d.by_epic), "epic", (r) => `${r.epic} (${num(r.tsk) ?? 0} task)`),
    byDepartment: named(asArray(d.by_department), "department", (r) => {
      const agents = num(r.agents) ?? 0;
      return `${r.department} (${agents} ${agents === 1 ? "agente" : "agenti"})`;
    }),
    reasons: { tsk: text(reasons.tsk), epic: text(reasons.epic), department: text(reasons.department) },
    truncated: d.truncated === true,
    withoutCost: Array.isArray(d.without_cost) ? d.without_cost.length : 0,
    dataAgeS: num(reading.data_age_seconds),
    readingAgeS: num(reading.age_seconds),
  };
}

function readDetail(readings: Reading[]): Detail | null {
  const reading = readings.find((r) => r.key === "cost_alert.dettaglio");
  if (!reading) return null;
  if (reading.available === false) {
    return { unreadable: { status: "assente", reason: reading.reason || "ragione non dichiarata" }, models: [], sessions: [] };
  }
  const d = asRecord(reading.detail);
  const estimated = Array.isArray(d.estimated) ? d.estimated.map(String) : [];
  return {
    unreadable: null,
    models: asArray(d.models).map((m) => ({ model: String(m.model), cost: num(m.cost), estimated: estimated.includes(String(m.model)) })),
    sessions: asArray(d.sessions).map((s) => ({ title: typeof s.title === "string" && s.title ? s.title : null, cost: num(s.cost) })),
  };
}

function readThresholds(alert: HeldPanel | undefined, readable: boolean, off: Reading | undefined): Thresholds {
  const alertOff = alert?.disabled === true || !!off;
  if (alertOff) {
    return { periods: [], pending: null, unreadable: { status: "spenta", reason: off?.reason || "il controllo dei costi è spento nella configurazione" } };
  }
  if (!readable) return { periods: [], pending: null, unreadable: unreadableOf(alert, "lettura non riuscita") };
  const readings = alert?.readings ?? [];
  const periods: PeriodReading[] = [];
  for (const period of ["session", "daily", "weekly"] as const) {
    const r = readings.find((x) => x.key === `cost_alert.${period}` && x.available !== false);
    if (r) periods.push({ period, value: num(r.value), detail: asRecord(r.detail) as PeriodDetail });
  }
  const pending = readings.find((r) => r.key === "cost_alert.pending" && r.available !== false);
  return { unreadable: null, periods, pending: pending ? Number(pending.value) || 0 : null };
}

function readConsumption(tokens: HeldPanel | undefined): Consumption {
  if (!tokens || tokens.observable !== true) return { unreadable: unreadableOf(tokens, "lettura non riuscita") };
  const values: Record<string, unknown> = {};
  for (const r of tokens.readings ?? []) {
    const m = /^tokens\.(.+)$/.exec(r.key ?? "");
    if (m && r.available !== false) values[m[1]] = r.value;
  }
  return {
    unreadable: null,
    input: num(values.input) ?? undefined,
    output: num(values.output) ?? undefined,
    cacheSavingsUsd: num(values.cache_savings_usd) ?? undefined,
    costUsd: num(values.cost_usd) ?? undefined,
  };
}

/**
 * The cost readings of the channel reduced to the shape the panel draws. Pure: no DOM, no request. A source
 * that cannot be read carries its reason and no number: nothing here turns «unknown» into 0.
 */
export function readCosts(panels: HeldPanel[]): CostsReading {
  const alert = panels.find((p) => p.key === "cost_alert");
  const tokens = panels.find((p) => p.key === "tokens");
  const alertReadings = alert?.readings ?? [];

  const off = alertReadings.find((r) => r.available === false && asRecord(r.detail).status === "spenta");
  // The attribution has its own source and age: a successful read of it alone does not make the thresholds readable.
  const readable =
    alert?.disabled !== true && !off && alertReadings.some((r) => r.available !== false && r.key !== ATTRIBUTION_KEY);
  const own = readable ? alertReadings.filter((r) => r.available !== false && r.key !== ATTRIBUTION_KEY) : [];
  const reliability = own.find((r) => r.key === "cost_alert.affidabilita");

  const thresholds = readThresholds(alert, readable, off);
  const consumption = readConsumption(tokens);
  const ageS = {
    thresholds: alert?.observable ? minAge(own) : null,
    tokens: tokens?.observable ? minAge((tokens.readings ?? []).filter((r) => r.available !== false)) : null,
  };
  return {
    thresholds,
    consumption,
    attribution: readAttribution(alertReadings),
    detail: readable ? readDetail(alertReadings) : null,
    notes: own.filter((r) => /^cost_alert\.nota_/.test(r.key ?? "")).map((r) => String(r.value)),
    reliability: reliability
      ? { value: String(reliability.value), reason: String(asRecord(reliability.detail).reason ?? "") }
      : null,
    ageS,
    sources: { thresholds: alert?.source, tokens: tokens?.source },
    noFigure: thresholds.unreadable !== null && consumption.unreadable !== null,
    panels: { alert, tokens },
  };
}
