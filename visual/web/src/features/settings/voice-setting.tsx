import { useRef, useState } from "react";
import { Switch } from "@/components/ui/switch";
import { REASON_ID } from "@/features/channel-status";
import { announce } from "@/lib/announce";
import { voiceStatus, type VoiceContext } from "@/lib/factory-state";
import type { ChannelView } from "@/lib/use-channel";

/**
 * The answer to the last switch. It is newer than a context message that was already there, so it wins until a
 * newer context arrives. Held by the always-mounted settings, so closing the sheet does not forget it.
 */
export interface VoiceReply {
  voice: VoiceContext;
  atMs: number;
}

export const VOICE_PATH = "/api/voce";
const NOTE_ID = "voce-stato";

/** The sentence under the switch. It carries the reason when the channel cannot be switched on. */
export function voiceNote(voice: VoiceContext | undefined): string {
  const status = voiceStatus(voice);
  if (status === "non-disponibile") return `Il canale vocale non è disponibile: ${voice?.reason}.`;
  if (status === "attivo") {
    return (
      `Voce ${voice?.voice}: ${voice?.spoken ?? 0} frasi lette ad alta voce. ` +
      `I file prodotti non vengono mai letti (${voice?.unspoken_artifacts ?? 0} finora).`
    );
  }
  if (voice && voice.available === false && voice.reason) {
    return `Il canale vocale è spento: ${voice.reason}. I file prodotti non vengono mai letti.`;
  }
  return "Il canale vocale legge ad alta voce le stesse frasi dello schermo. I file prodotti non vengono mai letti.";
}

/**
 * The voice channel switch. The only thing sent to the server is `{ enable: boolean }`: nothing the page shows
 * (and so no content of a produced file) can reach the synthesiser from here.
 *
 * Off is a choice (`spenta`), not a fault: it has no alarm look and no problem announcement. A channel that
 * cannot be switched on keeps the switch focusable (`aria-disabled`), says why in the note it is described by,
 * and the press does nothing.
 */
export function VoiceSetting({
  channel,
  reply,
  onReply,
}: {
  channel: ChannelView;
  reply: VoiceReply | null;
  onReply: (reply: VoiceReply) => void;
}) {
  const snapshot = channel.snapshot;
  const [inFlight, setInFlight] = useState(false);
  const busy = useRef(false);
  const fromChannel = snapshot?.voice as VoiceContext | undefined;
  const voice = reply && (!snapshot || reply.atMs >= snapshot.receivedAtMs) ? reply.voice : fromChannel;

  const status = voiceStatus(voice);
  const blocked = status === "non-disponibile";
  const commandsOff = !channel.commandsEnabled;

  async function toggle(enable: boolean) {
    if (busy.current) return;
    if (blocked) {
      announce(voiceNote(voice));
      return;
    }
    if (commandsOff) return;
    busy.current = true;
    setInFlight(true);
    try {
      const response = await fetch(VOICE_PATH, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enable }),
      });
      const body = (await response.json()) as VoiceContext;
      onReply({ voice: body, atMs: Date.now() });
      announce(
        body.active
          ? "Canale vocale attivo."
          : body.available === false && voiceStatus(body) === "non-disponibile"
            ? `Canale vocale non disponibile: ${body.reason}`
            : "Canale vocale disattivato.",
      );
    } catch {
      announce("Il cambio del canale vocale non è andato a buon fine: il servizio non ha risposto.");
    } finally {
      busy.current = false;
      setInFlight(false);
    }
  }

  const describedBy = commandsOff ? `${NOTE_ID} ${REASON_ID}` : NOTE_ID;
  return (
    <div className="flex flex-col gap-2" data-voice-status={status}>
      <div className="flex min-h-12 items-center justify-between gap-4">
        <label htmlFor="voce-toggle" className="sd-type-title-small text-on-surface">
          Canale vocale
        </label>
        <Switch
          id="voce-toggle"
          checked={status === "attivo"}
          aria-describedby={describedBy}
          aria-disabled={blocked || inFlight || commandsOff ? true : undefined}
          onCheckedChange={(next) => void toggle(next)}
        />
      </div>
      <p id={NOTE_ID} className="sd-type-body-small text-on-surface-variant">
        {voiceNote(voice)}
      </p>
    </div>
  );
}
