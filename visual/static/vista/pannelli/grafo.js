// Compartimento «Grafo della wiki»: la mappa della wiki, tutte le pagine (SVG) e, sul telefono, il
// vicinato. I dati sono quelli di `/api/grafo/mappa`: nodi e archi reali, nessuna coordinata.
// La disposizione si calcola qui ed e' deterministica (stesso input, stesso disegno).
//
// Tre regole:
//   1. Solo GET: la plancia non scrive nulla.
//   2. «spento» e «non osservabile» si dicono con la loro ragione; mai un grafo vuoto o uno zero.
//   3. La forma dipende dalla fascia di viewport, non dalla larghezza del pannello.

// TSK-1118
import { montaTocco } from '/vista/grafo-tocco.js';
import { montaDialogo } from '/vista/grafo-dialogo.js';

export const id = 'grafo';

// TSK-1119: pannello «Pagina» con le liste «Cosa cita» e «Chi la cita».
import { montaListe } from '/vista/grafo-liste.js';
let liste = null;

// TSK-1120: pannello «Flussi» e riproduzione sulla mappa, dalla lettura `flussi_sessioni`.
import { montaRiproduzione } from '/vista/grafo-riproduzione.js';
let riproduzione = null;

// Telefono = il lato corto del viewport sta sotto i 768 px (anche in orizzontale).
const FASCIA_TELEFONO = '(max-width: 767.98px), (max-height: 767.98px)';
const LARGHEZZA = 1000;
const ALTEZZA = 620;
const PASSO = 0.2;          // spostamento = 20 % della larghezza visibile
const FATTORE_ZOOM = 1.25;
const RILETTURA_MS = 5 * 60 * 1000;
// C4 (TSK-1243): la prima lettura del corpus puo' durare decine di secondi (18,7 s misurati sulla
// plancia vera, cache fredda). L'attesa dice che cosa succede e da quanto: a vista ogni secondo,
// alle tecnologie assistive ogni ANNUNCIO_ATTESA_S (un annuncio al secondo sarebbe rumore).
const ANNUNCIO_ATTESA_S = 10;

const $ = (sel, radice = document) => radice.querySelector(sel);
const $$ = (sel, radice = document) => [...radice.querySelectorAll(sel)];
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const G = {
  radice: null, dati: null, caricando: false, letturaMs: 0,
  x: [], y: [], uscenti: [], entranti: [], grado: [],
  sel: null, sopra: null,
  vb: { x: 0, y: 0, w: LARGHEZZA, h: ALTEZZA },
  forma: null, vicinato: null, mq: null,
};

// ── disposizione ─────────────────────────────────────────────────────────────

// Fruchterman-Reingold con partenza a spirale (nessun numero casuale) e raffreddamento lineare.
// Le pagine senza collegamenti non hanno forza che le tenga: stanno in fila in una fascia in
// basso, cosi' non allargano il disegno di quelle collegate.
const FASCIA_ISOLATE = 56;

