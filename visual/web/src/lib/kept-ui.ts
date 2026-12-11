import { useCallback, useEffect, useRef, useState, useSyncExternalStore, type RefCallback, type RefObject } from "react";

/**
 * What a person did on the page that the data does not know: the text typed in a field, the groups opened,
 * how far a region is scrolled. Held outside the components, by id, so it survives a re-render, a restart of
 * the data and also a change of sector (which unmounts the sector). Stable keys (`keys.ts`) are what keep
 * the focused node in place; this is what keeps the rest when a node does go away.
 *
 * Ids are strings chosen by the panel and stable across renders (`keptId("facts", "filter")`).
 */
const values = new Map<string, string>();
const openGroups = new Map<string, boolean>();
const scrollTops = new Map<string, number>();

const valueListeners = new Set<() => void>();
const subscribeValues = (listener: () => void) => {
  valueListeners.add(listener);
  return () => valueListeners.delete(listener);
};

/**
 * The text of a field, kept by id. Use as the value of a controlled `<input>`. Every component that reads the
 * same id sees a change made by another (a selection set on one panel and read by the next), and an id that
 * changes between renders reads its own value.
 */
export function useKeptValue(id: string, initial = ""): [string, (next: string) => void] {
  const value = useSyncExternalStore(subscribeValues, () => values.get(id) ?? initial);
  const set = useCallback(
    (next: string) => {
      values.set(id, next);
      valueListeners.forEach((listener) => listener());
    },
    [id],
  );
  return [value, set];
}

/** Whether a group is open, kept by id. Use as `open` and `onToggle` of a `<details>`. */
export function useKeptOpen(id: string, initial = false): [boolean, (next: boolean) => void] {
  const [open, setOpen] = useState(() => openGroups.get(id) ?? initial);
  const set = useCallback(
    (next: boolean) => {
      openGroups.set(id, next);
      setOpen(next);
    },
    [id],
  );
  return [open, set];
}

/**
 * Ids whose region lost its position only because its content shrank (a restart shows a short provisional
 * read). Marked from the size measure, never from a scroll event: the event of the clamp can be delivered
 * after the content has already grown back, and then it looks like the person scrolled to the top.
 */
const clamped = new Set<string>();

const overflows = (element: HTMLElement): boolean => element.scrollHeight > element.clientHeight + 1;

/**
 * Ref callback for a scrolling element: restores the kept position on mount and records it while it
 * scrolls. When the content shrinks the browser clamps the position to 0 and reports a scroll: that is not
 * the person scrolling, so it is not recorded; `restoreIfClamped` puts the position back when the content
 * returns.
 */
export function useKeptScroll<T extends HTMLElement>(id: string): RefCallback<T> {
  return useCallback(
    (element: T | null) => {
      if (!element) return;
      const saved = scrollTops.get(id);
      if (saved !== undefined) element.scrollTop = saved;
      const onScroll = () => {
        if (!clamped.has(id) && overflows(element)) scrollTops.set(id, element.scrollTop);
      };
      element.addEventListener("scroll", onScroll, { passive: true });
      return () => element.removeEventListener("scroll", onScroll);
    },
    [id],
  );
}

/**
 * Call when the region's content changed size. While it does not overflow the browser holds the position at
 * 0, which is not the person's choice: remember that; when it overflows again, put the kept position back.
 */
export function syncKeptScroll(id: string, element: HTMLElement): void {
  const saved = scrollTops.get(id);
  if (!saved) return;
  if (!overflows(element)) {
    clamped.add(id);
  } else if (clamped.has(id)) {
    clamped.delete(id);
    element.scrollTop = saved;
  }
}

/**
 * Moves focus to an element only the first time `key` takes a new value (a question that appears for the
 * first time), never on a re-render: taking the focus away from whoever is typing is worse than not giving
 * it. A falsy `key` resets, so the same value later counts as new.
 */
export function useFocusOnFirstAppearance(key: string | null | undefined, target: RefObject<HTMLElement | null>): void {
  const last = useRef<string | null>(null);
  useEffect(() => {
    if (!key) {
      last.current = null;
      return;
    }
    if (key !== last.current) {
      last.current = key;
      target.current?.focus({ preventScroll: true });
    }
  }, [key, target]);
}
