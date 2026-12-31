/** One message of `GET /api/chat` (`visual/chat.py`, `Message.as_dict`). */
export interface ThreadMessage {
  id: string;
  text: string;
  sent_at: number;
  turn: string;
  /** `in coda | in corso | fatta | errore | fermata` (the values stay Italian: they come from `Turn.status`). */
  status: string;
  reply: string | null;
  steps: string[];
  question: string | null;
  error: string | null;
  continues_session: boolean;
}

/** Whether the messages of the thread continue one session; `supported: null` when it cannot be verified. */
export interface Continuity {
  supported: boolean | null;
  session: string | null;
  reason: string | null;
}

export interface ThreadView {
  messages: ThreadMessage[];
  continuity: Continuity;
  max_messages: number;
  in_memory: boolean;
}

/** A read of `/api/chat`: `body` is null when the plancia did not answer, with the reason. */
export interface ThreadReading {
  body: ThreadView | null;
  reason: string | null;
  receivedAtMs: number;
}

/** The answer of `POST /api/chat`, `/api/chat/ferma`, `/api/chat/nuovo`. */
export interface ThreadOutcome {
  status: string;
  reason?: string;
  consequence?: string;
  position?: number;
  message?: string | null;
  turn?: string;
}
