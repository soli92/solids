import type { HeldPanel, Reading } from "@/lib/channel-types";
import { SEVERITIES, type DepartmentEntry, type DepartmentReading, type DepartmentsDetail, type Shape, type Severity } from "./types";

export const NO_READING = "Nessuna lettura per questo reparto nelle fonti lette";
export const NO_DEPARTMENT = "senza-reparto";

const WEIGHT: Record<string, number> = { errore: 3, avviso: 2, info: 1 };

/**
 * The dominant datum of a set of readings. PROVISIONAL rule, not confirmed by the client and declared on the
 * page with the text of `rules.dominant_data`: the most serious reading wins (errore > avviso > info); on a
 * tie the most recent (no date = the oldest); on a tie of date the first. The one function that applies the rule.
 */
export function mostSerious<T extends DepartmentReading>(readings: T[]): T | null {
  let chosen: T | null = null;
  for (const r of readings) {
    if (!(r.severity in WEIGHT)) continue;
    if (
      !chosen ||
      WEIGHT[r.severity] > WEIGHT[chosen.severity] ||
      (WEIGHT[r.severity] === WEIGHT[chosen.severity] && (r.data_at ?? 0) > (chosen.data_at ?? 0))
    )
      chosen = r;
  }
  return chosen;
}

/** A reading with where it came from and its age at the moment the channel delivered it. */
export interface LiveReading extends DepartmentReading {
  origin: "events" | "shape";
  /** Age in seconds at the instant of reading, base included; null when the server declared none. */
  baseAge: number | null;
}

export interface Composed {
  entry: DepartmentEntry;
  shape: Shape | null;
  shapeReadable: boolean;
  /** The detail reading is stale as a whole (the platform serves the last one that succeeded). */
  shapeStale: boolean;
  readings: LiveReading[];
  counts: Record<Severity, number>;
  dominant: LiveReading | null;
  /** State of the detail in one word when it is not a reading; null when readable or not expected. */
  shapeState: string | null;
}

export type ListRead =
  | { ok: true; panel: HeldPanel; reading: Reading; detail: DepartmentsDetail }
  | { ok: false; reason: string; panel: HeldPanel | null };

export type DetailsRead =
  | { kind: "ready"; panel: HeldPanel; reading: Reading; per: Record<string, Shape> }
  | { kind: "loading" | "unobservable"; reason: string; panel: HeldPanel | null; reading: Reading | null };

function readingOf(panel: HeldPanel | undefined, key: string): Reading | null {
  const readings = panel?.readings ?? [];
  return readings.find((r) => r.key === key) ?? readings.find((r) => r.key === panel?.key && !r.available) ?? readings.find((r) => !r.available) ?? null;
}

export function readList(panels: HeldPanel[]): ListRead {
  const panel = panels.find((p) => p.key === "reparti") ?? null;
  const reading = readingOf(panel ?? undefined, "reparti.elenco");
  const detail = reading?.detail as DepartmentsDetail | undefined;
  if (!panel || !reading || !reading.available || !detail || !Array.isArray(detail.departments)) {
    return { ok: false, reason: reading?.reason ?? "il collettore dei reparti non risponde", panel };
  }
  return { ok: true, panel, reading, detail };
}

export function readDetails(panels: HeldPanel[]): DetailsRead {
  const panel = panels.find((p) => p.key === "reparti_letture") ?? null;
  const reading = readingOf(panel ?? undefined, "reparti_letture");
  if (panel && reading && reading.available && reading.value && typeof reading.value === "object") {
    return { kind: "ready", panel, reading, per: reading.value as Record<string, Shape> };
  }
  const reason = reading?.reason ?? "la lettura di dettaglio non è nel payload";
  const loading = panel?.loading === true || /lettura in corso/i.test(reason);
  return { kind: loading ? "loading" : "unobservable", reason, panel, reading };
}

const liveAge = (declared: number | null | undefined, base: number | null | undefined): number | null =>
  typeof declared === "number" ? declared + (base ?? 0) : null;

/** A department: its coordination readings and, when it has a readable shape, the detail readings. */
export function compose(entry: DepartmentEntry, list: Extract<ListRead, { ok: true }>, details: DetailsRead): Composed {
  const shape = (details.kind === "ready" ? details.per[entry.slug] : null) ?? null;
  const shapeReadable = !!shape && (shape.status === "leggibile" || shape.status === "stantia");
  const baseEvents = list.reading.age_seconds ?? 0;
  const baseShape = details.kind === "ready" ? (details.reading.age_seconds ?? 0) : 0;
  const readings: LiveReading[] = [
    ...(entry.readings ?? []).map((r) => ({ ...r, origin: "events" as const, baseAge: liveAge(r.age_seconds, baseEvents) })),
    ...(shapeReadable && shape ? shape.readings.map((r) => ({ ...r, origin: "shape" as const, baseAge: liveAge(r.age_seconds, baseShape) })) : []),
  ];
  const counts = Object.fromEntries(SEVERITIES.map((s) => [s, readings.filter((r) => r.severity === s).length])) as Record<Severity, number>;
  // When the whole detail reading is missing it is not known which departments have a shape: the state holds
  // for all of them, and no department says «no reading» about what was not read.
  const shapeState = shape ? shape.status : details.kind !== "ready" ? details.kind === "loading" ? "in_lettura" : "non_osservabile" : null;
  return {
    entry,
    shape,
    shapeReadable,
    shapeStale: details.kind === "ready" && details.reading.stale === true,
    readings,
    counts,
    dominant: mostSerious(readings),
    shapeState,
  };
}

/** With the expected shape not readable (off, not observable, loading) the count is partial and says so. */
export function partial(c: Composed): string | null {
  return c.shapeState && c.shapeState !== "leggibile" && c.shapeState !== "stantia" ? c.shapeState : null;
}

/** Until the person chooses, the detail follows the department with the most serious reading. */
export function initialChoice(items: Composed[]): string {
  let best: Composed | null = null;
  for (const v of items) {
    if (!v.dominant) continue;
    const a = WEIGHT[v.dominant.severity];
    const b = best?.dominant ? WEIGHT[best.dominant.severity] : 0;
    if (!best || !best.dominant || a > b || (a === b && (v.dominant.data_at ?? 0) > (best.dominant.data_at ?? 0))) best = v;
  }
  return (best ?? items[0]).entry.slug;
}

export const STATE_WORD: Record<string, string> = {
  leggibile: "leggibile",
  stantia: "stantia",
  non_osservabile: "non osservabile",
  spenta: "spenta",
  in_lettura: "in lettura",
};
