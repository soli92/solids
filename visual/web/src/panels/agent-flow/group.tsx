import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { SourceLine } from "@/features/source-line";
import { keptId } from "@/lib/keys";
import { useKeptOpen } from "@/lib/kept-ui";
import { BLOCK, slug } from "./reading";

export const SCOPE = "agent-flow";

/**
 * A group of rows: heading with its total, the source and the age of its newest event, the first BLOCK rows
 * and, when there are more, a button that shows them all. Nothing is cut without the button, and the group
 * always states its total. The expanded state is kept by key, so a group that was opened stays open.
 */
export function Group({
  groupKey,
  title,
  total,
  source,
  ageS,
  note,
  rows,
  className,
  stale,
}: {
  groupKey: string;
  title: ReactNode;
  total: number;
  source: string;
  ageS: number | null;
  note?: ReactNode;
  rows: ReactNode[];
  className?: string;
  stale?: string | null;
}) {
  const [expanded, setExpanded] = useKeptOpen(keptId(SCOPE, `expand:${groupKey}`));
  const id = slug(groupKey);
  const shown = expanded ? rows : rows.slice(0, BLOCK);
  return (
    <div data-gruppo={groupKey} data-stantio-canale={stale ?? undefined} className={className ?? "flex flex-col gap-1"}>
      <h5 id={`fl-g-${id}`} className="sd-type-title-small text-on-surface [overflow-wrap:anywhere]">
        {title}
        <span className="sd-type-body-medium text-on-surface-variant" data-fl-n="">
          {" "}
          · {total}
        </span>
      </h5>
      {note}
      <SourceLine source={source} ageS={ageS} note={ageS === null ? null : "ultimo evento"} />
      <ul aria-labelledby={`fl-g-${id}`} className="flex flex-col gap-1">
        {shown}
      </ul>
      {rows.length > BLOCK ? (
        <div>
          <Button
            id={`fl-tutti-${id}`}
            type="button"
            variant="outline"
            // text-on-surface, not the outline variant's text-primary (about 6.1:1, under 7:1); the border keeps the outline colour
            className="text-on-surface"
            data-fl-tutti={groupKey}
            aria-expanded={expanded}
            aria-describedby={`fl-g-${id}`}
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? `Mostra solo i primi ${BLOCK}` : `Mostra tutti (${rows.length})`}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
