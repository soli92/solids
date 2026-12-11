import type { ComponentProps } from "react";
import { useKeptOpen } from "@/lib/kept-ui";

/**
 * A native `<details>` group whose open state is kept by `id` (see `kept-ui.ts`). The `summary` is the
 * visible name of the group, reachable from the keyboard and by the voice navigator (`DisclosureTriangle`).
 */
export function KeptDetails({
  id,
  summary,
  children,
  ...props
}: Omit<ComponentProps<"details">, "open" | "onToggle" | "id"> & { id: string; summary: React.ReactNode }) {
  const [open, setOpen] = useKeptOpen(id);
  return (
    <details {...props} data-chiave={id} open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="sd-type-label-large flex min-h-12 cursor-pointer items-center text-on-surface focus-ring">
        {summary}
      </summary>
      {children}
    </details>
  );
}
