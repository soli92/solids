import { useEffect, useRef, useState } from "react";
import type { ChannelView } from "@/lib/use-channel";
import type { DataStatus } from "./types";

const PATH = "/api/stato-dati";
/** The sources are re-read when the channel brings news, but never more often than this: no tight polling. */
export const MIN_INTERVAL_MS = 10000;

export interface DataStatusView {
  /** The last reading that succeeded, or `null` when none ever did. */
  data: DataStatus | null;
  receivedAtMs: number;
  /** The service never answered: nothing was read, so no number is shown. */
  neverRead: boolean;
  /** A re-read failed after a success: the last reading stays, declared old. */
  refreshFailed: boolean;
}

let last: { data: DataStatus; receivedAtMs: number } | null = null;

/**
 * Reads `/api/stato-dati` once on mount and again when the data channel delivers a new state, one request at a
 * time and at most one per `MIN_INTERVAL_MS`. A failed read never zeroes or hides the last good one.
 */
export function useDataStatus(channel: ChannelView): DataStatusView {
  const [view, setView] = useState<DataStatusView>(() => ({
    data: last?.data ?? null,
    receivedAtMs: last?.receivedAtMs ?? 0,
    neverRead: false,
    refreshFailed: false,
  }));
  const inFlight = useRef(false);
  const startedAt = useRef(-Infinity);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const alive = useRef(true);

  const read = useRef(async () => {
    inFlight.current = true;
    startedAt.current = Date.now();
    try {
      const response = await fetch(PATH, { cache: "no-store" });
      if (!response.ok) throw new Error(`status ${response.status}`);
      const data = (await response.json()) as DataStatus;
      last = { data, receivedAtMs: Date.now() };
      if (alive.current) setView({ data, receivedAtMs: last.receivedAtMs, neverRead: false, refreshFailed: false });
    } catch (problem) {
      console.error("[plancia] data status", problem);
      if (alive.current) setView((v) => (v.data ? { ...v, refreshFailed: true } : { ...v, neverRead: true }));
    } finally {
      inFlight.current = false;
    }
  });

  const request = useRef(() => {
    if (inFlight.current || timer.current !== null) return;
    const wait = MIN_INTERVAL_MS - (Date.now() - startedAt.current);
    if (wait <= 0) {
      void read.current();
      return;
    }
    timer.current = setTimeout(() => {
      timer.current = null;
      if (!inFlight.current) void read.current();
    }, wait);
  });

  useEffect(() => {
    alive.current = true;
    startedAt.current = -Infinity;
    request.current();
    return () => {
      alive.current = false;
      if (timer.current !== null) clearTimeout(timer.current);
      timer.current = null;
    };
  }, []);

  const news = channel.snapshot?.receivedAtMs;
  useEffect(() => {
    if (news !== undefined) request.current();
  }, [news]);

  return view;
}
