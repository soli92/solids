import { useCallback, useEffect, useState } from "react";
import { SECTORS, sectorFromFragment, type Sector } from "@/lib/sectors";

/** A fragment with parameters (`#grafo=<id>`) is a direct link read by a panel: it is not rewritten. */
const hasParameters = (hash: string) => hash.includes("=");

/** True when the fragment names a sector (or an alias) exactly; false for empty and unknown fragments. */
const isCanonical = (hash: string) => SECTORS.some((s) => `#${s.fragment}` === hash);

/**
 * The open sector, driven by the URL fragment. Empty, alias and unknown fragments open a sector and the
 * address is rewritten to its fragment, so what the page shows and what the address says never disagree.
 * `moveFocus` is true after a change of sector (not on first load), so focus goes to the new title only
 * when the person navigated.
 */
export function useSector(): { sector: Sector; open: (sector: Sector) => void; moveFocus: boolean } {
  const [state, setState] = useState(() => ({ sector: sectorFromFragment(window.location.hash), moveFocus: false }));

  useEffect(() => {
    const normalize = () => {
      const hash = window.location.hash;
      if (hasParameters(hash) || isCanonical(hash)) return;
      window.history.replaceState(null, "", `#${sectorFromFragment(hash).fragment}`);
    };
    normalize();
    const sync = () => {
      normalize();
      setState({ sector: sectorFromFragment(window.location.hash), moveFocus: true });
    };
    window.addEventListener("hashchange", sync);
    window.addEventListener("popstate", sync);
    return () => {
      window.removeEventListener("hashchange", sync);
      window.removeEventListener("popstate", sync);
    };
  }, []);

  const open = useCallback((sector: Sector) => {
    if (window.location.hash !== `#${sector.fragment}`) window.history.pushState(null, "", `#${sector.fragment}`);
    setState({ sector, moveFocus: true });
  }, []);

  return { sector: state.sector, open, moveFocus: state.moveFocus };
}
