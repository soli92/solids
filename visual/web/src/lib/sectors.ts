/**
 * The five sectors of the console. `id` is the code identifier; `fragment` is the URL fragment, kept
 * identical to the one the previous console and the voice navigator already use, so existing links
 * keep working. `label` is the Italian text shown to people.
 */
export const SECTORS = [
  { id: "overview", fragment: "panoramica", label: "Panoramica", subtitle: "Lo stato di tutto a colpo d'occhio." },
  { id: "wiki-graph", fragment: "grafo-wiki", label: "Grafo della wiki", subtitle: "Le pagine della wiki e i loro collegamenti." },
  { id: "agent-flow", fragment: "flusso-agenti", label: "Flusso degli agenti", subtitle: "Chi lavora, su che cosa e in che ordine." },
  { id: "data-status", fragment: "stato-dati", label: "Stato dei dati", subtitle: "Da dove viene ogni dato e quanto è fresco." },
  { id: "departments", fragment: "reparti", label: "Reparti", subtitle: "Il lavoro raggruppato per reparto." },
] as const;

export type Sector = (typeof SECTORS)[number];
export type SectorId = Sector["id"];

export const DEFAULT_SECTOR: Sector = SECTORS[0];

/** Fragments that open a sector without being its own: `#plancia` is how older links name the console. */
const ALIASES: Record<string, SectorId> = { plancia: "overview", contenuto: "overview" };

/** The sector for a URL fragment (with or without `#`). Anything unknown opens the overview. */
export function sectorFromFragment(hash: string): Sector {
  let raw = hash.replace(/^#/, "");
  try {
    raw = decodeURIComponent(raw);
  } catch {
    /* malformed `%` escape: use the raw text */
  }
  const byFragment = SECTORS.find((s) => s.fragment === raw);
  if (byFragment) return byFragment;
  const alias = ALIASES[raw];
  return SECTORS.find((s) => s.id === alias) ?? DEFAULT_SECTOR;
}
