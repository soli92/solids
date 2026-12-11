import { ScrollRegion } from "@/features/scroll-region";
import { SourceLine } from "@/features/source-line";
import { keptId } from "@/lib/keys";
import { StateMark } from "@/features/state-mark";
import { formatAmount, sentence } from "./format";
import type { Unreadable } from "./reading";

export const SCOPE = "costs";

/** A titled block of the panel. The id of the heading is stable: it names the block and its tables. */
export function Block({ id, title, children, className }: { id: string; title: string; children: React.ReactNode; className?: string }) {
  return (
    <section aria-labelledby={`costi-${id}`} data-costi-sezione={id} className={`flex flex-col gap-2 ${className ?? ""}`}>
      <h4 id={`costi-${id}`} className="sd-type-title-medium text-on-surface">
        {title}
      </h4>
      {children}
    </section>
  );
}

/**
 * A source that cannot give a figure: its state sign, what it is, and why. Never a number: not even a 0.
 * `intro` ends with a colon when the reason continues the sentence.
 */
export function Missing({ unreadable, intro }: { unreadable: Unreadable; intro: string }) {
  const word = unreadable.status === "spenta" ? "Spente per scelta" : undefined;
  const reason =
    unreadable.status === "spenta"
      ? `${sentence(unreadable.reason)} Non è un guasto`
      : unreadable.status === "in-lettura"
        ? "lettura in corso: nessun dato ancora ricevuto"
        : unreadable.reason;
  return (
    <p data-costi-manca={unreadable.status} className="sd-type-body-medium text-on-surface">
      <StateMark status={unreadable.status} word={word} /> <strong>{intro}</strong> {sentence(reason, intro.endsWith(":"))}
    </p>
  );
}

/** A table whose last column is numeric: header and figures are aligned at the end of the column. */
export function CostTable({
  id,
  title,
  firstColumn,
  rows,
}: {
  id: string;
  title: string;
  firstColumn: string;
  rows: { key: string; name: string; cost: number | null }[];
}) {
  const headingId = `costi-t-${id}`;
  return (
    <div data-costi-tabella={id} className="flex flex-col gap-1">
      <h5 id={headingId} className="sd-type-title-small text-on-surface">
        {title}
      </h5>
      <ScrollRegion id={keptId(SCOPE, `scroll:${id}`)} label={title}>
        <table aria-labelledby={headingId} className="w-full border-collapse sd-type-body-medium text-on-surface">
          <thead>
            <tr className="border-b border-outline-variant">
              <th scope="col" className="py-1 pr-4 text-start sd-type-label-large">
                {firstColumn}
              </th>
              <th scope="col" className="py-1 text-end sd-type-label-large">
                Costo
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key} className="border-b border-outline-variant last:border-b-0">
                <td className="py-1 pr-4">{row.name}</td>
                <td className="py-1 text-end tabular-nums">{formatAmount(row.cost) ?? "non osservabile"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
    </div>
  );
}

/** Source and age of a block, with the note of a channel that is not connected. */
export function BlockSource({ source, ageS, note, extra }: { source: string | undefined; ageS: number | null; note: string | null; extra?: string }) {
  return <SourceLine source={source} ageS={ageS} note={[extra, note].filter(Boolean).join(" · ") || null} />;
}
