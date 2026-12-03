// Compartimento «Reparti»: elenco degli otto reparti più «Senza reparto» a sinistra, dettaglio
// del reparto scelto a destra, sempre aperto e reso nella forma di dato del reparto.
//
// Due letture, nessun calcolo che il server non dichiari:
// - `reparti.elenco` (pannello `reparti`): gli agenti per reparto, chi è in corso (event store),
//   le letture di coordinamento e le regole provvisorie. I reparti e i loro nomi vengono da qui:
//   nessun nome di reparto è scritto in questo file.
// - `reparti_letture` (pannello omonimo): le quattro forme di dettaglio (soglia, esiti, gate,
//   documenti), ciascuna con stato, ragione, fonte, età e gravità dichiarate dal collettore.
//   È lenta: all'inizio arriva «in lettura» e poi si riempie; il pannello regge entrambi i casi.
//
// Una fonte che non si legge è «non osservabile» (o «spenta») con la ragione, mai uno zero, e la
// struttura del pannello resta.

import { elemento, elementoEta } from '/vista/util.js';
import { riconciliaFigli } from '/vista/riconcilia.js';
import { annuncia } from '/vista/annunci.js';
import { aggiornaScorrevoli } from '/vista/scorrimento.js';
import { sottotitolo } from '/vista/sottotitolo.js';

export const id = 'reparti';

const APPLICAZIONE = '(min-width: 64rem) and (min-height: 35rem)';
const SENZA_REPARTO = 'senza-reparto';
const NESSUNA_LETTURA = 'Nessuna lettura per questo reparto nelle fonti lette';

const PESO = { errore: 3, avviso: 2, info: 1 };
const LIVELLI = ['errore', 'avviso', 'info'];
const GLIFO = { errore: '■', avviso: '▲' };
const STATO_PAROLA = { leggibile: 'leggibile', stantia: 'stantia', non_osservabile: 'non osservabile',
                       spenta: 'spenta', in_lettura: 'in lettura' };
const ESITO_PAROLA = { fatto: 'fatto', mancante: 'mancante', non_osservabile: 'non osservabile' };
const ESITO_GLIFO = { fatto: '✓', mancante: '✕', non_osservabile: '…' };
const FORME = { soglia: 'soglia di costo', esiti: 'esiti per gravità', gate: 'passi del controllo prima del rilascio',
                documenti: 'documenti e relazioni' };
const ORIGINE_PAROLA = { declared: 'dichiarate', derived: 'derivate' };

/**
 * Il dato dominante di un insieme di letture. REGOLA PROVVISORIA, non confermata dal
 * committente e dichiarata in pagina con il testo di `detail.regole.dato_dominante`: vince la
 * lettura più grave (errore > avviso > info); a parità la più recente (senza data = la meno
 * recente); a parità di data la prima. È l'unica funzione che applica la regola: i reparti con
 * una forma la usano su letture di coordinamento e letture di dettaglio insieme.
 */
export function piuGrave(letture) {
  let scelta = null;
  for (const l of letture) {
    if (!(l.gravita in PESO)) continue;
    if (!scelta || PESO[l.gravita] > PESO[scelta.gravita] ||
        (PESO[l.gravita] === PESO[scelta.gravita] && (l.data_at || 0) > (scelta.data_at || 0))) scelta = l;
  }
  return scelta;
}

// ── Stato del pannello ────────────────────────────────────────────────────

let contenitore = null;
let ultimo = null;           // l'ultimo stato ricevuto
let scelto = null;           // slug mostrato nel dettaglio
let sceltaDellUtente = false;

// Testo riportato parola per parola da una fonte (report, log, skill): è un dato, non testo
// scritto dalla plancia. `data-verbatim` + `data-fonte` lo dichiarano, e la guardia TSK-971
// (accenti, gergo) lo esclude solo se il testo coincide con una lettura di /api/state:
// correggere un apostrofo in una citazione la renderebbe falsa.
function citazione(testo, fonte) {
  const s = nodo('span', 'verbatim', testo);
  // Una citazione senza fonte non è una citazione: senza `data-fonte` la guardia la controlla.
  if (fonte) { s.dataset.verbatim = ''; s.dataset.fonte = fonte; }
  return s;
}

function nodo(tag, classe, ...figli) {
  const el = elemento(tag, null, classe);
  for (const f of figli) if (f !== null && f !== undefined && f !== false) el.append(f);
  return el;
}

