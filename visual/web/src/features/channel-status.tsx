import { Check, RefreshCw, X } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ChannelView } from "@/lib/use-channel";
import { humanAge } from "@/lib/age";

export const REASON_ID = "canale-ragione";

const TEXT = {
  connesso: "Aggiornamenti connessi",
  riconnessione: "riconnessione in corso",
  caduto: "canale caduto",
} as const;

/** The channel status as written text plus an icon: never colour alone. */
export function ChannelChip({ channel }: { channel: ChannelView }) {
  const Icon = channel.status === "connesso" ? Check : channel.status === "caduto" ? X : RefreshCw;
  const text =
    channel.status === "connesso" ? TEXT.connesso : `Aggiornamenti: ${TEXT[channel.status]} da ${humanAge(channel.notConnectedForS)}`;
  return (
    <span
      id="canale-chip"
      data-stato={channel.status}
      className={cn(
        "sd-type-label-large inline-flex min-h-8 items-center gap-2 rounded-corner-full px-3",
        channel.status === "connesso" ? "bg-surface-container-highest text-on-surface" : "bg-destructive-container text-destructive-container-foreground",
      )}
    >
      <Icon aria-hidden="true" className="size-4" />
      <span>{text}</span>
    </span>
  );
}

/** Says why commands are off. Hidden while connected. */
export function ChannelReason({ channel }: { channel: ChannelView }) {
  return (
    <p id={REASON_ID} role="status" hidden={channel.commandsEnabled} className="sd-type-body-medium text-on-surface">
      {channel.commandsEnabled ? "" : channel.reason}
    </p>
  );
}
