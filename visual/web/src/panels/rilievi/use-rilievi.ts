import { useCallback, useEffect, useRef, useState } from "react";
import type { ChannelView } from "@/lib/use-channel";
import type { Candidate, HeldReading, RilieviReading } from "./types";

/** At most one read a second: the server state message arrives about twice a second. */
export const MIN_INTERVAL_MS = 1000;

const UNREACHABLE: RilieviReading = {
  observable: false,
  reason: "la plancia non risponde a /api/rilievi",
  source: "/api/rilievi",
  candidates: null,
  last_block_age_s: null,
};

async function read(): Promise<HeldReading> {
  let body: RilieviReading;
  try {
    const response = await fetch("/api/rilievi", { cache: "no-store" });
    if (!response.ok) throw new Error(String(response.status));
    body = (await response.json()) as RilieviReading;
  } catch {
    body = UNREACHABLE;
  }
  return { ...body, receivedAtMs: Date.now() };
}

/**
 * The candidates, read from `GET /api/rilievi` each time the channel delivers a state (and right after an
 * action). `candidates` is the last list read for real: it stays on the page when the source falls, so the
 * person sees an old list marked as such instead of an empty one.
 */
export function useRilievi(channel: ChannelView) {
  const [reading, setReading] = useState<HeldReading | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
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
    if (next.observable && Array.isArray(next.candidates)) setCandidates(next.candidates);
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

  return { reading, candidates, refresh };
}
