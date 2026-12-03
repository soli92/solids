// Il Resoconto nel compartimento Plancia: disegna il piano del compositore.
//
// I fatti e il piano arrivano da `GET /api/fatti`. Qui non si scrive nessuna affermazione:
// il testo di un fatto e' quello della fonte, le cornici e i collegamenti sono quelli del
// piano, le frasi di perimetro sono le costanti di `resoconto-regole.js`. Il pulsante di
// raggruppamento e' solo stato della vista, non una scrittura.

import { elemento, elementoEta, eta } from '/vista/util.js';
import { aggiornaScorrevoli } from '/vista/scorrimento.js';
import { riconciliaFigli } from '/vista/riconcilia.js';
import { conserva } from '/vista/conserva.js';
import { ETICHETTE_LIVELLO } from '/vista/resoconto-regole.js';
import {
  ID_CANALE, PER_GRAVITA, PER_REPARTO, agentiDalloStato, canaleDaDichiarare, conCanale,
  costruisciStruttura, firmaDellaStruttura,
} from '/vista/pannelli/_resoconto-struttura.js';
import { scriviNota, svuotaNota, verifica } from '/vista/verificatore.js';
import { frasePerFatto, statoCanale, suCambio } from '/vista/canale.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'plancia';

const RAGGRUPPAMENTI = [
  [PER_REPARTO, 'Per reparto'],
  [PER_GRAVITA, 'Per gravità'],
];

let contenitore = null;
let sezione = null;
let corpo = null;
let nota = null;            // #verifica-confine: l'esito del verificatore dopo ogni resa
let pulsanti = [];
let ultimoPayload = null;
let ultimoStato = null;
let scelto = null;          // raggruppamento scelto con il pulsante; null: quello del piano
let filtro = null;          // livello isolato con il pulsante «Solo» di un conteggio; null: tutti
let togli = null;           // pulsante «Mostra tutto», visibile solo con un filtro attivo
let firma = null;
let inVolo = false;
let daRifare = false;
// Chiavi dei <details> aperti mentre il Resoconto e' «non osservabile»: il corpo non ha piu'
// <details> da cui leggerle, quindi si tengono qui finche' una resa buona non le riapplica (TSK-1152).
let apertiSospesi = null;

// ── Elementi ──────────────────────────────────────────────────────────────

function fonteEdEta(nodo) {
  if (nodo.fonte === null && nodo.eta === null) return null;
  const meta = elemento('span', null, 'meta');
  if (nodo.fonte !== null) meta.append(String(nodo.fonte));
  if (nodo.eta !== null) {
    if (nodo.fonte !== null) meta.append(' · ');
    meta.append(elementoEta('letto', nodo.eta));
  }
  return meta;
}

// Un fatto: testo verbatim in `.ft` (mai markup), la parola della gravita' in `.gr` (nessuna
// per `info`: e' il livello di partenza, detto una volta), fonte ed eta' in `.meta`.
function disegnaFatto(nodo) {
  const el = elemento('li', null, 'fatto');
  el.dataset.id = nodo.id;
  el.dataset.sev = nodo.sev;
  if (nodo.negativo) el.dataset.negativo = '';
  if (nodo.livello) el.append(elemento('span', nodo.livello, 'liv'), ' ');
  if (nodo.parola) {
    const gr = elemento('span', nodo.parola, 'gr');
    gr.dataset.s = nodo.sev;
    el.append(gr, ' ');
  }
  el.append(elemento('span', nodo.testo, 'ft'));
  // Il valore e l'unita' della lettura, verbatim: il fatto e' etichetta piu' valore.
  if (nodo.valore !== null && nodo.valore !== undefined) {
    el.append(' ', elemento('span', nodo.unita ? `${nodo.valore} ${nodo.unita}` : nodo.valore, 'val'));
  }
  const meta = fonteEdEta(nodo);
  if (meta) el.append(' ', meta);
  if (nodo.avvertenza) el.append(' ', elemento('span', nodo.avvertenza, 'sta'));
  if (nodo.perimetro) el.append(' ', elemento('span', nodo.perimetro, 'perim'));
  if (nodo.filtrabile) el.append(' ', pulsanteFiltro(nodo.filtrabile));
  return el;
}

// «Solo» su un conteggio per livello: isola i gruppi di quel livello. Il pulsante e' dentro il
// conteggio, cosi' non e' testo del Resoconto; lo stato premuto lo rilegge il verificatore.
function pulsanteFiltro(livello) {
  const b = elemento('button', 'Solo', 're-filtro');
  b.type = 'button';
  b.dataset.filtro = livello;
  b.setAttribute('aria-label', `Solo ${ETICHETTE_LIVELLO[livello]}`);
  b.setAttribute('aria-pressed', String(filtro === livello));
  return b;
}

// Una riga per fatto: il collegamento del piano non si disegna, ogni fatto ha la sua riga.
function disegnaRighe(blocco) {
  const ul = elemento('ul', null, 're-righe');
  blocco.voci.forEach((voce) => ul.append(disegnaFatto(voce.nodo)));
  return ul;
}