const numero = (n) => Number(n).toLocaleString('it-IT', { maximumFractionDigits: 2 });

// L'età che il collettore ha calcolato al momento della lettura, più il tempo trascorso da allora.
const etaViva = (secondi, base) => (secondi === null || secondi === undefined ? null : secondi + (base || 0));

function etichettaEta(prefisso, secondi) {
  return secondi === null || secondi === undefined
    ? elemento('span', `${prefisso}: età non databile`, 'eta')
    : elementoEta(prefisso, secondi);
}

function meta(fonte, secondi, prefisso = 'dato di') {
  const el = nodo('span', 'meta');
  const f = elemento('span', fonte || 'fonte non dichiarata', 'rc-fonte');
  // Il percorso della fonte è la provenienza riportata com'è (può contenere «TSK-…»): citazione
  // legata a sé stessa, contata dalla guardia TSK-971 come le altre.
  if (fonte) { f.dataset.verbatim = ''; f.dataset.fonte = fonte; }
  el.append(f, ' · ', etichettaEta(prefisso, secondi));
  return el;
}

function marcatore(gravita) {
  const m = nodo('span', 'rc-gr');
  m.dataset.g = gravita;
  if (GLIFO[gravita]) {
    const glifo = elemento('span', `${GLIFO[gravita]} `);
    glifo.setAttribute('aria-hidden', 'true');
    m.append(glifo);
  }
  m.append(gravita);
  return m;
}

// ── Lettura dei dati dallo stato ──────────────────────────────────────────

const pannelloDel = (stato, chiave) => (stato.panels || []).find((p) => p.key === chiave) || null;

function letturaDel(pannello, chiave) {
  const l = (pannello && pannello.readings) || [];
  return l.find((r) => r.key === chiave) || l.find((r) => r.key === pannello.key && !r.available) ||
    l.find((r) => !r.available) || null;
}

function leggiElenco(stato) {
  const p = pannelloDel(stato, 'reparti');
  const r = letturaDel(p, 'reparti.elenco');
  if (!r || !r.available || !r.detail || !Array.isArray(r.detail.reparti)) {
    return { ok: false, ragione: (r && r.reason) || 'il collettore dei reparti non risponde', lettura: r };
  }
  return { ok: true, lettura: r, reparti: r.detail.reparti, regole: r.detail.regole || {},
           agentiLetti: r.detail.agenti_letti, fonteMappa: r.detail.fonte_mappa,
           fonteInCorso: r.detail.fonte_in_corso, nonOsservabili: r.detail.non_osservabili || {} };
}

function leggiDettagli(stato) {
  const p = pannelloDel(stato, 'reparti_letture');
  const r = letturaDel(p, 'reparti_letture');
  if (r && r.available && r.value && typeof r.value === 'object') {
    return { tipo: 'pronto', lettura: r, per: r.value };
  }
  const ragione = (r && r.reason) || 'la lettura di dettaglio non è nel payload';
  const inLettura = (p && p.in_lettura) || /lettura in corso/i.test(ragione);
  return { tipo: inLettura ? 'in_lettura' : 'non_osservabile', ragione, lettura: r, per: {} };
}

// Un reparto: le sue letture di coordinamento e, se ha una forma leggibile, quelle di dettaglio.
function compone(r, elenco, dettagli) {
  const forma = (dettagli.per && dettagli.per[r.slug]) || null;
  const formaLeggibile = !!forma && (forma.stato === 'leggibile' || forma.stato === 'stantia');
  const baseEventi = elenco.lettura.age_seconds || 0;
  const baseForma = (dettagli.lettura && dettagli.lettura.age_seconds) || 0;
  const letture = [
    ...(r.letture || []).map((l) => ({ ...l, origine: 'eventi', eta: etaViva(l.eta_secondi, baseEventi) })),
    ...(formaLeggibile ? forma.letture.map((l) => ({ ...l, origine: 'forma', eta: etaViva(l.eta_secondi, baseForma) })) : []),
  ];
  const conteggi = Object.fromEntries(LIVELLI.map((g) => [g, letture.filter((l) => l.gravita === g).length]));
  // Lo stato del dettaglio, in una parola, quando non è una lettura. Se la lettura di dettaglio
  // intera non c'è ancora (o non si legge) non si sa quali reparti abbiano una forma: lo stato
  // vale per tutti, e nessun reparto dichiara «nessuna lettura» su ciò che non è stato letto.
  const statoForma = forma ? forma.stato : (dettagli.tipo !== 'pronto' ? dettagli.tipo : null);
  const stantia = !!(dettagli.lettura && dettagli.lettura.stale);
  return { r, forma, formaLeggibile, stantia, letture, conteggi, dominante: piuGrave(letture), statoForma,
           baseForma, baseEventi };
}

