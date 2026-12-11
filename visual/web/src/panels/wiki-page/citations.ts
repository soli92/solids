import { useEffect, useRef, useState } from "react";

/** One row of `cites` / `cited_by` of `GET /api/grafo/citazioni` (only what the lists read). */
export interface CitationRow {
  id: string;
  title?: string;
  type?: string;
  resolution_text?: string;
  citations?: number;
}

export interface CitationList {
  total: number;
  rows: CitationRow[];
}

export interface CitationsAnswer {
  status: string;
  reason?: string;
  source?: string;
  read_age_s?: number;
  node_found?: boolean;
  node?: { id: string; title?: string; type?: string };
  cites?: CitationList;
  cited_by?: CitationList;
}

/** What the lists show: a read in flight, a full answer, or a state said with its reason. */
export type CitationsState =
  | { kind: "empty" }
  | { kind: "reading" }
  | { kind: "ok"; answer: CitationsAnswer; receivedAtMs: number }
  | { kind: "off" | "unobservable"; heading: string; reason: string };

function classify(http: Response, body: CitationsAnswer | null): CitationsState | null {
  if (!body) return { kind: "unobservable", heading: "Non osservabile.", reason: `le citazioni non rispondono (HTTP ${http.status}).` };
  if (body.status === "spento") {
    return { kind: "off", heading: "Liste spente.", reason: `${body.reason}. È una scelta della configurazione, non un guasto.` };
  }
  if (body.node_found === false) {
    return { kind: "unobservable", heading: "Pagina non trovata nel grafo.", reason: "la lettura corrente non la contiene." };
  }
  if (body.status !== "ok" || !body.cites || !body.cited_by) {
    return {
      kind: "unobservable",
      heading: "Non osservabile.",
      reason: `${body.reason || "motivo non dichiarato"}. Nessuna lista: l'assenza di righe qui non vuol dire «nessuna citazione».`,
    };
  }
  return null;
}

/**
 * Reads the complete citations of a page (no `limit`: the lists also declare the links the map does not draw,
 * unresolved or outside the wiki). Only GET. A newer choice makes an older answer void. While a new page is
 * read the previous answer stays up: the lists do not blink for a re-read of the same page.
 */
export function useCitations(id: string): CitationsState {
  const [state, setState] = useState<CitationsState>({ kind: "empty" });
  const sequence = useRef(0);
  useEffect(() => {
    const turn = ++sequence.current;
    if (!id) {
      setState({ kind: "empty" });
      return;
    }
    setState((current) => (current.kind === "ok" && current.answer.node?.id === id ? current : { kind: "reading" }));
    void (async () => {
      let next: CitationsState;
      try {
        const http = await fetch(`/api/grafo/citazioni?id=${encodeURIComponent(id)}`, { method: "GET", cache: "no-store" });
        let body: CitationsAnswer | null = null;
        try {
          body = (await http.json()) as CitationsAnswer;
        } catch {
          /* body is not JSON */
        }
        next = classify(http, body) ?? { kind: "ok", answer: body as CitationsAnswer, receivedAtMs: Date.now() };
      } catch (problem) {
        next = {
          kind: "unobservable",
          heading: "Non osservabile.",
          reason: `le citazioni non sono raggiungibili: ${problem instanceof Error ? problem.message : String(problem)}.`,
        };
      }
      if (turn === sequence.current) setState(next);
    })();
  }, [id]);
  return state;
}