function chiaveBlocco(b) {
  return [b.tipo, b.reparto || '', b.livello || '', b.cornice || ''].join('|');
}

function disegnaBlocco(b) {
  if (b.chiuso) {
    const det = document.createElement('details');
    det.className = 're-rep';
    det.dataset.blocco = b.tipo;
    det.dataset.chiave = chiaveBlocco(b);
    if (b.reparto) det.dataset.reparto = b.reparto;
    if (b.livello) det.dataset.livello = b.livello;
    const sommario = document.createElement('summary');
    sommario.append(elemento('span', b.cornice, 'fr'));
    det.append(sommario, disegnaRighe(b));
    return det;
  }
  const gruppo = elemento('section', null, b.tipo === 'testa' ? 're-gruppo re-testa' : 're-gruppo');
  if (b.tipo === 'testa') {
    gruppo.dataset.testa = '';
    gruppo.dataset.primo = '';
  } else {
    gruppo.dataset.blocco = b.tipo;
    if (b.reparto) gruppo.dataset.reparto = b.reparto;
    if (b.livello) gruppo.dataset.livello = b.livello;
  }
  if (b.cornice) {
    const titolo = elemento('h3', b.cornice, 'fr re-titolo');
    gruppo.append(titolo);
  }
  gruppo.append(disegnaRighe(b));
  return gruppo;
}

// ── Resa ──────────────────────────────────────────────────────────────────

function pronto() {
  contenitore.setAttribute('data-resoconto-pronto', '');
  aggiornaScorrevoli();
}

// Il corpo si RICONCILIA, non si rifa': un nodo ricreato a ogni lettura con un fatto cambiato
// fa perdere il fuoco a chi naviga con la tastiera (TSK-1145, guardia TSK-963). La
// riconciliazione e' posizionale (02 §7.1) e conserva l'attributo `open` del <details> che sta
// in quella posizione: l'apertura si riassegna percio' PER CHIAVE, cosi' cambiando
// raggruppamento un blocco aperto non passa al blocco che ne prende il posto.
function apertiNelCorpo() {
  return new Set([...corpo.querySelectorAll('details[open]')].map((d) => d.dataset.chiave));
}

function disegna(struttura) {
  const aperti = apertiSospesi || apertiNelCorpo();
  apertiSospesi = null;
  const bozza = document.createElement('div');
  struttura.blocchi.forEach((b) => bozza.append(disegnaBlocco(b)));
  const nota = elemento('p', struttura.notaInfo, 're-nota');
  nota.dataset.infoDefault = '';
  bozza.append(nota);
  riconciliaFigli(corpo, bozza);
  corpo.querySelectorAll('details').forEach((d) => {
    const voglio = aperti.has(d.dataset.chiave);
    if (d.open !== voglio) d.open = voglio;
  });
}

// Stesse parti, eta' diverse: si aggiornano le eta' e basta.
function aggiornaEta(struttura) {
  for (const b of struttura.blocchi) {
    for (const { nodo } of b.voci) {
      if (nodo.eta === null) continue;
      const el = [...corpo.querySelectorAll('.fatto')].find((e) => e.dataset.id === nodo.id);
      const span = el && el.querySelector('[data-eta-base]');
      if (!span) continue;
      span.dataset.etaBase = String(Math.round(nodo.eta));
      span.textContent = `${span.dataset.prefisso} ${eta(nodo.eta)}`;
    }
  }
}

function segnaPulsanti(raggruppamento) {
  pulsanti.forEach((p) => p.setAttribute('aria-pressed', String(p.dataset.grp === raggruppamento)));
}

// Con il canale non connesso la frase di `canale.js` sta UNA volta, sul fatto del canale in testa:
// «stantio: canale … da N s». Sta in uno `.sta-canale` a parte, fuori dalla firma, aggiornato sul
// posto (il DOM non si rifa' ogni secondo).
function segnaCanale(payload) {
  const frase = payload.canale ? payload.canale.avvertenza : null;
  for (const el of corpo.querySelectorAll('.fatto[data-id]')) {
    let sta = el.querySelector(':scope > .sta-canale');
    if (!frase || el.dataset.id !== ID_CANALE) { if (sta) sta.remove(); continue; }
    if (!sta) {
      sta = elemento('span', frase, 'sta sta-canale');
      el.append(' ', sta);
    } else if (sta.textContent !== frase) {
      sta.textContent = frase;
    }
  }
}

