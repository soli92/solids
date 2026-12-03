// Impostazioni della plancia (TSK-1252, rilievo C13; DECISIONI.md D1-D7, I3, I13).
//
// Un pulsante a icona sulla barra (posto 1, `#impostazioni-btn`) apre il foglio `#impostazioni`:
// - sotto 840 px e' una finestra modale a tutto schermo (`role="dialog"`, `aria-modal`): il resto della
//   pagina e' inerte, il Tab resta dentro, Esc, il velo o «Chiudi» la chiudono e il fuoco torna al pulsante;
// - da 840 px e' un foglio da 360 px che spinge il contenuto, non modale: Esc dal foglio o dal pulsante lo
//   chiude, e la plancia ricorda se resta aperto (D6), come il menu dei settori.
// All'apertura il fuoco va al titolo «Impostazioni».
//
// Dentro: Canale vocale (gruppo Lettura) e Mascotte (Aspetto), con la logica di sempre (vista/eventi.js,
// vista/comandi.js); il Tema a tre vie (Aspetto) usa l'API di TSK-1254 (vista/tema.js), non la riscrive.

import { annuncia } from '/vista/annunci.js';
import { CHIAVE_TEMA, impostaTema, temaCorrente } from '/vista/tema.js';

const $ = (id) => document.getElementById(id);
const MODALE = '(width < 840px)';                 // una sola soglia, come il menu dei settori (D5)
const MEMORIA = 'plancia.impostazioni-aperte';
const FUORI = ['.salta', '#barra', '#menu-area', '#contenuto', '.pie'];
const FOCALIZZABILI = 'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])';
const NOMI_TEMA = { sistema: 'come il sistema', light: 'chiaro', dark: 'scuro' };

const btn = $('impostazioni-btn');
const foglio = $('impostazioni');
const velo = $('impostazioni-velo');

const aperto = () => !foglio.hidden;
const modale = () => matchMedia(MODALE).matches;

function ricorda(si) {
  try { localStorage.setItem(MEMORIA, si ? '1' : '0'); } catch (_) { /* senza memoria: parte chiuso */ }
}
function ricordato() {
  try { return localStorage.getItem(MEMORIA) === '1'; } catch (_) { return false; }
}

function rendiInerte(si) {
  for (const sel of FUORI) document.querySelectorAll(sel).forEach((e) => { e.inert = si; });
}

function apri({ memoria = true, fuoco = true } = {}) {
  foglio.hidden = false;
  btn.setAttribute('aria-expanded', 'true');
  document.documentElement.classList.add('impostazioni-aperte');
  if (modale()) {
    foglio.setAttribute('role', 'dialog');
    foglio.setAttribute('aria-modal', 'true');
    velo.hidden = false;
    document.documentElement.classList.add('impostazioni-modale');
    rendiInerte(true);
  } else {
    if (memoria) ricorda(true);
    // Sotto 1200 px il menu dei settori si chiude (vista/guscio.js, evento `plancia:laterale`).
    document.dispatchEvent(new CustomEvent('plancia:laterale', { detail: 'impostazioni' }));
  }
  if (fuoco) $('impostazioni-titolo').focus();
}

// `memoria`: la chiusura chiesta da chi guarda si ricorda; quella che fa la plancia (cambio di soglia) no.
function chiudi({ riportaFuoco = true, memoria = false } = {}) {
  const eraModale = foglio.getAttribute('aria-modal') === 'true';
  foglio.hidden = true;
  btn.setAttribute('aria-expanded', 'false');
  foglio.removeAttribute('role');
  foglio.removeAttribute('aria-modal');
  velo.hidden = true;
  document.documentElement.classList.remove('impostazioni-aperte', 'impostazioni-modale');
  if (eraModale) rendiInerte(false);
  if (memoria && !modale()) ricorda(false);
  if (riportaFuoco) btn.focus();
}

// Nella finestra modale il Tab gira dentro: `inert` fa il grosso, questo copre un browser che non lo applica.
// Un gruppo di radio e' un solo arresto: conta solo la voce scelta (o la prima, se nessuna lo e').
function arresti() {
  const visti = new Set();
  return [...foglio.querySelectorAll(FOCALIZZABILI)].filter((x) => {
    if (x.disabled || !x.checkVisibility()) return false;
    if (x.type === 'radio') {
      if (visti.has(x.name)) return false;
      const scelto = foglio.querySelector(`input[type="radio"][name="${x.name}"]:checked`);
      if (scelto && scelto !== x) return false;
      visti.add(x.name);
    }
    return true;
  });
}

