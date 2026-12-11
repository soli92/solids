import type { SourceStatus } from "@/lib/source-status";

/** The five states `/api/stato-dati` gives a source. `spenta` (a choice) and `guasta` (a fault) are separate. */
export type RowStatus = "letta" | "stantia" | "guasta" | "spenta" | "in_lettura";

/** Worst first: the outcome of a group is its worst state. */
export const SEVERITY: RowStatus[] = ["guasta", "stantia", "in_lettura", "spenta", "letta"];

/** The common classification of `lib/source-status.ts` for each server state, so one sign serves every panel. */
export const MARK_STATUS: Record<RowStatus, SourceStatus> = {
  letta: "ok",
  stantia: "stantio",
  guasta: "assente",
  spenta: "spenta",
  in_lettura: "in-lettura",
};

export interface ValueReading {
  key?: string;
  label?: string;
  unit?: string;
  value?: unknown;
  detail?: { singular?: string; rows?: number | null } | null;
  empty_label?: string;
}

export interface Row {
  key: string;
  title: string | null;
  source: string | null;
  status: RowStatus;
  word: string;
  reason: string | null;
  age_seconds: number | null;
  data_age_seconds: number | null;
  readings: number;
  unavailable_readings: number;
  partial: boolean;
  missing_readings_reasons: Array<string | null>;
  loading_for_s: number | null;
  group: string;
  description: string | null;
  values: ValueReading[];
}

export interface Group {
  id: string;
  title: string;
  question: string;
}

export interface DataStatus {
  rows: Row[];
  sources: number;
  failures: { count: number; sources: string[]; complete: boolean };
  disabled: { count: number; sources: string[] };
  stale_sources: { count: number; sources: string[] };
  loading: { count: number; sources: string[] };
  loading_limit_s: number;
  groups: Group[];
}
