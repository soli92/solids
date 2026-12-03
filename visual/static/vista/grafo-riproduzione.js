// Pannello «Flussi» del compartimento Grafo della wiki: i flussi per sessione letti dall'event store
// e la loro riproduzione sulla mappa.
//
// Fonte: la lettura `flussi_sessioni` di `/api/state`, che la pagina riceve a ogni ciclo. Qui non si
// inventa niente:
//   - senza flussi registrati il pannello lo dice con la ragione del collettore, parola per parola,
//     e non offre «Riproduci»;
//   - un flusso accende i punti della mappa SOLO per le pagine della wiki che nomina; se non ne
//     nomina, lo dichiara e non disegna nodi ne' archi;
//   - il colore di ogni flusso lo assegna questa vista (la forma e il numero lo ripetono: il colore
//     non e' mai l'unico segno).
//
// Riproduzione: gli eventi scorrono in ordine di tempo, compressi in circa 16 secondi. Un punto
// acceso si spegne per decadimento dopo un terzo della durata registrata senza nuovi tocchi. Il
// contatore dice i NODI DISTINTI accesi (uno per punto, anche se piu' flussi lo toccano) e si
// aggiorna insieme al disegno. La regione `status` della pagina cambia pochissime volte (avvio,
// riassunto a meta', fine), mai a ogni passo.

const DURATA_RIPRODUZIONE_MS = 16000;
const TICK_MS = 120;
const VISIBILI = 8;
const FORME = ['circle', 'square', 'diamond', 'triangle', 'hexagon'];
const NOMI_ESITO = { finished: 'conclusa', aborted: 'interrotta', in_corso: 'in corso' };

const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function eta(secondi) {
  const s = Math.max(0, Math.round(secondi));
  return s < 10 ? 'ora' : s < 60 ? `${s} s fa` : s < 3600 ? `${Math.round(s / 60)} min fa` : `${Math.round(s / 3600)} h fa`;
}

function durata(s) {
  if (s === null || s === undefined) return 'in corso';
  if (s < 60) return `${Math.round(s * 10) / 10} s`;
  if (s < 3600) return `${Math.round(s / 6) / 10} min`;
  return `${Math.round(s / 360) / 10} h`;
}

function forma(tipo, cx, cy, r, extra) {
  const a = `class="ls" ${extra || ''}`;
  if (tipo === 'circle') return `<circle ${a} cx="${cx}" cy="${cy}" r="${r}"/>`;
  if (tipo === 'square') return `<rect ${a} x="${cx - r * 0.88}" y="${cy - r * 0.88}" width="${r * 1.76}" height="${r * 1.76}" rx="1.5"/>`;
  let p;
  if (tipo === 'diamond') p = [[cx, cy - r * 1.25], [cx + r * 1.25, cy], [cx, cy + r * 1.25], [cx - r * 1.25, cy]];
  else if (tipo === 'triangle') p = [[cx, cy - r * 1.3], [cx + r * 1.2, cy + r * 0.95], [cx - r * 1.2, cy + r * 0.95]];
  else p = [0, 1, 2, 3, 4, 5].map((k) => [cx + r * Math.cos((k * Math.PI) / 3), cy + r * Math.sin((k * Math.PI) / 3)]);
  return `<polygon ${a} points="${p.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' ')}"/>`;
}

// Esiste solo se c'e' qualcosa da riprodurre: senza flussi che nominano pagine della mappa non ci
// sono ne' pulsanti ne' contatore, neanche nascosti.
const RIPRODUZIONE = `
  <div id="w-comandi" class="w-comandi" role="group" aria-label="Riproduzione dei flussi">
    <button type="button" id="w-play">Riproduci</button>
    <button type="button" id="w-next">Passo</button>
    <button type="button" id="w-reset">Dall'inizio</button>
  </div>
  <p class="conta" id="w-conta"></p>
  <p class="nota" id="w-ora"></p>`;

