import { CircleAlert, CircleCheck, Clock, LoaderCircle } from "lucide-react";
import type { ComponentType } from "react";
import type { QueueEntry } from "./types";
import { humanAgo } from "@/lib/age";

const SIGN: Record<string, { word: string; Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }> }> = {
  "in coda": { word: "In coda", Icon: Clock },
  "in corso": { word: "In corso", Icon: LoaderCircle },
  fatta: { word: "Concluso", Icon: CircleCheck },
  errore: { word: "Errore", Icon: CircleAlert },
};

/** The one state sign of an entry: the word, with an icon that reinforces it and never replaces it. */
function StateSign({ status }: { status: string }) {
  const sign = SIGN[status] ?? { word: status, Icon: Clock };
  return (
    <span data-segno-stato={status} className="sd-type-label-large inline-flex items-center gap-1 text-on-surface">
      <sign.Icon aria-hidden className="size-4" />
      {sign.word}
    </span>
  );
}

/**
 * What this console sent and the state of each: the ones finished, the one running, the queue. Age since
 * sending, never the clock time. The console does not see the work of other sessions.
 */
export function Queue({ queue, nowMs }: { queue: QueueEntry[]; nowMs: number }) {
  return (
    <div className="flex flex-col gap-2">
      <p className="sd-type-body-medium text-on-surface-variant">
        I comandi partono uno alla volta, nell&apos;ordine di arrivo. Qui c&apos;è ciò che questa plancia ha inviato: la
        plancia non vede né blocca il lavoro delle altre sessioni.
      </p>
      <p hidden={queue.length > 0} id="coda-vuota" className="sd-type-body-medium text-on-surface">
        Nessun comando inviato da questa plancia.
      </p>
      <ol id="coda-azioni" aria-label="Comandi inviati e loro stato" hidden={queue.length === 0} className="flex flex-col gap-2">
        {queue.map((entry) => (
          <li
            key={entry.id}
            data-stato={entry.status}
            className="flex flex-wrap items-center gap-2 rounded-corner-medium bg-surface-container px-4 py-2"
          >
            {entry.sent_at !== undefined ? (
              <span className="sd-type-body-small text-on-surface-variant">
                {`inviato ${humanAgo(nowMs / 1000 - entry.sent_at)}`}
              </span>
            ) : null}
            <code>{entry.directive}</code>
            <StateSign status={entry.status} />
            {entry.error ? <span className="sd-type-body-small text-on-surface">{`Perché: ${entry.error}`}</span> : null}
          </li>
        ))}
      </ol>
    </div>
  );
}