function disponi(n, archi, grado) {
  const X = new Float64Array(n), Y = new Float64Array(n);
  const collegate = [], isolate = [];
  for (let i = 0; i < n; i++) (grado[i] > 0 ? collegate : isolate).push(i);
  const m = collegate.length, alto = ALTEZZA - (isolate.length ? FASCIA_ISOLATE : 0);
  const indice = new Map(collegate.map((i, p) => [i, p]));
  const px = new Float64Array(m), py = new Float64Array(m);
  const oro = Math.PI * (3 - Math.sqrt(5));
  for (let p = 0; p < m; p++) {
    const r = Math.sqrt((p + 0.5) / m);
    px[p] = LARGHEZZA / 2 + r * LARGHEZZA * 0.45 * Math.cos(p * oro);
    py[p] = alto / 2 + r * alto * 0.45 * Math.sin(p * oro);
  }
  if (m > 1) {
    const rete = archi.filter((a) => a[0] !== a[1]).map((a) => [indice.get(a[0]), indice.get(a[1])]);
    const k = Math.sqrt((LARGHEZZA * alto) / m) * 1.1;
    const giri = m <= 400 ? 250 : m <= 1200 ? 120 : 60;
    const DX = new Float64Array(m), DY = new Float64Array(m);
    for (let g = 0; g < giri; g++) {
      const t = (LARGHEZZA / 10) * (1 - g / giri) + 0.5;
      DX.fill(0); DY.fill(0);
      for (let i = 0; i < m; i++) {
        for (let j = i + 1; j < m; j++) {
          let dx = px[i] - px[j], dy = py[i] - py[j], d2 = dx * dx + dy * dy;
          if (d2 < 0.01) { dx = ((i * 7 + j) % 5) - 2 + 0.1; dy = ((i + j * 3) % 5) - 2 + 0.1; d2 = dx * dx + dy * dy; }
          const f = (k * k) / d2;
          DX[i] += dx * f; DY[i] += dy * f; DX[j] -= dx * f; DY[j] -= dy * f;
        }
      }
      for (const [a, b] of rete) {
        const dx = px[a] - px[b], dy = py[a] - py[b], d = Math.sqrt(dx * dx + dy * dy) || 0.1, f = d / k;
        DX[a] -= dx * f; DY[a] -= dy * f; DX[b] += dx * f; DY[b] += dy * f;
      }
      for (let i = 0; i < m; i++) {
        DX[i] += (LARGHEZZA / 2 - px[i]) * 0.02; DY[i] += (alto / 2 - py[i]) * 0.02;   // gravita'
        const d = Math.sqrt(DX[i] * DX[i] + DY[i] * DY[i]) || 1, s = Math.min(d, t) / d;
        px[i] = Math.max(8, Math.min(LARGHEZZA - 8, px[i] + DX[i] * s));
        py[i] = Math.max(8, Math.min(alto - 8, py[i] + DY[i] * s));
      }
    }
    // adatta il disegno alla tela, con un margine per i cerchi
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (let i = 0; i < m; i++) { x0 = Math.min(x0, px[i]); x1 = Math.max(x1, px[i]); y0 = Math.min(y0, py[i]); y1 = Math.max(y1, py[i]); }
    const sx = (LARGHEZZA - 60) / ((x1 - x0) || 1), sy = (alto - 60) / ((y1 - y0) || 1);
    for (let i = 0; i < m; i++) { px[i] = 30 + (px[i] - x0) * sx; py[i] = 30 + (py[i] - y0) * sy; }
  }
  collegate.forEach((i, p) => { X[i] = px[p]; Y[i] = py[p]; });
  const colonne = Math.max(1, Math.floor((LARGHEZZA - 60) / 16));
  isolate.forEach((i, p) => {
    X[i] = 30 + (p % colonne) * 16;
    Y[i] = ALTEZZA - FASCIA_ISOLATE + 20 + Math.floor(p / colonne) * 16;
  });
  return { X, Y };
}

const raggio = (i) => 2.2 + Math.sqrt(G.grado[i]) * 1.05;
const breve = (t) => (t.length > 28 ? `${t.slice(0, 27)}…` : t);
const arrotonda = (v) => Math.round(v * 10) / 10;

// ── disegno ──────────────────────────────────────────────────────────────────

function posto(occ, x, y, w, h) {
  for (const o of occ) if (x < o[0] + o[2] && x + w > o[0] && y < o[1] + o[3] && y + h > o[1]) return false;
  return x >= 0 && x + w <= LARGHEZZA && y >= 8 && y + h <= ALTEZZA;
}

// Etichetta vicino al nodo, nel primo punto libero fra le etichette gia' piazzate.
function etichetta(occ, cx, cy, r, testo, classe) {
  const w = testo.length * 5.7 + 6, h = 13;
  const dirs = [[1, 0], [-1, 0], [0, -1], [0, 1], [0.7, -0.7], [0.7, 0.7], [-0.7, -0.7], [-0.7, 0.7]];
  let meglio = null;
  for (let dist = 0; dist <= 60 && !meglio; dist += 15) {
    for (const [dx, dy] of dirs) {
      const px = cx + dx * (r + 4 + dist), py = cy + dy * (r + 4 + dist);
      const x = dx > 0.3 ? px : dx < -0.3 ? px - w : px - w / 2;
      const y = dy > 0.3 ? py : dy < -0.3 ? py - h : py - h / 2;
      if (posto(occ, x, y, w, h)) { meglio = { x, y, dist }; break; }
    }
  }
  if (!meglio) return '';
  occ.push([meglio.x, meglio.y, w, h]);
  const tx = meglio.x + w / 2;
  const guida = meglio.dist > 0
    ? `<line class="w-lead ${classe.includes('foc-l') ? 'foc-l' : ''}" x1="${cx}" y1="${cy}" x2="${tx}" y2="${meglio.y + h / 2}"/>` : '';
  return `${guida}<text class="${classe}" x="${tx.toFixed(1)}" y="${(meglio.y + h - 3).toFixed(1)}" text-anchor="middle">${esc(testo)}</text>`;
}

