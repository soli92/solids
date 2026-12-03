// Pannello «Pagina» del compartimento Grafo della wiki: titolo, percorso e tipo della pagina scelta,
// poi le liste «Cosa cita» e «Chi la cita».
//
// Fonte dei dati: `/api/grafo/citazioni?id=…`, senza `limite`, quindi COMPLETA. Non si usano le
// adiacenze della mappa: la mappa disegna solo i collegamenti fra pagine della wiki, mentre le
// liste dichiarano anche i collegamenti non risolti e quelli verso fuori dalla wiki.
//
// Regole:
//   1. Solo GET: la plancia non scrive nulla.
//   2. «spento» e «non osservabile» si dicono con la loro ragione; mai una lista vuota o uno zero
//      che non sia stato letto.
//   3. Le liste mostrano un primo blocco; «Mostra tutte (N)» le mostra intere, senza tetto.

const BLOCCO = 5;
const LISTE = [['cita', 'Cosa cita'], ['citata_da', 'Chi la cita']];

const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function eta(secondi) {
  const s = Math.max(0, Math.round(secondi));
  return s < 10 ? 'ora' : s < 60 ? `${s} s fa` : s < 3600 ? `${Math.round(s / 60)} min fa` : `${Math.round(s / 3600)} h fa`;
}

const SCHELETRO = `
<div class="pannello" data-p="pag" role="region" aria-labelledby="h-pag" aria-describedby="st-pag">
  <h3 id="h-pag" tabindex="-1" aria-describedby="st-pag">Pagina selezionata</h3>
  <p class="sottotitolo" id="st-pag">Che cosa cita la pagina scelta e da quali pagine è citata.</p>
  <div id="l-corpo"></div>
  <p class="solo-lettori" id="l-live" role="status" aria-live="polite"></p>
</div>`;

