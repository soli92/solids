import { useEffect, useRef, useState } from "react";
import type { Snapshot } from "@/lib/channel-types";
import type { FactsPayload } from "./types";

export const FACTS_PATH = "/api/fatti";

export interface FactsRead {
  /** The last good read; `null` until the first one and after a failed read. */
  payload: FactsPayload | null;
  /** Why the facts could not be read; `null` while they can. */
  problem: string | null;
  /** Local instant (ms) at which `payload` was read: the ages it declares grow from there. */
  readAtMs: number;
  /** True once a first read, good or failed, has finished. */
  settled: boolean;
}

const FIRST: FactsRead = { payload: null, problem: null, readAtMs: 0, settled: false };

async function readFacts(): Promise<FactsPayload> {
  const response = await fetch(FACTS_PATH, { cache: "no-store" });
  if (!response.ok) throw new Error(`${FACTS_PATH} ha risposto ${response.status}`);
  return (await response.json()) as FactsPayload;
}

/**
 * The facts of the report. They are not part of the data channel's snapshot, so they are read when the snapshot
 * changes (a new state, panel or context message, or a fallback read while the channel is down), never polled.
 * A change that arrives while a read is in flight asks for one more read when it ends, so the last word is always
 * the newest.
 */
export function useFacts(snapshot: Snapshot | null): FactsRead {
  const [read, setRead] = useState<FactsRead>(FIRST);
  const inFlight = useRef(false);
  const again = useRef(false);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  useEffect(() => {
    if (inFlight.current) {
      again.current = true;
      return;
    }
    inFlight.current = true;
    void (async () => {
      do {
        again.current = false;
        try {
          const payload = await readFacts();
          if (alive.current) setRead({ payload, problem: null, readAtMs: Date.now(), settled: true });
        } catch (problem) {
          const text = problem instanceof Error && problem.message ? problem.message : String(problem);
          if (alive.current) setRead({ payload: null, problem: text, readAtMs: Date.now(), settled: true });
        }
      } while (again.current && alive.current);
      inFlight.current = false;
    })();
  }, [snapshot]);

  return read;
}
