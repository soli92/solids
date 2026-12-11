import type { Panel } from "@/lib/channel-types";
import type { SourceStatus } from "@/lib/source-status";
import type { ChannelView } from "@/lib/use-channel";

export interface GateReading {
  status: SourceStatus;
  /** Why the gate cannot be read; set only when `status` is `assente`. */
  reason: string | null;
  question: string | null;
  /** True when an answer could go out: channel connected and the runtime able to take a write. */
  canAnswer: boolean;
  /** Why an answer cannot go out right now; empty when it can. */
  answerBlock: string;
}

export const SOURCE = "canale della plancia in memoria (turn)";
export const LIMIT_SESSION = "La plancia non vede i gate di una sessione indipendente: le domande compaiono nel terminale.";
export const LIMIT_MEMORY = "Lo stato del gate vive in memoria nella plancia e si perde al riavvio della plancia.";

const UNREADABLE = "canale non disponibile";

/** The turn as the channel carries it: only the keys the gate reads. Anything else is not a readable turn. */
function readTurn(value: unknown): { question: string | null } | null {
  if (!value || typeof value !== "object") return null;
  const turn = value as Record<string, unknown>;
  if (typeof turn.phase !== "string") return null;
  return { question: typeof turn.question === "string" && turn.question ? turn.question : null };
}

/** The single hook of the reading: the whole panel draws from what this returns. */
export function readGate(channel: ChannelView): GateReading {
  const snapshot = channel.snapshot;
  const none = { question: null, canAnswer: false, answerBlock: "" };
  if (!snapshot) {
    return channel.fallbackFailed
      ? { ...none, status: "assente", reason: UNREADABLE }
      : { ...none, status: "in-lettura", reason: null };
  }
  const turn = readTurn(snapshot.turn);
  // A failed fallback read while the channel is down: nothing says whether the question is still waiting.
  if (!turn || (!channel.commandsEnabled && channel.fallbackFailed)) {
    return { ...none, status: "assente", reason: UNREADABLE };
  }
  const write = snapshot.write as { write_available?: unknown } | undefined;
  const answerBlock = !channel.commandsEnabled
    ? "Non posso rispondere da qui: canale non disponibile."
    : write?.write_available === false
      ? "Non posso rispondere da qui: il runtime non accetta risposte in questo momento."
      : "";
  return {
    status: channel.commandsEnabled ? "ok" : "stantio",
    reason: null,
    question: turn.question,
    canAnswer: answerBlock === "",
    answerBlock,
  };
}

/** The cost-alert notices not yet taken in charge: a state of the cost readings, not of the gate channel. */
export type CostNotice =
  | { kind: "pending"; count: number; panel: Panel }
  | { kind: "none"; panel: Panel }
  | { kind: "off"; panel: Panel }
  | { kind: "unreadable"; panel: Panel; reason: string };

export function readCostNotice(panels: Panel[]): CostNotice | null {
  const panel = panels.find((p) => p.key === "cost_alert");
  if (!panel) return null;
  if (panel.disabled === true) return { kind: "off", panel };
  const reading = (panel.readings ?? []).find((r) => r.key === "cost_alert.pending");
  if (!panel.observable || !reading || reading.available === false) {
    return { kind: "unreadable", panel, reason: reading?.reason ?? "la fonte non è leggibile" };
  }
  const count = Number(reading.value) || 0;
  return count > 0 ? { kind: "pending", count, panel } : { kind: "none", panel };
}