// `suSeleziona(id)`: scelta di una riga. `inMappa(id)`: la pagina e' fra quelle disegnate (sceglibile).
export function montaListe(contenitore, { suSeleziona, inMappa }) {
  contenitore.insertAdjacentHTML('beforeend', SCHELETRO);
  const radice = contenitore.querySelector('[data-p="pag"]');
  const titolo = radice.querySelector('#h-pag'), corpo = radice.querySelector('#l-corpo'),
    live = radice.querySelector('#l-live');
  const S = { id: null, nodo: null, risposta: null, esteso: { cita: false, citata_da: false }, giro: 0 };

  function vuoto() {
    S.id = null; S.risposta = null;
    titolo.textContent = 'Pagina selezionata';
    corpo.innerHTML = '<p class="nota">Nessuna pagina scelta. Tocca un punto della mappa, oppure cerca una ' +
      'pagina per nome e scegli un risultato: qui compaiono le pagine che cita e quelle che la citano.</p>';
  }

  function riga(r) {
    const sceglibile = inMappa(r.id);
    const dettaglio = [r.tipo, r.risoluzione_testo, r.citazioni > 1 ? `${r.citazioni} occorrenze` : '',
      sceglibile || r.tipo === 'fuori dal grafo' ? '' : 'fuori dalla mappa'].filter(Boolean).join(' · ');
    const nome = esc(r.titolo || r.id);
    return `<li class="l-riga">${sceglibile
      ? `<button type="button" data-l-id="${esc(r.id)}">${nome}</button>`
      : `<span class="l-nome">${nome}</span>`}<span class="nota">${esc(dettaglio)}</span></li>`;
  }

  function lista(chiave, nome) {
    const l = S.risposta[chiave], mostrate = S.esteso[chiave] ? l.righe : l.righe.slice(0, BLOCCO);
    let h = `<h4 id="l-t-${chiave}">${nome} <span class="l-n">${l.totale}</span></h4>`;
    if (!l.totale) {
      return `${h}<p class="nota">Nessuna riga: il grafo è stato letto e non ci sono collegamenti di questo tipo.</p>`;
    }
    h += `<ul class="l-righe" id="l-${chiave}" aria-labelledby="l-t-${chiave}" tabindex="-1">${mostrate.map(riga).join('')}</ul>`;
    h += l.totale > mostrate.length
      ? `<p class="l-piu"><button type="button" data-l-tutte="${chiave}" aria-describedby="l-t-${chiave}">Mostra tutte (${l.totale})</button></p>`
      : (l.totale > BLOCCO ? `<p class="nota">Tutte le ${l.totale} righe sono mostrate.</p>` : '');
    return h;
  }

  function disegna() {
    const r = S.risposta, n = r.nodo || S.nodo || { id: S.id };
    titolo.textContent = `Pagina: ${n.titolo || n.id}`;
    corpo.innerHTML = `<p class="nota">${esc(n.id)} · ${esc(n.tipo || 'pagina')}</p>` +
      LISTE.map(([chiave, nome]) => lista(chiave, nome)).join('') +
      `<p class="nota l-fonte">Fonte: ${esc(r.fonte)}, letto ${esc(eta(r.letto_da_s))}.</p>`;
  }

  function stato(classe, testo, ragione) {
    S.risposta = null;
    corpo.innerHTML = `<p class="w-stato ${classe}"><strong>${esc(testo)}</strong>${ragione ? ` <span>${esc(ragione)}</span>` : ''}</p>`;
  }

  async function mostra(id, nodo) {
    if (id === null || id === undefined) return vuoto();
    if (id !== S.id) S.esteso = { cita: false, citata_da: false };
    S.id = id; S.nodo = nodo || null;
    titolo.textContent = `Pagina: ${(nodo && nodo.titolo) || id}`;
    const giro = ++S.giro;
    if (!S.risposta) corpo.innerHTML = '<p class="nota">Lettura delle citazioni in corso…</p>';
    let r = null;
    try {
      const http = await fetch(`/api/grafo/citazioni?id=${encodeURIComponent(id)}`, { method: 'GET', cache: 'no-store' });
      try { r = await http.json(); } catch (_) { /* corpo non JSON */ }
      if (giro !== S.giro) return;   // nel frattempo e' stata scelta un'altra pagina
      if (!r) return stato('non-osservabile', 'Non osservabile.', `le citazioni non rispondono (HTTP ${http.status}).`);
      if (r.stato === 'spento') return stato('spento', 'Liste spente.', `${r.ragione}. È una scelta della configurazione, non un guasto.`);
      if (r.nodo_trovato === false) return stato('non-osservabile', 'Pagina non trovata nel grafo.', 'la lettura corrente non la contiene.');
      if (r.stato !== 'ok' || !r.cita || !r.citata_da) {
        return stato('non-osservabile', 'Non osservabile.', `${r.ragione || 'motivo non dichiarato'}. Nessuna lista: l'assenza di righe qui non vuol dire «nessuna citazione».`);
      }
    } catch (problema) {
      if (giro !== S.giro) return;
      return stato('non-osservabile', 'Non osservabile.', `le citazioni non sono raggiungibili: ${problema.message}.`);
    }
    S.risposta = r;
    disegna();
  }

  radice.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('button');
    if (!b) return;
    if (b.dataset.lId !== undefined) {
      titolo.focus();   // la riga cambia pagina: il fuoco va sul titolo della nuova pagina, non su BODY
      suSeleziona(b.dataset.lId);
    } else if (b.dataset.lTutte && S.risposta) {
      const chiave = b.dataset.lTutte, l = S.risposta[chiave], prima = Math.min(l.righe.length, BLOCCO);
      S.esteso[chiave] = true;
      disegna();
      // il fuoco passa alla prima riga comparsa (o alla lista), l'annuncio e' uno solo
      const voci = radice.querySelectorAll(`#l-${chiave} li`), nuova = voci[prima];
      const punto = (nuova && nuova.querySelector('button')) || radice.querySelector(`#l-${chiave}`);
      if (punto) punto.focus();
      const nome = LISTE.find((x) => x[0] === chiave)[1];
      live.textContent = `${nome}: mostrate tutte le ${l.totale} righe.`;
    }
  });

  vuoto();
  return { mostra, vuoto, nascondi() { radice.hidden = true; }, mostraPannello() { radice.hidden = false; } };
}
