/* TSK-1254 — preferenza del tema ricordata dal browser (DECISIONI EP-122, Q4 e I3).
   Script classico, sincrono, in testa alla pagina: mette `data-theme` prima del primo disegno.
   «Sistema» = nessuna chiave e nessun `data-theme`: la plancia segue `prefers-color-scheme` (misurato, I4).
   Il controllo sta nelle Impostazioni (TSK-1252) e usa `vista/tema.js`. Se il browser vieta la memoria
   (navigazione privata, dati bloccati) il tema resta quello del sistema e la pagina non si rompe. */
(function () {
  try {
    var t = window.localStorage.getItem('plancia-tema');
    if (t === 'light' || t === 'dark') document.documentElement.setAttribute('data-theme', t);
  } catch (e) { /* memoria non disponibile: vale il sistema */ }
})();
