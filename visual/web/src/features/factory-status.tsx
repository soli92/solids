import { useSyncExternalStore } from "react";
import { Mascot } from "@/features/mascot/mascot";
import { MASCOT_STATES } from "@/features/mascot/mascot-states";
import {
  deriveFactoryState,
  deriveMascotState,
  type ConcurrencyContext,
  type TurnContext,
  type WriteContext,
} from "@/lib/factory-state";
import { mascotPref } from "@/lib/mascot-pref";
import { sourcesSentence } from "@/lib/source-status";
import type { ChannelView } from "@/lib/use-channel";

/**
 * What the factory is doing, in words, and the mascot beside it.
 *
 * The text lines are ALWAYS written, whether or not the mascot is shown: everything the mascot can say is
 * said here too (`#stato-frase` for the factory, `#stato-fonti` for the sources, `#stato-scrittura` for the
 * write service). The mascot is drawn after them and is `aria-hidden`; it is never the only carrier.
 */
export function FactoryStatus({ channel }: { channel: ChannelView }) {
  const shown = useSyncExternalStore(mascotPref.subscribe, mascotPref.getSnapshot);
  const snapshot = channel.snapshot;
  const panels = snapshot?.panels ?? [];
  const ctx = {
    turn: snapshot?.turn as TurnContext | undefined,
    write: snapshot?.write as WriteContext | undefined,
    concurrency: snapshot?.concurrency as ConcurrencyContext | undefined,
    panels,
  };
  const factoryText = snapshot ? MASCOT_STATES[deriveFactoryState(ctx)].text : "In attesa del primo stato della factory.";
  const writeOff = ctx.write?.write_available === false;

  return (
    <div id="stato-factory" className="flex min-w-0 items-center gap-3">
      <div className="flex min-w-0 flex-col">
        <p id="stato-frase" className="sd-type-body-medium text-on-surface">
          {factoryText}
        </p>
        {snapshot ? (
          <p id="stato-fonti" className="sd-type-body-small text-on-surface-variant">
            {sourcesSentence(panels)}
          </p>
        ) : null}
        {writeOff ? (
          <p id="stato-scrittura" className="sd-type-body-small text-on-surface-variant">
            {MASCOT_STATES["scrittura-off"].text}
          </p>
        ) : null}
      </div>
      {shown && snapshot ? <Mascot state={deriveMascotState(ctx)} /> : null}
    </div>
  );
}
