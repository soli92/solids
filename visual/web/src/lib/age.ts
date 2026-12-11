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