function costruisciSvg() {
  const { nodi, archi } = G.dati;
  let d = '';
  for (const [a, b] of archi) d += `M${arrotonda(G.x[a])} ${arrotonda(G.y[a])}L${arrotonda(G.x[b])} ${arrotonda(G.y[b])}`;
  let cerchi = '';
  for (let i = 0; i < nodi.length; i++) {
    cerchi += `<circle class="wn" data-i="${i}" cx="${arrotonda(G.x[i])}" cy="${arrotonda(G.y[i])}" r="${raggio(i).toFixed(1)}"/>`;
  }
  // le pagine piu' collegate hanno sempre il nome scritto
  const occ = [], hub = G.grado.map((g, i) => i).sort((a, b) => G.grado[b] - G.grado[a] || a - b).slice(0, 12);
  let nomi = '';
  for (const i of hub) if (G.grado[i] > 0) nomi += etichetta(occ, G.x[i], G.y[i], raggio(i), breve(nodi[i].titolo), 'wl hub');
  $('#w-area', G.radice).innerHTML =
    `<svg class="wsvg" id="w-svg" viewBox="0 0 ${LARGHEZZA} ${ALTEZZA}" aria-hidden="true" focusable="false">` +
    `<path class="w-base" d="${d}"/><g id="w-hl"></g><g id="w-nodi-base">${cerchi}</g><g id="w-lab">${nomi}</g></svg>`;
  G.vb = { x: 0, y: 0, w: LARGHEZZA, h: ALTEZZA };
}

function vista() {
  const svg = $('#w-svg', G.radice);
  if (!svg) return;
  const v = G.vb;
  v.w = Math.max(160, Math.min(LARGHEZZA, v.w));
  v.h = v.w * (ALTEZZA / LARGHEZZA);
  v.x = Math.max(0, Math.min(LARGHEZZA - v.w, v.x));
  v.y = Math.max(0, Math.min(ALTEZZA - v.h, v.y));
  svg.setAttribute('viewBox', [v.x, v.y, v.w, v.h].map((n) => String(arrotonda(n))).join(' '));
}

function zoom(fattore, cx, cy) {
  const v = G.vb, nw = Math.max(160, Math.min(LARGHEZZA, v.w / fattore)), k = nw / v.w;
  if (cx === undefined) { cx = v.x + v.w / 2; cy = v.y + v.h / 2; }
  v.x = cx - (cx - v.x) * k; v.y = cy - (cy - v.y) * k; v.w = nw;
  vista();
}

function sposta(verso) {
  const passo = G.vb.w * PASSO;
  if (verso === 'l') G.vb.x -= passo; else if (verso === 'r') G.vb.x += passo;
  else if (verso === 'u') G.vb.y -= passo; else G.vb.y += passo;
  vista();
}

function vistaIntera() { G.vb = { x: 0, y: 0, w: LARGHEZZA, h: ALTEZZA }; vista(); }

// ── evidenza: passaggio sopra o selezione ────────────────────────────────────

const tipoDi = (i) => G.dati.nodi[i].tipo || 'pagina';

