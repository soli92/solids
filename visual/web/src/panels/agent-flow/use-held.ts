import { useRef } from "react";
import type { Source } from "./reading";

/**
 * While a source is being read again (a data restart) the last good read stays on screen, its age growing:
 * the groups, their open state and the focus on their buttons are not torn down for a refresh.
 */
export function useHeld<T>(source: Source<T>): Source<T> {
  const last = useRef<Source<T> | null>(null);
  if (source.state === "ok") last.current = source;
  return source.state === "loading" && last.current ? last.current : source;
}