const SCHELETRO = `
<div class="pannello" data-p="flu" role="region" aria-labelledby="h-flu" aria-describedby="st-flu">
  <h3 id="h-flu" aria-describedby="st-flu">Flussi</h3>
  <p class="sottotitolo" id="st-flu">Le sessioni registrate. Riproducile per vedere sulla mappa quali pagine hanno toccato.</p>
  <section id="w-adesso" aria-labelledby="h-adesso">
    <h4 id="h-adesso">Sub-agenti adesso</h4>
    <p class="w-fonte" id="w-adesso-stato"></p>
    <ul class="w-fl-elenco" id="w-adesso-elenco" aria-labelledby="h-adesso"></ul>
  </section>
  <section id="w-percorso" aria-labelledby="h-percorso">
    <h4 id="h-percorso">Percorso di lettura</h4>
    <p><label for="w-perc-sel">Agente</label> <select id="w-perc-sel"><option value="">nessuno</option></select></p>
    <p class="nota" id="w-perc-legenda"></p>
    <ol class="w-perc-elenco" id="w-perc-elenco" aria-labelledby="h-percorso"></ol>
  </section>
  <p class="w-fonte" id="w-fonte"></p>
  <div id="w-riprod"></div>
  <ul class="w-fl-elenco" id="w-fl-elenco" aria-label="Flussi registrati"></ul>
  <p class="w-fl-piu" id="w-fl-piu" hidden><button type="button" id="w-fl-tutti" aria-expanded="false">Mostra tutti i flussi</button></p>
  <p class="nota" id="w-fl-limite"></p>
</div>`;

