/* TSK-1175, mutazione di G6 in guasta: il fatto «Agenti in corso» non osservabile mostra comunque un numero.
   Atteso: rosso nello stato guasta (dove G6 chiede «non osservabile» e nessun numero). */
(() => { const R = document.querySelector('[data-p="res"]') || document.body;
  const metti = () => R.querySelectorAll('.fatto').forEach(f => { const w = document.createTreeWalker(f, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) if (/Agenti in corso:?\s*(?!\d)/.test(n.textContent) && !/Agenti in corso:?\s*\d/.test(n.textContent)) n.textContent = n.textContent.replace(/Agenti in corso:?\s*/, 'Agenti in corso: 3 '); });
  metti(); new MutationObserver(metti).observe(R, { subtree: true, childList: true, characterData: true }); })();
