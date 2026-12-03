// Avviso dei rilievi nella Panoramica (TSK-1246, C16 del verbale 22).
//
// Decisione del maintainer (2026-11-26): il pannello «Rilievi candidati» resta nel settore Flusso degli
// agenti; quando ci sono candidati da decidere e' la Panoramica a portarci. L'avviso dice quanti sono e
// da quando (ora in cui e' stato detto il primo ancora da decidere, dalla trascrizione), e il collegamento
// porta al pannello con il fuoco. Senza candidati da decidere, o con l'estrattore non leggibile, l'avviso
// non c'e': «non so» non e' «zero», e qui non si dice nessuno dei due (lo dice il pannello).
//
// Fonte: la lettura `rilievi` di `/api/state` (collettore `visual/collectors/rilievi.py`), non una
// seconda lettura di `/api/rilievi`. Solo lettura.

import { elemento } from '/vista/util.js';

export const id = 'avviso-rilievi';

let radice = null;
let frase = null;
let collegamento = null;

function lettura(stato) {
  for (const p of (stato && stato.panels) || []) {
    for (const l of p.readings || []) if (l.key === 'rilievi') return l;
  }
  return null;
}

// Dopo il cambio di settore il guscio porta il fuoco sul titolo del settore (`hashchange`): questo
// ascoltatore, registrato al clic, gira dopo il suo e porta il fuoco sul titolo del pannello. Non sul
// contenitore: il suo `tabindex` lo decide `scorrimento.js` (solo se il pannello scorre) e lo toglie
// poco dopo, e il fuoco cadeva su BODY (misurato: 110 ms dopo).
function portaAlPannello() {
  window.addEventListener('hashchange', () => {
    const t = document.getElementById('t-rilievi');
    if (!t) return;
    if (!t.hasAttribute('tabindex')) t.tabIndex = -1;
    t.focus({ preventScroll: true });
    t.scrollIntoView({ block: 'start' });
  }, { once: true });
}

export function monta(contenitore) {
  radice = contenitore;
  radice.hidden = true;
  radice.classList.add('sezione-nota');
  frase = elemento('span', null);
  frase.setAttribute('role', 'status');
  collegamento = elemento('a', 'Apri i rilievi');
  collegamento.href = '#flusso-agenti';
  collegamento.addEventListener('click', portaAlPannello);
  radice.append(frase, ' ', collegamento);
}

export function renderizza(stato) {
  if (!radice) return;
  const l = lettura(stato);
  const n = l && l.available ? Number(l.value) || 0 : 0;
  radice.hidden = n === 0;
  if (n === 0) { if (frase.textContent) frase.textContent = ''; return; }
  const ora = l.detail && l.detail.primo_proposto_ora;
  const quando = ora ? `, il primo detto alle ${ora}` : '';
  const testo = (n === 1 ? '1 rilievo candidato da decidere' : `${n} rilievi candidati da decidere`) + quando + '.';
  if (frase.textContent !== testo) frase.textContent = testo;
}
