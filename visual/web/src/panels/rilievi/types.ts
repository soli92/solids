/** Shapes of `GET /api/rilievi` and `POST /api/rilievi/azione`. */

export type Decision = "conferma" | "riclassifica" | "scarta";

export const CLASSES = ["A", "B", "C", "D"] as const;

export interface Candidate {
  id: string;
  text?: string | null;
  quote?: string | null;
  time?: string | null;
  proposed_class?: string | null;
  rationale?: string | null;
  /** `proposto | confermato | scartato` (the values stay Italian). */
  status?: string | null;
  cn?: string | null;
  speaker_unattributed?: boolean;
}

export interface ActionsState {
  available: boolean;
  reason: string | null;
  /** Name of the declared minutes file, never its path. */
  minutes: string | null;
}

export interface RilieviReading {
  observable: boolean;
  reason: string | null;
  source: string;
  candidates: Candidate[] | null;
  last_block_age_s: number | null;
  cursor?: unknown;
  actions?: ActionsState;
}

/** A reading with the local instant it was received, so its age keeps growing between reads. */
export interface HeldReading extends RilieviReading {
  receivedAtMs: number;
}

export interface ActionRequest {
  action: Decision;
  id: string;
  class?: string;
  reason?: string;
}

export interface ActionResult {
  action?: string;
  reason?: string;
  class?: string;
  cn?: string;
  segments?: unknown;
  time?: string;
  deleted?: boolean;
}

export interface ActionOutcome {
  /** `eseguito | rifiutato | conflitto | non-disponibile` */
  status: string;
  reason?: string;
  result?: ActionResult;
}
