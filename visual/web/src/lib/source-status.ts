import type { Panel } from "@/lib/channel-types";

/**
 * The one classification of a source's state, used by the panel lines, the counting sentence and the
 * announcements, so that the three count the same way. `spenta` (switched off by configuration) is a choice,
 * not a fault: it is counted apart from `assente` (not observable).
 */
export type SourceStatus = "ok" | "stantio" | "assente" | "spenta" | "in-lettura";

/** A read still in flight past this many seconds is a fault (same value as `LOADING_LIMIT_S` in `visual/data_status.py`). */
export const READ_LIMIT_S = 60;

const READING_IN_PROGRESS = /lettura in corso/;

export function sourceStatus(panel: Panel): SourceStatus {
  if (!panel.observable) {
    if (panel.disabled === true) return "spenta";
    if (panel.loading === true) {
      const since = panel.loading_for_s;
      return typeof since === "number" && since > READ_LIMIT_S ? "assente" : "in-lettura";
    }
    const readings = panel.readings ?? [];
    const waiting =
      panel.loading === undefined &&
      readings.length > 0 &&
      readings.every((r) => !r.available && READING_IN_PROGRESS.test(r.reason ?? ""));
    return waiting ? "in-lettura" : "assente";
  }
  return (panel.readings ?? []).some((r) => r.stale) ? "stantio" : "ok";
}

/** The word shown to people for each status. */
export const STATUS_WORD: Record<SourceStatus, string> = {
  ok: "letto",
  stantio: "stantio",
  assente: "non osservabile",
  spenta: "spento",
  "in-lettura": "lettura in corso",
};

/** «Fonti: 12 osservabili su 14, 1 non osservabile, ...»: the counting sentence. */
export function sourcesSentence(panels: Panel[]): string {
  const statuses = panels.map(sourceStatus);
  const count = (name: SourceStatus) => statuses.filter((s) => s === name).length;
  const absent = count("assente");
  const reading = count("in-lettura");
  const stale = count("stantio");
  const off = count("spenta");
  const parts = [`${panels.length - absent - reading - off} osservabili su ${panels.length}`];
  if (absent) parts.push(`${absent} non osservabili`);
  if (off) parts.push(`${off} ${off === 1 ? "spenta" : "spente"}`);
  if (reading) parts.push(`${reading} in lettura`);
  if (stale) parts.push(`${stale} con dati stantii`);
  return `Fonti: ${parts.join(", ")}.`;
}