// Con la forma attesa ma non leggibile (spenta, non osservabile, in lettura) il conteggio è
// parziale: lo si dichiara, e un «nessuna lettura» non copre ciò che non si è letto.
function parziale(c) {
  return c.statoForma && c.statoForma !== 'leggibile' && c.statoForma !== 'stantia' ? c.statoForma : null;
}

function reparti(elenco, dettagli) {
  return elenco.reparti.map((r) => compone(r, elenco, dettagli));
}

function sceltaIniziale(voci) {
  let migliore = null;
  for (const v of voci) {
    if (!v.dominante) continue;
    if (!migliore || PESO[v.dominante.gravita] > PESO[migliore.dominante.gravita] ||
        (PESO[v.dominante.gravita] === PESO[migliore.dominante.gravita] &&
         (v.dominante.data_at || 0) > (migliore.dominante.data_at || 0))) migliore = v;
  }
  return (migliore || voci[0]).r.slug;
}

// ── Elenco ────────────────────────────────────────────────────────────────

function testoConteggi(c) {
  const p = parziale(c);
  const parti = LIVELLI.filter((g) => c.conteggi[g] > 0).map((g) => `${g} ${c.conteggi[g]}`);
  if (c.stantia && c.forma) parti.push('dettaglio stantia');
  if (parti.length) return parti.join(' · ') + (p ? ` · dettaglio ${STATO_PAROLA[p]}` : '');
  if (p) return `dettaglio ${STATO_PAROLA[p]}`;
  return 'nessuna lettura nelle fonti lette';
}

function testoInCorso(r) {
  if (r.in_corso === null || r.in_corso === undefined) return 'in corso: non osservabile';
  // Uno zero porta il perimetro: è «0 in questa factory», non «0 nel mondo».
  const nota = r.in_corso_stantio ? ' (stantio)' : (r.in_corso === 0 ? ' (questa factory)' : '');
  return `in corso: ${r.in_corso}${nota}`;
}

function voceElenco(c, elenco) {
  const r = c.r;
  const li = nodo('li', 'rc-voce');
  const b = nodo('button', 'rc-it');
  b.type = 'button';
  b.dataset.rep = r.slug;
  b.setAttribute('aria-controls', 'rc-det');
  if (r.slug === scelto) b.setAttribute('aria-current', 'true');
  const r1 = nodo('span', 'rc-r1', elemento('span', r.nome, 'rc-nome'));
  if (r.slug === scelto) r1.append(elemento('span', 'mostrato', 'rc-sel'));
  const r2 = nodo('span', 'rc-r2');
  const peggiore = c.dominante && c.dominante.gravita !== 'info' ? c.dominante.gravita : null;
  if (peggiore) r2.dataset.peggiore = peggiore;
  r2.append(testoConteggi(c));
  const r3 = nodo('span', 'rc-r3', `${testoInCorso(r)} · ${r.agenti_n} agenti`);
  b.append(r1, r2, r3);
  // «Senza reparto» ha la stessa altezza delle altre voci: la fonte e l'età della mappa stanno
  // nel dettaglio (`bloccoAgenti`), per decisione del committente del 2026-11-23 (TSK-1115).
  li.append(b);
  return li;
}

function pannelloElenco(voci, elenco) {
  const p = nodo('div', 'pannello rc-elenco');
  p.dataset.p = 'rcl';
  p.setAttribute('role', 'region');
  p.setAttribute('aria-label', 'Elenco dei reparti');
  const h = elemento('h3', 'Elenco dei reparti');
  h.id = 'rc-elenco-h';
  h.tabIndex = -1;
  const ul = nodo('ul', 'rc-ul');
  ul.setAttribute('aria-label', 'Reparti');
  ul.dataset.primo = '';  // primo contenuto del compartimento (A8d, TSK-1125)
  if (voci) voci.forEach((c) => ul.append(voceElenco(c, elenco)));
  p.append(h, ul);
  return p;
}