function mostra() {
  const { agenti, illeggibile } = agentiDalloStato(ultimoStato);
  const canale = statoCanale();
  const payload = conCanale(ultimoPayload, canale, canaleDaDichiarare(canale) ? frasePerFatto() : null);
  const struttura = costruisciStruttura(payload, { raggruppamento: scelto, agenti, illeggibile, filtro });
  segnaPulsanti(struttura.raggruppamento);
  togli.hidden = !struttura.filtro;
  if (struttura.filtro) togli.textContent = `Mostra tutto (ora solo ${ETICHETTE_LIVELLO[struttura.filtro]})`;
  const nuova = firmaDellaStruttura(struttura);
  if (nuova === firma && corpo.firstElementChild && !corpo.querySelector('[data-non-osservabile]')) {
    aggiornaEta(struttura);
  } else {
    // Il Resoconto si disegna fuori dal ciclo di `ciclo.js`: senza `conserva` il fuoco su un suo
    // sommario, perso con lo stato «non osservabile», non tornava (TSK-1174, caso V2 a 1280).
    conserva(() => disegna(struttura));
    firma = nuova;
  }
  segnaCanale(payload);
  corpo.removeAttribute('aria-busy');
  scriviNota(nota, verifica(sezione, payload));
  pronto();
}

// Una scelta della vista (raggruppamento, filtro): si ridisegna dal payload gia' letto.
function rifai() {
  if (!ultimoPayload) return;
  try { mostra(); } catch (problema) {
    console.error('[plancia] resoconto', problema);
    nonOsservabile(problema.message || String(problema));
  }
}

// Il canale cambia senza nuove letture: si ridisegna dal payload gia' letto. Mentre non e'
// connesso, l'eta' della caduta e le avvertenze avanzano di secondo in secondo.
function ridisegnaPerCanale() {
  if (!ultimoPayload || inVolo) return;
  try { mostra(); } catch (problema) {
    console.error('[plancia] resoconto', problema);
    nonOsservabile(problema.message || String(problema));
  }
}

function nonOsservabile(ragione) {
  // Due guasti di fila: il corpo e' gia' «non osservabile», le chiavi da tenere sono quelle di prima.
  if (!apertiSospesi) apertiSospesi = apertiNelCorpo();
  firma = null;
  const p = elemento('p', `non osservabile: ${ragione}`, 're-p re-guasto');
  p.dataset.nonOsservabile = '';
  conserva(() => corpo.replaceChildren(p));   // il fuoco perso qui resta sospeso fino al ritorno
  svuotaNota(nota);           // senza fatti non c'e' nulla da verificare
  corpo.removeAttribute('aria-busy');
  pronto();
}

async function leggi() {
  const risposta = await fetch('/api/fatti', { cache: 'no-store' });
  if (!risposta.ok) throw new Error(`/api/fatti ha risposto ${risposta.status}`);
  return risposta.json();
}

async function aggiorna() {
  inVolo = true;
  try {
    do {
      daRifare = false;
      try {
        ultimoPayload = await leggi();
        mostra();
      } catch (problema) {
        console.error('[plancia] resoconto', problema);
        ultimoPayload = null;
        nonOsservabile(problema && problema.message ? problema.message : String(problema));
      }
    } while (daRifare);
  } finally {
    inVolo = false;
  }
}

// ── Contratto del caricatore ──────────────────────────────────────────────

export function monta(radice) {
  contenitore = radice;
  sezione = document.createElement('section');
  sezione.className = 'resoconto';
  sezione.setAttribute('aria-labelledby', 't-resoconto');
  const testa = elemento('div', null, 'sezione-testa');
  const titolo = elemento('h2', 'Resoconto');
  titolo.id = 't-resoconto';
  titolo.tabIndex = -1;
  testa.append(titolo, sottotitolo(titolo, 'st-resoconto',
    'I fatti sulla factory, per reparto o per gravità. Il testo di ogni fatto è quello della sua fonte.', sezione));

  const gruppo = elemento('div', null, 're-controllo');
  pulsanti = RAGGRUPPAMENTI.map(([chiave, etichetta]) => {
    const b = elemento('button', etichetta);
    b.type = 'button';
    b.dataset.grp = chiave;
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', () => {
      scelto = chiave;
      segnaPulsanti(chiave);      // la scelta si vede subito, anche prima che arrivino i fatti
      rifai();
    });
    return b;
  });
  togli = elemento('button', 'Mostra tutto', 're-togli');
  togli.type = 'button';
  togli.hidden = true;
  togli.addEventListener('click', () => { filtro = null; rifai(); });
  gruppo.append(...pulsanti, togli);

  corpo = elemento('div', null, 're');
  corpo.dataset.corpo = '';
  corpo.setAttribute('aria-busy', 'true');
  corpo.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('[data-filtro]');
    if (!b) return;
    filtro = filtro === b.dataset.filtro ? null : b.dataset.filtro;
    rifai();
  });
  nota = document.createElement('section');
  nota.id = 'verifica-confine';
  nota.setAttribute('data-verifica-confine', '');
  sezione.append(testa, gruppo, corpo, nota);
  radice.replaceChildren(sezione);
  suCambio(ridisegnaPerCanale);
  setInterval(() => { if (canaleDaDichiarare(statoCanale())) ridisegnaPerCanale(); }, 1000);
}

export function renderizza(stato) {
  ultimoStato = stato;
  if (!contenitore) return;
  if (inVolo) { daRifare = true; return; }
  aggiorna();
}
