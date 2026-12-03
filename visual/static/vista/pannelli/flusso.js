// Compartimento «Flusso degli agenti»: nodi e archi dell'event store, ciascuno con fonte ed eta'.
//
// Dati: le letture `flusso.nodi`, `flusso.archi`, `flusso.in_corso` del pannello `flusso` di
// `/api/state`. Un nodo e' un `task_id`; un arco esiste solo dove un evento porta un `parent_id`.
// Nulla e' dedotto e nessuna registrazione e' incorporata nella pagina: se la fonte non si
// legge, il pannello dice «non osservabile» con la ragione e conserva la sua struttura.
//
// Altezza (A8h, TSK-1148): i nodi sono raggruppati per stato, gli archi per chi ha lanciato.
// Ogni gruppo mostra le prime BLOCCO righe e un pulsante «Mostra tutti (N)» le mostra intere,
// senza tetto: nulla e' tagliato senza pulsante, e il gruppo dichiara sempre il proprio totale.
// Lo stato «espanso» vive qui (`espansi`), non nel DOM: il renderer lo rilegge a ogni ciclo,
// quindi un gruppo aperto resta aperto (02-lld §P2, punti 3-6).

import { elemento, elementoEta } from '/vista/util.js';
import { riconciliaFigli } from '/vista/riconcilia.js';
import { aggiornaScorrevoli } from '/vista/scorrimento.js';
import { PERIMETRO_AGENTI } from '/vista/resoconto-regole.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'flusso';

const FONTE_NOMINALE = 'registro degli eventi';
const BLOCCO = 5;

// Gli stati di terminazione dell'event store sono codici inglesi (`record-event.py`): in pagina si
// scrivono in italiano (TSK-1263). Uno stato fuori da questo elenco resta com'e': nasconderlo
// toglierebbe un dato (oggi le terminazioni sono solo queste tre, `TERMINAZIONI` di flusso.py).
export const PAROLE_STATO = { finished: 'finito', aborted: 'interrotto', blocked: 'bloccato' };
const parolaStato = (s) => PAROLE_STATO[s] || s;

// Ordine dei gruppi dei nodi: prima cio' che e' in corso, poi cio' che chiede attenzione.
const ORDINE_STATI = ['in corso', 'bloccato', 'interrotto', 'finito'];

// G6, frase di perimetro di TSK-1110: importata dalla fonte unica, non copiata.
const FRASE_PERIMETRO = PERIMETRO_AGENTI;

let radice = null;
let ultimoStato = null;
const espansi = new Set();

function pannelloDel(stato) {
  return (stato.panels || []).find((p) => p.key === 'flusso') || null;
}

// A fonte illeggibile il collettore restituisce UNA lettura non disponibile con chiave
// `flusso`, non le tre: quella vale per ciascuna, con la sua ragione.
function lettura(pannello, chiave) {
  const letture = (pannello && pannello.readings) || [];
  return letture.find((r) => r.key === chiave) ||
    letture.find((r) => r.key === 'flusso' && !r.available) || null;
}

function ts(testo) {
  const t = Date.parse(testo);
  return Number.isNaN(t) ? null : t;
}

// L'eta' di un nodo o di un arco non usa l'orologio del browser: parte dall'eta' del dato piu'
// recente (data_age_seconds, calcolata dal server) e vi somma la distanza fra quell'istante e il
// proprio. Un evento senza data valida non ha eta': lo dice.
function etaDi(tsElemento, ultimoMs, etaUltimo) {
  const t = ts(tsElemento);
  if (t === null || ultimoMs === null || etaUltimo === null || etaUltimo === undefined) return null;
  return etaUltimo + (ultimoMs - t) / 1000;
}

function riga(...figli) {
  const el = document.createElement('span');
  el.className = 'fl-riga';
  figli.forEach((f) => f && el.append(f));
  return el;
}

function etichettaEta(secondi, prefisso = 'evento') {
  return secondi === null
    ? elemento('span', 'età non databile', 'eta')
    : elementoEta(prefisso, secondi);
}

function pannelloVuoto(sigla, titolo, nome, sotto) {
  const sezione = document.createElement('div');
  sezione.className = 'pannello';
  sezione.dataset.p = sigla;
  sezione.setAttribute('role', 'region');
  sezione.setAttribute('aria-label', nome);
  const h = elemento('h3', titolo);
  sezione.append(h, sottotitolo(h, sotto[0], sotto[1], sezione));
  return sezione;
}

function nonOsservabile(ragione) {
  const blocco = elemento('div', null, 'fl-non-osservabile');
  blocco.append(elemento('p', 'non osservabile', 'valore'),
                elemento('p', ragione || 'ragione non dichiarata', 'ragione'));
  return blocco;
}

