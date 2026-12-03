// Guscio della plancia: sei settori scelti dal frammento dell'indirizzo, menu dei settori
// a scomparsa, titolo della finestra (STRUTTURA.md, TSK-1248). Nel codice il settore si chiama ancora
// «compartimento» (`.cmpt`, `data-comp-id`): nome interno, vedi TSK-1256 AC4.
//
// - `#panoramica`, `#grafo-wiki`, `#flusso-agenti`, `#stato-dati`, `#reparti`, `#costi` aprono il proprio
//   settore; il cambio e' annunciato e il fuoco va sul titolo del settore, cosi'
//   chi usa la tastiera o un lettore di schermo riparte da li'. `#plancia` (nome vecchio) apre la
//   Panoramica. Un frammento che non e' un settore ne' un elemento di un settore apre la
//   Panoramica e lo dice.
// - Il menu e' sempre chiuso finche' non lo apre il pulsante «Settori» (niente rail, DECISIONI.md Q1).
//   Sotto 840 px e' un cassetto modale (`role="dialog"`): il resto della pagina e' `inert`, il Tab
//   resta dentro, Esc o un tocco sul velo lo chiudono e riportano il fuoco al pulsante; scegliere
//   una voce, anche quella gia' aperta, lo chiude. Da 840 px e' un cassetto che spinge il
//   contenuto, non modale: il fuoco resta dov'e', Esc dal menu o dal pulsante lo chiude, e la
//   plancia ricorda per chi guarda se resta aperto (Q2, Q6). Quando la finestra passa la soglia
//   il cassetto modale si chiude e quello che spinge torna come lo si era lasciato.

import { aggiornaScorrevoli } from '/vista/scorrimento.js';

const $ = (id) => document.getElementById(id);
const MODALE = '(width < 840px)';     // `--sd-breakpoint-expanded`, come lo scaffold di soli-ds
const MEMORIA = 'plancia.menu-aperto';
const PREDEFINITO = 'panoramica';
// Nomi vecchi dei settori (dizionario della plancia, TSK-1256): un link esistente a `#plancia` apre la
// Panoramica e l'indirizzo si riscrive col nome nuovo, senza avviso di settore inesistente.
const ALIAS = { plancia: 'panoramica' };
// Tutto cio' che sta fuori dal cassetto e puo' ricevere il fuoco o il puntatore.
const FUORI_DAL_CASSETTO = ['.salta', '#barra', '#contenuto', '.pie'];
const FOCALIZZABILI = 'a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])';

let corrente = null;

const compartimento = (id) => [...document.querySelectorAll('.cmpt[data-comp-id]')]
  .find((c) => c.dataset.compId === id) || null;
const titoloDi = (cmpt) => cmpt.querySelector(':scope > h2');
const nomeDi = (cmpt) => titoloDi(cmpt).textContent.trim();

// ── Titolo della finestra ─────────────────────────────────────────────────

// Il titolo del progetto lo scrive la testata in `#titolo-pagina` (da `visual_channel.titolo`);
// qui gli si aggiunge il compartimento aperto, cosi' le schede del browser si distinguono.
function aggiornaTitoloFinestra() {
  const titolo = ($('titolo-pagina').textContent || '').trim() || 'Plancia';  // la console, non il settore
  const cmpt = corrente && compartimento(corrente);
  const nome = cmpt ? nomeDi(cmpt) : '';
  document.title = nome && nome !== titolo ? `${titolo} · ${nome}` : titolo;
}

// ── Cassetto ──────────────────────────────────────────────────────────────

const cassettoAperto = () => $('barra').classList.contains('aperta');
const modale = () => matchMedia(MODALE).matches;

// La memoria del browser puo' mancare (finestra privata, dati bloccati): senza, il menu parte chiuso.
function ricorda(aperto) {
  try { localStorage.setItem(MEMORIA, aperto ? '1' : '0'); } catch (_) { /* senza memoria */ }
}
function ricordato() {
  try { return localStorage.getItem(MEMORIA) === '1'; } catch (_) { return false; }
}

function rendiInerte(si) {
  for (const sel of FUORI_DAL_CASSETTO) document.querySelectorAll(sel).forEach((e) => { e.inert = si; });
}

function apriCassetto({ memoria = true } = {}) {
  $('barra').classList.add('aperta');
  $('nav-btn').setAttribute('aria-expanded', 'true');
  if (!modale()) {
    if (memoria) ricorda(true);
    annunciaLaterale('menu');
    return;
  }
  const menu = $('menu');
  menu.setAttribute('role', 'dialog');
  menu.setAttribute('aria-modal', 'true');
  menu.setAttribute('aria-label', 'Menu dei settori');
  $('scrim').hidden = false;
  document.documentElement.classList.add('nav-aperto');
  rendiInerte(true);
  const voce = $('nav').querySelector('.nav-ul a[aria-current="page"]') || $('nav').querySelector('.nav-ul a');
  if (voce) voce.focus();
}

