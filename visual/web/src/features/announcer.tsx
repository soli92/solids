import { useSyncExternalStore } from "react";
import { announceStore, REGION_IDS } from "@/lib/announce";
import { cn } from "@/lib/utils";

/**
 * The two live regions, always in the page and visible only to assistive technology. `polite`, not
 * `assertive`: an announcement that interrupts the reading in progress informs less than it disturbs.
 */
export function Announcer() {
  const { regions } = useSyncExternalStore(announceStore.subscribe, announceStore.getState);
  return (
    <>
      <p role="status" aria-live="polite" id={REGION_IDS.action} className="sr-only">
        {regions.action}
      </p>
      <p role="status" aria-live="polite" id={REGION_IDS.sources} className="sr-only">
        {regions.sources}
      </p>
    </>
  );
}

/**
 * A visible `log` of the outcomes of commands, next to the commands: whoever zooms in sees it where they
 * pressed. Entries are added, the last three stay.
 */
export function OutcomeLog({ className }: { className?: string }) {
  const { outcomes } = useSyncExternalStore(announceStore.subscribe, announceStore.getState);
  return (
    <div role="log" aria-label="Esito dei comandi" id="esito-comando" className={cn("flex flex-col gap-1", className)}>
      {outcomes.map((entry) => (
        <p key={entry.id} data-problema={entry.problem ? "" : undefined} className="sd-type-body-medium text-on-surface">
          {entry.problem ? "Problema: " : ""}
          {entry.text}
        </p>
      ))}
    </div>
  );
}
