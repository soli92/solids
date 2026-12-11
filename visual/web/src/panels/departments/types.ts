/** Shapes of the two departments readings, as the server serves them (contract keys, English). */

export type Severity = "errore" | "avviso" | "info";
export const SEVERITIES: Severity[] = ["errore", "avviso", "info"];

/** One reading of a department: coordination readings and the detail readings share this base. */
export interface DepartmentReading {
  text: string;
  agent?: string | null;
  source?: string | null;
  severity: string;
  data_at?: number | null;
  age_seconds?: number | null;
  // threshold shape
  value?: number;
  threshold?: number;
  unit?: string;
  period?: string;
  exceeded?: boolean;
  // gate shape
  number?: number;
  outcome?: string;
  reason?: string | null;
  age_of?: string;
  // documents shape
  page?: string;
  title?: string | null;
  page_status?: string | null;
}

export interface DepartmentEntry {
  slug: string;
  name: string;
  agents: string[];
  agents_count: number;
  agents_not_listed?: string[];
  in_progress: number | null;
  in_progress_observable: boolean;
  in_progress_reason?: string | null;
  in_progress_stale?: boolean;
  in_progress_scope?: string;
  readings: DepartmentReading[];
  severity_counts: Record<string, number>;
  dominant: DepartmentReading | null;
  no_reading?: string;
}

export interface DepartmentsDetail {
  departments: DepartmentEntry[];
  rules?: { dominant_data?: string; non_coordination_severity?: string };
  agents_read?: number;
  map_source?: string;
  in_progress_source?: string;
  unobservable?: Record<string, string>;
}

export type ShapeStatus = "leggibile" | "stantia" | "non_osservabile" | "spenta" | "in_lettura";

export interface ShapeData {
  tag?: string;
  bypass?: { present?: boolean; reason?: string };
  cqrl?: {
    verdicts?: Record<string, number>;
    finding?: Record<string, number>;
    reports_read?: number;
    reports_malformed?: number;
  };
  lint?: Record<string, number>;
  malformed?: { source: string; reason: string }[];
  pages_total?: number;
  pages_by_status?: Record<string, number>;
  relations?: { total?: number; by_origin?: Record<string, number>; unresolved?: number; age_note?: string };
  last_log_entry?: string;
}

export interface Shape {
  department: string;
  shape: "soglia" | "esiti" | "gate" | "documenti" | string;
  source: string;
  status: ShapeStatus | string;
  reason: string | null;
  data_at: number | null;
  age_seconds: number | null;
  readings: DepartmentReading[];
  data: ShapeData;
  severity_rule: string;
  dominant: DepartmentReading | null;
}
