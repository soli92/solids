/** Answer of `GET /api/grafo/mappa`. Only the keys the map reads are typed. */
export type MapStatus = "ok" | "spento" | "non osservabile";

export interface MapNode {
  id: string;
  title: string;
  type?: string;
  status?: string;
}

export interface MapPayload {
  status: MapStatus;
  disabled?: boolean;
  observable?: boolean | null;
  reason?: string;
  source?: string;
  /** ISO instant the corpus was read, as the server reports it. */
  read_at?: string;
  /** Seconds between that read and the moment the server answered. */
  read_age_s?: number;
  built_in_s?: number;
  nodes?: MapNode[];
  /** `[source index, target index, ...]` into `nodes`. */
  edges?: number[][];
  counts?: {
    pages: number;
    links: number;
    not_drawn?: { unresolved?: number; outside_wiki?: number };
  };
  flow?: string;
}

/** One row of `incoming[]` / `outgoing[]` of `GET /api/grafo/nodo` (shape GraphNeighbour); only what the neighbourhood reads. */
export interface NeighbourRow {
  id: string;
  title?: string;
  type?: string;
  subtype?: string;
  /** 1 or 2: the neighbourhood takes the direct ones (`hop=1` asks for no other). */
  step?: number;
}

/** Answer of `GET /api/grafo/nodo?id=…&hop=1`. */
export interface NodeAnswer {
  status: MapStatus;
  disabled?: boolean;
  observable?: boolean | null;
  reason?: string;
  error?: string;
  node_found?: boolean;
  node?: { id: string; title?: string; type?: string; subtype?: string };
  incoming?: NeighbourRow[];
  outgoing?: NeighbourRow[];
}
