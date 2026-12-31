import { useCallback, useEffect, useRef, useState } from "react";
import type { ThreadOutcome, ThreadReading, ThreadView } from "./types";

export const CHAT_PATH = "/api/chat";

/** One read every two seconds while the conversation is open: the thread changes as its turns run. */
export const READ_INTERVAL_MS = 2000;

/** Closed, the thread is still read, less often: the header button says what is running, asked or ready. */
export const CLOSED_INTERVAL_MS = 10000;

async function read(): Promise<ThreadReading> {
  try {
    const response = await fetch(CHAT_PATH, { cache: "no-store" });
    if (!response.ok) throw new Error(String(response.status));
    return { body: (await response.json()) as ThreadView, reason: null, receivedAtMs: Date.now() };
  } catch {
    return { body: null, reason: `la plancia non risponde a ${CHAT_PATH}`, receivedAtMs: Date.now() };
  }
}

/** The only requests the conversation makes: each asks the runtime to queue, stop or forget. Nothing is written. */
export async function post(path: string, body: object): Promise<{ code: number; outcome: ThreadOutcome | null }> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  let outcome: ThreadOutcome | null = null;
  try {
    outcome = (await response.json()) as ThreadOutcome;
  } catch {
    /* body is not JSON: the status code decides */
  }
  return { code: response.status, outcome };
}

/**
 * The thread, read every `READ_INTERVAL_MS` while the conversation is open and every `CLOSED_INTERVAL_MS` while it
 * is closed (UX/UI review of TSK-1408, F1: a closed sheet must not hide a running message or a ready reply).
 * `last` is the last body read for real: it stays when the plancia stops answering, marked as old, instead of an
 * empty thread.
 */
export function useConversation(open: boolean) {
  const [reading, setReading] = useState<ThreadReading | null>(null);
  const [last, setLast] = useState<ThreadReading | null>(null);
  const busy = useRef(false);
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    const next = await read();
    busy.current = false;
    if (!alive.current) return;
    setReading(next);
    if (next.body) setLast(next);
  }, []);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), open ? READ_INTERVAL_MS : CLOSED_INTERVAL_MS);
    return () => clearInterval(timer);
  }, [open, refresh]);

  return { reading, last, refresh };
}