function evidenza() {
  const svg = $('#w-svg', G.radice);
  if (!svg) return;
  const f = G.sopra !== null ? G.sopra : G.sel, hl = $('#w-hl', G.radice), lab = $('#w-lab', G.radice),
    cap = $('#w-hov', G.radice), nodi = G.dati.nodi;
  $$('.wn.adj,.wn.sel', svg).forEach((n) => n.classList.remove('adj', 'sel'));
  $$('.foc-l', lab).forEach((n) => n.remove());
  if (f === null) {
    svg.classList.remove('foc');
    hl.innerHTML = '';
    cap.textContent = 'Passa sopra una pagina o toccala per vedere i suoi collegamenti. Da tastiera: cerca la pagina per nome qui sotto.';
    return;
  }
  svg.classList.add('foc');
  const vicini = new Set();
  let linee = '';
  for (const e of G.uscenti[f]) { vicini.add(e[1]); linee += `<line class="ho" x1="${G.x[f]}" y1="${G.y[f]}" x2="${G.x[e[1]]}" y2="${G.y[e[1]]}"/>`; }
  for (const e of G.entranti[f]) { vicini.add(e[0]); linee += `<line class="hi" x1="${G.x[e[0]]}" y1="${G.y[e[0]]}" x2="${G.x[f]}" y2="${G.y[f]}"/>`; }
  hl.innerHTML = linee;
  const cerchi = $$('.wn', svg);
  vicini.forEach((k) => cerchi[k].classList.add('adj'));
  cerchi[f].classList.add('sel');
  const occ = [[0, 0, 0, 0]];
  let nomi = etichetta(occ, G.x[f], G.y[f], 8, `${breve(nodi[f].titolo)} · ${tipoDi(f)}`, 'wl foc-l fcs');
  if (vicini.size <= 16) for (const k of vicini) nomi += etichetta(occ, G.x[k], G.y[k], 4, breve(nodi[k].titolo), 'wl foc-l');
  lab.insertAdjacentHTML('beforeend', nomi);
  cap.textContent = `${G.sopra !== null ? 'Sopra' : 'Selezionata'}: ${nodi[f].titolo} · ${tipoDi(f)} · cita ${G.uscenti[f].length} (linea piena), citata da ${G.entranti[f].length} (tratteggiata).`;
}

function annuncia(testo) {
  const live = $('#w-live', G.radice);
  if (live) live.textContent = testo;
}

// La selezione e' una sola per le due forme: mappa e vicinato la leggono e la scrivono qui.
function seleziona(i, { dalVicinato = false } = {}) {
  if (i === null || i === undefined || !G.dati || !G.dati.nodi[i]) return;
  G.sel = i; G.sopra = null;
  evidenza();
  const n = G.dati.nodi[i];
  annuncia(`Pagina selezionata: ${n.titolo}, ${tipoDi(i)}. Cita ${G.uscenti[i].length} pagine, citata da ${G.entranti[i].length}.`);
  if (!dalVicinato && G.vicinato) G.vicinato.mostra(n.id);
  if (liste) liste.mostra(n.id, n);   // TSK-1119
}

// ── ricerca per nome sulle pagine della mappa ────────────────────────────────

function cerca(testo) {
  const ago = testo.trim().toLowerCase(), uscita = $('#w-ricerca-esiti', G.radice), stato = $('#w-ricerca-stato', G.radice);
  uscita.innerHTML = '';
  if (!ago) { stato.textContent = ''; return; }
  const trovati = [];
  G.dati.nodi.forEach((n, i) => { if (n.titolo.toLowerCase().includes(ago) || n.id.toLowerCase().includes(ago)) trovati.push(i); });
  stato.textContent = trovati.length ? `${trovati.length} pagine trovate, tutte elencate.` : 'Nessuna pagina trovata.';
  uscita.innerHTML = trovati.map((i) =>
    `<li><button type="button" data-w-nodo="${i}">${esc(G.dati.nodi[i].titolo)}</button><span class="nota">${esc(G.dati.nodi[i].id)}</span></li>`).join('');
}

// ── forma: mappa o vicinato, secondo la fascia di viewport ───────────────────

async function montaVicinato() {
  const contenitore = $('#w-vic', G.radice);
  if (!contenitore || G.vicinato) return;
  contenitore.textContent = '';
  const mio = G.forma;
  try {
    const modulo = await import('/vista/grafo-vicinato.js');
    if (G.forma !== mio || G.vicinato) return;   // la fascia e' cambiata mentre il modulo arrivava
    const centro = G.sel !== null && G.dati ? G.dati.nodi[G.sel].id : null;
    G.vicinato = modulo.montaVicinato(contenitore, {
      centro,
      mappa: G.dati,   // TSK-1153: la mappa e' gia' letta, il vicinato non la rilegge
      suSeleziona: (ident) => {
        const i = G.dati.nodi.findIndex((n) => n.id === ident);
        if (i >= 0) seleziona(i, { dalVicinato: true });
      },
    });
  } catch (problema) {
    contenitore.innerHTML = `<p class="nota" role="status">Vicinato non disponibile: ${esc(problema && problema.message ? problema.message : problema)}.</p>`;
  }
}

