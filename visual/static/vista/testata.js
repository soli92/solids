// Testata: frase di stato, mascotte, titolo e identita'.

import { Mascotte, statoDa, statoFactory, STATI } from '/mascotte.js';
import { INTERVALLO_MS, S } from '/vista/stato.js';
import { $, elemento } from '/vista/util.js';
import { riconciliaFigli } from '/vista/riconcilia.js';
import { fraseFonti } from '/vista/fonti.js';

export function renderTestata(payload) {
  // La frase di stato e' scritta SEMPRE, prima del ramo che decide se disegnare la
  // mascotte: se stesse dopo, spegnere la mascotte spegnerebbe anche l'informazione.
  // La frase parla della FACTORY (il lavoro, le altre sessioni); le fonti hanno la loro
  // riga, contata come la regione `status`. La mascotte, invece, puo' mostrare entrambe.
  const chiave = statoDa(payload);
  $('stato-frase').textContent = STATI[statoFactory(payload)].testo;
  $('stato-fonti').textContent = fraseFonti(payload.panels || []);

  const host = $('mascotte');
  const accesa = Mascotte.attiva();
  host.hidden = !accesa;
  if (accesa) {
    if (!S.mascotte) S.mascotte = new Mascotte(host);
    S.mascotte.mostra(chiave);
  }

  const id = payload.identity;

  // Il titolo arriva dalla configurazione (`visual_channel.titolo`, default «Plancia»): chi
  // apre la pagina deve riconoscere il proprio progetto, non lo strumento. Si scrive solo se
  // e' cambiato, perche' `riconcilia` non governa gli elementi fuori dai riquadri e riscrivere
  // un h1 a ogni ciclo di 5 s lo farebbe rileggere da una tecnologia assistiva.
  const titolo = id.titolo || 'Plancia';
  const h1 = $('titolo-pagina');
  if (h1 && h1.textContent !== titolo) h1.textContent = titolo;
  if (document.title.indexOf(titolo) !== 0) document.title = `${titolo} · attività della factory`;

  const dl = document.createElement('dl');
  const voci = [
    ['Plancia', `v${id.plancia_version}`],
    ['Pattern factory', id.pattern_version + (id.pattern_version_drift ? ' — divergente' : '')],
    ['Dati', id.read_only ? 'sola lettura' : `scrittura nel perimetro di ${id.perimetro_scrittura || 'ADR-EP121-001'}`],
    ['Aggiornamento', `ogni ${INTERVALLO_MS / 1000} s`],
  ];
  for (const [nome, valore] of voci) {
    const riga = document.createElement('div');
    riga.append(elemento('dt', nome), elemento('dd', valore));
    dl.append(riga);
  }
  riconciliaFigli($('identita'), dl);
}
