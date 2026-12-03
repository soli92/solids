// TSK-1251 (EP-122, rilievo C10): ogni sezione e ogni pannello dice, sotto il titolo, che cosa mostra.
// Il sottotitolo e' un paragrafo subito dopo l'intestazione (chi legge in sequenza lo trova li') e
// l'intestazione lo cita con `aria-describedby`: quando il fuoco arriva sul titolo, il lettore di schermo
// legge anche il sottotitolo. L'id e' fisso, non generato: i pannelli si ridisegnano a ogni lettura e
// `riconcilia` tiene gli stessi nodi solo se gli attributi non cambiano.
// Regole di scrittura (proposta TSK-1251): al massimo 110 caratteri, presente indicativo, prima che cosa
// mostra e poi da dove viene o che cosa ci si fa; nessuna parola dell'elenco vietato
// (tests/visual/test_sottotitoli.py).

function aggiungiDescrizione(el, id) {
  const ids = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
  if (!ids.includes(id)) el.setAttribute('aria-describedby', [...ids, id].join(' '));
}

// Crea il sottotitolo `testo` con id `id`, descrive con esso l'intestazione `h` (e, se data, la regione
// `regione`) e lo restituisce: chi chiama lo inserisce subito dopo `h`.
export function sottotitolo(h, id, testo, regione = null) {
  const p = document.createElement('p');
  p.className = 'sottotitolo';
  p.id = id;
  p.textContent = testo;
  aggiungiDescrizione(h, id);
  if (regione) aggiungiDescrizione(regione, id);
  return p;
}
