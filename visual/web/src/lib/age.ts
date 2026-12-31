import type { HeldPanel, Reading } from "@/lib/channel-types";

/**
 * Age of a datum in whole seconds, or `null` when the server declared none. An unknown age is NOT 0: it is
 * shown as «non osservabile». `nowMs` is the local clock (`ChannelView.nowMs`), so the age keeps growing
 * between messages: the age the server declared plus the time since the message arrived.
 */
export function ageSeconds(declaredS: number | null | undefined, receivedAtMs: number, nowMs: number): number | null {
  if (typeof declaredS !== "number") return null;
  return Math.round(declaredS + Math.max(0, nowMs - receivedAtMs) / 1000);
}

/** Age of a panel: the oldest age declared by its readings. */
export function panelAgeSeconds(panel: HeldPanel, nowMs: number): number | null {
  const ages = (panel.readings ?? []).map((r) => r.age_seconds).filter((a): a is number => typeof a === "number");
  if (ages.length === 0) return null;
  return ageSeconds(Math.max(...ages), panel.receivedAtMs, nowMs);
}

/** Age of one reading of a panel. */
export function readingAgeSeconds(reading: Reading, panel: HeldPanel, nowMs: number): number | null {
  return ageSeconds(reading.age_seconds, panel.receivedAtMs, nowMs);
}

/** A non-breaking space: the unit of an age never wraps away from its number. */
const NBSP = " ";

/**
 * An age a person reads, in whole units: seconds up to two minutes, then minutes, hours up to two days, then days.
 * The one age format of the plancia (TSK-1410): every age on the page goes through here, so «3 min» means the same
 * thing in every panel. Durations and configured intervals (a cycle, a limit) are not ages and keep their seconds.
 */
export function humanAge(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  if (s < 120) return `${s}${NBSP}s`;
  if (s < 7200) return `${Math.floor(s / 60)}${NBSP}min`;
  if (s < 172800) return `${Math.floor(s / 3600)}${NBSP}h`;
  return `${Math.floor(s / 86400)}${NBSP}g`;
}

/** «3 min fa». */
export const humanAgo = (seconds: number): string => `${humanAge(seconds)} fa`;

/** The note of a datum shown while the channel is not connected: how long it has been away. */
export function channelStaleNote(status: string, notConnectedForS: number): string {
  return `stantio: canale ${status === "caduto" ? "caduto" : "in riconnessione"} da ${humanAge(notConnectedForS)}`;
}
