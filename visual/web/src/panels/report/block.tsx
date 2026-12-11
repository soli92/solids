import { KeptDetails } from "@/features/kept-details";
import { keptId } from "@/lib/keys";
import { cn } from "@/lib/utils";
import { FactItem } from "./fact-item";
import type { ReportBlock } from "./structure";

export const SCOPE = "report";

/** Identity of a block: what the plan calls it. Never its position, never its content. */
export function blockKey(b: ReportBlock): string {
  return [b.type, b.department || "", b.level || "", b.frame || ""].join("|");
}

export interface RowContext {
  readAtMs: number;
  nowMs: number;
  staleChannel: string | null;
  channelPhrase: string | null;
  filter: string | null;
  onFilter: (level: string) => void;
}

function Rows({ block, row }: { block: ReportBlock; row: RowContext }) {
  return (
    <ul className="re-righe m-0 list-none p-0">
      {block.entries.map(({ node }) => (
        <FactItem key={node.id} node={node} {...row} />
      ))}
    </ul>
  );
}

/**
 * One block of the plan. A closed one (the information facts when grouped by severity) is a native `<details>`
 * whose open state is kept by the block's identity, so it survives a re-read, a failed read and a change of
 * grouping. An open one is a group with its frame as heading. The head is the first block and says so.
 */
export function Block({ block, row }: { block: ReportBlock; row: RowContext }) {
  const key = blockKey(block);
  if (block.closed) {
    return (
      <KeptDetails
        id={keptId(SCOPE, `block:${key}`)}
        data-blocco={block.type}
        data-reparto={block.department ?? undefined}
        data-livello={block.level ?? undefined}
        summary={<span className="fr font-medium">{block.frame ?? ""}</span>}
        className="re-rep mb-4 max-w-[72ch] rounded-corner-small border border-[length:var(--sd-border-width-thin)] border-outline-variant bg-surface px-3 open:pb-2"
      >
        <Rows block={block} row={row} />
      </KeptDetails>
    );
  }
  const head = block.type === "testa";
  return (
    <section
      data-testa={head ? "" : undefined}
      data-primo={head ? "" : undefined}
      data-blocco={head ? undefined : block.type}
      data-reparto={head ? undefined : (block.department ?? undefined)}
      data-livello={head ? undefined : (block.level ?? undefined)}
      className={cn(
        "re-gruppo mb-4 max-w-[72ch]",
        head && "re-testa rounded-corner-small border-2 border-on-surface bg-surface px-3 py-2",
      )}
    >
      {block.frame ? <h4 className="fr re-titolo mb-1 sd-type-title-small font-bold text-on-surface">{block.frame}</h4> : null}
      <Rows block={block} row={row} />
    </section>
  );
}
