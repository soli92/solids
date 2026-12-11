import { DETAIL_ID, countsText, inProgressText } from "./detail";
import type { Composed } from "./read";

export const LIST_HEADING_ID = "departments-list-heading";

/** The list: one button per department (the eight and «Senza reparto»), all of the same height. */
export function DepartmentList({
  items,
  selected,
  onChoose,
}: {
  items: Composed[] | null;
  selected: string | null;
  onChoose: (slug: string) => void;
}) {
  return (
    <div role="region" aria-labelledby={LIST_HEADING_ID} className="flex min-w-0 flex-col gap-2">
      <h4 id={LIST_HEADING_ID} tabIndex={-1} className="sd-type-title-medium text-on-surface">
        Elenco dei reparti
      </h4>
      <ul aria-label="Reparti" className="flex flex-col gap-1">
        {(items ?? []).map((c) => {
          const e = c.entry;
          const current = e.slug === selected;
          const worst = c.dominant && c.dominant.severity !== "info" ? c.dominant.severity : null;
          return (
            <li key={e.slug} className="flex min-w-0">
              <button
                type="button"
                id={`department-${e.slug}`}
                data-rep={e.slug}
                aria-controls={DETAIL_ID}
                aria-current={current ? "true" : undefined}
                onClick={() => onChoose(e.slug)}
                className={`flex min-h-12 w-full flex-col justify-center rounded-corner-small border-s-[6px] px-3 py-1 text-left focus-ring ${
                  current ? "border-on-surface bg-surface-container-highest ring-1 ring-on-surface" : "border-outline bg-surface-container"
                }`}
              >
                <span className="sd-type-label-large flex flex-wrap items-baseline gap-x-2 font-bold text-on-surface">
                  <span data-nome>{e.name}</span>
                  {current ? <span className="sd-type-label-small rounded-corner-extra-small border border-current px-1">mostrato</span> : null}
                </span>
                <span
                  data-peggiore={worst ?? undefined}
                  className={`sd-type-body-small ${worst === "errore" ? "font-bold text-sd-danger-text" : worst === "avviso" ? "font-semibold text-sd-warning-text" : "text-on-surface"}`}
                >
                  {countsText(c)}
                </span>
                <span className="sd-type-body-small text-on-surface-variant">{`${inProgressText(e)} · ${e.agents_count} agenti`}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
