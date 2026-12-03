// Vicinato del grafo della wiki per lo schermo del telefono: la pagina scelta al centro e i suoi
// vicini diretti, sei per pagina, ciascuno un bersaglio da 44 px. Legge `/api/grafo/nodo` (un
// passo) e, solo senza un centro ne' una mappa dati, `/api/grafo/mappa`. Non conosce il pannello che lo ospita.
// TSK-1153: chi ha gia' letto la mappa la passa (`mappa`), cosi' un'apertura costa una lettura sola.

const PER_PAGINA = 6;
const CRONOLOGIA_MAX = 50;

function h(tag, attrs, ...figli) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v === null || v === undefined) continue;
    el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const f of figli) if (f !== null && f !== undefined) el.append(f);
  return el;
}

async function leggi(url) {
  let r;
  try {
    r = await fetch(url, { headers: { accept: 'application/json' } });
  } catch (e) {
    return { stato: 'non osservabile', ragione: 'la plancia non risponde (' + (e && e.message ? e.message : 'rete') + ')' };
  }
  let j = null;
  try { j = await r.json(); } catch (e) { /* risposta non JSON */ }
  if (j && (j.stato === 'spento' || j.spento === true)) return { stato: 'spento', ragione: j.ragione || 'capability spenta' };
  if (!r.ok) return { stato: 'non osservabile', ragione: (j && (j.errore || j.ragione)) || 'risposta HTTP ' + r.status };
  if (!j) return { stato: 'non osservabile', ragione: 'risposta non leggibile' };
  if (j.osservabile === false || j.stato === 'non osservabile') {
    return { stato: 'non osservabile', ragione: j.ragione || 'il grafo non e\' leggibile' };
  }
  return { stato: 'ok', dati: j };
}

// Il centro di partenza senza una scelta: la pagina della wiki con piu' collegamenti, a parita' l'id piu' basso.
function paginaPiuCollegata(mappa) {
  const nodi = mappa.nodi || [];
  if (!nodi.length) return null;
  const grado = new Array(nodi.length).fill(0);
  for (const [a, b] of mappa.archi || []) {
    if (a === b) continue;
    grado[a] += 1; grado[b] += 1;
  }
  let best = 0;
  for (let i = 1; i < nodi.length; i += 1) {
    if (grado[i] > grado[best] || (grado[i] === grado[best] && nodi[i].id < nodi[best].id)) best = i;
  }
  return nodi[best].id;
}

// Vicini diretti con la direzione: cita (->), e' citata da (<-), entrambi (<->). I collegamenti
// verso destinazioni che non esistono nel grafo non sono vicini: si contano, non si disegnano.
function elencoVicini(dati) {
  const m = new Map();
  let nonRisolti = 0;
  const raccogli = (righe, chiave) => {
    for (const r of righe || []) {
      if (r.passo && r.passo !== 1) continue;
      if (r.id === dati.id) continue;
      if (r.tipo === 'fuori dal grafo') { nonRisolti += 1; continue; }
      const v = m.get(r.id) || { id: r.id, titolo: r.titolo || r.id, tipo: r.sottotipo || r.tipo || '', o: 0, n: 0 };
      v[chiave] = 1;
      m.set(r.id, v);
    }
  };
  raccogli(dati.in_uscita, 'o');
  raccogli(dati.in_ingresso, 'n');
  const lista = [...m.values()].map((v, i) => Object.assign(v, { ordine: i }));
  lista.sort((a, b) => (b.o + b.n) - (a.o + a.n) || a.ordine - b.ordine);
  return { lista, nonRisolti };
}

const FRECCIA = { 10: '→', 1: '←', 11: '↔' };
const VERBO = { 10: 'cita', 1: 'è citata da', 11: 'cita ed è citata da' };

