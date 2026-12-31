import { cn } from "@/lib/utils";
import { humanAge } from "@/lib/age";

/**
 * «Fonte: ... · Età: N s» under a datum: no datum is shown without its source and its age. An unknown age
 * reads «non osservabile» (never 0). `note` is appended after the age (for example the channel-stale note).
 */
export function SourceLine({
  source,
  ageS,
  note,
  className,
}: {
  source: string | undefined;
  ageS: number | null;
  note?: string | null;
  className?: string;
}) {
  return (
    <p className={cn("sd-type-body-small wrap-anywhere text-on-surface-variant", className)}>
      Fonte: {source ?? "non dichiarata"} · Età: {ageS === null ? "non osservabile" : humanAge(ageS)}
      {note ? ` · ${note}` : ""}
    </p>
  );
}
