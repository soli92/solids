// Pannello «Tutti i comandi»: l'intero catalogo derivato (acceso, spento, non verificabile),
// raggruppato per famiglia, con una ricerca che non ha tetto di risultati.
//
// Lo stato e la ragione di ogni comando vengono dal server (`scrittura.comandi`): qui si
// mostrano, non si calcolano. Il dialogo di conferma e l'invio sono quelli di
// `/vista/comandi.js`: ogni invio e' una `submit()` della sessione, in coda se un'altra azione e' in corso.

import { $, elemento } from '/vista/util.js';
import { esito } from '/vista/annunci.js';
import { riempi } from '/vista/riconcilia.js';
import {
  avviaDalPulsante, campoArgomento, conPunto, fraseClasse, invioNelCampo, pastigliaClasse, ricordaArgomento,
  ripristinaArgomenti,
} from '/vista/comandi.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'comandi';

const NOTA_ACCESO = '«Acceso» vuol dire che la chiave di configurazione del comando è vera: ' +
  'non che il comando funzioni.';

let tutti = [];
let scrittura = { scrittura_disponibile: false, turno_in_corso: false };
let pannello = null;
let inChiaro = new Map();

// La regola della ricerca sta in un posto solo: ogni parola scritta deve comparire nella
// famiglia, nel nome, nel comando o nella descrizione. Nessun limite al numero di risultati.
export function corrisponde(azione, ricerca) {
  const parole = String(ricerca).toLowerCase().split(/\s+/).filter(Boolean);
  if (!parole.length) return true;
  const campi = [azione.famiglia, azione.nome, azione.direttiva, azione.descrizione]
    .join(' ').toLowerCase();
  return parole.every((p) => campi.includes(p));
}

const idSicuro = (testo) => String(testo).replace(/\W+/g, '');

function motivoDelBlocco(azione) {
  if (azione.stato !== 'acceso') return azione.ragione || `Il comando è ${azione.stato}.`;
  if (!scrittura.scrittura_disponibile) return 'I comandi non sono disponibili: la sessione non risponde.';
  return null;
}

function schedaComando(azione) {
  const voce = elemento('li', null, `cmd cmd-${idSicuro(azione.stato)}`);
  voce.dataset.stato = azione.stato;
  voce.dataset.cellaComando = '';
  voce.dataset.classe = azione.classe || '';
  const blocco = motivoDelBlocco(azione);
  const base = `cmd-${idSicuro(azione.direttiva)}`;

  const testa = elemento('div', null, 'cmd-testa');
  const b = document.createElement('button');
  b.type = 'button';
  b.dataset.direttiva = azione.direttiva;
  b.dataset.cmdBottone = '';
  b.append(elemento('span', azione.nome));
  if (azione.stato === 'acceso') {
    const pastiglia = pastigliaClasse(azione);
    if (pastiglia) b.append(pastiglia);
  }
  b.setAttribute('aria-describedby', `${base}-d`);
  // `aria-disabled` e non `disabled`: il fuoco resta dov'e' e, premendolo, la pagina dice perche'.
  if (blocco) b.setAttribute('aria-disabled', 'true');
  // Lo stato si legge sempre come testo, mai solo dal colore. Per gli accesi lo dice gia' la sezione in cui stanno
  // (F8 del critico): la parola compare solo dove e' un'eccezione, fra gli spenti e i non verificabili.
  testa.append(b);
  if (azione.stato !== 'acceso') testa.append(elemento('span', azione.stato, `stato-comando stato-${idSicuro(azione.stato)}`));

  const dettaglio = elemento('p', null, 'cmd-descrizione');
  dettaglio.id = `${base}-d`;
  if (azione.nome !== azione.direttiva) dettaglio.append(elemento('code', azione.direttiva), ' ');
  if (azione.stato === 'acceso') dettaglio.append(`${conPunto(azione.descrizione || '')} ${fraseClasse(azione)}`);
  else dettaglio.append(azione.descrizione || '');
  voce.append(testa, dettaglio);
  // Il campo dell'argomento solo dove il comando si puo' avviare: uno spento non lo chiede.
  if (azione.argomento && azione.stato === 'acceso') voce.append(campoArgomento(azione, 'tc'));
  if (blocco) voce.append(elemento('p', blocco, 'cmd-ragione ragione'));
  return voce;
}

