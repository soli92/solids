import type { CommandAction } from "./types";

/**
 * The one search rule: every word typed must appear in the family, the name, the directive or the description.
 * No cap on the number of results.
 */
export function matches(action: CommandAction, query: string): boolean {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return true;
  const haystack = [action.family, action.name, action.directive, action.description].join(" ").toLowerCase();
  return words.every((word) => haystack.includes(word));
}

/** Groups by family, keeping the order the catalogue came in. */
export function byFamily(actions: CommandAction[]): Map<string, CommandAction[]> {
  const families = new Map<string, CommandAction[]>();
  for (const action of actions) {
    const name = action.family || "Altri comandi";
    const list = families.get(name);
    if (list) list.push(action);
    else families.set(name, [action]);
  }
  return families;
}

/** A string safe inside an element id. */
export const safeId = (text: string): string => text.replace(/\W+/g, "");

/** Descriptions of the catalogue do not always end with a full stop: add it before the class sentence. */
export const withStop = (text: string): string => {
  const t = text.trim();
  return /[.!?…]$/.test(t) ? t : `${t}.`;
};

export function classSentence(action: CommandAction): string {
  if (action.class === "solo-lettura") return "Solo lettura: parte subito.";
  if (action.class === "non-classificato") {
    return "Non classificato: la plancia non sa cosa modifica. Chiede una conferma prima di partire.";
  }
  return "Chiede una conferma prima di partire.";
}