// ── Dettaglio: forme ──────────────────────────────────────────────────────

function elencoLetture(letture, classe = 'rc-lista') {
  const ul = nodo('ul', classe);
  for (const l of letture) {
    const li = nodo('li', 'lettura rc-lettura');
    li.dataset.g = l.gravita;
    li.append(nodo('p', 'valore', marcatore(l.gravita), ' ', citazione(l.testo, l.fonte)),
              meta(l.fonte, l.eta));
    ul.append(li);
  }
  return ul;
}

function formaSoglia(f, base) {
  const wrap = nodo('div', 'rc-forma-corpo');
  for (const l of f.letture) {
    const pct = l.soglia > 0 ? Math.round((l.valore / l.soglia) * 100) : null;
    const box = nodo('div', 'rc-soglia');
    box.dataset.superata = String(!!l.superata);
    box.append(nodo('p', 'valore', marcatore(l.gravita), ' ', citazione(l.testo, l.fonte)));
    const barra = nodo('div', 'rc-barra');
    barra.setAttribute('aria-hidden', 'true');
    const riempimento = nodo('span');
    riempimento.style.width = `${pct === null ? 0 : Math.min(pct, 100)}%`;
    barra.append(riempimento, nodo('i'));
    box.append(barra);
    const dati = `${numero(l.valore)} su soglia ${numero(l.soglia)} ${l.unita}` +
      `${pct === null ? '' : ` (${pct} %)`} · ${l.superata ? 'superata' : 'sotto soglia'} · soglia al bordo destro`;
    box.append(nodo('span', 'meta rc-soglia-dati', dati), nodo('br'),
               meta(l.fonte, etaViva(l.eta_secondi, base)));
    wrap.append(box);
  }
  return wrap;
}

function tabellaConteggi(titolo, conteggi, nota) {
  const tr = nodo('tr');
  tr.append(elemento('th', titolo));
  tr.firstChild.scope = 'row';
  for (const g of LIVELLI) tr.append(elemento('td', conteggi && conteggi[g] !== undefined ? conteggi[g] : '—'));
  if (nota) tr.append(elemento('td', nota, 'meta'));
  return tr;
}

function formaEsiti(f, base) {
  const wrap = nodo('div', 'rc-forma-corpo');
  const d = f.dati || {};
  const t = nodo('table', 'rc-esiti rc-conteggi');
  const cap = elemento('caption', 'Conteggi per gravità, mai un totale senza gravità', 'solo-lettori');
  const testa = nodo('tr', null, elemento('th', 'Fonte'));
  testa.firstChild.scope = 'col';
  for (const g of LIVELLI) { const th = elemento('th', g); th.scope = 'col'; testa.append(th); }
  const corpo = nodo('tbody');
  if (d.cqrl) {
    corpo.append(tabellaConteggi('Verdetti delle review', d.cqrl.verdetti),
                 tabellaConteggi('Finding delle review', d.cqrl.finding));
  }
  if (d.lint) corpo.append(tabellaConteggi('Lint della wiki', d.lint));
  t.append(cap, nodo('thead', null, testa), corpo);
  wrap.append(t);
  const note = [];
  if (d.cqrl) note.push(`${d.cqrl.report_letti} report letti, ${d.cqrl.report_malformati} illeggibili e non contati`);
  else note.push('review: non osservabili');
  if (!d.lint) note.push('lint: non osservabile');
  wrap.append(nodo('p', 'meta', note.join(' · ')));
  if ((d.malformati || []).length) {
    const ul = nodo('ul', 'rc-lista rc-malformati');
    d.malformati.forEach((m) => ul.append(nodo('li', 'meta', `${m.fonte}: ${m.ragione} (non contato)`)));
    wrap.append(ul);
  }
  const tab = nodo('table', 'rc-esiti');
  const capL = elemento('caption', `Esiti letti (${f.letture.length})`, 'rc-cap');
  const th = nodo('tr');
  ['Gravità', 'Esito', 'Fonte · età'].forEach((x) => { const c = elemento('th', x); c.scope = 'col'; th.append(c); });
  const tb = nodo('tbody');
  for (const l of f.letture) {
    tb.append(nodo('tr', null, nodo('td', null, marcatore(l.gravita)),
                   nodo('td', null, citazione(l.testo, l.fonte)), nodo('td', null, meta(l.fonte, etaViva(l.eta_secondi, base)))));
  }
  tab.append(capL, nodo('thead', null, th), tb);
  wrap.append(tab);
  return wrap;
}

