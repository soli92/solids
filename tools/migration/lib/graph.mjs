// graph.mjs — Grafo degli import: cicli, profondita', ordine bottom-up. Puro, senza I/O.

/**
 * @param {string[]} nodes            chiavi ordinate
 * @param {Map<string,string[]>} edges nodo -> importati (solo nodi del grafo)
 * @param {string[]} [starts]          radici di visita preferite (entry point)
 * @returns {{ depth: Map<string,number>, cycles: string[], roots: string[], bottomUp: string[], usedBy: Map<string,string[]> }}
 */
export function analyzeGraph(nodes, edges, starts = []) {
  const usedBy = new Map(nodes.map((n) => [n, []]));
  for (const [from, tos] of edges) for (const to of tos) usedBy.get(to)?.push(from);
  for (const list of usedBy.values()) list.sort();

  const roots = nodes.filter((n) => (usedBy.get(n) ?? []).length === 0);

  // DFS iterativa (colori) per individuare gli archi all'indietro.
  const color = new Map(); // undefined bianco, 1 grigio, 2 nero
  const back = new Set(); // "from\0to"
  const order = [...new Set([...starts, ...roots, ...nodes])];
  for (const s of order) {
    if (color.get(s)) continue;
    const stack = [[s, 0]];
    color.set(s, 1);
    while (stack.length) {
      const top = stack[stack.length - 1];
      const [node, i] = top;
      const kids = edges.get(node) ?? [];
      if (i < kids.length) {
        top[1]++;
        const k = kids[i];
        const c = color.get(k);
        if (c === 1) {
          back.add(`${node}\0${k}`);
        } else if (!c) {
          color.set(k, 1);
          stack.push([k, 0]);
        }
      } else {
        color.set(node, 2);
        stack.pop();
      }
    }
  }

  // Profondita' = cammino piu' lungo da una radice sul DAG (archi all'indietro rimossi).
  const indeg = new Map(nodes.map((n) => [n, 0]));
  for (const [from, tos] of edges) {
    for (const to of tos) if (!back.has(`${from}\0${to}`)) indeg.set(to, indeg.get(to) + 1);
  }
  const depth = new Map();
  const queue = nodes.filter((n) => indeg.get(n) === 0);
  for (const n of queue) depth.set(n, 1);
  for (let qi = 0; qi < queue.length; qi++) {
    const n = queue[qi];
    for (const k of edges.get(n) ?? []) {
      if (back.has(`${n}\0${k}`)) continue;
      depth.set(k, Math.max(depth.get(k) ?? 0, depth.get(n) + 1));
      indeg.set(k, indeg.get(k) - 1);
      if (indeg.get(k) === 0) queue.push(k);
    }
  }
  for (const n of nodes) if (!depth.has(n)) depth.set(n, 1); // difensivo: non dovrebbe accadere

  const bottomUp = [...nodes].sort((a, b) => depth.get(b) - depth.get(a) || (a < b ? -1 : a > b ? 1 : 0));
  return { depth, cycles: cyclicNodes(nodes, edges), roots, bottomUp, usedBy };
}

/**
 * Nodi che stanno in un ciclo: componenti fortemente connesse (Tarjan, iterativo, O(V+E))
 * con piu' di un nodo, o con un auto-arco. Indipendente dall'ordine di visita.
 * @returns {string[]} ordinati
 */
function cyclicNodes(nodes, edges) {
  const index = new Map();
  const low = new Map();
  const onStack = new Set();
  const sccStack = [];
  const out = [];
  let counter = 0;
  for (const s of nodes) {
    if (index.has(s)) continue;
    index.set(s, counter);
    low.set(s, counter++);
    sccStack.push(s);
    onStack.add(s);
    const work = [[s, 0]];
    while (work.length) {
      const top = work[work.length - 1];
      const [v, i] = top;
      const kids = edges.get(v) ?? [];
      if (i < kids.length) {
        top[1]++;
        const w = kids[i];
        if (!index.has(w)) {
          index.set(w, counter);
          low.set(w, counter++);
          sccStack.push(w);
          onStack.add(w);
          work.push([w, 0]);
        } else if (onStack.has(w)) {
          low.set(v, Math.min(low.get(v), index.get(w)));
        }
      } else {
        work.pop();
        if (work.length) {
          const p = work[work.length - 1][0];
          low.set(p, Math.min(low.get(p), low.get(v)));
        }
        if (low.get(v) === index.get(v)) {
          const comp = [];
          let w;
          do {
            w = sccStack.pop();
            onStack.delete(w);
            comp.push(w);
          } while (w !== v);
          if (comp.length > 1 || (edges.get(v) ?? []).includes(v)) out.push(...comp);
        }
      }
    }
  }
  return out.sort();
}
