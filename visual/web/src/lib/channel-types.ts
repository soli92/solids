/**
 * Shapes carried by the data channel (`GET /api/state` and the SSE messages `state`, `panel`, `context`).
 * Only the keys the shell reads are typed. The inner keys of `detail` and `value` inside a reading are
 * renamed elsewhere, so they pass through untyped.
 */

export type ChannelStatus = "connesso" | "riconnessione" | "caduto";

export interface Reading {
  key?: string;
  label?: string;
  source?: string;
  available?: boolean;
  stale?: boolean;
  reason?: string | null;
  age_seconds?: number | null;
  data_age_seconds?: number | null;
  observed_at?: number | null;
  empty_label?: string;
  detail?: unknown;
  value?: unknown;
}

export interface Panel {
  key: string;
  title?: string;
  description?: string;
  source?: string;
  observable?: boolean;
  disabled?: boolean;
  loading?: boolean;
  loading_for_s?: number;
  readings?: Reading[];
}

/** A panel as held by the shell: the server data plus the local instant it was received. */
export interface HeldPanel extends Panel {
  receivedAtMs: number;
}

export interface Identity {
  title?: string;
  pattern_version?: string;
  [key: string]: unknown;
}

/** The whole state; `turn`, `write`, `concurrency`, `voice` pass through for the panels that read them. */
export interface Snapshot {
  identity: Identity;
  panels: HeldPanel[];
  turn?: unknown;
  write?: unknown;
  concurrency?: unknown;
  voice?: unknown;
  observed_at?: string;
  receivedAtMs: number;
}

export interface ChannelState {
  status: ChannelStatus;
  /** Local instant (ms) since which the channel is not connected; 0 while connected. */
  notConnectedSinceMs: number;
  snapshot: Snapshot | null;
  /** True once the starting content is there: a first state, or a first fallback read that failed. */
  startingContentSettled: boolean;
  /** Last fallback read failed: the facts shown are older than they look. */
  fallbackFailed: boolean;
}