// Un gruppo: titolo con il totale, fonte ed eta' dell'evento piu' recente del gruppo, le prime
// BLOCCO righe e, se ce ne sono di piu', il pulsante. Il pulsante e' sempre l'ultimo figlio.
function gruppo(chiave, titolo, righe, fonte, etaRecente, classe) {
  const g = elemento('div', null, `fl-gruppo ${classe || ''}`.trim());
  g.dataset.gruppo = chiave;
  const idTitolo = `fl-g-${chiave.replace(/[^\w-]/g, '_')}`;
  const testa = elemento('h4', null, 'fl-testa');
  testa.id = idTitolo;
  testa.append(titolo, elemento('span', ` · ${righe.length}`, 'fl-n'));
  g.append(testa);
  g.append(riga(elemento('span', `fonte: ${fonte}`, 'fl-fonte'),
                etichettaEta(etaRecente, 'ultimo evento')));
  const aperto = espansi.has(chiave);
  const ul = document.createElement('ul');
  ul.className = 'fl-elenco';
  ul.setAttribute('aria-labelledby', idTitolo);
  (aperto ? righe : righe.slice(0, BLOCCO)).forEach((r) => ul.append(r));
  g.append(ul);
  if (righe.length > BLOCCO) {
    const b = elemento('button', aperto ? `Mostra solo i primi ${BLOCCO}` : `Mostra tutti (${righe.length})`,
      'fl-tutti');
    b.type = 'button';
    b.dataset.flTutti = chiave;
    b.setAttribute('aria-describedby', idTitolo);
    g.append(b);
  }
  return g;
}

function rigaNodo(nodo, fonte, ultimoMs, etaUltimo) {
  const li = document.createElement('li');
  li.className = 'fl-nodo';
  li.dataset.nodoId = nodo.id;
  li.dataset.acceso = nodo.in_corso ? 'si' : 'no';
  const stato = nodo.in_corso
    ? elemento('span', 'in corso', 'fl-stato fl-acceso')
    : elemento('span', `spento: ${nodo.stato ? parolaStato(nodo.stato) : 'stato non registrato'}`, 'fl-stato fl-spento');
  li.append(riga(
    elemento('strong', nodo.agente || 'agente non registrato'),
    elemento('code', nodo.id),
    stato,
    etichettaEta(etaDi(nodo.ts, ultimoMs, etaUltimo)),
    elemento('span', `fonte: ${fonte}`, 'fl-fonte'),
  ));
  return li;
}

function chiaveStato(n) {
  return n.in_corso ? 'in corso' : (n.stato ? parolaStato(n.stato) : 'stato non registrato');
}

function sezioneNodi(rNodi, ultimoMs) {
  const sez = pannelloVuoto('fdia', 'Agenti nel flusso', 'Agenti nel flusso',
    ['st-fdia', 'I lavori degli agenti: quelli in corso e quelli finiti, interrotti o bloccati.']);
  sez.dataset.flusso = 'nodi';
  if (!rNodi || !rNodi.available) {
    const no = nonOsservabile(rNodi ? rNodi.reason : 'lettura degli agenti assente dalla risposta');
    no.dataset.primo = '';  // primo contenuto del compartimento (A8d, TSK-1125)
    sez.append(no);
    return sez;
  }
  const nodi = Array.isArray(rNodi.value) ? rNodi.value : [];
  const fonte = rNodi.source || FONTE_NOMINALE;
  sez.append(elemento('p', `Fonte: ${fonte} (${FONTE_NOMINALE}). Raggruppati per stato; chi ha lanciato chi è nel pannello accanto.`, 'fl-fonte'));
  if (!nodi.length) {
    const vuoto = elemento('p', rNodi.vuoto || 'nessun agente', 'valore');
    vuoto.dataset.primo = '';  // primo contenuto del compartimento (A8d, TSK-1125)
    sez.append(vuoto);
    return sez;
  }
  const etaUltimo = rNodi.data_age_seconds;
  const perStato = new Map();
  nodi.forEach((n) => {
    const k = chiaveStato(n);
    if (!perStato.has(k)) perStato.set(k, []);
    perStato.get(k).push(n);
  });
  const chiavi = [...perStato.keys()].sort((a, b) => {
    const ia = ORDINE_STATI.indexOf(a), ib = ORDINE_STATI.indexOf(b);
    return (ia < 0 ? ORDINE_STATI.length : ia) - (ib < 0 ? ORDINE_STATI.length : ib) || a.localeCompare(b);
  });
  chiavi.forEach((k, i) => {
    // dentro il gruppo: il piu' recente per primo
    const membri = perStato.get(k).slice().sort((a, b) => (ts(b.ts) ?? -Infinity) - (ts(a.ts) ?? -Infinity));
    const recente = membri.map((n) => etaDi(n.ts, ultimoMs, etaUltimo)).filter((e) => e !== null);
    const titolo = k === 'in corso' ? 'In corso' : `Spenti: ${k}`;
    const g = gruppo(`nodi:${k}`, titolo, membri.map((n) => rigaNodo(n, fonte, ultimoMs, etaUltimo)),
      fonte, recente.length ? Math.min(...recente) : null, k === 'in corso' ? 'fl-g-acceso' : 'fl-g-spento');
    // primo contenuto del compartimento (A8d, TSK-1125): il primo gruppo del primo pannello
    if (i === 0) g.dataset.primo = '';
    sez.append(g);
  });
  return sez;
}

