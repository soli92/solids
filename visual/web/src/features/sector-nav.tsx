import { cn } from "@/lib/utils";
import { SECTORS, type Sector } from "@/lib/sectors";

type SectorNavProps = {
  current: Sector;
  onSelect: (sector: Sector) => void;
  className?: string;
};

/**
 * The list of sectors. `data-nav` carries the fragment and the container id is `menu`: the voice
 * navigator finds the sectors by those two names.
 */
export function SectorNav({ current, onSelect, className }: SectorNavProps) {
  return (
    <nav aria-label="Settori" id="menu" className={className}>
      <ul className="flex flex-col gap-1">
        {SECTORS.map((sector) => {
          const active = sector.id === current.id;
          return (
            <li key={sector.id}>
              <a
                href={`#${sector.fragment}`}
                data-nav={sector.fragment}
                aria-current={active ? "page" : undefined}
                onClick={(event) => {
                  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
                  event.preventDefault();
                  onSelect(sector);
                }}
                className={cn(
                  "sd-type-label-large flex min-h-12 items-center rounded-corner-full px-4 text-on-surface state-layer focus-ring",
                  active && "bg-secondary-container font-semibold text-on-secondary-container",
                )}
              >
                {sector.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
