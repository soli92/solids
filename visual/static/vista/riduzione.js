// Riduzione dell'altezza della Plancia (A8h, A8d; TSK-1149).
//
// 1. Il dettaglio del pannello laterale (`#lat-dettaglio`: identita', indice, gate, lavoro in
//    corso) e' chiuso sotto i 48 rem, cosi' sopra la piega restano la riga di stato e «In testa»
//    del Resoconto senza cambiare l'ordine lat > com > res. Si apre da solo quando il gate chiede
//    attenzione (una domanda, un esito, un errore, una fonte del gate non osservabile, il modulo di
//    risposta): un gruppo chiuso non nasconde mai cio' che chiede una persona. Da 48 rem in su e'
//    sempre aperto. Una scelta della persona (aprire o chiudere) resta finche' la larghezza non
//    attraversa la soglia. Lo stesso vale per i gruppi `details[data-chiuso-stretto]`.
// 2. Sotto i 48 rem i pannelli della Panoramica sono impilati e il Resoconto viene prima di Comandi
//    (eccezione a DECISIONI Q8, 2026-11-30): l'ordine del DOM segue la vista, cosi' il Tab non salta
//    (WCAG 2.4.3, 1.3.2). Da 48 rem Comandi torna prima del Resoconto. Si sposta un nodo solo quando la
//    larghezza attraversa la soglia; il fuoco, lo scorrimento e gli ascoltatori restano com'erano.
// 3. Un collegamento interno verso un elemento dentro un <details> chiuso apre il <details>
//    prima che il guscio porti li' il fuoco (fase di cattura del clic, poi `hashchange`).
//
// Non scrive nulla sul server: e' solo stato della vista.

const STRETTO = window.matchMedia('(max-width: 47.99rem)');

const $ = (id) => document.getElementById(id);

export function richiedeAttenzione() {
  const gate = $('pannello-gate');
  const risposta = $('risposta');
  return !!(gate && gate.querySelector('[data-risp], #gate-esito, [role="alert"], .ragione'))
    || !!(risposta && !risposta.hidden);
}

function allinea() {
  const d = $('lat-dettaglio');
  if (d) {
    const voglio = !STRETTO.matches || richiedeAttenzione();
    if (d.open !== voglio) d.open = voglio;
  }
  // Gli altri gruppi «chiusi sullo stretto» (`details[data-chiuso-stretto]`; erano le fonti della
  // Panoramica fino a TSK-1250): il loro sommario porta il riassunto, quindi restano richiudibili
  // anche da 48 rem in su.
  document.querySelectorAll('details[data-chiuso-stretto]').forEach((g) => {
    if (g.open === STRETTO.matches) g.open = !STRETTO.matches;
  });
}

// Sposta Comandi dopo il Resoconto (stretto) o prima (largo), solo se serve. Un nodo spostato perde il
// fuoco e lo scorrimento: si rimettono, cosi' chi sta usando la tastiera non si ritrova all'inizio.
export function ordinaPannelli() {
  const com = document.querySelector('.pannelli[data-c="panoramica"] > [data-p="com"]');
  const res = document.querySelector('.pannelli[data-c="panoramica"] > [data-p="res"]');
  if (!com || !res || com.parentNode !== res.parentNode) return;
  const comPrima = Boolean(com.compareDocumentPosition(res) & Node.DOCUMENT_POSITION_FOLLOWING);
  if (STRETTO.matches !== comPrima) return;          // gia' nell'ordine giusto
  const fuoco = document.activeElement;
  const dentro = fuoco && com.contains(fuoco) ? fuoco : null;
  const scorrimento = com.scrollTop;
  if (STRETTO.matches) res.after(com); else res.before(com);
  com.scrollTop = scorrimento;
  if (dentro && dentro.isConnected && document.activeElement !== dentro) dentro.focus({ preventScroll: true });
  // Con l'impaginazione cambia anche l'altezza del documento: lo scorrimento della finestra non torna da
  // solo. Il fuoco resta in vista (ORACOLO-iter3 di TSK-1247: a 375 dopo 1280 il fuoco stava a y=2451).
  const attivo = document.activeElement;
  if (attivo && attivo !== document.body && res.parentNode.contains(attivo)) attivo.scrollIntoView({ block: 'nearest' });
}

function apriSeServe() {
  const d = $('lat-dettaglio');
  if (d && !d.open && richiedeAttenzione()) d.open = true;
}

export function apriAntenati(el) {
  for (let d = el && el.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) {
    if (!d.open) d.open = true;
  }
}

function bersaglioDi(hash) {
  if (!hash || hash.length < 2) return null;
  try { return document.getElementById(decodeURIComponent(hash.slice(1))); } catch { return null; }
}

function avvia() {
  allinea();
  ordinaPannelli();
  STRETTO.addEventListener('change', () => { allinea(); ordinaPannelli(); });
  const osserva = new MutationObserver(apriSeServe);
  ['pannello-gate', 'risposta'].forEach((id) => {
    const el = $(id);
    if (el) osserva.observe(el, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] });
  });
  document.addEventListener('click', (ev) => {
    const a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (a) apriAntenati(bersaglioDi(a.getAttribute('href')));
  }, true);
  window.addEventListener('hashchange', () => apriAntenati(bersaglioDi(location.hash)));
  apriAntenati(bersaglioDi(location.hash));
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', avvia);
else avvia();
