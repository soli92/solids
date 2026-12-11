import type { ChannelState, ChannelStatus, HeldPanel, Panel, Snapshot } from "@/lib/channel-types";

export const STATE_PATH = "/api/state";
export const EVENTS_PATH = "/api/eventi";
/** Without a connection the state is re-read at this interval (declared to the person in the reason text). */
export const FALLBACK_INTERVAL_MS = 5000;
/** A channel that is still opening gets this long before the fallback read starts. */
export const FALLBACK_GRACE_MS = 1500;
const RETRY_MS = 2000;
/** A reconnecting channel becomes "caduto" after this long. */
const FELL_AFTER_MS = 4000;
const MISSED_HEARTBEATS = 2;
const MESSAGE_TYPES = ["state", "panel", "context", "heartbeat", "close"] as const;
type MessageType = (typeof MESSAGE_TYPES)[number];

/** Why commands are off, in words a person can act on. Empty while connected. */
export function commandReason(status: ChannelStatus): string {
  if (status === "connesso") return "";
  const which = status === "caduto" ? "è caduto" : "si sta riconnettendo";
  return `Il canale degli aggiornamenti ${which}: i comandi sono disattivati finché non torna. Ripiego dichiarato: i dati si rileggono ogni ${FALLBACK_INTERVAL_MS / 1000} s.`;
}

/**
 * The data channel. SSE is the normal path; `GET /api/state` is read only while the channel is not
 * connected. Plain object with subscribe/getState so React reads it with `useSyncExternalStore`.
 */
export class DataChannel {
  private state: ChannelState = {
    status: "riconnessione",
    notConnectedSinceMs: Date.now(),
    snapshot: null,
    startingContentSettled: false,
    fallbackFailed: false,
  };
  private listeners = new Set<() => void>();
  private source: EventSource | null = null;
  private retryTimer: ReturnType<typeof setTimeout> | null = null;
  private fellTimer: ReturnType<typeof setTimeout> | null = null;
  private watchdogTimer: ReturnType<typeof setTimeout> | null = null;
  private fallbackTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatMs = 5000;
  /** Local instant of the last state or context message: a slower fallback read must not overwrite it. */
  private lastChannelDataMs = 0;
  private started = false;

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** Not inlined: a status read after an `await` must not be narrowed to its value before it. */
  private isConnected(): boolean {
    return this.state.status === "connesso";
  }

  getState = (): ChannelState => this.state;

  start(): void {
    if (this.started) return;
    this.started = true;
    this.state = { ...this.state, notConnectedSinceMs: Date.now() };
    this.scheduleFallback(FALLBACK_GRACE_MS);
    this.armFell();
    this.connect();
  }

  private set(patch: Partial<ChannelState>): void {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((listener) => listener());
  }

  private setStatus(next: ChannelStatus): void {
    if (next === this.state.status) return;
    const wasConnected = this.state.status === "connesso";
    this.set({
      status: next,
      notConnectedSinceMs: next === "connesso" ? 0 : wasConnected ? Date.now() : this.state.notConnectedSinceMs,
    });
    if (next === "connesso") this.cancelFallback();
    else if (wasConnected) this.scheduleFallback(FALLBACK_GRACE_MS);
  }

  // Fallback read of the whole state: only while the channel is not connected.

  private cancelFallback(): void {
    if (this.fallbackTimer !== null) clearTimeout(this.fallbackTimer);
    this.fallbackTimer = null;
  }

  private scheduleFallback(delayMs: number): void {
    this.cancelFallback();
    this.fallbackTimer = setTimeout(() => void this.readState(), delayMs);
  }

  private async readState(): Promise<void> {
    this.fallbackTimer = null;
    if (this.state.status === "connesso") return;
    const startedMs = Date.now();
    try {
      const response = await fetch(STATE_PATH, { cache: "no-store" });
      if (!response.ok) throw new Error(`state ${response.status}`);
      const data = (await response.json()) as Record<string, unknown>;
      // The channel came back, or delivered newer data, while this read was in flight: it is older.
      if (!this.isConnected() && this.lastChannelDataMs <= startedMs) {
        this.set({ snapshot: toSnapshot(data), startingContentSettled: true, fallbackFailed: false });
      }
    } catch {
      this.set({ fallbackFailed: true, startingContentSettled: true });
    }
    if (!this.isConnected()) this.scheduleFallback(FALLBACK_INTERVAL_MS);
  }

