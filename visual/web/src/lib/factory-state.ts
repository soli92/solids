import type { HeldPanel } from "@/lib/channel-types";
import { sourceStatus } from "@/lib/source-status";

/**
 * The parts of the channel's context the status line, the mascot and the settings read. They travel in the
 * snapshot as `turn`, `write`, `concurrency` and `voice` (typed there as unknown): this file is where their
 * shape is declared for the code that reads them.
 */
export interface TurnContext {
  phase?: string;
}
export interface WriteContext {
  write_available?: boolean;
}
export interface ConcurrencyContext {
  other_sessions?: number | null;
}
export interface VoiceContext {
  active?: boolean;
  available?: boolean;
  reason?: string | null;
  voice?: string | null;
  spoken?: number;
  queued?: number;
  unspoken_artifacts?: number;
}

export interface FactoryContext {
  turn?: TurnContext;
  write?: WriteContext;
  concurrency?: ConcurrencyContext;
  panels: HeldPanel[];
}

/** The nine things the factory can be telling people. The table that says them is in `features/mascot`. */
export type FactoryStateId =
  | "inattivo"
  | "in-lavorazione"
  | "attesa-risposta"
  | "concluso"
  | "errore"
  | "non-osservabile"
  | "stantio"
  | "scrittura-off"
  | "concorrenza";

/**
 * The state of the FACTORY, without the sources: what the status sentence says. The state of the sources has
 * its own line (`sourcesSentence`), counted as its own live region, so the sentence does not change when one
 * source is slow.
 */
export function deriveFactoryState(ctx: FactoryContext): FactoryStateId {
  const phase = ctx.turn?.phase;
  if (phase === "errore") return "errore";
  if (phase === "attesa-risposta") return "attesa-risposta";
  if (phase === "in-lavorazione") return "in-lavorazione";
  if ((ctx.concurrency?.other_sessions ?? 0) > 0) return "concorrenza";
  if (phase === "concluso") return "concluso";
  return "inattivo";
}

/**
 * The state the mascot draws: the factory's, plus the sources and the write service. No new truth: every
 * branch is a fact the page already writes as text (`FactoryStatus`), which the parity test checks.
 */
export function deriveMascotState(ctx: FactoryContext): FactoryStateId {
  const phase = ctx.turn?.phase;
  if (phase === "errore") return "errore";
  if (phase === "attesa-risposta") return "attesa-risposta";
  if (phase === "in-lavorazione") return "in-lavorazione";
  if ((ctx.concurrency?.other_sessions ?? 0) > 0) return "concorrenza";
  // The same classification as the counting sentence (`sourcesSentence`): a source still being read or
  // switched off by configuration is not a fault, so the mascot does not draw one.
  const statuses = ctx.panels.map(sourceStatus);
  if (statuses.includes("assente")) return "non-osservabile";
  if (statuses.includes("stantio")) return "stantio";
  if (ctx.write && ctx.write.write_available === false) return "scrittura-off";
  if (phase === "concluso") return "concluso";
  return "inattivo";
}

/** The status of the voice channel as people should read it. */
export type VoiceStatus = "attivo" | "spenta" | "non-disponibile";

const SWITCHED_OFF_BY_CONFIGURATION = /spento nella configurazione/;

/**
 * `spenta` is a choice (the person left it off, or the configuration switches it off) and is never shown as a
 * fault. `non-disponibile` is a fault: something it needs is missing, and the reason says what.
 */
export function voiceStatus(voice: VoiceContext | undefined): VoiceStatus {
  if (!voice) return "spenta";
  if (voice.active) return "attivo";
  if (voice.available === false && !SWITCHED_OFF_BY_CONFIGURATION.test(voice.reason ?? "")) return "non-disponibile";
  return "spenta";
}