function disegna() {
  const campo = $('cerca-comando');
  const ricerca = campo ? campo.value : '';
  const trovati = tutti.filter((a) => corrisponde(a, ricerca));
  const perFamiglia = (voci) => {
    const famiglie = new Map();
    for (const a of voci) {
      const nome = a.famiglia || 'Altri comandi';
      if (!famiglie.has(nome)) famiglie.set(nome, []);
      famiglie.get(nome).push(a);
    }
    return famiglie;
  };
  // Spenti e non verificabili in una parte richiudibile (TSK-1253 D3): non sono invocabili e non fingono di
  // esserlo. Stanno nello stesso elenco, cosi' la ricerca e il conteggio li comprendono.
  const accesi = trovati.filter((a) => a.stato === 'acceso');
  const altri = trovati.filter((a) => a.stato !== 'acceso');
  inChiaro = new Map(tutti.map((a) => [a.direttiva, a]));
  const prima = document.getElementById('comandi-spenti');
  // Una ricerca che trova comandi solo fra gli spenti li mostra; altrimenti resta come l'ha lasciata la persona.
  const apriSpenti = (prima && prima.open) || (ricerca.trim() && !accesi.length && altri.length > 0);

  let n = 0;
  const famiglieIn = (contenitore, famiglie) => {
    for (const [nome, voci] of famiglie) {
      const gruppo = elemento('section', null, 'famiglia');
      const titolo = elemento('h4', `${nome} (${voci.length})`);
      titolo.id = `fam-${n++}`;
      gruppo.setAttribute('aria-labelledby', titolo.id);
      const elenco = elemento('ul', null, 'elenco-voci');
      voci.forEach((a) => elenco.append(schedaComando(a)));
      gruppo.append(titolo, elenco);
      contenitore.append(gruppo);
    }
  };
  riempi($('elenco-comandi'), (contenitore) => {
    famiglieIn(contenitore, perFamiglia(accesi));
    if (altri.length) {
      const dett = document.createElement('details');
      dett.id = 'comandi-spenti';
      dett.className = 'comandi-spenti';
      if (apriSpenti) dett.open = true;
      dett.append(elemento('summary',
        `Spenti e non verificabili (${altri.length}): non si possono avviare, ognuno dice perché`));
      famiglieIn(dett, perFamiglia(altri));
      contenitore.append(dett);
    }
  });
  ripristinaArgomenti($('elenco-comandi'));

  const elenco = $('elenco-comandi');
  elenco.dataset.risultati = String(trovati.length);
  elenco.dataset.totale = String(tutti.length);
  const conteggio = $('conteggio-comandi');
  const testo = !tutti.length
    ? 'Nessun comando nel catalogo: CAPABILITIES.md non è leggibile.'
    : (ricerca.trim()
        ? (trovati.length ? `${trovati.length} su ${tutti.length} comandi corrispondono a «${ricerca.trim()}».`
                          : `Nessun comando corrisponde a «${ricerca.trim()}».`)
        : `${tutti.length} comandi.`);
  if (conteggio.textContent !== testo) conteggio.textContent = testo;
  const avviabili = tutti.filter((a) => a.stato === 'acceso').length;
  const conta = $('tutti-conta');
  const frase = tutti.length ? `Mostra tutti i comandi: ${tutti.length}, ${avviabili} si possono avviare` : 'Mostra tutti i comandi';
  if (conta && conta.textContent !== frase) conta.textContent = frase;
}

