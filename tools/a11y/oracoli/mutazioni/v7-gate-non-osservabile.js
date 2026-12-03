/* TSK-1175, mutazione di V7: il riquadro del gate dice «Non osservabile» al posto di «Nessun gate in attesa»,
   anche dopo un ridisegno, mentre la fonte dei gate e' osservabile. Atteso: rosso in ogni stato della build (la
   regola segue la fonte, /api/state scrittura_disponibile, che questa mutazione non tocca). */
(() => { const R = document.body;
  const scambia = () => { const w = document.createTreeWalker(R, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) if (/Nessun gate in attesa/.test(n.textContent)) n.textContent = n.textContent.replace(/Nessun gate in attesa\.?/, 'Non osservabile: gate non leggibili.'); };
  scambia(); new MutationObserver(scambia).observe(R, { subtree: true, childList: true, characterData: true }); })();
