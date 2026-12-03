/* TSK-1175, mutazione di V7: il riquadro del gate perde la frase «Nessun gate in attesa» (resta vuoto), cioe' la
   plancia non dichiara piu' cosa vede della fonte dei gate. Atteso: rosso dove la fonte e' osservabile. */
(() => { const R = document.body;
  const togli = () => { const w = document.createTreeWalker(R, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) if (/Nessun gate in attesa/.test(n.textContent)) n.textContent = n.textContent.replace(/Nessun gate in attesa\.?/, ''); };
  togli(); new MutationObserver(togli).observe(R, { subtree: true, childList: true, characterData: true }); })();
