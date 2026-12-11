/** The part of the channel state the commands panel reads: `write` (catalogue, queue, availability). */

export interface CommandArgument {
  name: string;
  description: string;
}

export interface CommandAction {
  directive: string;
  name: string;
  description?: string;
  family?: string;
  /** `acceso | spento | non verificabile` (the values stay Italian). */
  status: string;
  reason?: string | null;
  consequence?: string | null;
  class?: string;
  hard_to_undo?: boolean;
  required?: boolean;
  highlighted?: boolean;
  argument?: CommandArgument | null;
}

export interface QueueEntry {
  id: string;
  directive: string;
  /** `in coda | in corso | fatta | errore` */
  status: string;
  error?: string | null;
  sent_at?: number;
}

export interface WriteState {
  write_available?: boolean;
  unavailable_reason?: string | null;
  current_turn?: unknown;
  actions?: CommandAction[];
  commands?: CommandAction[];
  queue?: QueueEntry[];
}

export interface ConcurrencyState {
  warning?: string | null;
  observation_age_s?: number | null;
}

/** The answer of `POST /api/invia`. */
export interface SendOutcome {
  status: string;
  reason?: string;
  consequence?: string;
  position?: number;
}
