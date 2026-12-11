import { STATUS_WORD, type SourceStatus } from "@/lib/source-status";
import { cn } from "@/lib/utils";

/**
 * The one sign of a data state: the word (the carrying signal, in the text), a symbol (hidden from assistive
 * technology so the word is read once) and a border shape. Colour only reinforces. Switched off and reading
 * are not faults and stay quiet: no fill. The word and the symbol keep the neutral text colour (7:1 on any
 * container); only the border and the fill carry the state colour.
 */
const LOOK: Record<SourceStatus, { symbol: string; classes: string; symbolClass?: string }> = {
  ok: {
    symbol: "✓",
    classes: "border-sd-success bg-sd-success/15 text-on-surface border-solid",
  },
  stantio: {
    symbol: "▲",
    classes: "border-sd-warning bg-sd-warning/15 text-on-surface border-dashed",
  },
  assente: {
    symbol: "✕",
    classes:
      "border-sd-danger bg-sd-danger/15 text-on-surface border-double border-[length:var(--sd-border-width-thick)]",
  },
  spenta: {
    symbol: "○",
    classes: "border-outline text-on-surface-variant border-dotted border-[length:var(--sd-border-width-medium)]",
  },
  "in-lettura": {
    symbol: "↻",
    classes: "border-outline text-on-surface-variant border-groove border-[length:var(--sd-border-width-thick)]",
  },
};

export function StateMark({
  status,
  word,
  className,
}: {
  status: SourceStatus;
  /** The word the server declared for this state, when it has one; otherwise the common word. */
  word?: string;
  className?: string;
}) {
  const look = LOOK[status];
  return (
    <span
      data-segno-stato={status}
      className={cn(
        "sd-type-label-large inline-flex items-center gap-1 max-w-full break-words rounded-corner-small border border-[length:var(--sd-border-width-thin)] px-2 leading-relaxed forced-colors:border-[CanvasText]",
        look.classes,
        className,
      )}
    >
      <span aria-hidden="true" className={look.symbolClass}>{look.symbol}</span>
      {word ?? STATUS_WORD[status]}
    </span>
  );
}