// `radice`: contenitore del compartimento. `grafo`: {nodi: () => [{id,...}] | null, annuncia(testo)}.
export function montaRiproduzione(radice, { nodi, annuncia }) {
  radice.insertAdjacentHTML('beforeend', SCHELETRO);
  const $ = (sel) => radice.querySelector(sel);
  const el = {
    pannello: $('[data-p="flu"]'), fonte: $('#w-fonte'), riprod: $('#w-riprod'),
    get play() { return $('#w-play'); }, get conta() { return $('#w-conta'); }, get ora() { return $('#w-ora'); },
    elenco: $('#w-fl-elenco'), piu: $('#w-fl-piu'), tutti: $('#w-fl-tutti'), limite: $('#w-fl-limite'),
  };
  const S = {
    lettura: undefined, firma: null, extra: '', flussi: [], tocchi: [], t0: 0, T: 1, finestra: 1, WC: 0,
    timer: null, avvio: null, riassunto: false, tuttiMostrati: false, inSospeso: null,
    nonInMappa: 0,
  };

  const linea = (ts) => (ts ? Date.parse(ts) / 1000 : NaN);
  const suonando = () => S.timer !== null;

  // ── dati: flussi e tocchi sui nodi della mappa ─────────────────────────────

  function costruisciTocchi() {
    const mappa = new Map();
    (nodi() || []).forEach((n, i) => mappa.set(n.id, i));
    const tempi = [];
    S.flussi.forEach((f) => (f.agenti || []).forEach((a) => {
      [a.lanciato_ts, a.terminato_ts].forEach((ts) => { const t = linea(ts); if (!Number.isNaN(t)) tempi.push(t); });
    }));
    // L'orologio parte un attimo PRIMA del primo evento: all'inizio nessun nodo e' acceso.
    const primo = tempi.length ? Math.min(...tempi) : 0, durataReg = tempi.length ? Math.max(...tempi) - primo : 0;
    S.t0 = primo - Math.max(1, durataReg * 0.02);
    S.T = Math.max(1, durataReg + (primo - S.t0));
    S.finestra = S.T / 3;
    S.tocchi = [];
    S.nonInMappa = 0;
    S.flussi.forEach((f, fi) => {
      const nominate = new Set(f.pagine_wiki || []);
      nominate.forEach((p) => { if (!mappa.has(p)) S.nonInMappa++; });
      const tocca = (ts, pagine) => {
        const t = linea(ts);
        if (Number.isNaN(t)) return;
        pagine.filter((p) => mappa.has(p)).forEach((p) => S.tocchi.push({ fi, nodo: mappa.get(p), t: t - S.t0 }));
      };
      // Il collettore dice le pagine per FLUSSO, non per agente: i tocchi cadono all'inizio e alla
      // fine del flusso. Se un agente dichiarasse le proprie pagine, valgono al suo lancio e alla sua fine.
      const perAgente = (f.agenti || []).filter((a) => Array.isArray(a.pagine_wiki));
      if (perAgente.length) perAgente.forEach((a) => { tocca(a.lanciato_ts, a.pagine_wiki); tocca(a.terminato_ts, a.pagine_wiki); });
      else { tocca(f.inizio_ts, [...nominate]); tocca(f.fine_ts, [...nominate]); }
    });
    S.tocchi.sort((a, b) => a.t - b.t);
  }

  // Stato al tempo `wc`: per ogni coppia flusso-nodo l'ultimo tocco nella finestra.
  function stato(wc) {
    const m = new Map();
    for (const t of S.tocchi) {
      if (t.t > wc || wc - t.t >= S.finestra) continue;
      const k = `${t.fi}:${t.nodo}`, r = m.get(k) || { fi: t.fi, nodo: t.nodo, n: 0 };
      r.n++; r.eta = wc - t.t;
      m.set(k, r);
    }
    return [...m.values()].map((r) => ({ ...r, lv: r.eta < S.finestra / 3 ? 3 : r.eta < (S.finestra * 2) / 3 ? 2 : 1 }));
  }

  // ── disegno sulla mappa ────────────────────────────────────────────────────

  function strato() {
    const svg = radice.querySelector('#w-svg');
    if (!svg) return null;
    let g = svg.querySelector('#w-lit-n');
    if (!g) {
      g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      g.setAttribute('id', 'w-lit-n');
      const prima = svg.querySelector('#w-lab');
      if (prima) svg.insertBefore(g, prima); else svg.append(g);
    }
    return g;
  }

  // Aggiorna disegno, contatore e orario nello stesso istante: il numero dice sempre quel che si vede.
  function aggiorna() {
    const lit = stato(S.WC), distinti = new Set(lit.map((r) => r.nodo)).size;
    const g = strato(), n = nodi();
    if (g && n) {
      const svgOk = radice.querySelector('#w-svg');
      const cerchi = svgOk.querySelectorAll('.wn');
      let h = '';
      const perNodo = new Map();
      lit.forEach((r) => { (perNodo.get(r.nodo) || perNodo.set(r.nodo, []).get(r.nodo)).push(r); });
      perNodo.forEach((rs, nodo) => {
        const c = cerchi[nodo];
        if (!c) return;
        const cx = +c.getAttribute('cx'), cy = +c.getAttribute('cy');
        rs.forEach((r, j) => {
          const tipo = FORME[(r.fi + Math.floor(r.fi / 5)) % 5], rr = 6 + (r.lv - 1) + j * 5;
          h += `<g class="ln f${(r.fi % 5) + 1}" data-i="${nodo}" data-lv="${r.lv}">${forma(tipo, cx, cy, rr)}` +
            `<text class="lnum" x="${cx}" y="${(cy + 3.6).toFixed(1)}" text-anchor="middle">${r.fi + 1}</text></g>`;
        });
      });
      g.innerHTML = h;
    }
    if (el.conta) el.conta.textContent = `pagine toccate: ${distinti}`;
    const attivi = new Set(lit.map((r) => r.fi)).size;
    const s = Math.round(S.WC), reg = Math.round(S.T);
    if (el.ora) el.ora.textContent = `Tempo registrato: ${s} s su ${reg} s. Un punto si spegne dopo ${Math.round(S.finestra)} s senza nuovi tocchi.`;
    return { distinti, attivi };
  }

  function etichette() {
    if (el.play) el.play.textContent = suonando() ? 'Metti in pausa' : S.WC >= S.T ? 'Riproduci di nuovo' : S.WC > 0 ? 'Riprendi la riproduzione' : 'Riproduci';
  }

  // ── riproduzione ───────────────────────────────────────────────────────────

  function ferma() {
    if (S.timer !== null) { clearInterval(S.timer); S.timer = null; }
  }

  function avvia() {
    if (suonando()) {
      ferma();
      const r = aggiorna(); etichette();
      annuncia(`Riproduzione in pausa. Pagine toccate: ${r.distinti}.`);
      return;
    }
    if (S.WC >= S.T) S.WC = 0;
    S.riassunto = S.WC >= S.T / 2;
    const da = S.WC, inizio = performance.now(), velocita = S.T / DURATA_RIPRODUZIONE_MS;
    annuncia(`Riproduzione avviata: ${S.flussi.length} flussi, circa ${Math.round(DURATA_RIPRODUZIONE_MS / 1000)} secondi. ` +
      `Il numero di pagine toccate può salire e scendere: un punto si spegne per decadimento. ` +
      `Il riassunto arriva a metà e alla fine, non a ogni passo.`);
    S.timer = setInterval(() => {
      S.WC = Math.min(S.T, da + (performance.now() - inizio) * velocita);
      const r = aggiorna();
      if (S.WC >= S.T) {
        ferma(); etichette();
        annuncia(`Riproduzione conclusa, pagine toccate alla fine della registrazione: ${r.distinti} ` +
          `(le altre si sono spente per decadimento), ${r.attivi} flussi attivi.`);
        applicaSospeso();
      } else if (!S.riassunto && S.WC >= S.T / 2) {
        S.riassunto = true;
        annuncia(`A metà della riproduzione, pagine toccate: ${r.distinti}, ${r.attivi} flussi attivi.`);
      }
    }, TICK_MS);
    aggiorna(); etichette();
  }

  function passo() {
    ferma();
    const prossimo = S.tocchi.find((t) => t.t > S.WC + 1e-9);
    if (!prossimo) { aggiorna(); etichette(); annuncia('Nessun altro evento nei flussi.'); return; }
    S.WC = prossimo.t;
    const r = aggiorna(); etichette();
    annuncia(`Evento successivo. Pagine toccate: ${r.distinti}.`);
  }

  function dallInizio() {
    ferma(); S.WC = 0;
    aggiorna(); etichette();
    annuncia('Flussi riportati all\'inizio: nessuna pagina toccata.');
  }

  // ── elenco dei flussi e stato della fonte ──────────────────────────────────

  function riga(f, i) {
    const tipo = FORME[(i + Math.floor(i / 5)) % 5];
    const sv = `<svg viewBox="0 0 64 24" aria-hidden="true" focusable="false">${forma(tipo, 13, 12, 9)}` +
      `<text class="lnum" x="13" y="15.6" text-anchor="middle">${i + 1}</text><line class="le" x1="26" y1="12" x2="62" y2="12"/></svg>`;
    const pagine = f.pagine_wiki && f.pagine_wiki.length
      ? `${f.pagine_wiki.length} pagine della wiki nominate` : (f.nota_wiki || 'il flusso non nomina pagine della wiki');
    return `<li class="f${(i % 5) + 1}" data-esito="${esc(f.esito)}">${sv}<span class="w-fl-testo">` +
      `<strong>Flusso ${i + 1}</strong> <span class="meta">sessione ${esc(f.sessione)}</span>` +
      `<span class="meta">${esc((f.sequenza || []).join(' → ') || 'nessun agente')}</span>` +
      `<span class="meta">${esc(NOMI_ESITO[f.esito] || f.esito)} · durata ${esc(durata(f.durata_secondi))} · ${esc(pagine)}</span></span></li>`;
  }

  function disegnaElenco() {
    const tot = S.flussi.length, da = S.tuttiMostrati ? 0 : Math.max(0, tot - VISIBILI);
    el.elenco.innerHTML = S.flussi.slice(da).map((f, k) => riga(f, da + k)).join('');
    el.piu.hidden = tot <= VISIBILI;
    el.tutti.setAttribute('aria-expanded', String(S.tuttiMostrati));
    el.tutti.textContent = S.tuttiMostrati ? `Mostra solo gli ultimi ${VISIBILI}` : `Mostra tutti i ${tot} flussi`;
  }

  function testoFonte(l) {
    const d = (l && l.detail) || {}, st = d.stato;
    const fonte = l ? `Fonte: ${esc(l.source)}, letta ${esc(eta(l.age_seconds || 0))}` : '';
    if (!l) return '<strong>Non osservabile.</strong> <span>la plancia non ha servito la lettura dei flussi (flussi_sessioni).</span>';
    if (st === 'spenta') return `<strong>Spenta.</strong> <span>${esc(l.reason)}. Spento non è un guasto: è una scelta della configurazione.</span> <span class="nota">${fonte}</span>`;
    if (!l.available) return `<strong>Non osservabile.</strong> <span>${esc(l.reason || 'motivo non dichiarato')}.</span> <span class="nota">${fonte}</span>`;
    if (!l.value || !l.value.length) {
      return `<strong>Nessun flusso registrato.</strong> <span>${esc(d.ragione || l.vuoto)}</span> <span class="nota">${fonte}</span>`;
    }
    const ultimo = l.data_age_seconds !== null && l.data_age_seconds !== undefined ? `, ultimo evento ${esc(eta(l.data_age_seconds))}` : '';
    const stantia = st === 'stantia' ? ` <strong>Dato stantio:</strong> ${esc(d.ragione || 'ultimo evento oltre 24 ore fa')}.` : '';
    return `<strong>${l.value.length} flussi registrati.</strong>${stantia} <span class="nota">${fonte}${ultimo}</span>`;
  }

  function applicaSospeso() {
    if (S.inSospeso && !suonando()) { const l = S.inSospeso; S.inSospeso = null; aggiorna_lettura(l, true); }
  }

  function aggiorna_lettura(l, forza) {
    const firma = JSON.stringify([l && l.available, l && l.value, l && l.reason, l && l.detail && l.detail.stato,
      l && l.detail && l.detail.ragione, (nodi() || []).length]);
    if (suonando() && firma !== S.firma) { S.inSospeso = l; return; }   // niente ridisegni a meta' riproduzione
    S.lettura = l;
    if (firma === S.firma && !forza) { el.fonte.innerHTML = testoFonte(l) + S.extra; return; }   // l'eta' si rinnova a ogni ciclo
    S.firma = firma;
    S.flussi = l && l.available && Array.isArray(l.value) ? l.value : [];
    const d = (l && l.detail) || {};
    el.limite.textContent = d.limite ? `Limite: ${d.limite}.` : '';
    ferma();
    S.extra = '';
    costruisciTocchi();
    S.WC = 0;
    disegnaElenco();
    const puoi = S.tocchi.length > 0;
    el.riprod.innerHTML = puoi ? RIPRODUZIONE : '';
    if (puoi) { aggiorna(); etichette(); }
    else {
      const g = strato(); if (g) g.innerHTML = '';
      if (S.flussi.length) {
        S.extra = ` <span>Nessun flusso nomina pagine della mappa${S.nonInMappa ? ` (${S.nonInMappa} nominate non sono fra le pagine disegnate)` : ''}: niente da accendere, quindi nessuna riproduzione.</span>`;
      }
    }
    el.fonte.innerHTML = testoFonte(l) + S.extra;
    if (typeof disegnaPercorso === 'function') disegnaPercorso();   // TSK-1262: anche dopo un ridisegno della mappa
    const legenda = radice.querySelector('#w-flussi');
    if (legenda) {
      legenda.textContent = !l ? 'Flussi: non osservabile, lettura non servita.'
        : d.stato === 'spenta' ? `Flussi: spenta. ${l.reason}.`
        : !l.available ? `Flussi: non osservabile. ${l.reason}.`
        : !S.flussi.length ? `Flussi: nessun flusso registrato. ${d.ragione || ''}`
        : `Flussi: ${S.flussi.length} registrati; ogni flusso ha un numero, un colore e una forma.`;
    }
  }

  el.riprod.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('button');
    if (!b) return;
    if (b.id === 'w-play') avvia(); else if (b.id === 'w-next') passo(); else if (b.id === 'w-reset') dallInizio();
  });
  el.tutti.addEventListener('click', () => { S.tuttiMostrati = !S.tuttiMostrati; disegnaElenco(); });

  // TSK-1260: sub-agenti al lavoro adesso, dalla lettura `subagenti_in_corso` (transcript letti a ogni
  // ciclo, dichiarato dal collettore). «Da quanto» e l'eta' del dato si rinnovano a ogni ciclo; alle
  // tecnologie assistive si annuncia solo il cambio del numero di agenti in corso.
  const PAROLA = { in_corso: 'in corso', senza_notizie: 'senza notizie', finito: 'finito' };
  let inCorsoPrima = null;
  let agentiAdesso = [];

  // TSK-1262: percorso di lettura di un agente (o di una query: l'agente wiki-query). Fonti: gli agenti
  // di «Sub-agenti adesso» e quelli dei flussi registrati, con le loro `letture` in ordine. Sulla mappa:
  // segmenti fra le pagine nell'ordine di lettura e un numero per passo; accanto, lo stesso percorso
  // come elenco ordinato (l'alternativa testuale, sempre presente anche dove la mappa non c'e').
  const percorsi = () => {
    const m = new Map();
    for (const f of S.flussi) for (const a of f.agenti || []) {
      if ((a.letture || []).length) m.set(a.task_id, { task_id: a.task_id, agente: a.agente, sessione: String(f.sessione || '').slice(0, 8), letture: a.letture });
    }
    for (const a of agentiAdesso) if ((a.letture || []).length) m.set(a.task_id, a);
    return [...m.values()];
  };
  function disegnaPercorso() {
    const sel = $('#w-perc-sel'), ol = $('#w-perc-elenco'), legenda = $('#w-perc-legenda');
    const elenco = percorsi(), scelto = sel.value;
    const voci = '<option value="">nessuno</option>' + elenco.map((a) =>
      `<option value="${esc(a.task_id)}">${esc(a.agente)} · sessione ${esc(a.sessione)} · ${a.letture.length} letture</option>`).join('');
    if (sel.dataset.voci !== voci) { sel.innerHTML = voci; sel.dataset.voci = voci; sel.value = elenco.some((a) => a.task_id === scelto) ? scelto : ''; }
    const a = elenco.find((x) => x.task_id === sel.value);
    const svg = radice.querySelector('#w-svg');
    let g = svg && svg.querySelector('#w-perc-n');
    if (svg && !g) {
      g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      g.setAttribute('id', 'w-perc-n');
      const prima = svg.querySelector('#w-lab');
      if (prima) svg.insertBefore(g, prima); else svg.append(g);
    }
    if (!a) {
      if (g) g.innerHTML = '';
      ol.innerHTML = '';
      legenda.textContent = elenco.length ? 'Scegli un agente per vedere le pagine che ha letto, in ordine.'
        : 'Nessun agente con pagine della wiki lette fra quelli in corso, recenti o registrati.';
      return;
    }
    const indice = new Map((nodi() || []).map((n, i) => [n.id, i]));
    const cerchi = svg ? svg.querySelectorAll('.wn') : [];
    const punti = a.letture.map((l, k) => {
      const i = indice.get(l.pagina), c = i === undefined ? null : cerchi[i];
      return { k, l, c: c ? [+c.getAttribute('cx'), +c.getAttribute('cy')] : null };
    });
    const fuori = punti.filter((p) => !p.c).length;
    if (g) {
      let h = '';
      const inMappa = punti.filter((p) => p.c);
      for (let j = 1; j < inMappa.length; j++) {
        const [x1, y1] = inMappa[j - 1].c, [x2, y2] = inMappa[j].c;
        h += `<line class="ho" data-passo="${inMappa[j].k + 1}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`;
      }
      inMappa.forEach((p) => {
        h += `<g class="ln f1" data-passo="${p.k + 1}" data-pagina="${esc(p.l.pagina)}">${forma('circle', p.c[0], p.c[1], 7)}` +
          `<text class="lnum" x="${p.c[0]}" y="${(p.c[1] + 3.6).toFixed(1)}" text-anchor="middle">${p.k + 1}</text></g>`;
      });
      g.innerHTML = h;
    }
    const titolo = (id) => { const n = (nodi() || [])[indice.get(id)]; return n && n.titolo ? n.titolo : id; };
    ol.innerHTML = punti.map((p) => `<li data-pagina="${esc(p.l.pagina)}">${esc(titolo(p.l.pagina))} <span class="meta">${esc(p.l.pagina)} · ${esc(String(p.l.ts).slice(11, 19))}${p.c ? '' : ' · non disegnata sulla mappa'}</span></li>`).join('');
    legenda.textContent = `Percorso di ${a.agente}: ${a.letture.length} letture. Sulla mappa ogni pagina letta porta il numero del passo e una linea la unisce alla successiva; l'elenco qui sotto è lo stesso percorso in ordine.`
      + (fuori ? ` ${fuori} letture sono di pagine non disegnate sulla mappa.` : '') + (svg ? '' : ' La mappa non è disegnata in questa forma: vale l’elenco.');
  }
  $('#w-perc-sel').addEventListener('change', disegnaPercorso);
  function aggiornaAdesso(l) {
    const stato = $('#w-adesso-stato'), ul = $('#w-adesso-elenco');
    const d = (l && l.detail) || {};
    const letta = l ? ` <span class="nota">Fonte: registri delle sessioni dei sub-agenti, letti ${esc(eta(l.age_seconds || 0))}; ciclo di lettura ${esc(String(d.ciclo_secondi || '?'))} s.</span>` : '';
    let agenti = [];
    if (!l) stato.innerHTML = '<strong>Non osservabile.</strong> <span>la plancia non ha servito la lettura dei sub-agenti (subagenti_in_corso).</span>';
    else if (!l.available) stato.innerHTML = `<strong>Non osservabile.</strong> <span>${esc(l.reason || 'motivo non dichiarato')}.</span>${letta}`;
    else {
      agenti = Array.isArray(l.value) ? l.value : [];
      const n = d.in_corso || 0;
      stato.innerHTML = (agenti.length
        ? `<strong>${n === 1 ? '1 sub-agente in corso' : `${n} sub-agenti in corso`}.</strong>`
        : `<strong>Nessun sub-agente in corso.</strong> <span>${esc(l.vuoto || '')}.</span>`) + letta;
      if (inCorsoPrima !== null && n !== inCorsoPrima) annuncia(n === 1 ? '1 sub-agente in corso.' : `${n} sub-agenti in corso.`);
      inCorsoPrima = n;
    }
    agentiAdesso = agenti;
    ul.innerHTML = agenti.map((a) => {
      const quando = a.stato === 'finito' ? `finito ${eta(a.secondi)}`
        : a.stato === 'senza_notizie' ? `senza notizie da ${durata(a.silenzio_secondi)}` : `in corso da ${durata(a.secondi)}`;
      const pagine = (a.letture || []).length;
      return `<li data-stato="${esc(a.stato)}" data-agente="${esc(a.agente)}"><span><strong>${esc(a.agente)}</strong> · ${esc(PAROLA[a.stato] || a.stato)}`
        + `<span class="meta">${esc(quando)} · sessione ${esc(a.sessione)} · ${pagine === 1 ? '1 pagina della wiki letta' : `${pagine} pagine della wiki lette`}</span></span></li>`;
    }).join('');
    ul.hidden = !agenti.length;
    disegnaPercorso();
  }

  return {
    // TSK-1260: la lettura `subagenti_in_corso` di /api/state (o null se la pagina non la serve).
    aggiornaAdesso,
    // La lettura `flussi_sessioni` di /api/state (o null se la pagina non la serve).
    aggiorna: aggiorna_lettura,
    lettura: () => S.lettura,
    // La mappa e' stata ridisegnata: lo strato dei punti accesi va rimesso al suo posto.
    riallinea() { if (S.lettura !== undefined) { S.firma = null; aggiorna_lettura(S.lettura, true); } },
    mostra() { el.pannello.hidden = false; },
    nascondi() { ferma(); el.pannello.hidden = true; },
    smonta() { ferma(); },
  };
}