function contatore(rNodi, rInCorso) {
  const blocco = elemento('p', null, 'fl-contatore');
  blocco.dataset.flusso = 'contatore';
  if (!rNodi || !rNodi.available) {
    blocco.textContent = 'Agenti in corso: non osservabile';
    return blocco;
  }
  const nodi = Array.isArray(rNodi.value) ? rNodi.value : [];
  const accesi = nodi.filter((n) => n.in_corso).length;
  blocco.dataset.accesi = String(accesi);
  blocco.dataset.totale = String(nodi.length);
  const quando = accesi === 1 ? '1 agente in corso' : `${accesi} agenti in corso`;
  blocco.textContent = `${quando} in questo momento, su ${nodi.length} nel registro`;
  if (rInCorso && rInCorso.available && rInCorso.value !== accesi) {
    blocco.dataset.discordante = 'si';
  }
  return blocco;
}

function rigaArco(a, fonte, ultimoMs, etaUltimo) {
  const li = document.createElement('li');
  li.className = 'fl-arco';
  li.dataset.arcoDa = a.da;
  li.dataset.arcoA = a.a;
  li.append(riga(
    elemento('span', '→ ', 'fl-freccia'), elemento('code', a.a),
    etichettaEta(etaDi(a.ts, ultimoMs, etaUltimo)),
    elemento('span', `fonte: ${fonte}`, 'fl-fonte'),
  ));
  return li;
}

function sezioneArchi(rArchi, rNodi, ultimoMs) {
  const blocco = elemento('div', null, 'fl-archi');
  blocco.dataset.flusso = 'archi';
  blocco.append(elemento('h4', 'Chi ha lanciato chi'));
  if (!rArchi || !rArchi.available) {
    blocco.append(nonOsservabile(rArchi ? rArchi.reason : 'lettura di chi ha lanciato chi assente dalla risposta'));
    return blocco;
  }
  const archi = Array.isArray(rArchi.value) ? rArchi.value : [];
  const fonte = rArchi.source || FONTE_NOMINALE;
  blocco.append(elemento('p', `Fonte: ${fonte}. Raggruppati per chi ha lanciato.`, 'fl-fonte'));
  if (!archi.length) {
    const nodi = rNodi && rNodi.available && Array.isArray(rNodi.value) ? rNodi.value.length : null;
    const perche = elemento('p', null, 'fl-senza-archi');
    perche.dataset.flusso = 'senza-archi';
    perche.textContent = (nodi
      ? `Nessun collegamento: i ${nodi} agenti del registro non portano un padre (parent_id), e un collegamento nasce solo da quel campo. `
      : 'Nessun collegamento: nessun evento registrato porta un padre (parent_id), e un collegamento nasce solo da quel campo. ') +
      'La parentela non è dedotta dal tempo né dal nome: se l’hook che registra i lanci dei ' +
      'sub-agenti non scrive il padre, qui non compare nulla. Non è un flusso vuoto: è un ' +
      'collegamento non registrato.';
    blocco.append(perche);
    return blocco;
  }
  const etaUltimo = rArchi.data_age_seconds;
  const perPadre = new Map();
  archi.forEach((a) => {
    if (!perPadre.has(a.da)) perPadre.set(a.da, []);
    perPadre.get(a.da).push(a);
  });
  // prima i padri con piu' lanci; a parita', in ordine di nome
  [...perPadre.entries()].sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0]))
    .forEach(([padre, figli]) => {
      const ordinati = figli.slice().sort((a, b) => (ts(b.ts) ?? -Infinity) - (ts(a.ts) ?? -Infinity));
      const recente = ordinati.map((a) => etaDi(a.ts, ultimoMs, etaUltimo)).filter((e) => e !== null);
      const titolo = document.createDocumentFragment();
      titolo.append(elemento('code', padre), ' ha lanciato');
      const g = gruppo(`archi:${padre}`, titolo, ordinati.map((a) => rigaArco(a, fonte, ultimoMs, etaUltimo)),
        fonte, recente.length ? Math.min(...recente) : null, 'fl-g-archi');
      if (!figli[0].padre_nel_registro) {
        g.querySelector('.fl-testa').after(elemento('p', 'padre non presente nel registro', 'fl-nota'));
      }
      blocco.append(g);
    });
  return blocco;
}

