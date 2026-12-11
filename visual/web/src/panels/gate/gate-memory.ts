import { useSyncExternalStore } from "react";

/**
 * What the gate panel remembers between two readings: the answer just sent. After the answer the reading no
 * longer carries the question; without this memory the outcome would vanish at the first update and leave
 * «Nessun gate in attesa» in its place. Held outside the component so a change of sector does not lose it.
 */
export interface GateOutcome {
  /** The answer sent («Sì» / «No»); absent for a failure. */
  answer?: string;
  /** Why the answer did not go out. */
  error?: string;
  /** The question the answer was for. */
  question: string | null;
  /** True once a reading without a question has been seen after the answer. */
  questionGone: boolean;
}

interface Memory {
  outcome: GateOutcome | null;
  inFlight: boolean;
}

let memory: Memory = { outcome: null, inFlight: false };
const listeners = new Set<() => void>();

function set(next: Memory): void {
  memory = next;
  listeners.forEach((listener) => listener());
}

export const gateMemory = {
  get: (): Memory => memory,
  subscribe(listener: () => void): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
  setInFlight: (inFlight: boolean) => set({ ...memory, inFlight }),
  setOutcome: (outcome: GateOutcome | null) => set({ ...memory, outcome }),
  /**
   * An outcome dissolves only when a NEW question shows up: the same question still in the reading right after
   * the send means the reading has not caught up with the answer yet.
   */
  reconcile(question: string | null): void {
    const outcome = memory.outcome;
    if (!outcome) return;
    if (outcome.answer) {
      if (!question && !outcome.questionGone) set({ ...memory, outcome: { ...outcome, questionGone: true } });
      else if (question && (question !== outcome.question || outcome.questionGone)) set({ ...memory, outcome: null });
    } else if (outcome.error && question !== outcome.question) {
      set({ ...memory, outcome: null });
    }
  },
};

export function useGateMemory(): Memory {
  return useSyncExternalStore(gateMemory.subscribe, gateMemory.get);
}