function formaGate(f, base) {
  const wrap = nodo('div', 'rc-forma-corpo');
  const d = f.dati || {};
  const riga = [`ultimo tag di release: ${d.tag}`];
  if (d.bypass && d.bypass.presente) {
    riga.push(`gate scavalcato con motivo dichiarato${d.bypass.motivo ? `: ${d.bypass.motivo}` : ''}`);
  }
  wrap.append(nodo('p', 'meta', riga.join(' · ')));
  const ol = nodo('ol', 'rc-gate');
  ol.setAttribute('aria-label', 'Passi del controllo prima del rilascio');
  for (const l of f.letture) {
    const li = nodo('li');
    li.dataset.esito = l.esito;
    li.append(elemento('span', ESITO_GLIFO[l.esito] || '…', 'g-s'));
    li.firstChild.setAttribute('aria-hidden', 'true');
    const corpo = nodo('span', 'g-c');
    corpo.append(nodo('strong', null, `${l.numero}. `, citazione(l.testo, l.fonte)), ': ',
                 nodo('span', 'g-esito', ESITO_PAROLA[l.esito] || l.esito), ' ', marcatore(l.gravita));
    if (l.ragione) corpo.append(nodo('span', 'meta g-ragione', l.ragione));
    corpo.append(meta(l.fonte, etaViva(l.eta_secondi, base), l.eta_di === 'tag' ? 'tag di' : 'dato di'));
    li.append(corpo);
    ol.append(li);
  }
  wrap.append(ol);
  return wrap;
}

function formaDocumenti(f, base) {
  const wrap = nodo('div', 'rc-forma-corpo');
  const d = f.dati || {};
  const stati = Object.entries(d.pagine_per_stato || {})
    .map(([s, n]) => `${s.replace(/_/g, ' ')} ${n}`).join(' · ');
  const rel = d.relazioni || {};
  const origini = Object.entries(rel.per_origine || {})
    .map(([o, n]) => `${ORIGINE_PAROLA[o] || o} ${n}`).join(' · ');
  const dl = nodo('dl', 'rc-doc-sintesi');
  const coppia = (k, v) => { dl.append(elemento('dt', k), elemento('dd', v)); };
  coppia('Pagine della wiki', `${d.pagine_totale} (${stati})`);
  coppia('Relazioni', `${rel.totale} (${origini}), ${rel.non_risolte} non risolte`);
  if (rel.nota_eta) coppia('Età delle relazioni', rel.nota_eta);
  if (d.ultima_voce_log) coppia('Ultima voce del registro', d.ultima_voce_log);
  wrap.append(dl);
  const ul = nodo('ul', 'rc-doc');
  for (const l of f.letture) {
    const li = nodo('li');
    li.append(nodo('code', null, l.pagina), l.titolo ? ` — ${l.titolo}` : '',
              nodo('br'), nodo('span', 'valore', marcatore(l.gravita), ' ', citazione(l.testo, l.fonte)),
              nodo('br'), l.stato_pagina ? nodo('span', 'meta', `stato della pagina: ${l.stato_pagina} · `) : null,
              meta(l.fonte, etaViva(l.eta_secondi, base)));
    ul.append(li);
  }
  wrap.append(ul);
  return wrap;
}

const RESA_FORMA = { soglia: formaSoglia, esiti: formaEsiti, gate: formaGate, documenti: formaDocumenti };

// Letture di dettaglio non disponibili per intero: struttura conservata, stato e ragione.
function bloccoDettaglioAssente(dettagli) {
  const sez = nodo('section', 'rc-forma');
  sez.dataset.stato = dettagli.tipo;
  sez.append(elemento('h4', 'Dettaglio del reparto'),
             nodo('p', 'rc-forma-testa', nodo('strong', 'rc-stato', STATO_PAROLA[dettagli.tipo]), `: ${dettagli.ragione}`));
  if (dettagli.lettura && dettagli.lettura.source) sez.append(nodo('p', 'meta', `Fonte: ${dettagli.lettura.source}`));
  return sez;
}