function smontaVicinato() {
  if (G.vicinato) { try { G.vicinato.smonta(); } catch (_) { /* gia' smontato */ } G.vicinato = null; }
  const contenitore = $('#w-vic', G.radice);
  if (contenitore) contenitore.textContent = '';
}

function applicaForma() {
  const forma = G.mq.matches ? 'vicinato' : 'mappa';
  document.documentElement.dataset.wmodo = forma;
  if (forma === G.forma) return;
  G.forma = forma;
  if (!G.dati || !G.dati.nodi) return;   // senza dati non c'e' niente da mostrare ne' da montare
  if (forma === 'vicinato') montaVicinato(); else { smontaVicinato(); evidenza(); }
}

// ── stato del compartimento ──────────────────────────────────────────────────

function eta(ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  return s < 10 ? 'ora' : s < 60 ? `${s} s fa` : s < 3600 ? `${Math.round(s / 60)} min fa` : `${Math.round(s / 3600)} h fa`;
}

function etaLettura() {
  const letto = G.dati && Date.parse(G.dati.letto_il);
  const conta = $('#w-letti', G.radice);   // TSK-1120: era #w-conta
  if (!conta || !G.dati || !G.dati.conteggi) return;
  const c = G.dati.conteggi, nd = c.non_disegnati || {};
  conta.textContent = `${c.pagine} pagine e ${c.collegamenti} collegamenti letti il ` +
    `${String(G.dati.letto_il).replace('T', ' ').replace('Z', ' UTC')}` + (letto ? ` (${eta(Date.now() - letto)})` : '') +
    `. Non disegnati: ${nd.non_risolti ?? 0} collegamenti non risolti, ${nd.verso_fuori_dalla_wiki ?? 0} verso pagine fuori dalla wiki.`;
}

function mostraStato(classe, titolo, ragione) {
  const corpo = $('#w-corpo', G.radice), box = $('#w-stato', G.radice);
  corpo.hidden = true;
  box.hidden = false;
  if (liste) liste.nascondi();   // TSK-1119: senza grafo non ci sono liste da mostrare
  if (riproduzione) riproduzione.nascondi();   // TSK-1120
  box.className = `w-stato ${classe}`;
  box.innerHTML = `<strong>${esc(titolo)}</strong>${ragione ? ` <span>${esc(ragione)}</span>` : ''}`;
  document.documentElement.dataset.wmodo = G.mq.matches ? 'vicinato' : 'mappa';
  G.radice.dataset.stato = classe;
}

function applicaDati(corpo) {
  G.dati = corpo;
  if (corpo.stato === 'spento') {
    smontaVicinato();
    return mostraStato('spento', 'Grafo spento.', `${corpo.ragione || 'grafo_conoscenza.enabled: false'}. È una scelta della configurazione, non un guasto.`);
  }
  if (corpo.stato !== 'ok' || !corpo.nodi) {
    smontaVicinato();
    return mostraStato('non-osservabile', 'Non osservabile.',
      `${corpo.ragione || 'motivo non dichiarato'}. Nessuna mappa: l'assenza di pagine qui non vuol dire «nessuna pagina».`);
  }
  const n = corpo.nodi.length;
  G.uscenti = Array.from({ length: n }, () => []);
  G.entranti = Array.from({ length: n }, () => []);
  for (const a of corpo.archi) { G.uscenti[a[0]].push(a); G.entranti[a[1]].push(a); }
  G.grado = G.uscenti.map((u, i) => u.length + G.entranti[i].length);
  const { X, Y } = disponi(n, corpo.archi, G.grado);
  G.x = [...X].map(arrotonda); G.y = [...Y].map(arrotonda);
  // la selezione sopravvive alla rilettura solo se la pagina c'e' ancora
  if (G.sel !== null && !corpo.nodi[G.sel]) G.sel = null;
  G.sopra = null;
  costruisciSvg();
  if (riproduzione) { riproduzione.mostra(); if (G.flussi !== undefined) riproduzione.aggiorna(G.flussi, true); else riproduzione.riallinea(); }   // TSK-1120: stato reale dei flussi, al posto della riga fissa
  $('#w-stato', G.radice).hidden = true;
  $('#w-corpo', G.radice).hidden = false;
  etaLettura();
  evidenza();
  if (liste) { liste.mostraPannello(); if (G.sel !== null) liste.mostra(corpo.nodi[G.sel].id, corpo.nodi[G.sel]); else liste.vuoto(); }   // TSK-1119
  G.radice.dataset.stato = 'ok';
  // TSK-1153: una rilettura non rimonta un vicinato gia' montato. Rimontarlo sostituiva i bottoni sotto il dito
  // e il tocco andava perso; il vicinato tiene il suo centro e rilegge i vicini al prossimo spostamento.
  if (G.forma === 'vicinato') montaVicinato();
}

