import { useCallback, useEffect, useRef } from "react";
import { syncKeptScroll, useKeptScroll } from "@/lib/kept-ui";
import { cn } from "@/lib/utils";

/**
 * A region that scrolls. It is a Tab stop, a `region` with a name and carries `data-scorre` ONLY while its
 * content really overflows (measured again when the region or its content changes size): a stop that
 * scrolls nothing is an empty stop. The scroll position is kept by `id`.
 */
export function ScrollRegion({
  id,
  label,
  className,
  children,
}: {
  id: string;
  label: string;
  className?: string;
  children: React.ReactNode;
}) {
  const keepScroll = useKeptScroll<HTMLDivElement>(id);
  const region = useRef<HTMLDivElement | null>(null);
  const inner = useRef<HTMLDivElement>(null);
  const setRegion = useCallback(
    (node: HTMLDivElement | null) => {
      region.current = node;
      return keepScroll(node);
    },
    [keepScroll],
  );

  useEffect(() => {
    const element = region.current;
    if (!element) return;
    const measure = () => {
      syncKeptScroll(id, element);
      const scrolls = element.scrollWidth > element.clientWidth + 1 || element.scrollHeight > element.clientHeight + 1;
      if (scrolls) {
        element.tabIndex = 0;
        element.setAttribute("role", "region");
        element.setAttribute("aria-label", `${label} (tabella che scorre)`);
        element.setAttribute("data-scorre", "true");
      } else {
        element.removeAttribute("tabindex");
        element.removeAttribute("role");
        element.removeAttribute("aria-label");
        element.removeAttribute("data-scorre");
      }
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    if (inner.current) observer.observe(inner.current);
    // `toggle` does not bubble from the group: a region inside a closed `<details>` measures 0 until it opens.
    const details = element.closest("details");
    details?.addEventListener("toggle", measure);
    return () => {
      observer.disconnect();
      details?.removeEventListener("toggle", measure);
    };
  }, [id, label]);

  return (
    <div ref={setRegion} data-etichetta={label} data-chiave={id} className={cn("overflow-auto focus-ring", className)}>
      <div ref={inner}>{children}</div>
    </div>
  );
}