function bloccoForma(c, dettagli) {
  const f = c.forma;
  if (!f) return dettagli.tipo !== 'pronto' ? bloccoDettaglioAssente(dettagli) : null;
  const sez = nodo('section', 'rc-forma');
  sez.dataset.forma = f.forma;
  sez.dataset.stato = f.stato;
  const h = elemento('h4', `Dettaglio: ${FORME[f.forma] || f.forma}`);
  const testa = nodo('p', 'rc-forma-testa');
  testa.append(nodo('strong', 'rc-stato', STATO_PAROLA[f.stato] || f.stato));
  if (f.ragione) testa.append(': ', f.ragione);
  sez.append(h, testa);
  // Due età diverse: quella del dato (per ogni voce, qui sotto) e quella della lettura, che la
  // plancia rinnova ogni 120 s e serve come ultima riuscita. Stantia si dice con la parola.
  const lett = nodo('p', 'meta rc-lettura-eta');
  lett.dataset.stantia = String(c.stantia);
  if (c.stantia) lett.append(nodo('strong', 'rc-stato', 'lettura stantia'), ' · ');
  lett.append(etichettaEta('letta', c.baseForma), ' · ', etichettaEta('dato di', etaViva(f.eta_secondi, c.baseForma)));
  sez.append(lett);
  if (c.formaLeggibile) {
    sez.append(nodo('p', 'meta', `Fonte: ${f.fonte}`),
               nodo('p', 'meta rc-gravita-regola', `Gravità: ${f.regola_gravita}`));
    const resa = RESA_FORMA[f.forma];
    sez.append(resa ? resa(f, c.baseForma) : elencoLetture(f.letture.map((l) => ({ ...l, eta: etaViva(l.eta_secondi, c.baseForma) }))));
  } else {
    sez.append(nodo('p', 'meta', `Fonte: ${f.fonte}`));
  }
  return sez;
}

// ── Dettaglio ─────────────────────────────────────────────────────────────

function conteggiGravita(c) {
  const ul = nodo('ul', 'rc12-cnt');
  ul.setAttribute('aria-label', 'Letture per gravità');
  for (const g of LIVELLI) {
    const n = c.conteggi[g];
    const li = nodo('li', n ? 'pos' : 'zero');
    li.dataset.s = g;
    if (GLIFO[g]) { li.append(elemento('span', `${GLIFO[g]} `)); li.firstChild.setAttribute('aria-hidden', 'true'); }
    li.append(`${g} ${n}`);
    ul.append(li);
  }
  const p = parziale(c);
  if (p) {
    ul.append(nodo('li', 'rc12-parz', `conteggio parziale: il dettaglio è ${STATO_PAROLA[p]}`));
  }
  return ul;
}

function bloccoInCorso(c, elenco) {
  const r = c.r;
  const p = nodo('p', 'rc12-inc');
  p.dataset.inCorso = r.in_corso === null || r.in_corso === undefined ? 'non-osservabile' : String(r.in_corso);
  p.append(nodo('strong', null, testoInCorso(r).replace(/^in corso/, 'In corso')), ' ');
  const dettaglio = nodo('span', 'meta');
  if (r.in_corso === null || r.in_corso === undefined) {
    dettaglio.append(`${r.in_corso_ragione || 'registro degli eventi non leggibile'} · fonte: ${elenco.fonteInCorso || 'registro degli eventi'}`);
  } else {
    dettaglio.append(`${r.in_corso_perimetro} · fonte: ${elenco.fonteInCorso || 'registro degli eventi'} · `,
                     etichettaEta('dato di', etaViva(elenco.lettura.data_age_seconds, 0)));
    if (r.in_corso_ragione) dettaglio.append(` · stantio: ${r.in_corso_ragione}`);
  }
  if (elenco.lettura.stale) dettaglio.append(' · ', nodo('strong', 'rc-stato', 'lettura stantia'), ' ', etichettaEta('letta', elenco.lettura.age_seconds));
  p.append(dettaglio);
  return p;
}

function bloccoDominante(c, elenco) {
  const d = c.dominante;
  const regola = (elenco.regole && elenco.regole.dato_dominante) || 'regola non dichiarata dalla fonte';
  const box = nodo('div', 'rc12-dom');
  const testa = nodo('p', 'rc12-dom-testa', nodo('strong', null, 'Dato dominante'));
  testa.append(` — regola provvisoria: ${regola}`);
  box.append(testa);
  if (!d) {
    box.append(nodo('p', 'rc12-vuoto', NESSUNA_LETTURA));
    return box;
  }
  box.append(nodo('p', 'valore', marcatore(d.gravita), ' ', citazione(d.testo, d.fonte)),
             meta(d.fonte, d.eta === undefined ? etaViva(d.eta_secondi, 0) : d.eta));
  return box;
}