function mostraAttesa(inizio) {
  const box = $('#w-stato', G.radice);
  if (!box || G.dati) return;
  const s = Math.floor((Date.now() - inizio) / 1000);
  if (!box.querySelector('.w-attesa')) {
    box.innerHTML = '<strong class="w-attesa">Lettura del grafo della wiki in corso</strong> ' +
      '<span>il server legge le pagine e i collegamenti della wiki; alla prima apertura richiede più tempo.</span> ' +
      '<span class="w-attesa-eta" aria-hidden="true"></span><span class="solo-lettori w-attesa-sr"></span>';
  }
  box.dataset.attesaS = String(s);
  box.querySelector('.w-attesa-eta').textContent = `· da ${s} s`;
  // Per decine compiute, non per «s multiplo di 10»: sotto carico un giro del timer puo' saltare.
  const decine = Math.floor(s / ANNUNCIO_ATTESA_S);
  if (decine > Number(box.dataset.annunciato || 0)) {
    box.dataset.annunciato = String(decine);
    box.querySelector('.w-attesa-sr').textContent = `Ancora in lettura, da ${decine * ANNUNCIO_ATTESA_S} secondi.`;
  }
}

async function leggi() {
  if (G.caricando) return;
  G.caricando = true;
  let attesa = null;
  if (!G.dati) { const inizio = Date.now(); mostraAttesa(inizio); attesa = setInterval(() => mostraAttesa(inizio), 1000); }
  try {
    const risposta = await fetch('/api/grafo/mappa', { method: 'GET', cache: 'no-store' });
    let corpo = null;
    try { corpo = await risposta.json(); } catch (_) { /* corpo non JSON */ }
    if (!risposta.ok || !corpo) {
      const ragione = `la mappa non risponde (HTTP ${risposta.status})`;
      if (!G.dati || G.dati.ragione !== ragione) applicaDati({ stato: 'non osservabile', ragione });
    } else if (!G.dati || G.dati.stato !== corpo.stato || G.dati.letto_il !== corpo.letto_il
        || G.dati.ragione !== corpo.ragione) {
      applicaDati(corpo);
    }
  } catch (problema) {
    const ragione = `la mappa non e' raggiungibile: ${problema.message}`;
    if (!G.dati || G.dati.ragione !== ragione) applicaDati({ stato: 'non osservabile', ragione });
  } finally {
    clearInterval(attesa);
    G.caricando = false;
    G.letturaMs = Date.now();
  }
}

// ── gesti: trascinamento, rotella, tastiera, pulsanti ────────────────────────

