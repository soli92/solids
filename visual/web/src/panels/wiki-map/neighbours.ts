import type { MapNode, NeighbourRow, NodeAnswer } from "./types";

/** Neighbours shown on one screen of the phone form. */
export const PER_PAGE = 6;
/** Pages kept for «Torna alla pagina precedente». */
export const HISTORY_MAX = 50;

/** `o`: the centre cites it, `n`: it cites the centre (both can be 1). */
export interface Neighbour {
  id: string;
  title: string;
  kind: string;
  o: 0 | 1;
  n: 0 | 1;
}

export interface Neighbourhood {
  center: { id: string; title: string; kind: string };
  neighbours: Neighbour[];
  /** Links to a destination that is not in the graph: counted, never drawn as neighbours. */
  unresolved: number;
}

export type NeighboursRead =
  | { kind: "ok"; value: Neighbourhood }
  | { kind: "spento" | "non osservabile"; reason: string };

/** The centre when nothing was chosen: the wiki page with most links, the lowest id among equals. */
export function mostConnected(nodes: MapNode[], edges: number[][]): string | null {
  if (!nodes.length) return null;
  const degree = new Array<number>(nodes.length).fill(0);
  for (const [a, b] of edges) {
    if (a === b) continue;
    degree[a] += 1;
    degree[b] += 1;
  }
  let best = 0;
  for (let i = 1; i < nodes.length; i += 1) {
    if (degree[i] > degree[best] || (degree[i] === degree[best] && nodes[i].id < nodes[best].id)) best = i;
  }
  return nodes[best].id;
}

/** Direct neighbours with the direction, most linked first (both directions), then in the order the server gave them. */
export function listNeighbours(answer: NodeAnswer): Neighbourhood | null {
  const center = answer.node;
  if (!center) return null;
  const found = new Map<string, Neighbour>();
  let unresolved = 0;
  const collect = (rows: NeighbourRow[] | undefined, key: "o" | "n") => {
    for (const row of rows ?? []) {
      if (row.step && row.step !== 1) continue;
      if (row.id === center.id) continue;
      if (row.type === "fuori dal grafo") {
        unresolved += 1;
        continue;
      }
      const entry = found.get(row.id) ?? { id: row.id, title: row.title || row.id, kind: row.subtype || row.type || "", o: 0, n: 0 };
      entry[key] = 1;
      found.set(row.id, entry);
    }
  };
  collect(answer.outgoing, "o");
  collect(answer.incoming, "n");
  const neighbours = [...found.values()]
    .map((entry, order) => ({ entry, order }))
    .sort((a, b) => b.entry.o + b.entry.n - (a.entry.o + a.entry.n) || a.order - b.order)
    .map((x) => x.entry);
  return {
    center: { id: center.id, title: center.title || center.id, kind: center.subtype || center.type || "" },
    neighbours,
    unresolved,
  };
}

/** Reads the neighbours of a page. Never throws: a failure is an answer, «non osservabile» with its reason. */
export async function readNeighbours(id: string, signal?: AbortSignal): Promise<NeighboursRead> {
  let response: Response;
  try {
    response = await fetch(`/api/grafo/nodo?id=${encodeURIComponent(id)}&hop=1`, { headers: { accept: "application/json" }, cache: "no-store", signal });
  } catch (problem) {
    if (signal?.aborted) throw problem;
    return { kind: "non osservabile", reason: `la plancia non risponde (${problem instanceof Error ? problem.message : "rete"})` };
  }
  let body: NodeAnswer | null = null;
  try {
    body = (await response.json()) as NodeAnswer;
  } catch {
    /* body is not JSON */
  }
  if (body && (body.status === "spento" || body.disabled === true)) return { kind: "spento", reason: body.reason || "capability spenta" };
  if (body?.node_found === false) return { kind: "non osservabile", reason: `la pagina ${id} non è nel grafo` };
  if (!response.ok) return { kind: "non osservabile", reason: body?.error || body?.reason || `risposta HTTP ${response.status}` };
  if (!body) return { kind: "non osservabile", reason: "risposta non leggibile" };
  if (body.observable === false || body.status === "non osservabile") return { kind: "non osservabile", reason: body.reason || "il grafo non è leggibile" };
  const value = listNeighbours(body);
  return value ? { kind: "ok", value } : { kind: "non osservabile", reason: "la risposta non porta la pagina" };
}
