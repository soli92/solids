import { useEffect, useState, useSyncExternalStore } from "react";
import { commandReason, dataChannel } from "@/lib/channel";
import type { ChannelState } from "@/lib/channel-types";

export interface ChannelView extends ChannelState {
  /** Whole seconds since the channel is not connected (0 while connected). */
  notConnectedForS: number;
  commandsEnabled: boolean;
  /** Why commands are off; empty while connected. */
  reason: string;
  /** Local clock, ticking once a second, so that ages shown keep growing. */
  nowMs: number;
}

/** Starts the channel once and mirrors its status on the root element, where tests and the voice navigator read it. */
export function useChannel(): ChannelView {
  const state = useSyncExternalStore(dataChannel.subscribe, dataChannel.getState);
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    dataChannel.start();
    const timer = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-canale", state.status);
    root.setAttribute("data-comandi", state.status === "connesso" ? "attivi" : "disattivati");
  }, [state.status]);

  const connected = state.status === "connesso";
  return {
    ...state,
    nowMs,
    notConnectedForS: connected ? 0 : Math.max(0, Math.floor((nowMs - state.notConnectedSinceMs) / 1000)),
    commandsEnabled: connected,
    reason: commandReason(state.status),
  };
}