function trattieniTab(evento) {
  const voci = arresti();
  if (!voci.length) return;
  const primo = voci[0];
  const ultimo = voci[voci.length - 1];
  const attivo = document.activeElement;
  if (!foglio.contains(attivo) || attivo === $('impostazioni-titolo')) {
    if (!foglio.contains(attivo) || evento.shiftKey) {
      evento.preventDefault();
      (evento.shiftKey ? ultimo : primo).focus();
    }
  } else if (evento.shiftKey && attivo === primo) {
    evento.preventDefault();
    ultimo.focus();
  } else if (!evento.shiftKey && attivo === ultimo) {
    evento.preventDefault();
    primo.focus();
  }
}

// Il menu dei settori si e' aperto: sotto 1200 px il foglio si chiude, senza toccare la memoria.
document.addEventListener('plancia:laterale', (evento) => {
  if (evento.detail !== 'impostazioni' && aperto() && !modale() && matchMedia('(width < 1200px)').matches) {
    chiudi({ riportaFuoco: false });
  }
});
// La finestra si stringe sotto 1200 px con tutti e due aperti: resta il foglio, il menu si chiude.
matchMedia('(width < 1200px)').addEventListener('change', (e) => {
  if (e.matches && aperto() && !modale()) document.dispatchEvent(new CustomEvent('plancia:laterale', { detail: 'impostazioni' }));
});

btn.addEventListener('click', () => (aperto() ? chiudi({ memoria: true }) : apri()));
$('impostazioni-chiudi').addEventListener('click', () => chiudi({ memoria: true }));
velo.addEventListener('click', () => chiudi());

document.addEventListener('keydown', (evento) => {
  if (!aperto()) return;
  const attivo = document.activeElement;
  if (evento.key === 'Escape' && !evento.defaultPrevented) {
    // Modale: Esc chiude sempre. Non modale: solo dal foglio o dal suo pulsante, cosi' non ruba l'Esc
    // al menu dei settori o a un altro controllo della pagina.
    if (modale() || foglio.contains(attivo) || attivo === btn) {
      evento.preventDefault();
      chiudi({ memoria: true });
    }
  } else if (evento.key === 'Tab' && modale()) {
    trattieniTab(evento);
  }
}, true);

// Passata la soglia dei 840 px il foglio cambia natura: la finestra modale aperta si chiude (resterebbe una
// pagina inerte senza velo), e da 840 px il foglio torna come chi guarda l'aveva lasciato.
matchMedia(MODALE).addEventListener('change', () => {
  if (aperto()) chiudi({ riportaFuoco: false });
  if (!modale() && ricordato()) apri({ memoria: false, fuoco: false });
});
if (!modale() && ricordato()) apri({ memoria: false, fuoco: false });

// ── Tema (TSK-1254 Q4, I3, I4) ─────────────────────────────────────────

function mostraTema(tema) {
  const scelto = document.querySelector(`#impostazioni-tema input[value="${tema}"]`);
  if (scelto) scelto.checked = true;
}

mostraTema(temaCorrente());
$('impostazioni-tema').addEventListener('change', (evento) => {
  const tema = evento.target.value;
  const ricordata = impostaTema(tema);
  // Se il browser non permette di ricordarla, lo si dice accanto al controllo, non solo all'annuncio.
  $('tema-nota').hidden = ricordata;
  annuncia(`Tema ${NOMI_TEMA[tema]}.${ricordata ? '' : ' La scelta vale solo per questa pagina.'}`);
});
// Un'altra scheda ha cambiato tema: lo applica `seguiAltreSchede()` di app.js (TSK-1254); qui si aggiorna solo
// la scelta mostrata. Chiamare anche qui `seguiAltreSchede` applicherebbe il tema due volte e nasconderebbe
// la mutazione del suo test (tests/visual/test_palette_tsk1254.py, «mut-schede»).
window.addEventListener('storage', (e) => {
  if (e.key === CHIAVE_TEMA || e.key === null) mostraTema(temaCorrente());
});