function bloccoLettureEventi(c) {
  const eventi = c.letture.filter((l) => l.origine === 'eventi');
  const sez = nodo('section', 'rc-sez');
  sez.append(elemento('h4', `Letture di coordinamento (${eventi.length})`));
  if (eventi.length) sez.append(elencoLetture(eventi));
  else sez.append(nodo('p', 'rc12-vuoto', c.formaLeggibile || !parziale(c) ? NESSUNA_LETTURA :
    `${NESSUNA_LETTURA}: il dettaglio è ${STATO_PAROLA[parziale(c)]}`));
  return sez;
}

function bloccoAgenti(c, elenco) {
  const r = c.r;
  const sez = nodo('section', 'rc-sez');
  sez.append(elemento('h4', `Agenti (${r.agenti_n})`));
  const inCorso = new Set((r.letture || []).map((l) => l.agente));
  const ul = nodo('ul', 'rc-ag-ul');
  const nomi = r.slug === SENZA_REPARTO ? [...new Set([...(r.agenti || []), ...(r.agenti_non_in_elenco || [])])] : (r.agenti || []);
  for (const a of nomi) {
    const li = nodo('li', inCorso.has(a) ? 'ic' : null, inCorso.has(a) ? `${a} · in corso` : a);
    ul.append(li);
  }
  if (nomi.length) sez.append(ul);
  else sez.append(nodo('p', 'rc12-vuoto', r.slug === SENZA_REPARTO ? 'Nessun agente senza reparto.' : 'Nessun agente in questo reparto.'));
  const fonte = nodo('p', 'meta');
  fonte.append(`${elenco.fonteMappa || '.claude/agents/*.md'} · ${elenco.agentiLetti} file letti · `,
               etichettaEta('letto', elenco.lettura.age_seconds));
  sez.append(fonte);
  const non = Object.entries(elenco.nonOsservabili || {});
  if (non.length && r.slug === SENZA_REPARTO) {
    const ul2 = nodo('ul', 'rc-lista');
    non.forEach(([a, motivo]) => ul2.append(nodo('li', 'meta', `${a}: non osservabile, ${motivo}`)));
    sez.append(nodo('p', 'meta', 'Agenti non osservabili, non contati in nessun reparto:'), ul2);
  }
  return sez;
}

function pannelloDettaglio(c, elenco, dettagli) {
  const p = nodo('div', 'pannello rc-det');
  p.dataset.p = 'rcd';
  p.id = 'rc-det';
  p.setAttribute('role', 'region');
  p.setAttribute('aria-label', 'Dettaglio del reparto');
  const torna = nodo('p', 'rc-torna', Object.assign(elemento('a', 'Torna all’elenco dei reparti'), { href: '#rc-elenco-h' }));
  torna.firstChild.dataset.torna = '';
  // Titolo fisso (DECISIONI EP-122, TSK-1251 Q2), con il nome del reparto scelto.
  const h = elemento('h3', c ? `Dettaglio del reparto: ${c.r.nome}` : 'Dettaglio del reparto');
  h.id = 'rc-det-h';
  h.tabIndex = -1;
  p.append(torna, h, sottotitolo(h, 'st-rc-det',
    'Gli agenti del reparto scelto e una lettura: costo, esiti, controllo prima del rilascio o documenti.', p));
  if (!c) return p;
  p.append(conteggiGravita(c), bloccoInCorso(c, elenco), bloccoDominante(c, elenco));
  const forma = bloccoForma(c, dettagli);
  if (forma) p.append(forma);
  p.append(bloccoLettureEventi(c), bloccoAgenti(c, elenco));
  const gravita = (elenco.regole && elenco.regole.gravita_non_coordinamento) || null;
  p.append(nodo('p', 'meta rc-regole',
    nodo('strong', null, 'Regole provvisorie, non ancora confermate dal committente. '),
    gravita ? `Gravità: ${gravita}.` : ''));
  return p;
}

// ── Struttura intera ──────────────────────────────────────────────────────

