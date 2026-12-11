import type { ComponentType } from "react";
import type { SectorId } from "@/lib/sectors";
import type { ChannelView } from "@/lib/use-channel";

/** What a panel module exports as `panel`. */
export interface PanelDefinition {
  /** Stable, English, kebab-case; also the folder name. Becomes `data-panel` and the heading id. */
  id: string;
  /** The sector the panel lives in. */
  sector: SectorId;
  /** Position inside the sector, ascending; leave gaps (10, 20, 30). Ties break by `id`. */
  order: number;
  /** The visible heading, Italian. */
  title: string;
  Component: ComponentType<{ channel: ChannelView }>;
}

/**
 * Every `panels/<id>/index.tsx` is found here by the bundler: adding a panel is adding a folder, with no
 * shared file to edit (so panels written in parallel do not collide).
 */
const modules = import.meta.glob<{ panel: PanelDefinition }>("./*/index.tsx", { eager: true });

const ALL: PanelDefinition[] = Object.values(modules)
  .map((m) => m.panel)
  .sort((a, b) => a.order - b.order || a.id.localeCompare(b.id));

export const panelsFor = (sector: SectorId): PanelDefinition[] => ALL.filter((p) => p.sector === sector);
