import { useCallback, useEffect, useRef, useState } from "react";
import type { ChannelView } from "@/lib/use-channel";
import type { ConsoleReading, HeldConsole } from "./types";

export const CONSOLE_PATH = "/api/console";

/** At most one read every two seconds: `/api/console` composes the whole observed state. */
export const MIN_INTERVAL_MS = 2000;

async function read(): Promise<HeldConsole> {
  try {
    const response = await fetch(CONSOLE_PATH, { cache: "no-store" });
    if (!response.ok) throw new Error(String(response.status));
    return { body: (await response.json()) as ConsoleReading, reason: null, receivedAtMs: Date.now() };
  } catch {
    return { body: null, reason: `la plancia non risponde a ${CONSOLE_PATH}`, receivedAtMs: Date.now() };
  }
}

/**
 * The console, read again each time the channel delivers a state (at most every `MIN_INTERVAL_MS`). `last` is
 * the last body read for real: it stays on the page when the source falls, marked as old, instead of an empty
 * stream.
 */
export function useConsole(channel: ChannelView) {
  const [reading, setReading] = useState<HeldConsole | null>(null);
  const [last, setLast] = useState<HeldConsole | null>(null);
  const busy = useRef(false);
  const lastMs = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    const next = await read();
    busy.current = false;
    lastMs.current = Date.now();
    if (!alive.current) return;
    setReading(next);
    if (next.body) setLast(next);
  }, []);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (timer.current !== null) clearTimeout(timer.current);
    };
  }, []);

  const tick = channel.snapshot?.receivedAtMs ?? 0;
  useEffect(() => {
    if (timer.current !== null) return;
    const wait = Math.max(0, MIN_INTERVAL_MS - (Date.now() - lastMs.current));
    timer.current = setTimeout(() => {
      timer.current = null;
      void refresh();
    }, wait);
  }, [tick, refresh]);

  return { reading, last };
}