export function monta(contenitore) {
  pannello = contenitore;
  contenitore.classList.add('pannello-comandi');
  const sezione = elemento('section', null, 'sezione');
  sezione.setAttribute('aria-labelledby', 't-tutti-comandi');
  // Titolo e sottotitolo stanno fuori dall'accordion (TSK-1251: il sottotitolo e' visibile e segue il titolo);
  // l'accordion (TSK-1253, DECISIONI I7; TSK-1247 punto 12) e' chiuso all'apertura, cosi' il pannello Comandi mostra
  // i comandi in evidenza e non un elenco lungo. Si apre dal riassunto, dalla tavolozza (Ctrl+K) o da un collegamento.
  const titolo = elemento('h3', 'Tutti i comandi', 'tutti-titolo');
  titolo.id = 't-tutti-comandi';
  const dett = document.createElement('details');
  dett.id = 'tutti-comandi';
  dett.className = 'tutti-comandi';
  const riassunto = document.createElement('summary');
  const conta = elemento('span', 'Mostra tutti i comandi', 'tutti-conta');
  conta.id = 'tutti-conta';
  riassunto.append(conta);
  dett.append(riassunto);
  const testa = elemento('div', null, 'sezione-testa');
  testa.append(elemento('p', NOTA_ACCESO, 'sezione-nota nota-acceso'));

  const cerca = elemento('div', null, 'cerca-comando');
  const etichetta = elemento('label', 'Cerca un comando');
  etichetta.htmlFor = 'cerca-comando';
  const campo = document.createElement('input');
  campo.type = 'search';
  campo.id = 'cerca-comando';
  campo.autocomplete = 'off';
  campo.spellcheck = false;
  campo.setAttribute('aria-controls', 'elenco-comandi');
  campo.addEventListener('input', disegna);
  cerca.append(etichetta, campo);

  const conteggio = elemento('p', 'Lettura dei comandi in corso…', 'sezione-nota conteggio-comandi');
  conteggio.id = 'conteggio-comandi';
  conteggio.setAttribute('role', 'status');
  const elenco = elemento('div', null, 'elenco-comandi');
  elenco.id = 'elenco-comandi';
  // Un solo ascoltatore: le schede si riconciliano e non si ricreano.
  elenco.addEventListener('click', (evento) => {
    const b = evento.target.closest('button[data-direttiva]');
    if (!b) return;
    const azione = inChiaro.get(b.dataset.direttiva);
    if (!azione) return;
    if (b.getAttribute('aria-disabled') === 'true') {
      esito(`${azione.nome}: ${motivoDelBlocco(azione)}`);
      return;
    }
    avviaDalPulsante(azione, b);
  });
  elenco.addEventListener('keydown', invioNelCampo);
  elenco.addEventListener('input', ricordaArgomento);
  dett.append(testa, cerca, conteggio, elenco);
  sezione.append(titolo, sottotitolo(titolo, 'st-tutti-comandi', 'Il catalogo dei comandi, con ricerca per nome.', sezione), dett);
  contenitore.append(sezione);
}

// Per la tavolozza (Ctrl+K): i comandi del catalogo e il passaggio al comando scelto. Si porta il comando in
// vista filtrando per la sua direttiva, e il fuoco va al campo dell'argomento se c'e', altrimenti ad «Avvia».
export const comandiDelCatalogo = () => tutti;

export function portaAlComando(direttiva) {
  const campo = $('cerca-comando');
  if (!campo) return false;
  $('tutti-comandi').open = true;
  campo.value = direttiva;
  disegna();
  const voce = [...document.querySelectorAll('#elenco-comandi [data-cella-comando]')]
    .find((v) => v.querySelector(`button[data-direttiva="${CSS.escape(direttiva)}"]`));
  if (!voce) return false;
  const spenti = voce.closest('details');
  if (spenti) spenti.open = true;
  const bersaglio = voce.querySelector('input[data-argomento]') || voce.querySelector('button[data-direttiva]');
  bersaglio.focus();
  bersaglio.scrollIntoView({ block: 'center' });
  return true;
}

export function renderizza(stato) {
  scrittura = stato.scrittura || scrittura;
  tutti = Array.isArray(scrittura.comandi) ? scrittura.comandi : [];
  disegna();
  // Pronto dopo la prima resa con i dati: chi misura aspetta questo, non un ritardo fisso.
  pannello.dataset.pronto = 'true';
}
