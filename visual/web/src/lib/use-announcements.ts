import { useEffect, useRef } from "react";
import { announce, withdrawPending } from "@/lib/announce";
import type { ChannelStatus, Panel } from "@/lib/channel-types";
import { sourceStatus, type SourceStatus } from "@/lib/source-status";

const CHANNEL_SENTENCE: Record<ChannelStatus, string> = {
  connesso: "Canale degli aggiornamenti: connesso. I dati arrivano appena cambiano e i comandi sono di nuovo disponibili.",
  riconnessione:
    "Canale degli aggiornamenti: riconnessione in corso. I dati mostrati possono essere stantii e i comandi sono disattivati.",
  caduto: "Canale degli aggiornamenti: caduto. I dati mostrati sono stantii e i comandi sono disattivati.",
};

/**
 * Announces a change of the connection, apart from the first connection after loading (not news). Not a
 * flow: whoever has lost the channel must hear it at once.
 */
export function useChannelAnnouncements(status: ChannelStatus): void {
  const previous = useRef<ChannelStatus | null>(null);
  const connectedOnce = useRef(false);
  useEffect(() => {
    if (previous.current === status) return;
    previous.current = status;
    if (connectedOnce.current || status !== "connesso") announce(CHANNEL_SENTENCE[status], "sources");
    if (status === "connesso") connectedOnce.current = true;
  }, [status]);
}

/**
 * Announces the sources that are not observable, as a flow (15 s window, see `announce.ts`). A source that
 * goes back to "reading" after being absent stays counted as absent until it is decided again, so a restart
 * (everything "reading", then back) does not announce "all is well" and "all is gone" in turn. A switched-off
 * source (`spenta`) is a choice and is never announced as a fault.
 */
export function useSourceAnnouncements(panels: Panel[]): void {
  const decided = useRef(new Map<string, SourceStatus>());
  const lastSignature = useRef<string | null>(null);
  useEffect(() => {
    if (panels.length === 0) return;
    const absent: string[] = [];
    for (const panel of panels) {
      const status = sourceStatus(panel);
      if (status !== "in-lettura") decided.current.set(panel.key, status);
      if (status === "assente" || (status === "in-lettura" && decided.current.get(panel.key) === "assente")) {
        absent.push(panel.title ?? panel.key);
      }
    }
    const signature = absent.slice().sort().join(",");
    if (signature === lastSignature.current) return;
    lastSignature.current = signature;
    if (absent.length) {
      announce(`Fonti non osservabili (${absent.length}): ${absent.join(", ")}.`, "sources", { flow: true });
    } else {
      withdrawPending("sources");
    }
  }, [panels]);
}
