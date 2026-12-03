// Caricatore dei pannelli. L'elenco dei moduli lo serve `/api/vista/pannelli`, ricavato da
// `vista/pannelli/*.js`: un pannello nuovo e' un file nuovo, senza toccare la shell.
//
// Contratto di un modulo (export): `id` (stringa), `monta(contenitore)`,
// `renderizza(stato)`. Il contenitore e' `#pannello-<id>` se la pagina lo dichiara,
// altrimenti una `<section id="pannello-<id>">` creata dentro `#pannelli` (o, mancando,
// dentro `main`). Un pannello guasto non ferma gli altri ne' il ciclo.

import { S } from '/vista/stato.js';

const montati = [];

function contenitoreDi(id) {
  let c = document.getElementById(`pannello-${id}`);
  if (c) return c;
  c = document.createElement('section');
  c.id = `pannello-${id}`;
  (document.getElementById('pannelli') || document.querySelector('main')).append(c);
  return c;
}

function applica(pannello, stato) {
  try { pannello.renderizza(stato); } catch (problema) {
    console.error('[plancia] pannello', pannello.id, problema);
  }
}

export function renderizzaPannelli(stato) {
  montati.forEach((p) => applica(p, stato));
}

export async function caricaPannelli() {
  let moduli = [];
  try {
    const risposta = await fetch('/api/vista/pannelli', { cache: 'no-store' });
    if (risposta.ok) moduli = (await risposta.json()).moduli || [];
  } catch (problema) {
    console.error('[plancia] elenco dei pannelli non disponibile', problema);
  }
  for (const percorso of moduli) {
    try {
      const pannello = await import(percorso);
      pannello.monta(contenitoreDi(pannello.id));
      montati.push(pannello);
      // Montato dopo la prima lettura: parte dall'ultimo stato, non dal prossimo ciclo.
      if (S.ultimoPayload) applica(pannello, S.ultimoPayload);
    } catch (problema) {
      console.error('[plancia] pannello non caricato', percorso, problema);
    }
  }
}
