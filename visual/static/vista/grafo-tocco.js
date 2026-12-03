// Tocco sulla mappa del grafo. I punti sono di pochi pixel: non c'e' un elemento per nodo da
// colpire, vale una regola di prossimita'. Con un puntatore grossolano (dito o penna) il tocco
// sceglie la pagina piu' vicina entro 22 px di raggio in pixel di schermo (44 px di diametro),
// calcolati dalla posizione reale dei punti con il viewBox e lo zoom correnti. Se sotto il dito ce
// n'e' piu' di una compare un elenco di bottoni da almeno 44x44 px: le piu' vicine, al massimo 8,
// e l'elenco lo dichiara. Con il mouse resta il colpo diretto sul punto.
//
// Il trascinamento (oltre 8 px) e i gesti a due dita non sono tocchi: li gestisce il pannello.

const RAGGIO_TOCCO = 22;
const MASSIMO_CANDIDATI = 8;

const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// `G` e' lo stato del pannello (x, y, dati, radice); `seleziona(i)` sceglie una pagina.
export function montaTocco(G, { seleziona }) {
  const radice = G.radice;
  const area = radice.querySelector('#w-area');
  const dita = new Set();
  let piuDita = false;

  const elenco = document.createElement('div');
  elenco.id = 'w-cand';
  elenco.className = 'w-cand';
  elenco.hidden = true;
  elenco.setAttribute('role', 'group');
  area.insertAdjacentElement('afterend', elenco);

  const nascondi = () => { elenco.hidden = true; elenco.textContent = ''; };

  window.addEventListener('pointerdown', (e) => {
    dita.add(e.pointerId);
    if (dita.size > 1) piuDita = true;
  }, true);
  const rilascia = (e) => {
    dita.delete(e.pointerId);
    if (dita.size === 0) piuDita = false;
  };
  // Registrati dopo i gesti del pannello: quando il pannello legge `piuDita` sul rilascio
  // dell'ultimo dito, il flag non e' ancora stato azzerato.
  window.addEventListener('pointerup', rilascia);
  window.addEventListener('pointercancel', rilascia);

  // Dopo un tocco il browser sintetizza mousedown/click sul punto toccato: con l'elenco gia' in
  // pagina (e il fuoco spostato) cadrebbero su un'altra pagina. I gesti sul disegno non li vogliono.
  area.addEventListener('touchend', (e) => { if (e.cancelable) e.preventDefault(); });

  const grossolano = (e) => e.pointerType === 'touch' || e.pointerType === 'pen'
    || matchMedia('(pointer: coarse)').matches;

  // Pagine entro `raggio` pixel di schermo da (cx, cy), dalla piu' vicina.
  function vicine(cx, cy, raggio) {
    const svg = radice.querySelector('#w-svg');
    const m = svg && svg.getScreenCTM();
    if (!m) return [];
    const trovate = [];
    for (let i = 0; i < G.x.length; i++) {
      const sx = m.a * G.x[i] + m.c * G.y[i] + m.e, sy = m.b * G.x[i] + m.d * G.y[i] + m.f;
      const d = Math.hypot(sx - cx, sy - cy);
      if (d <= raggio) trovate.push([i, d]);
    }
    return trovate.sort((a, b) => a[1] - b[1] || a[0] - b[0]).map((t) => t[0]);
  }

  elenco.addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('button');
    if (!b) return;
    // la scelta la fa il pannello (data-w-nodo); qui si chiude l'elenco e il fuoco torna al disegno
    nascondi();
    area.focus();
  });
  elenco.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    e.stopPropagation();
    nascondi();
    area.focus();
  });

  function mostra(candidati) {
    elenco.hidden = false;
    if (!candidati.length) {
      elenco.removeAttribute('aria-labelledby');
      elenco.innerHTML = '<p class="nota" role="status">Nessuna pagina sotto il dito. Ingrandisci con + e riprova, oppure cerca la pagina per nome.</p>';
      return;
    }
    const titolo = candidati.length > MASSIMO_CANDIDATI
      ? `${candidati.length} pagine sotto il dito: ecco le ${MASSIMO_CANDIDATI} più vicine. Ingrandisci per vedere le altre.`
      : `${candidati.length} pagine sotto il dito. Scegline una.`;
    elenco.setAttribute('aria-labelledby', 'w-cand-t');
    elenco.innerHTML = `<p class="nota" id="w-cand-t"><strong>${esc(titolo)}</strong></p><ul class="w-righe">` +
      candidati.slice(0, MASSIMO_CANDIDATI).map((k) =>
        `<li><button type="button" data-w-nodo="${k}">${esc(G.dati.nodi[k].titolo)}</button></li>`).join('') + '</ul>';
    elenco.querySelector('button').focus();
  }

  return {
    // Vero se il rilascio e' stato preso come tocco (anche per scartarlo); falso se spetta al mouse.
    suTocco(e) {
      if (!grossolano(e) || !G.dati || !G.dati.nodi) return false;
      nascondi();
      if (piuDita) return true;
      const candidati = vicine(e.clientX, e.clientY, RAGGIO_TOCCO);
      if (candidati.length === 1) seleziona(candidati[0]);
      else mostra(candidati);
      return true;
    },
    chiudiElenco: nascondi,
  };
}