function nonOsservabile(ragione) {
  const el = nodo('div', 'rc-non-osservabile');
  el.append(nodo('p', 'valore', 'non osservabile'), nodo('p', 'ragione', ragione || 'ragione non dichiarata'));
  return el;
}

function costruisci() {
  const radice = document.createElement(contenitore.tagName);
  if (!ultimo) {
    const attesa = pannelloElenco(null, null);
    attesa.append(nodo('p', 'attesa', 'Lettura in corso…'));
    radice.append(attesa, pannelloDettaglio(null, null, null));
    return radice;
  }
  const elenco = leggiElenco(ultimo);
  if (!elenco.ok) {
    const l = pannelloElenco(null, null);
    l.append(nonOsservabile(`Reparti non osservabili: ${elenco.ragione}`));
    const d = pannelloDettaglio(null, null, null);
    d.append(nodo('p', 'rc12-vuoto', 'Nessun reparto da mostrare finché la fonte non si legge.'));
    radice.append(l, d);
    return radice;
  }
  const dettagli = leggiDettagli(ultimo);
  const voci = reparti(elenco, dettagli);
  if (!voci.length) {
    radice.append(pannelloElenco(null, elenco), pannelloDettaglio(null, elenco, dettagli));
    return radice;
  }
  // Finché la persona non sceglie, segue il reparto con la lettura più grave (si riempie con i dati).
  if (!sceltaDellUtente || !voci.some((v) => v.r.slug === scelto)) scelto = sceltaIniziale(voci);
  const corrente = voci.find((v) => v.r.slug === scelto);
  const elencoPannello = pannelloElenco(voci, elenco);
  const dettaglio = pannelloDettaglio(corrente, elenco, dettagli);
  radice.append(elencoPannello, dettaglio);
  contenitore.dataset.dettaglio = dettagli.tipo;
  return radice;
}

function disegna() {
  if (!contenitore) return;
  const bozza = costruisci();
  // `tabindex` dei pannelli lo assegna la misura dello scorrimento: una lettura nuova non lo toglie.
  const vecchi = [...contenitore.children];
  [...bozza.children].forEach((p, i) => {
    const v = vecchi[i];
    if (v && v.dataset.p === p.dataset.p && v.hasAttribute('tabindex') && !p.hasAttribute('tabindex')) {
      p.setAttribute('tabindex', v.getAttribute('tabindex'));
    }
  });
  riconciliaFigli(contenitore, bozza);
  contenitore.setAttribute('data-reparti-pronto', '');
  aggiornaScorrevoli();
}

export function monta(c) {
  contenitore = c;
  c.addEventListener('click', (evento) => {
    const torna = evento.target.closest('a[data-torna]');
    if (torna) {
      evento.preventDefault();
      const corrente = c.querySelector('.rc-it[aria-current="true"]') || c.querySelector('.rc-it');
      if (corrente) { corrente.scrollIntoView({ block: 'center' }); corrente.focus({ preventScroll: true }); }
      return;
    }
    const voce = evento.target.closest('button.rc-it');
    if (!voce) return;
    scelto = voce.dataset.rep;
    sceltaDellUtente = true;
    disegna();
    const dettaglio = c.querySelector('.rc-det');
    if (dettaglio) dettaglio.scrollTop = 0;
    // Il nome del reparto, non il titolo: il titolo è «Dettaglio del reparto: <nome>» (TSK-1251 Q2).
    const nome = voce.querySelector('.rc-nome')?.textContent || c.querySelector('#rc-det-h').textContent;
    if (matchMedia(APPLICAZIONE).matches) {
      // Nell'applicazione a schermo intero il dettaglio è accanto: il fuoco resta sul pulsante.
      annuncia(`Dettaglio mostrato: ${nome}, nel pannello a destra.`);
    } else {
      // Sul telefono il dettaglio sta sotto l'elenco: il fuoco lo segue, e un collegamento riporta su.
      const h = c.querySelector('#rc-det-h');
      h.scrollIntoView({ block: 'start' });
      h.focus({ preventScroll: true });
      annuncia(`Dettaglio mostrato: ${nome}, sotto l’elenco.`);
    }
  });
  matchMedia(APPLICAZIONE).addEventListener('change', () => { if (ultimo) disegna(); });
  disegna();
}

export function renderizza(stato) {
  if (!contenitore) return;
  ultimo = stato;
  disegna();
}
