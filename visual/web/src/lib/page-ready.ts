import { useEffect } from "react";

/**
 * "Page ready" signal: the `data-pronto` attribute on the root element. Oracles and the voice navigator
 * already wait for exactly this name, so it stays. It must rise only once every sector has its starting
 * content, never earlier: whoever owns the data channel passes `ready` here.
 */
export const PAGE_READY_ATTRIBUTE = "data-pronto";

export function usePageReady(ready: boolean): void {
  useEffect(() => {
    const root = document.documentElement;
    if (ready) root.setAttribute(PAGE_READY_ATTRIBUTE, "");
    else root.removeAttribute(PAGE_READY_ATTRIBUTE);
  }, [ready]);
}
