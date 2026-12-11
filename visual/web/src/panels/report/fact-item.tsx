import { Button } from "@/components/ui/button";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import { cn } from "@/lib/utils";
import { LEVEL_LABELS } from "./rules";
import { CHANNEL_ID, type ReportNode } from "./structure";

/**
 * The look of the severity word. The word is the carrying signal; the symbol before it (hidden from assistive
 * technology, so the word is read once) and the border shape say it again without colour: a double border for a
 * source that is not observable. Information has no word at all: it is the starting level, said once in the note.
 */
const WORD_LOOK: Record<string, { symbol: string; classes: string }> = {
  info: { symbol: "▲", classes: "text-on-surface-variant" },
  avviso: { symbol: "▲", classes: "text-sd-warning-text" },
  errore: { symbol: "■", classes: "text-sd-danger-text" },
  non_osservabile: {
    symbol: "◆",
    classes: "text-sd-danger-text border-double border-[length:var(--sd-border-width-thick)]",
  },
  // a capability switched off by configuration is a choice, not a fault: neutral, with a dashed border (TSK-1369)
  spenta: { symbol: "○", classes: "text-on-surface-variant border-dashed" },
};

const ROW = "order-2 sd-type-body-small text-on-surface-variant";

/**
 * One fact, one row: the severity word, the text verbatim in `.ft` (never markup), the value on the right, then
 * source and age, the stale warning and the scope phrase when it is a negative. The «Solo» button of a count
 * filters the report to that level.
 */
export function FactItem({
  node,
  readAtMs,
  nowMs,
  staleChannel,
  channelPhrase,
  filter,
  onFilter,
}: {
  node: ReportNode;
  readAtMs: number;
  nowMs: number;
  /** The channel is not connected: every fact is stale and says so. */
  staleChannel: string | null;
  /** The phrase of the channel, written once, on the fact of the channel. */
  channelPhrase: string | null;
  /** The level the report is filtered to, or null. */
  filter: string | null;
  onFilter: (level: string) => void;
}) {
  const look = (node.disabled ? WORD_LOOK.spenta : WORD_LOOK[node.sev]) ?? WORD_LOOK.info;
  // The age of the channel fact is already counted by the clock of the channel: it does not grow twice.
  const age = ageSeconds(node.ageS, node.id === CHANNEL_ID ? nowMs : readAtMs, nowMs);
  const hasSource = node.source !== null || node.ageS !== null;
  return (
    <li
      data-id={node.id}
      data-sev={node.sev}
      data-negativo={node.negative ? "" : undefined}
      data-spenta={node.disabled ? "" : undefined}
      data-stantio-canale={staleChannel ?? undefined}
      className="fatto flex flex-wrap items-baseline gap-x-2 border-b border-outline-variant py-1 wrap-anywhere last:border-b-0 sd-type-body-medium text-on-surface"
    >
      {node.level ? <span className={cn("liv", ROW)}>{node.level}</span> : null}
      {node.word ? (
        <>
          <span aria-hidden="true" className={cn("sd-type-label-medium", look.classes)}>
            {look.symbol}
          </span>
          <span
            data-s={node.sev}
            className={cn(
              "gr sd-type-label-medium whitespace-nowrap rounded-corner-small border border-[length:var(--sd-border-width-thin)] border-current px-1.5",
              look.classes,
            )}
          >
            {node.word}
          </span>
        </>
      ) : null}
      <span className="ft min-w-0 flex-[1_1_12rem] tabular-nums">{node.text}</span>
      {node.value !== null ? (
        <span className="val ms-auto tabular-nums">{node.unit ? `${node.value} ${node.unit}` : node.value}</span>
      ) : null}
      {hasSource ? (
        <SourceLine className={cn("meta", ROW)} source={node.source ?? undefined} ageS={age} />
      ) : null}
      {node.warning ? <span className={cn("sta", ROW)}>{node.warning}</span> : null}
      {node.scope ? <span className={cn("perim basis-full", ROW)}>{node.scope}</span> : null}
      {channelPhrase && node.id === CHANNEL_ID ? (
        <span className={cn("sta sta-canale", ROW)}>{channelPhrase}</span>
      ) : null}
      {node.filterable ? (
        <Button
          type="button"
          size="xs"
          variant="outline"
          id={`report-filter-${node.filterable}`}
          data-filtro={node.filterable}
          aria-label={`Solo ${LEVEL_LABELS[node.filterable]}`}
          aria-pressed={filter === node.filterable}
          onClick={() => onFilter(node.filterable as string)}
          className="re-filtro order-1 ms-auto text-on-surface aria-pressed:border-[length:var(--sd-border-width-thick)] aria-pressed:font-bold"
        >
          Solo
        </Button>
      ) : null}
    </li>
  );
}
