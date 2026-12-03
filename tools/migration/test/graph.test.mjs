// graph.test.mjs — analyzeGraph: i cicli sono le componenti fortemente connesse.

import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeGraph } from '../lib/graph.mjs';

const mk = (pairs, nodes) => {
  const edges = new Map(nodes.map((n) => [n, []]));
  for (const [a, b] of pairs) edges.get(a).push(b);
  return edges;
};
const permutations = (xs) =>
  xs.length <= 1 ? [xs] : xs.flatMap((x, i) => permutations([...xs.slice(0, i), ...xs.slice(i + 1)]).map((p) => [x, ...p]));

describe('analyzeGraph cicli', () => {
  const pairs = [['A', 'B'], ['B', 'C'], ['C', 'A'], ['D', 'A']];

  test('A->B->C->A piu D->A: ciclo {A,B,C}', () => {
    const nodes = ['A', 'B', 'C', 'D'];
    assert.deepEqual(analyzeGraph(nodes, mk(pairs, nodes)).cycles, ['A', 'B', 'C']);
  });

  test('il risultato non dipende dall ordine dei nodi ne dalle radici di partenza', () => {
    const base = ['A', 'B', 'C', 'D'];
    for (const nodes of permutations(base)) {
      for (const starts of [[], ['B'], ['C'], ['A']]) {
        const edges = mk(pairs, base);
        assert.deepEqual(analyzeGraph(nodes, edges, starts).cycles, ['A', 'B', 'C'], `${nodes} / ${starts}`);
      }
    }
  });

  test('auto-arco e due cicli distinti; i nodi aciclici restano fuori', () => {
    const nodes = ['S', 'X', 'Y', 'Z', 'W'];
    const e = mk([['S', 'S'], ['X', 'Y'], ['Y', 'X'], ['Z', 'X'], ['W', 'Z']], nodes);
    assert.deepEqual(analyzeGraph(nodes, e).cycles, ['S', 'X', 'Y']);
  });

  test('depth e bottomUp invariati su grafo ciclico', () => {
    const nodes = ['A', 'B', 'C', 'D'];
    const g = analyzeGraph(nodes, mk(pairs, nodes));
    assert.deepEqual([...g.depth].sort(), [['A', 2], ['B', 3], ['C', 4], ['D', 1]]);
    assert.deepEqual(g.bottomUp, ['C', 'B', 'A', 'D']);
  });
});
