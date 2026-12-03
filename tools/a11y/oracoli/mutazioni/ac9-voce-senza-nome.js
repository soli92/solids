/* TSK-1128/1175, mutazione di AC9-cassetto: la prima voce del cassetto perde il nome accessibile (regola axe
   link-name), anche dopo un ridisegno. Atteso: rosso, con il nodo dentro il cassetto (riga AC9-mutazione). */
(() => { const togli = () => { const a = document.querySelector('#nav a'); if (!a || !a.textContent) return;
  a.textContent = ''; ['aria-label', 'aria-labelledby', 'title'].forEach(x => a.removeAttribute(x)); };
  togli(); const n = document.querySelector('#nav'); if (n) new MutationObserver(togli).observe(n, { subtree: true, childList: true, characterData: true }); })();