export function montaVicinato(contenitore, { centro = null, mappa = null, suSeleziona = () => {} } = {}) {
  let id = null;
  let dati = null;          // vicini del centro corrente: { nodo, lista, nonRisolti }
  let guasto = null;        // { stato, ragione } se il centro non si legge
  let pagina = 0;
  const cronologia = [];
  let sequenza = 0;
  let morto = false;
  let osservatore = null;
  let fotogramma = 0;

  // `data-stato` sulla radice: caricamento -> disegno -> ok (layout fatto), oppure lo stato del guasto.
  // Chi misura aspetta questo segnale, non un tempo fisso.
  const radice = h('div', { class: 'vic', 'data-vicinato': '', 'data-stato': 'caricamento' });
  const corpo = h('div', { class: 'vic-corpo' });
  const annuncio = h('p', { class: 'solo-lettori', id: 'live-vic', role: 'status', 'aria-live': 'polite' });
  radice.append(corpo, annuncio);
  contenitore.append(radice);

  const dire = (testo) => { if (annuncio.textContent !== testo) annuncio.textContent = testo; };

  function disegnaLayout() {
    fotogramma = 0;
    const tela = corpo.querySelector('#vic-tela');
    if (!tela || !tela.offsetParent) return;
    const bs = [...tela.querySelectorAll('.vic-n')];
    const n = bs.length;
    const W = tela.clientWidth;
    let bw = 0; let bh = 44;
    for (const b of bs) { bw = Math.max(bw, b.offsetWidth); bh = Math.max(bh, b.offsetHeight); }
    const centroEl = tela.querySelector('.vic-centro');
    const ch = centroEl ? centroEl.offsetHeight : 44;
    const cw = centroEl ? centroEl.offsetWidth : 44;
    const rx = Math.max(20, Math.min(W / 2 - bw / 2 - 3, 190));
    const ry = Math.max(2 * bh + 8, 96);
    // Un vicino vicino all'orizzontale puo' sovrapporsi al riquadro centrale quando il titolo va a capo
    // (verifica indipendente TSK-1130: a 320 e 375 px due pulsanti coprivano il titolo, centro a 5 vicini).
    // Se si sovrappone in orizzontale, si allontana in verticale quanto basta; la tela si allunga.
    const spostamenti = bs.map((b, k) => {
      const a = -Math.PI / 2 + (k * 2 * Math.PI) / Math.max(n, 1);
      const dx = rx * Math.cos(a); let dy = ry * Math.sin(a);
      const libero = (ch + bh) / 2 + 4;
      if (Math.abs(dx) < (cw + bw) / 2 + 4 && Math.abs(dy) < libero) dy = (dy < 0 ? -1 : 1) * libero;
      return [dx, dy];
    });
    const dyMax = spostamenti.reduce((m, s) => Math.max(m, Math.abs(s[1])), 0);
    const H = Math.max(296, 2 * ry + bh + 8, ch + 2 * bh + 24, 2 * dyMax + bh + 8);
    const cx = W / 2; const cy = H / 2;
    let linee = '';
    tela.style.height = H + 'px';
    bs.forEach((b, k) => {
      const x = cx + spostamenti[k][0]; const y = cy + spostamenti[k][1];
      b.style.left = x.toFixed(1) + 'px'; b.style.top = y.toFixed(1) + 'px';
      linee += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" class="${b.dataset.o === '1' ? 'vo' : 'vi'}"/>`;
    });
    const svg = tela.querySelector('#vic-linee');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.innerHTML = linee;
    if (dati && !guasto) radice.dataset.stato = 'ok';
  }
  const pianifica = () => { if (!fotogramma && !morto) fotogramma = requestAnimationFrame(disegnaLayout); };

  function osserva() {
    if (osservatore) osservatore.disconnect();
    if (typeof ResizeObserver === 'undefined') return;
    osservatore = new ResizeObserver(pianifica);
    const tela = corpo.querySelector('#vic-tela');
    if (!tela) return;
    osservatore.observe(tela);
    tela.querySelectorAll('.vic-n, .vic-centro').forEach((e) => osservatore.observe(e));
  }

  function disegna() {
    corpo.replaceChildren();
    radice.dataset.stato = guasto ? guasto.stato : dati ? 'disegno' : 'caricamento';
    if (guasto) {
      const ragione = guasto.stato === 'spento' ? 'Grafo spento: ' : 'Grafo non osservabile: ';
      corpo.append(h('p', { class: 'vic-stato', 'data-stato': guasto.stato, id: 'vic-stato', tabindex: '-1' }, ragione + guasto.ragione + '.'));
      if (osservatore) osservatore.disconnect();
      return;
    }
    if (!dati) { corpo.append(h('p', { class: 'nota vic-stato' }, 'Lettura del vicinato in corso.')); return; }
    const { nodo, lista, nonRisolti } = dati;
    const np = Math.max(1, Math.ceil(lista.length / PER_PAGINA));
    if (pagina >= np) pagina = np - 1;
    const da = pagina * PER_PAGINA;
    const pg = lista.slice(da, da + PER_PAGINA);

    const tela = h('div', { class: 'vic-tela', id: 'vic-tela', 'data-primo': '' },  // primo contenuto sotto i 768 px (A8d, TSK-1125)
     
      h('svg', { class: 'vic-linee', id: 'vic-linee', 'aria-hidden': 'true', focusable: 'false' }),
      h('div', { class: 'vic-centro', id: 'vic-centro', tabindex: '-1' },
        h('span', { class: 'vic-c-t' }, nodo.titolo || nodo.id),
        h('span', { class: 'vic-c-s' }, nodo.sottotipo || nodo.tipo || '')));
    pg.forEach((v, k) => {
      const dir = v.o * 10 + v.n;
      tela.append(h('button', { type: 'button', class: 'vic-n', 'data-nodo': v.id, 'data-k': k, 'data-o': v.o, 'data-n': v.n },
        h('span', { class: 'd', 'aria-hidden': 'true' }, FRECCIA[dir]),
        h('span', { class: 'solo-lettori' }, VERBO[dir] + ' '),
        h('span', { class: 'nm' }, v.titolo)));
    });
    const indietro = cronologia.length === 0;
    const nav = h('div', { class: 'vic-nav pulsantiera', role: 'group', 'aria-label': 'Pagine di vicini' },
      h('button', { type: 'button', 'data-vpag': '-1', 'aria-disabled': pagina === 0 ? 'true' : false }, 'Precedenti'),
      h('span', { class: 'vic-pg', id: 'vic-pg', tabindex: '-1' }, testoPagina(lista.length, da, pg.length, pagina, np)),
      h('button', { type: 'button', 'data-vpag': '1', 'aria-disabled': pagina >= np - 1 ? 'true' : false }, 'Successivi'),
      h('button', { type: 'button', 'data-indietro': '', 'aria-disabled': indietro ? 'true' : false }, 'Torna alla pagina precedente'));
    corpo.append(
      h('p', { class: 'nota vic-leg', id: 'vic-leg' },
        h('span', { 'aria-hidden': 'true' }, '→'), ' cita · ', h('span', { 'aria-hidden': 'true' }, '←'),
        ' è citata da · ', h('span', { 'aria-hidden': 'true' }, '↔'), ' entrambi. Tocca una pagina per portarla al centro.'),
      tela, nav);
    if (nonRisolti) {
      corpo.append(h('p', { class: 'nota vic-nota' },
        nonRisolti + (nonRisolti === 1 ? ' collegamento punta' : ' collegamenti puntano') + ' a una destinazione che non esiste nel grafo: non e\' mostrato come vicino.'));
    }
    osserva();
    pianifica();
  }

  function testoPagina(tot, da, quanti, p, np) {
    return `Vicini ${tot ? `${da + 1}–${da + quanti}` : '0'} di ${tot} · pagina ${p + 1} di ${np}`;
  }

  async function carica(nuovo) {
    const mio = ++sequenza;
    const r = await leggi('/api/grafo/nodo?id=' + encodeURIComponent(nuovo) + '&hop=1');
    if (mio !== sequenza || morto) return { annullato: true };
    if (r.stato !== 'ok') return { guasto: r };
    if (r.dati.nodo_trovato === false) return { guasto: { stato: 'non osservabile', ragione: 'la pagina ' + nuovo + ' non e\' nel grafo' } };
    const { lista, nonRisolti } = elencoVicini(r.dati);
    return { dati: { nodo: r.dati.nodo, lista, nonRisolti } };
  }

  // Porta `nuovo` al centro. `focus`: dove portare il fuoco dopo il disegno (il vecchio nodo sparisce).
  async function vai(nuovo, { storia = true, notifica = true, fuoco = 'centro' } = {}) {
    const precedente = id;
    const r = await carica(nuovo);
    if (r.annullato) return;
    if (r.guasto) {
      guasto = r.guasto; dati = null;
      disegna();
      dire((r.guasto.stato === 'spento' ? 'Grafo spento: ' : 'Grafo non osservabile: ') + r.guasto.ragione + '.');
      const el = corpo.querySelector('#vic-stato');
      if (el && fuoco) el.focus();
      return;
    }
    guasto = null;
    if (storia && precedente !== null && precedente !== nuovo) {
      cronologia.push(precedente);
      if (cronologia.length > CRONOLOGIA_MAX) cronologia.shift();
    }
    id = nuovo; dati = r.dati; pagina = 0;
    const dentro = radice.contains(document.activeElement);
    disegna();
    if (fuoco === 'centro' || dentro) {
      const c = corpo.querySelector('#vic-centro');
      if (c) c.focus();
    }
    if (notifica) {
      const { nodo, lista } = dati;
      const cita = lista.filter((v) => v.o).length; const citata = lista.filter((v) => v.n).length;
      dire(`Pagina selezionata: ${nodo.titolo || nodo.id}, ${nodo.sottotipo || nodo.tipo || 'pagina'}. Cita ${cita} pagine, citata da ${citata}.`);
    }
  }

  function cambiaPagina(delta, bottone) {
    if (!dati) return;
    const np = Math.max(1, Math.ceil(dati.lista.length / PER_PAGINA));
    const nuova = pagina + delta;
    if (nuova < 0 || nuova >= np) return;
    pagina = nuova;
    disegna();
    const dopo = corpo.querySelector(`[data-vpag="${delta}"]`) || corpo.querySelector('#vic-pg');
    if (dopo) dopo.focus();
    const pg = corpo.querySelector('#vic-pg');
    if (pg) dire(pg.textContent);
  }

  function suClick(e) {
    const el = e.target.closest ? e.target.closest('button') : null;
    if (!el || !radice.contains(el)) return;
    if (el.dataset.nodo) {
      suSeleziona(el.dataset.nodo);
      vai(el.dataset.nodo);
    } else if (el.dataset.vpag) {
      if (el.getAttribute('aria-disabled') === 'true') return;
      cambiaPagina(Number(el.dataset.vpag), el);
    } else if ('indietro' in el.dataset) {
      if (el.getAttribute('aria-disabled') === 'true' || !cronologia.length) return;
      const prima = cronologia.pop();
      suSeleziona(prima);
      vai(prima, { storia: false });
    }
  }
  radice.addEventListener('click', suClick);
  window.addEventListener('resize', pianifica);

  (async () => {
    let partenza = centro;
    if (!partenza) {
      const m = mappa && mappa.nodi ? { stato: 'ok', dati: mappa } : await leggi('/api/grafo/mappa');
      if (morto) return;
      if (m.stato !== 'ok') { guasto = m; disegna(); return; }
      partenza = paginaPiuCollegata(m.dati);
      if (!partenza) { guasto = { stato: 'non osservabile', ragione: 'il grafo non ha pagine della wiki' }; disegna(); return; }
    }
    disegna();
    await vai(partenza, { storia: false, notifica: false, fuoco: null });
  })();

  return {
    mostra(nuovo) { if (!morto && nuovo && nuovo !== id) return vai(nuovo, { fuoco: null }); return undefined; },
    smonta() {
      morto = true;
      sequenza += 1;
      if (osservatore) osservatore.disconnect();
      if (fotogramma) cancelAnimationFrame(fotogramma);
      window.removeEventListener('resize', pianifica);
      radice.removeEventListener('click', suClick);
      radice.remove();
    },
  };
}
