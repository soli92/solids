// Grouping is always on: Italian does not group four digits by default, and «6300,00» beside «41.200,00» reads badly.
const GROUPING = { useGrouping: "always" as unknown as boolean };
const money = new Intl.NumberFormat("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: 2, ...GROUPING });
const whole = new Intl.NumberFormat("it-IT", { maximumFractionDigits: 0, ...GROUPING });

export const formatWhole = (n: number): string => whole.format(n);

/**
 * An amount is always «digits + USD». Below one cent it is not zero: it says so. Zero is written only when the
 * measure really is zero. `null` when there is no number: the caller says «non osservabile», never 0.
 */
export function formatAmount(value: number | null | undefined, exact?: number | null): string | null {
  const v = typeof exact === "number" ? exact : value;
  if (typeof v !== "number" || !Number.isFinite(v)) return null;
  if (v > 0 && v < 0.005) return "meno di 0,01 USD";
  return `${money.format(v)} USD`;
}

/** A reason is a sentence: capital initial, final stop, no «spenta:» prefix; it continues in lower case after a colon. */
export function sentence(reason: string | null | undefined, continues = false): string {
  let t = String(reason || "ragione non dichiarata").trim().replace(/^spenta:\s*/i, "");
  const acronym = /^[A-ZÀ-Ý]{2}/.test(t) || /^[A-Z]+-\d/.test(t);
  t = (continues && !acronym ? t.charAt(0).toLowerCase() : t.charAt(0).toUpperCase()) + t.slice(1);
  return /[.!?…]$/.test(t) ? t : `${t}.`;
}
