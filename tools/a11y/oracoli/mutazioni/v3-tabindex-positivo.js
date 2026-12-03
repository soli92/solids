/* TSK-1175, mutazione di V3: un tabindex positivo sull'ultimo pannello con nome porta il Tab li' per primo,
   quindi l'ordine di Tab non coincide piu' con quello visivo. Atteso: rosso.
   La pagina riscrive `tabindex` dei pannelli che scorrono (vista/scorrimento.js, V5): la mutazione si riapplica
   a ogni cambio dell'attributo, altrimenti sparirebbe in silenzio in alcune larghezze (misurato a 1280). */
(() => { const P = [...document.querySelectorAll('.cmpt:not([hidden]) [data-p]')]; const u = P[P.length - 1]; if (!u) return;
  const metti = () => { if (u.getAttribute('tabindex') !== '1') u.setAttribute('tabindex', '1'); };
  metti(); new MutationObserver(metti).observe(u, { attributes: true, attributeFilter: ['tabindex'] }); })();
