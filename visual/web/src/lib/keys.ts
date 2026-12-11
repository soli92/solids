import type { Panel, Reading } from "@/lib/channel-types";

/**
 * Reconciliation keys. React keeps a DOM node (and so the focus, the typed text and the scroll inside it)
 * for as long as its key and its position in the tree are the same. So a list that is fed by the channel is
 * keyed by what the server calls the item, never by its position and never by anything derived from its
 * content (a title, an age, a state). A restart of the data makes panels go "loading" and back: the key
 * does not change, so nothing is unmounted.
 *
 * The same holds for the shape of a component: a focusable element must not move between two different
 * parents (or between two component types) when the state changes from loading to loaded. Render the same
 * element in every state and change only what is inside it.
 */
export const panelKey = (panel: Pick<Panel, "key">): string => panel.key;

/**
 * Key of a reading inside its panel. The server names readings with `key`; the label is the fallback, and
 * the index only when a reading has neither (the item then has no identity of its own).
 */
export function readingKey(reading: Reading, index: number): string {
  return reading.key ?? reading.label ?? `#${index}`;
}

/** Id of a piece of kept interface state (see `kept-ui.ts`): the scope first, then the thing. */
export const keptId = (scope: string, thing: string): string => `${scope}:${thing}`;
