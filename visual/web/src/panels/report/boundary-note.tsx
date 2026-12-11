import { useEffect, useState } from "react";
import { keptId } from "@/lib/keys";
import { useKeptOpen } from "@/lib/kept-ui";
import { cn } from "@/lib/utils";
import { ASPECTS, NOT_A_PROOF, verify, type CheckResult } from "./boundary-check";
import type { FactsPayload } from "./types";

const SCOPE = "report-boundary";
const LABELS = new Map(ASPECTS);

/**
 * Name of the DOM event that asks the note for a check on the DOM as it is now, with the payload given in
 * `detail.payload` (default: the one drawn), and answers in `detail.result`. It is how a test alters the drawn
 * page and calls the verifier again without waiting for a render, which would rewrite what was altered.
 */
export const CHECK_EVENT = "boundary-check";

/**
 * The note «Verifica del confine»: last element of the report. The outcome and the signal that the check ran are
 * attributes of the section (`data-verifica-esito`, `data-verifica-pronta`): whoever waits for them does not use
 * timed waits. The list of the checks sits in a `<details>`, opened when one fails, otherwise as the person left it
 * (closed if never opened: the count is already in the sentence above).
 */
export function BoundaryNote({
  result,
  root,
  payload,
}: {
  result: CheckResult | null;
  root: () => HTMLElement | null;
  payload: FactsPayload | null;
}) {
  const [section, setSection] = useState<HTMLElement | null>(null);
  const failed = result !== null && result.outcome !== "pass";
  const [kept, setKept] = useKeptOpen(keptId(SCOPE, "list"));
  // A list opened by force (a failed check) is not the person's choice; it becomes one if they close it.
  const [dismissed, setDismissed] = useState(false);
  useEffect(() => {
    if (!failed) setDismissed(false);
  }, [failed]);

  useEffect(() => {
    if (!section) return;
    const onCheck = (event: Event) => {
      const detail = (event as CustomEvent<{ payload?: FactsPayload; result?: CheckResult }>).detail;
      const target = root();
      const data = detail.payload ?? payload;
      if (target && data) detail.result = verify(target, data);
    };
    section.addEventListener(CHECK_EVENT, onCheck);
    return () => section.removeEventListener(CHECK_EVENT, onCheck);
  }, [section, root, payload]);

  const done = result?.checks.filter((x) => x.ok).length ?? 0;
  const total = result?.checks.length ?? 0;
  const note = "max-w-[52ch] sd-type-body-medium text-on-surface-variant";
  return (
    <section
      ref={setSection}
      id="verifica-confine"
      data-verifica-confine=""
      data-verifica-esito={result?.outcome}
      data-verifica-pronta={result ? "" : undefined}
      aria-labelledby={result ? "t-verifica-confine" : undefined}
      className="mt-4 min-w-0 border-t border-outline-variant pt-2"
    >
      {result ? (
        <>
          <h4 id="t-verifica-confine" className="mb-1 sd-type-title-small text-on-surface">
            Verifica del confine
          </h4>
          <p className={cn("nota my-1", note)}>
            Controllo sul Resoconto che vedi, rifatto a ogni aggiornamento: {done} aspetti superati su {total}.
          </p>
          <details
            className="ver-dett"
            data-forzato={failed && !dismissed ? "" : undefined}
            open={failed ? !dismissed : kept}
            onToggle={(event) => {
              const open = event.currentTarget.open;
              if (failed) setDismissed(!open);
              else setKept(open);
            }}
          >
            <summary className="sd-type-label-large flex min-h-12 cursor-pointer items-center text-on-surface focus-ring">
              Mostra i {total} controlli
            </summary>
            <ul className="ver-lista my-1 list-none p-0">
              {result.checks.map((x) => (
                <li
                  key={x.id}
                  data-v={x.id}
                  data-esito={x.ok ? "ok" : "fail"}
                  className="my-1 max-w-[52ch] sd-type-body-medium text-on-surface wrap-anywhere"
                >
                  <span aria-hidden="true">{x.ok ? "✓ " : "■ "}</span>
                  <strong className={x.ok ? undefined : "text-sd-danger-text underline"}>
                    {x.ok ? "superato" : "NON superato"}
                  </strong>
                  {` · ${LABELS.get(x.id)}`}
                  {x.ok ? "" : ` — ${x.detail}`}
                </li>
              ))}
            </ul>
          </details>
          <p className={cn("nota my-1", note)}>{NOT_A_PROOF}</p>
          <p className={cn("nota my-1", note)}>
            Il controllo cerca i modi più comuni di nascondere un fatto: gli altri non sono controllati.
          </p>
        </>
      ) : null}
    </section>
  );
}