// `memoria`: la chiusura chiesta da chi guarda si ricorda; quella che fa la plancia da sola
// (cambio di soglia, scelta di un settore nel cassetto modale) no.
function chiudiCassetto(riportaFuoco, { memoria = false } = {}) {
  const eraAperto = cassettoAperto();
  $('barra').classList.remove('aperta');
  $('nav-btn').setAttribute('aria-expanded', 'false');
  const menu = $('menu');
  menu.removeAttribute('role');
  menu.removeAttribute('aria-modal');
  menu.removeAttribute('aria-label');
  $('scrim').hidden = true;
  document.documentElement.classList.remove('nav-aperto');
  if (eraAperto) rendiInerte(false);
  if (memoria && !modale()) ricorda(false);
  if (riportaFuoco) $('nav-btn').focus();
}

// Il Tab resta nel cassetto: `inert` fa gia' il grosso, ma un browser che non lo applica non
// deve poter portare il fuoco dietro il velo.
function trattieniTab(evento) {
  const voci = [...$('nav').querySelectorAll(FOCALIZZABILI)]
    .filter((n) => n.getBoundingClientRect().width > 0 && !n.closest('[hidden]'));
  if (!voci.length) return;
  const primo = voci[0];
  const ultimo = voci[voci.length - 1];
  const attivo = document.activeElement;
  if (!$('nav').contains(attivo)) {
    evento.preventDefault();
    (evento.shiftKey ? ultimo : primo).focus();
  } else if (evento.shiftKey && attivo === primo) {
    evento.preventDefault();
    ultimo.focus();
  } else if (!evento.shiftKey && attivo === ultimo) {
    evento.preventDefault();
    primo.focus();
  }
}

// Sotto 1200 px (`--sd-breakpoint-large`) menu e Impostazioni non stanno aperti insieme: a 840 px al contenuto
// resterebbero 200 px (visual oracle TSK-1252). Chi si apre lo dice con un evento, l'altro si chiude senza
// toccare la memoria di chi guarda: e' la plancia a chiuderlo, non una scelta.
const STRETTA = '(width < 1200px)';
function annunciaLaterale(chi) {
  document.dispatchEvent(new CustomEvent('plancia:laterale', { detail: chi }));
}
document.addEventListener('plancia:laterale', (evento) => {
  if (evento.detail !== 'menu' && cassettoAperto() && !modale() && matchMedia(STRETTA).matches) chiudiCassetto(false);
});

// ── Compartimenti ─────────────────────────────────────────────────────────