function collegaGesti() {
  const radice = G.radice, area = $('#w-area', radice);
  let trascina = null;

  area.addEventListener('pointerover', (e) => {
    const n = e.target.closest && e.target.closest('.wn');
    if (!n || trascina || e.pointerType === 'touch') return;
    const i = +n.getAttribute('data-i');
    if (G.sopra !== i) { G.sopra = i; evidenza(); }
  });
  area.addEventListener('pointerout', (e) => {
    const n = e.target.closest && e.target.closest('.wn');
    if (!n || G.sopra === null) return;
    G.sopra = null; evidenza();
  });
  area.addEventListener('pointerdown', (e) => {
    if (e.button > 0) return;
    const r = $('#w-svg', radice).getBoundingClientRect();
    trascina = { x: e.clientX, y: e.clientY, vx: G.vb.x, vy: G.vb.y, k: G.vb.w / r.width, mosso: false };
  });
  window.addEventListener('pointermove', (e) => {
    if (!trascina) return;
    const dx = e.clientX - trascina.x, dy = e.clientY - trascina.y;
    if (!trascina.mosso && Math.hypot(dx, dy) > 8) { trascina.mosso = true; G.sopra = null; evidenza(); }
    if (trascina.mosso) { G.vb.x = trascina.vx - dx * trascina.k; G.vb.y = trascina.vy - dy * trascina.k; vista(); }
  });
  window.addEventListener('pointerup', (e) => {
    if (!trascina) return;
    const t = trascina; trascina = null;
    if (t.mosso) return;
    const n = e.target.closest && e.target.closest('#w-svg .wn');
    if (G.tocco && G.tocco.suTocco(e)) return;   // TSK-1118
    if (n) seleziona(+n.getAttribute('data-i'));
  });
  window.addEventListener('pointercancel', () => { trascina = null; });
  area.addEventListener('wheel', (e) => {
    if (!(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    const r = $('#w-svg', radice).getBoundingClientRect();
    zoom(e.deltaY < 0 ? FATTORE_ZOOM : 1 / FATTORE_ZOOM,
      G.vb.x + ((e.clientX - r.left) / r.width) * G.vb.w, G.vb.y + ((e.clientY - r.top) / r.height) * G.vb.h);
  }, { passive: false });
  area.addEventListener('keydown', (e) => {
    if (e.target !== area || e.metaKey || e.ctrlKey || e.altKey) return;
    let preso = true;
    if (e.key === '+' || e.key === '=') zoom(FATTORE_ZOOM);
    else if (e.key === '-') zoom(1 / FATTORE_ZOOM);
    else if (e.key === '0') vistaIntera();
    else if (e.key === 'ArrowLeft') sposta('l'); else if (e.key === 'ArrowRight') sposta('r');
    else if (e.key === 'ArrowUp') sposta('u'); else if (e.key === 'ArrowDown') sposta('d');
    else preso = false;
    if (preso) e.preventDefault();
  });

  radice.addEventListener('click', (e) => {
    const pulsante = e.target.closest && e.target.closest('button');
    if (!pulsante || !G.dati || !G.dati.nodi) return;
    if (pulsante.dataset.wpan) sposta(pulsante.dataset.wpan);
    else if (pulsante.dataset.wzoom === '+') zoom(FATTORE_ZOOM);
    else if (pulsante.dataset.wzoom === '-') zoom(1 / FATTORE_ZOOM);
    else if (pulsante.dataset.wzoom === '0') vistaIntera();
    else if (pulsante.dataset.wNodo !== undefined) seleziona(+pulsante.dataset.wNodo);
  });
  $('#w-ricerca', radice).addEventListener('input', (e) => cerca(e.target.value));
  $('#w-cerca', radice).addEventListener('submit', (e) => e.preventDefault());
}

// ── montaggio ────────────────────────────────────────────────────────────────

const SCHELETRO = `
<div class="pannello" data-p="map" role="region" aria-labelledby="h-mappa" aria-describedby="st-mappa">
  <h3 id="h-mappa" aria-describedby="st-mappa">Mappa della wiki</h3>
  <p class="sottotitolo" id="st-mappa">Un punto per pagina, una linea per collegamento. Scegli una pagina, anche cercandola per nome.</p>
  <p class="w-stato attesa" id="w-stato" role="status" aria-live="polite">Lettura del grafo in corso…</p>
  <div id="w-corpo" hidden>
    <div class="mappa-wrap" id="w-wrap">
      <div class="w-barra" role="group" aria-label="Vista del disegno">
        <button type="button" data-wpan="l" aria-label="Sposta a sinistra">←</button>
        <button type="button" data-wpan="u" aria-label="Sposta in alto">↑</button>
        <button type="button" data-wpan="d" aria-label="Sposta in basso">↓</button>
        <button type="button" data-wpan="r" aria-label="Sposta a destra">→</button>
        <button type="button" data-wzoom="+" aria-label="Ingrandisci">+</button>
        <button type="button" data-wzoom="-" aria-label="Riduci">−</button>
        <button type="button" data-wzoom="0">Vista intera</button>
        <button type="button" id="w-fs-btn" aria-pressed="false">Schermo intero</button>
      </div>
      <figure class="w-figura" id="w-fig" data-primo aria-label="Disegno del grafo della wiki">
        <div id="w-area" tabindex="0" role="group" aria-keyshortcuts="ArrowLeft ArrowRight ArrowUp ArrowDown + - 0" aria-label="Disegno: frecce per spostare, + e − per lo zoom, 0 per la vista intera"></div>
        <figcaption id="w-hov" class="nota"></figcaption>
      </figure>
      <div id="w-vic" class="vic"></div>
    </div>
    <form id="w-cerca" class="w-cerca solo-mappa" role="search">
      <label for="w-ricerca">Cerca una pagina per nome</label>
      <input type="search" id="w-ricerca" autocomplete="off" aria-describedby="w-ricerca-stato">
      <p class="nota" id="w-ricerca-stato" role="status"></p>
      <ul class="w-righe" id="w-ricerca-esiti" aria-label="Pagine trovate"></ul>
    </form>
    <p class="conta" id="w-letti"></p>   <!-- TSK-1120: era #w-conta -->
    <p class="solo-lettori" id="w-live" role="status" aria-live="polite"></p>
    <details class="legenda solo-mappa" open>
      <summary>Legenda del disegno</summary>
      <ul class="g-leg">
        <li><svg viewBox="0 0 54 20" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="4" class="lg-n"/></svg>
          <span><strong>pagina</strong>: punto, più grande se più collegata</span></li>
        <li><svg viewBox="0 0 54 20" aria-hidden="true" focusable="false"><line x1="2" y1="10" x2="52" y2="10" class="lg-e"/></svg>
          <span><strong>collegamento</strong> fra due pagine della wiki</span></li>
        <li><svg viewBox="0 0 54 20" aria-hidden="true" focusable="false"><line x1="2" y1="10" x2="52" y2="10" class="lg-o"/></svg>
          <span><strong>cita</strong>: linea piena dalla pagina scelta</span></li>
        <li><svg viewBox="0 0 54 20" aria-hidden="true" focusable="false"><line x1="2" y1="10" x2="52" y2="10" class="lg-i"/></svg>
          <span><strong>è citata da</strong>: linea tratteggiata verso la pagina scelta</span></li>
        <li id="w-flussi" class="w-flussi"></li>
      </ul>
    </details>
  </div>
</div>`;

export function monta(contenitore) {
  G.radice = contenitore;
  contenitore.dataset.stato = 'caricamento';
  contenitore.innerHTML = SCHELETRO;
  // TSK-1119: il pannello «Pagina» sta nell'area `pag` della griglia; sceglie solo pagine disegnate.
  liste = montaListe(contenitore, {
    inMappa: (ident) => !!G.dati && !!G.dati.nodi && G.dati.nodi.some((n) => n.id === ident),
    suSeleziona: (ident) => { const i = G.dati.nodi.findIndex((n) => n.id === ident); if (i >= 0) seleziona(i); },
  });
  // TSK-1120: area `flu` della griglia
  riproduzione = montaRiproduzione(contenitore, { nodi: () => (G.dati && G.dati.nodi) || null, annuncia });
  G.mq = matchMedia(FASCIA_TELEFONO);
  G.mq.addEventListener('change', applicaForma);
  collegaGesti();
  // TSK-1118
  G.tocco = montaTocco(G, { seleziona });
  montaDialogo(contenitore);
  applicaForma();
  // La mappa si legge quando il compartimento si apre: i dati costano una lettura del corpus.
  const sezione = contenitore.closest('section') || contenitore;
  const apri = () => { if (!sezione.hidden && !G.dati) leggi(); };
  new MutationObserver(apri).observe(sezione, { attributes: true, attributeFilter: ['hidden'] });
  apri();
}

// TSK-1120
function letturaFlussi(stato, chiave = 'flussi_sessioni') {
  const pannelli = (stato && stato.panels) || [];
  for (const p of pannelli) for (const l of p.readings || []) if (l.key === chiave) return l;
  return null;
}

export function renderizza(stato) {
  if (stato) G.flussi = letturaFlussi(stato);   // TSK-1120
  if (stato) G.adesso = letturaFlussi(stato, 'subagenti_in_corso');   // TSK-1260
  const sezione = G.radice && (G.radice.closest('section') || G.radice);
  if (!sezione || sezione.hidden) return;
  if (riproduzione && G.flussi !== undefined) riproduzione.aggiorna(G.flussi);   // TSK-1120
  if (riproduzione && G.adesso !== undefined) riproduzione.aggiornaAdesso(G.adesso);   // TSK-1260
  if (!G.dati) return void leggi();
  if (G.dati.stato === 'ok') etaLettura();
  // Un grafo spento o non osservabile si rilegge a ogni ciclo: la capability puo' cambiare.
  if (G.dati.stato !== 'ok' || Date.now() - G.letturaMs > RILETTURA_MS) leggi();
}