function legenda() {
  const sez = document.createElement('div');
  sez.className = 'fl-legenda';
  sez.dataset.flusso = 'legenda';
  sez.append(elemento('h4', 'Legenda'));
  const dl = document.createElement('dl');
  [
    ['fl-acceso', 'in corso', 'lanciato e non ancora terminato'],
    ['fl-spento', 'spento: finito, interrotto, bloccato', 'ha una terminazione registrata'],
    ['fl-nota', 'padre non presente nel registro', 'il collegamento c’è, ma il padre non ha eventi propri'],
  ].forEach(([classe, termine, spiegazione]) => {
    const r = document.createElement('div');
    r.append(elemento('dt', termine, `fl-voce ${classe}`), elemento('dd', spiegazione, 'fl-spiega'));
    dl.append(r);
  });
  sez.append(dl);
  sez.append(elemento('p', 'Ogni stato è scritto a parole: il colore non è l’unico segnale.', 'fl-spiega'));
  return sez;
}

function sezioneLista(rArchi, rNodi, rInCorso, ultimoMs, pannello) {
  const sez = pannelloVuoto('flis', 'Chi ha lanciato chi e legenda', 'Chi ha lanciato chi e legenda',
    ['st-flis', 'Chi ha lanciato quali lavori. Vale solo per questa factory, non per altre sessioni.']);
  sez.dataset.flusso = 'lista';
  sez.append(contatore(rNodi, rInCorso));
  if (FRASE_PERIMETRO) sez.append(elemento('p', FRASE_PERIMETRO, 'fl-perimetro'));
  const note = [];
  const detail = (rNodi && rNodi.detail) || {};
  if (detail.malformed) note.push(`${detail.malformed} righe malformate scartate`);
  if (detail.parziale) note.push('lettura parziale: il tempo di lettura è finito prima della fine dei file');
  if (rNodi && rNodi.stale) note.push('lettura stantia');
  if (note.length) sez.append(elemento('p', note.join('; '), 'fl-nota-lettura'));
  sez.append(sezioneArchi(rArchi, rNodi, ultimoMs));
  sez.append(legenda());
  if (pannello && pannello.source) sez.append(elemento('p', `Fonte del pannello: ${pannello.source}`, 'fl-fonte'));
  return sez;
}

export function monta(contenitore) {
  radice = contenitore;
  // Un solo ascoltatore delegato: il clic aggiorna `espansi` e ridisegna subito dall'ultimo
  // payload, senza fetch. Il pulsante resta lo stesso nodo (riconciliazione), quindi il fuoco
  // non si muove.
  radice.addEventListener('click', (ev) => {
    const b = ev.target.closest('[data-fl-tutti]');
    if (!b || !radice.contains(b)) return;
    const k = b.dataset.flTutti;
    if (espansi.has(k)) espansi.delete(k); else espansi.add(k);
    if (ultimoStato) renderizza(ultimoStato);
  });
}

export function renderizza(stato) {
  if (!radice) return;
  ultimoStato = stato;
  const pannello = pannelloDel(stato);
  const rNodi = lettura(pannello, 'flusso.nodi');
  const rArchi = lettura(pannello, 'flusso.archi');
  const rInCorso = lettura(pannello, 'flusso.in_corso');
  const tuttiTs = [];
  [rNodi, rArchi].forEach((r) => {
    if (r && r.available && Array.isArray(r.value)) r.value.forEach((v) => {
      const t = ts(v.ts);
      if (t !== null) tuttiTs.push(t);
    });
  });
  const ultimoMs = tuttiTs.length ? Math.max(...tuttiTs) : null;

  const bozza = document.createElement('div');
  bozza.append(sezioneNodi(rNodi, ultimoMs),
               sezioneLista(rArchi, rNodi, rInCorso, ultimoMs, pannello));
  // Il contenitore e' la griglia dei pannelli: i figli sono i pannelli, senza un involucro.
  const fragment = document.createElement(radice.tagName);
  [...bozza.children].forEach((f) => fragment.append(f));
  riconciliaFigli(radice, fragment);
  aggiornaScorrevoli();  // V5: un pannello che scorre riceve la sosta di Tab subito, non al primo ridimensionamento
  radice.dataset.flussoRenderizzato = '';
}
