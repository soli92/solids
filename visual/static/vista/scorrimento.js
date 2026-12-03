// Le regioni che scorrono: punto di Tab, `region` con nome e segnale visivo SOLO quando il
// contenuto scorre davvero. I listener si registrano alla prima importazione.

// Una regione e' un punto di Tab, un `region` con nome e un luogo con un segnale visivo
// SOLO quando il suo contenuto scorre. Si rimisura a ogni lettura e a ogni cambio di
// dimensione (zoom, rotazione).
let misurandoScorrevoli = false;
export function aggiornaScorrevoli() {
  if (misurandoScorrevoli) return;  // tetto anti-ciclo: gli attributi scritti qui non devono rientrare
  misurandoScorrevoli = true;
  try { misuraScorrevoli(); } finally { misurandoScorrevoli = false; }
}

// Un pannello che scorre (applicazione a schermo intero) e non contiene nulla che prenda il
// fuoco e' un punto di Tab, altrimenti da tastiera non si scorre. Se contiene controlli, il Tab
// passa gia' di li' e un punto in piu' sarebbe solo una sosta vuota. Nome e `role` del pannello
// li dichiara chi lo disegna: qui si decide solo la sosta.
const FOCALIZZABILI = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';

function misuraPannelli() {
  document.querySelectorAll('.pannello').forEach((el) => {
    const scorre = el.offsetParent !== null && el.scrollHeight > el.clientHeight + 1;
    const conControlli = scorre && [...el.querySelectorAll(FOCALIZZABILI)].some((n) => {
      const r = n.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });
    if (scorre && !conControlli) {
      if (el.getAttribute('tabindex') !== '0') el.setAttribute('tabindex', '0');
    } else if (el.hasAttribute('tabindex')) {
      el.removeAttribute('tabindex');
    }
  });
}

function misuraScorrevoli() {
  document.querySelectorAll('.scorrevole').forEach((el) => {
    const scorre = el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1;
    if (scorre) {
      if (el.getAttribute('tabindex') !== '0') el.setAttribute('tabindex', '0');
      el.setAttribute('role', 'region');
      el.setAttribute('aria-label', `${el.dataset.etichetta} (tabella che scorre)`);
      el.dataset.scorre = 'true';
    } else {
      el.removeAttribute('tabindex');
      el.removeAttribute('role');
      el.removeAttribute('aria-label');
      el.removeAttribute('data-scorre');
    }
  });
  // Dopo le tabelle: una tabella che scorre e' gia' una sosta dentro il pannello.
  misuraPannelli();
}
window.addEventListener('resize', aggiornaScorrevoli);
// `toggle` non risale: serve la cattura. Dentro un <details> chiuso le misure valgono 0,
// quindi all'apertura la regione va rimisurata subito, non al ciclo dopo.
document.addEventListener('toggle', aggiornaScorrevoli, true);
