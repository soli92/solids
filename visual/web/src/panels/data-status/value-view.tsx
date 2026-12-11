import { ScrollRegion } from "@/features/scroll-region";
import { keptId } from "@/lib/keys";
import { SCOPE } from "./scope";
import type { ValueReading } from "./types";
import { COLUMNS } from "./words";

/** A value as text for a cell or a `dd`: scalars as they are, a list of scalars joined, anything deeper summarised. */
export function valueText(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (Array.isArray(value)) {
    if (value.length === 0) return "nessuna voce";
    if (value.every((x) => x === null || typeof x !== "object")) return value.map(valueText).join(", ");
    return value.length === 1 ? "1 voce" : `${value.length} voci`;
  }
  if (typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>);
    const flat = entries.filter(([, x]) => x === null || typeof x !== "object");
    if (flat.length === 0) return entries.length ? `${entries.length} campi` : "—";
    return flat.map(([k, x]) => `${k}: ${valueText(x)}`).join(" · ");
  }
  if (typeof value === "number" && Number.isFinite(value) && !Number.isInteger(value)) return String(value).replace(".", ",");
  return String(value);
}

const ISO_INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/;
const DEFAULT_ROWS = 8;

/** An instant read as an age («17 min fa»): the full value stays in the cell title. */
function cellText(value: unknown, nowMs: number): { text: string; title?: string } {
  if (typeof value === "string" && ISO_INSTANT.test(value)) {
    const at = new Date(value).getTime();
    if (!Number.isNaN(at)) return { text: agoText(Math.max(0, (nowMs - at) / 1000)), title: value };
  }
  return { text: valueText(value) };
}

/** «12 s fa», «3 min fa», «2 h fa». */
export function agoText(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)} s fa`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} min fa`;
  return `${Math.round(seconds / 3600)} h fa`;
}

/** One reading of «Valori letti» (already in the words of the console): a table, pairs, a list or a text. */
export function ValueView({ reading, sourceKey, index, nowMs }: { reading: ValueReading; sourceKey: string; index: number; nowMs: number }) {
  const value = reading.value;
  if (Array.isArray(value) && value.length && typeof value[0] === "object" && value[0] !== null) {
    const unit = value.length === 1 && reading.detail?.singular ? reading.detail.singular : (reading.unit || "voci");
    const columns = Object.keys(value[0] as Record<string, unknown>);
    const limit = reading.detail && "rows" in reading.detail ? reading.detail.rows : DEFAULT_ROWS;
    const rows = (value as Array<Record<string, unknown>>).slice(0, limit ?? value.length);
    return (
      <>
        <p className="sd-type-body-medium text-on-surface">{`${value.length} ${unit}`}</p>
        <ScrollRegion id={keptId(SCOPE, `scroll:${sourceKey}:${reading.key ?? index}`)} label={reading.label ?? "Valori"} className="max-h-64">
          <table className="sd-type-body-small text-on-surface">
            <thead>
              <tr>
                {columns.map((c) => (
                  <th key={c} scope="col" className="whitespace-nowrap px-2 py-1 text-left">{COLUMNS[c] ?? c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, i) => (
                <tr key={i}>
                  {columns.map((c) => {
                    const cell = cellText(row[c], nowMs);
                    return (
                      <td key={c} title={cell.title} className="whitespace-nowrap px-2 py-1">{cell.text}</td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
      </>
    );
  }
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return (
      <dl className="sd-type-body-small grid gap-1">
        {Object.entries(value as Record<string, unknown>).map(([k, v]) => (
          <div key={k}>
            <dt className="text-on-surface-variant">{k}</dt>
            <dd className="m-0 text-on-surface">{valueText(v)}</dd>
          </div>
        ))}
      </dl>
    );
  }
  if (Array.isArray(value)) {
    return <p className="sd-type-body-medium text-on-surface">{value.length ? valueText(value) : (reading.empty_label ?? "nessun elemento")}</p>;
  }
  return <p className="sd-type-body-medium text-on-surface">{valueText(value)}</p>;
}
