import { createContext, useContext } from "react";
import { ageSeconds } from "@/lib/age";
import { cn } from "@/lib/utils";

/** Where the ages of the two readings come from: the instant each arrived, and the local clock. */
export interface Clock {
  nowMs: number;
  listAtMs: number;
  shapeAtMs: number;
}

export const ClockContext = createContext<Clock>({ nowMs: 0, listAtMs: 0, shapeAtMs: 0 });

export type AgeOf = "list" | "shape";

/** «5 s fa», «3 min fa», «2 h fa»; «mai» is never shown: a missing age reads «età non databile» elsewhere. */
export function ago(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)} s fa`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} min fa`;
  return `${Math.round(seconds / 3600)} h fa`;
}

/** An age that keeps growing between messages; an unknown age is said, never zero. */
export function Age({ prefix, seconds, of }: { prefix: string; seconds: number | null | undefined; of: AgeOf }) {
  const clock = useContext(ClockContext);
  if (typeof seconds !== "number") return <span>{prefix}: età non databile</span>;
  const live = ageSeconds(seconds, of === "list" ? clock.listAtMs : clock.shapeAtMs, clock.nowMs) ?? seconds;
  return <span data-age-base={Math.round(seconds)}>{`${prefix} ${ago(live)}`}</span>;
}

/** Source and age of one datum: the source is the provenance as written (it can contain an id), the age is live. */
export function Provenance({
  source,
  seconds,
  of,
  prefix = "dato di",
}: {
  source: string | null | undefined;
  seconds: number | null | undefined;
  of: AgeOf;
  prefix?: string;
}) {
  return (
    <span className="sd-type-body-small block text-on-surface-variant [overflow-wrap:anywhere]">
      <span data-fonte={source ?? undefined} data-verbatim={source ? "" : undefined}>
        {source || "fonte non dichiarata"}
      </span>
      {" · "}
      <Age prefix={prefix} seconds={seconds} of={of} />
    </span>
  );
}

const GLYPH: Record<string, string> = { errore: "■", avviso: "▲" };

/** Severity as the word, with a symbol (hidden from assistive technology) for the two that need attention. */
export function SeverityMark({ severity }: { severity: string }) {
  return (
    <span
      data-gravita={severity}
      className={cn(
        "font-bold",
        severity === "avviso" && "text-sd-warning-text",
        severity === "errore" && "border-b-2 border-current text-sd-danger-text",
      )}
    >
      {GLYPH[severity] ? <span aria-hidden="true">{GLYPH[severity]} </span> : null}
      {severity}
    </span>
  );
}

/** Text quoted word for word from a source (report, log, skill): it is a datum, not text written by the console. */
export function Quote({ text, source }: { text: string; source?: string | null }) {
  return (
    <span data-verbatim={source ? "" : undefined} data-fonte={source ?? undefined}>
      {text}
    </span>
  );
}

export const numberIt = (n: number): string => Number(n).toLocaleString("it-IT", { maximumFractionDigits: 2 });