function apri(id, { fuoco = false, nota = false } = {}) {
  const cmpt = compartimento(id);
  const cambia = corrente !== id;
  const primaVolta = corrente === null;
  document.querySelectorAll('.cmpt[data-comp-id]').forEach((c) => { c.hidden = c !== cmpt; });
  document.querySelectorAll('[data-nav]').forEach((a) => {
    if (a.dataset.nav === id) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  const nome = nomeDi(cmpt);
  $('nav-corrente').textContent = nome;
  const sotto = $('barra-sottotitolo');
  sotto.textContent = cmpt.dataset.sottotitolo || '';
  sotto.hidden = !cmpt.dataset.sottotitolo;
  const avviso = $('cmp-avviso');
  avviso.hidden = !nota;
  avviso.textContent = nota ? 'Il settore richiesto non esiste: è aperta la Panoramica.' : '';
  corrente = id;
  if (modale()) chiudiCassetto(false);
  aggiornaTitoloFinestra();
  if ((cambia && !primaVolta) || nota) {
    $('annuncio-compartimento').textContent =
      `Settore: ${nome}${nota ? ' (il settore richiesto non esiste)' : ''}`;
  }
  if (cambia && !primaVolta) {
    window.scrollTo(0, 0);
    cmpt.querySelectorAll('.pannello').forEach((p) => { p.scrollTop = 0; });
  }
  // Un compartimento nascosto misura zero: le soste dei suoi pannelli si decidono quando e' aperto.
  aggiornaScorrevoli();
  if (fuoco) titoloDi(cmpt).focus({ preventScroll: true });
}

function frammento() {
  const grezzo = (location.hash || '').replace(/^#/, '');
  try { return decodeURIComponent(grezzo); } catch (_) { return grezzo; }  // `%` malformato
}

function daFrammento({ fuoco = false } = {}) {
  const voce = frammento();
  if (!voce || voce === 'contenuto') return apri(corrente || PREDEFINITO, { fuoco });
  if (ALIAS[voce]) {
    history.replaceState(null, '', `#${ALIAS[voce]}`);
    return apri(ALIAS[voce], { fuoco });
  }
  if (compartimento(voce)) return apri(voce, { fuoco });
  // Un frammento con parametri (`#grafo=<id>`) e' un collegamento diretto per un pannello della
  // Plancia: lo legge quel pannello, qui non si riscrive.
  if (voce.includes('=')) return apri(corrente || PREDEFINITO, { fuoco: false });
  // Un'ancora dentro un compartimento (per esempio una sezione della Plancia) apre quel
  // compartimento; il browser porta poi la vista sull'ancora.
  const dentro = document.getElementById(voce)?.closest('.cmpt[data-comp-id]');
  if (dentro) return apri(dentro.dataset.compId, { fuoco: false });
  apri(PREDEFINITO, { fuoco, nota: true });
  history.replaceState(null, '', `#${PREDEFINITO}`);
}

// ── Ascoltatori ───────────────────────────────────────────────────────────

$('nav-btn').addEventListener('click', () => (cassettoAperto() ? chiudiCassetto(false, { memoria: true }) : apriCassetto()));
$('nav-chiudi').addEventListener('click', () => chiudiCassetto(true));
$('scrim').addEventListener('click', () => chiudiCassetto(true));

$('nav').addEventListener('click', (evento) => {
  const voce = evento.target.closest('a[data-nav]');
  if (!voce || evento.button !== 0 || evento.metaKey || evento.ctrlKey || evento.shiftKey || evento.altKey) return;
  evento.preventDefault();
  const id = voce.dataset.nav;
  if (location.hash !== `#${id}`) history.pushState(null, '', `#${id}`);
  // Anche la voce gia' aperta passa da qui: chiude il cassetto e porta il fuoco sul titolo.
  apri(id, { fuoco: true });
});

document.addEventListener('keydown', (evento) => {
  if (!cassettoAperto()) return;
  if (!modale()) {
    // Non modale: Esc chiude il menu solo se il fuoco e' nel menu o sul suo pulsante, cosi' non
    // ruba l'Esc a un altro controllo della pagina (per esempio al foglio delle Impostazioni).
    const attivo = document.activeElement;
    if (evento.key === 'Escape' && !evento.defaultPrevented &&
        ($('menu').contains(attivo) || attivo === $('nav-btn'))) {
      evento.preventDefault();
      chiudiCassetto(true, { memoria: true });
    }
    return;
  }
  if (evento.key === 'Escape') {
    evento.preventDefault();
    chiudiCassetto(true);
  } else if (evento.key === 'Tab') {
    trattieniTab(evento);
  }
}, true);

// Il suggerimento dei pulsanti a icona si nasconde con Esc e torna al prossimo passaggio o fuoco.
document.addEventListener('keydown', (evento) => {
  const btn = evento.key === 'Escape' && document.activeElement?.closest?.('.icona-btn[data-tip]');
  if (btn) btn.classList.add('tip-chiuso');
});
for (const tipo of ['focusout', 'mouseout']) {
  document.addEventListener(tipo, (evento) => evento.target.closest?.('.icona-btn')?.classList.remove('tip-chiuso'));
}

window.addEventListener('hashchange', () => daFrammento({ fuoco: true }));
window.addEventListener('popstate', () => daFrammento({ fuoco: true }));

// Passata la soglia dei 840 px il menu cambia natura: il cassetto modale aperto si chiude (resterebbe
// una pagina inerte senza velo), e da 840 px il menu torna come chi guarda l'aveva lasciato.
function cambiaSoglia() {
  if (cassettoAperto()) chiudiCassetto(false);
  if (!modale() && ricordato()) apriCassetto({ memoria: false });
}
matchMedia(MODALE).addEventListener('change', cambiaSoglia);

// Il titolo del progetto arriva con la prima lettura: la finestra lo segue.
new MutationObserver(aggiornaTitoloFinestra)
  .observe($('titolo-pagina'), { childList: true, characterData: true, subtree: true });

// `data-pronto` sulla radice dopo il primo ciclo di lettura, riuscito o no: chi misura la
// pagina (oracoli, misure) aspetta questo segnale invece di un tempo fisso.
const primaLettura = new MutationObserver(() => {
  document.documentElement.setAttribute('data-pronto', '');
  primaLettura.disconnect();
});
primaLettura.observe($('aggiornamento'), { childList: true, characterData: true, subtree: true });

// La barra ferma in alto va a capo col testo grande (200 % a 375 px: 169 px invece di 3 rem):
// `--barra-h` segue l'altezza vera, cosi' `scroll-padding-top` non lascia il fuoco sotto la
// barra (A8j, TSK-1179). Senza ResizeObserver resta il valore del foglio di stile.
if ('ResizeObserver' in window) {
  new ResizeObserver(() => {
    document.documentElement.style.setProperty('--barra-h', `${$('barra').offsetHeight}px`);
  }).observe($('barra'));
}

daFrammento({ fuoco: false });
if (!modale() && ricordato()) apriCassetto({ memoria: false });
