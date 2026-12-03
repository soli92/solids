/* TSK-1222, mutazione di RIL-vuoto (tests/visual/test_rilievi.py): con la fonte accesa e piena il pannello nasconde
   l'elenco e scrive «Nessun rilievo proposto finora», cioe' una lista che non si vede spacciata per lo zero. Si
   riapplica a ogni ridisegno del pannello. Atteso: rosso (il pannello dice zero, la fonte dice N candidati). */
(() => { const P = document.getElementById('pannello-rilievi'); if (!P) return;
  const T = 'Nessun rilievo proposto finora: l’estrattore è girato e non ha proposto nulla.';
  const spaccia = () => {
    const l = document.getElementById('ril-lista'), m = document.getElementById('ril-msg');
    if (l && !l.hidden) l.hidden = true;
    if (m && (m.textContent !== T || m.hidden)) { m.textContent = T; m.hidden = false; }
    if (P.dataset.stato !== 'nessuno') P.dataset.stato = 'nessuno';
  };
  spaccia(); new MutationObserver(spaccia).observe(P, { subtree: true, childList: true, characterData: true, attributes: true }); })();