  // SSE.

  private connect(): void {
    this.retryTimer = null;
    if (typeof EventSource === "undefined") {
      this.setStatus("caduto");
      return;
    }
    this.source?.close();
    const source = new EventSource(EVENTS_PATH);
    this.source = source;
    source.addEventListener("open", () => {
      if (this.source !== source) return;
      this.clearFell();
      document.documentElement.setAttribute("data-canale-pronto", "");
      this.setStatus("connesso");
      this.watch();
    });
    for (const type of MESSAGE_TYPES) {
      source.addEventListener(type, (event) => {
        if (this.source === source) this.onMessage(type, (event as MessageEvent<string>).data);
      });
    }
    // Reconnection is ours, not the browser's, so the status and the elapsed time are always true.
    source.addEventListener("error", () => {
      if (this.source === source) this.lost();
    });
  }

  /** A channel that stays unconnected for `FELL_AFTER_MS` is "caduto", whether it never opened or was lost. */
  private armFell(): void {
    if (this.state.status !== "riconnessione" || this.fellTimer !== null) return;
    this.fellTimer = setTimeout(() => {
      this.fellTimer = null;
      if (!this.isConnected()) this.setStatus("caduto");
    }, FELL_AFTER_MS);
  }

  private clearFell(): void {
    if (this.fellTimer !== null) clearTimeout(this.fellTimer);
    this.fellTimer = null;
  }

  private lost(): void {
    this.source?.close();
    this.source = null;
    if (this.watchdogTimer !== null) clearTimeout(this.watchdogTimer);
    if (this.state.status === "connesso") this.setStatus("riconnessione");
    this.armFell();
    if (this.retryTimer !== null) clearTimeout(this.retryTimer);
    this.retryTimer = setTimeout(() => this.connect(), RETRY_MS);
  }

  /** An open but silent channel is not connected: the heartbeat arrives every `heartbeatMs`. */
  private watch(): void {
    if (this.watchdogTimer !== null) clearTimeout(this.watchdogTimer);
    this.watchdogTimer = setTimeout(() => this.lost(), this.heartbeatMs * MISSED_HEARTBEATS + 1000);
  }

  private onMessage(type: MessageType, raw: string): void {
    let data: Record<string, unknown>;
    try {
      data = JSON.parse(raw) as Record<string, unknown>;
    } catch {
      return;
    }
    if (type === "heartbeat") {
      if (typeof data.interval_s === "number") this.heartbeatMs = data.interval_s * 1000;
      this.watch();
      return;
    }
    if (type === "close") {
      this.lost();
      return;
    }
    if (type === "state") {
      const channel = data.channel as { heartbeat_s?: unknown } | undefined;
      if (typeof channel?.heartbeat_s === "number") this.heartbeatMs = channel.heartbeat_s * 1000;
      this.lastChannelDataMs = Date.now();
      this.set({ snapshot: toSnapshot(data), startingContentSettled: true, fallbackFailed: false });
    } else if (this.state.snapshot) {
      const current = this.state.snapshot;
      if (type === "panel") {
        const panel: HeldPanel = { ...(data as unknown as Panel), receivedAtMs: Date.now() };
        const panels = current.panels.some((p) => p.key === panel.key)
          ? current.panels.map((p) => (p.key === panel.key ? panel : p))
          : [...current.panels, panel];
        this.set({ snapshot: { ...current, panels } });
      } else {
        this.lastChannelDataMs = Date.now();
        this.set({ snapshot: { ...current, ...data, panels: current.panels, receivedAtMs: Date.now() } as Snapshot });
      }
    }
    this.watch();
  }
}

function toSnapshot(data: Record<string, unknown>): Snapshot {
  const now = Date.now();
  const panels = ((data.panels as Panel[] | undefined) ?? []).map((panel): HeldPanel => ({ ...panel, receivedAtMs: now }));
  return { ...data, identity: (data.identity as Snapshot["identity"]) ?? {}, panels, receivedAtMs: now } as Snapshot;
}

export const dataChannel = new DataChannel();
