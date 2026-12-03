/* TSK-1175, mutazione di G6: i fatti del Resoconto perdono la frase di perimetro («non osserva altre sessioni»),
   anche dopo ogni ridisegno. Atteso: rosso negli stati in cui G6 chiede la frase (riposo, wave, worst). */
(() => { const R = document.querySelector('[data-p="res"]') || document.body;
  const togli = () => R.querySelectorAll('.fatto').forEach(f => { const w = document.createTreeWalker(f, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) if (/non osserva altre sessioni/.test(n.textContent)) n.textContent = n.textContent.replace(/non osserva altre sessioni/g, 'osserva'); });
  togli(); new MutationObserver(togli).observe(R, { subtree: true, childList: true, characterData: true }); })();
