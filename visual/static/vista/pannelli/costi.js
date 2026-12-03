// Settore «Costi»: quanto costa il lavoro della factory e quali consumi stanno dietro.
//
// Non si calcola nulla qui: gli importi, le soglie, l'affidabilita' e il dettaglio per modello e per
// sessione arrivano dalle letture dei costi di `/api/state` (collettori dei token e delle soglie di
// costo), cioe' dal canale, senza una seconda richiesta. Cio' che non si legge non diventa zero:
// il pannello dice quale fonte manca e perche'. Solo lettura: prendere in carico un avviso resta
// alla sessione.

import { riconciliaFigli } from '/vista/riconcilia.js';
import { aggiornaScorrevoli } from '/vista/scorrimento.js';
import { sottotitolo } from '/vista/sottotitolo.js';
import { elemento, elementoEta } from '/vista/util.js';
import { costiDaPannelli } from '/vista/costi-letture.js';

export const id = 'costi';

const PERIODI = [['session', 'Sessione'], ['daily', 'Giorno'], ['weekly', 'Settimana']];
const FINESTRA = { session: 'la sessione in corso', daily: 'da mezzanotte', weekly: 'dal lunedì' };
const AZIONE = { warn: 'avvisa', escalate: 'passa a una persona' };
const AFFIDABILITA = { affidabile: 'affidabile', sottostima: 'sottostima', 'non verificabile': 'non verificabile' };

// Il raggruppamento delle migliaia e' sempre acceso: l'italiano di default non lo mette a 4 cifre e in una
// colonna «6300,00» accanto a «41.200,00» si legge male.
const numero = new Intl.NumberFormat('it-IT', { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always' });
const intero = new Intl.NumberFormat('it-IT', { maximumFractionDigits: 0, useGrouping: 'always' });

let contenitore = null;

export function monta(c) {
  contenitore = c;
}

// Un importo e' sempre «cifre + USD». Sotto un centesimo non e' zero: lo si dice. Lo zero e' scritto
// solo quando la misura vale davvero zero.
export function importo(valore, esatto) {
  const v = typeof esatto === 'number' ? esatto : valore;
  if (typeof v !== 'number' || !Number.isFinite(v)) return null;
  if (v > 0 && v < 0.005) return 'meno di 0,01 USD';
  return `${numero.format(v)} USD`;
}

function riga(nome, testo) {
  const r = document.createElement('div');
  r.append(elemento('dt', nome), elemento('dd', testo));
  return r;
}

function sezione(titolo, classe) {
  const s = elemento('section', null, `costi-sezione ${classe || ''}`.trim());
  const h = elemento('h4', titolo);
  s.append(h);
  return s;
}

// Una ragione e' una frase: maiuscola iniziale, punto finale, senza il prefisso «spenta:» della fonte.
// Dopo un'intestazione che finisce con i due punti la frase continua: l'iniziale resta minuscola, salvo
// sigle e codici («URL», «EP-3», «TSK-12»), che restano come sono.
function frase(ragione, continua) {
  let t = String(ragione || 'ragione non dichiarata').trim().replace(/^spenta:\s*/i, '');
  const sigla = /^[A-ZÀ-Ý]{2}/.test(t) || /^[A-Z]+-\d/.test(t);
  t = t.charAt(0)[continua && !sigla ? 'toLowerCase' : 'toUpperCase']() + t.slice(1);
  return /[.!?…]$/.test(t) ? t : `${t}.`;
}

// Il segno di stato e' uno solo per tutta la plancia (css/segno-stato.css): parola, simbolo e forma del bordo.
function segno(stato, parola) {
  const el = elemento('span', parola, 'segno-stato');
  el.dataset.stato = stato;
  return el;
}

// `stato`: guasta (non osservabile), spenta (scelta di configurazione), stantia; senza stato, solo una frase.
function mancante(stato, parola, intro, ragione) {
  const p = elemento('p', null, 'costi-manca');
  if (stato) p.append(segno(stato, parola), ' ');
  if (intro) p.append(elemento('strong', intro), ' ');
  p.append(frase(ragione, /:$/.test(intro || '')));
  return p;
}

function schedaPeriodo(chiave, nome, l) {
  const d = l.detail || {};
  const scheda = elemento('li', null, 'costi-scheda');
  scheda.dataset.periodo = chiave;
  scheda.dataset.superata = d.breached ? 'true' : 'false';
  scheda.append(elemento('h5', nome, 'costi-periodo'));
  const cifre = importo(l.value, d.costo_esatto);
  scheda.append(elemento('p', cifre || 'non letto', 'costi-importo'));
  // Il verdetto e' il segno di stato unico: «Sotto la soglia» come leggibile, «Soglia superata» come esito negativo.
  const verdetto = elemento('p', null, 'costi-verdetto');
  verdetto.append(d.breached ? segno('guasta', 'Soglia superata') : segno('letta', 'Sotto la soglia'));
  scheda.append(verdetto);
  // Uno zero misurato non e' «non letto»: lo dice a parole (il numero da solo non distingue un periodo vuoto).
  if (cifre !== null && (d.costo_esatto === 0 || (d.costo_esatto === undefined && l.value === 0))) {
    scheda.append(elemento('p', `Nessun consumo ${chiave === 'session' ? 'nella sessione' : 'nel periodo'}.`, 'costi-vuoto'));
  }
  const soglia = typeof d.threshold_usd === 'number' ? `${intero.format(d.threshold_usd)} USD` : null;
  const pct = typeof d.ratio === 'number' ? `${intero.format(d.ratio * 100)}% della soglia` : null;
  scheda.append(elemento('p', [pct, soglia ? `soglia di ${soglia}` : null].filter(Boolean).join(', ') || 'soglia non dichiarata',
    'costi-soglia'));
  // La barra e' una decorazione: il contenuto e' tutto nelle parole accanto. Oltre il 100% resta piena
  // e la percentuale scritta dice la verita'; da superata e' a strisce, non solo di un altro colore.
  const barra = elemento('div', null, 'costi-barra');
  barra.setAttribute('aria-hidden', 'true');
  const riempimento = elemento('span', null, 'costi-barra-pieno');
  riempimento.style.setProperty('--riempimento', `${Math.min(100, Math.max(0, (d.ratio || 0) * 100))}%`);
  barra.append(riempimento);
  scheda.append(barra);
  scheda.append(elemento('p', `Conta ${FINESTRA[chiave]}.`, 'costi-finestra'));
  return scheda;
}

function sezioneSoglie(c) {
  const s = sezione('Soglie di spesa', 'costi-soglie');
  if (c.soglie.spenta) {
    s.append(mancante('spenta', 'Spente per scelta', 'Soglie di costo:', `${frase(c.soglie.spenta)} Non è un guasto`));
    return s;
  }
  if (c.soglie.guasto) {
    s.append(mancante('guasta', 'Non osservabile', 'Soglie di costo:', c.soglie.guasto));
    return s;
  }
  const schede = PERIODI.filter(([k]) => c.soglie.periodi[k]);
  if (!schede.length) {
    s.append(mancante(null, '', 'Nessuna soglia configurata.',
      'Il controllo è acceso ma non ha regole: senza soglia non c’è un importo per periodo'));
  } else {
    const elenco = elemento('ul', null, 'costi-schede');
    elenco.setAttribute('aria-label', 'Costo per periodo contro la soglia');
    schede.forEach(([k, nome]) => elenco.append(schedaPeriodo(k, nome, c.soglie.periodi[k])));
    s.append(elenco);
    // L'azione prevista si dice una volta sola se e' la stessa per tutti i periodi superati.
    const azioni = [...new Set(schede.map(([k]) => c.soglie.periodi[k])
      .filter((l) => l.detail && l.detail.breached && l.detail.action).map((l) => l.detail.action))];
    if (azioni.length) {
      s.append(elemento('p', `Per ${azioni.length === 1 ? 'i periodi superati l’azione prevista è' : 'i periodi superati le azioni previste sono'}: ` +
        `${azioni.map((a) => AZIONE[a] || a).join(' oppure ')}.`, 'costi-azione'));
    }
  }
  const n = c.soglie.pendenti;
  const p = elemento('p', null, 'costi-pendenti');
  p.dataset.pendenti = String(n === null ? 'ignoti' : n);
  if (n === null) p.textContent = 'Gli avvisi da prendere in carico non sono leggibili.';
  else if (n === 0) p.textContent = 'Nessun avviso da prendere in carico.';
  else {
    p.append(elemento('strong', n === 1 ? '1 avviso di costo da prendere in carico.' : `${n} avvisi di costo da prendere in carico.`),
      ' Si prendono in carico chiedendolo alla sessione: la plancia non scrive.');
  }
  s.append(p);
  return s;
}

function sezioneConsumi(c) {
  const s = sezione('Consumi della sessione mostrata', 'costi-consumi');
  if (c.token.guasto) {
    s.append(mancante('guasta', 'Non osservabile', 'Conteggio dei token:', c.token.guasto));
    return s;
  }
  const dl = elemento('dl', null, 'costi-coppie');
  const t = c.token.valori;
  if (t.input !== undefined) dl.append(riga('Token in ingresso', intero.format(t.input)));
  if (t.output !== undefined) dl.append(riga('Token in uscita', intero.format(t.output)));
  if (t.cache_savings_usd !== undefined) dl.append(riga('Risparmio da cache (stima)', importo(t.cache_savings_usd)));
  // Il costo del conteggio dei token compare solo se le soglie non danno gia' il costo della sessione:
  // i due possono non coincidere e una scheda deve avere un solo importo.
  if (t.cost_usd !== undefined && !c.soglie.periodi.session) {
    dl.append(riga('Costo stimato della sessione', importo(t.cost_usd)));
  }
  s.append(dl);
  return s;
}

function tabellaVoci(titolo, colonna, righe, ragione) {
  const blocco = elemento('div', null, 'costi-voci');
  if (!righe.length) {
    blocco.append(titoloTabella(titolo), mancante(null, '', 'Nessuna riga.', ragione));
    return blocco;
  }
  blocco.append(tabella(titolo, [colonna, 'Costo'], righe.map((r) => [r[0], importo(r[1])])));
  return blocco;
}

// Costo per task, epica e reparto del mese: gli importi sono quelli dello strumento dei costi, sommati
// per epica e per reparto. Cio' che non ha un task o un agente non e' attribuito e si conta in eventi.
function sezioneAttribuzione(c) {
  const a = c.attribuzione;
  if (!a) return null;
  const s = sezione('Costo per task, epica e reparto', 'costi-attribuzione');
  if (a.guasto) {
    s.append(mancante('guasta', 'Non osservabile', 'Costo per task, epica e reparto:', a.guasto));
    return s;
  }
  const r = a.ragioni || {};
  const intro = elemento('p', null, 'costi-fonte');
  intro.append(`Mese corrente (${a.periodo}), ${intero.format(a.eventi)} eventi. Fonte: registro degli eventi del mese e strumento dei costi. `);
  if (a.etaDato !== null && a.etaDato !== undefined) intro.append(elementoEta('dato di', a.etaDato));
  s.append(intro);
  const tot = importo(a.totale);
  s.append(elemento('p', `${tot ? `Totale dello strumento: ${tot}. ` : ''}La somma dei gruppi non coincide con il totale: ` +
    `${intero.format(a.non_attribuiti_tsk)} eventi non hanno un task e ${intero.format(a.non_attribuiti_reparto)} non hanno un agente con un reparto.`,
  'costi-totale'));
  s.append(tabellaVoci('Per task', 'Task', (a.per_tsk || []).map((x) => [x.id, x.costo]), r.tsk));
  s.append(tabellaVoci('Per epica (somma dei costi dei task)', 'Epica',
    (a.per_epica || []).map((x) => [`${x.epica} (${x.tsk} task)`, x.costo]), r.epica));
  s.append(tabellaVoci('Per reparto (somma dei costi degli agenti)', 'Reparto',
    (a.per_reparto || []).map((x) => [`${x.reparto} (${x.agenti} ${x.agenti === 1 ? 'agente' : 'agenti'})`, x.costo]), r.reparto));
  const nota = [];
  if (a.troncato) nota.push('L’elenco è troncato: ci sono più voci di quante se ne leggano per volta.');
  if ((a.senza_costo || []).length) nota.push(`Lo strumento non ha dato il costo di ${a.senza_costo.length} task.`);
  nota.push('Si mostrano al massimo 10 righe per gruppo, dalla più costosa.');
  nota.forEach((t) => s.append(elemento('p', t, 'costi-fonte')));
  return s;
}

function sezioneNote(c) {
  if (!c.note.length) return null;
  const s = sezione('Cosa questi numeri non coprono', 'costi-note');
  const ul = elemento('ul', null, 'costi-elenco');
  c.note.forEach((n) => ul.append(elemento('li', n)));
  s.append(ul);
  return s;
}

function sezioneAffidabilita(c) {
  const a = c.affidabilita;
  if (!a) return null;
  const s = sezione('Affidabilità della misura', 'costi-affidabilita');
  const p = elemento('p', null, 'costi-affidabile');
  p.append(elemento('strong', AFFIDABILITA[a.valore] || a.valore));
  if (a.motivo) p.append(`: ${a.motivo}`);
  s.append(p);
  return s;
}

// Il titolo di una tabella e' un titolo vero (h5, sotto l'h4 della sezione): sta nell'indice dei titoli e
// da' alla tabella il suo nome. Gli id si ricavano dal testo, cosi' restano stabili fra un disegno e l'altro.
function idTitolo(titolo) {
  return `costi-t-${titolo.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`;
}

function titoloTabella(titolo) {
  const h = elemento('h5', titolo, 'costi-titolo-tabella');
  h.id = idTitolo(titolo);
  return h;
}

// L'ultima colonna e' numerica: intestazione e cifre sono allineate a fine colonna.
function tabella(titolo, colonne, righe) {
  const blocco = elemento('div', null, 'costi-tabella');
  const scorrevole = elemento('div', null, 'scorrevole');
  scorrevole.dataset.etichetta = titolo;
  const t = document.createElement('table');
  t.setAttribute('aria-labelledby', idTitolo(titolo));
  const testa = document.createElement('tr');
  colonne.forEach((col, i) => {
    const th = elemento('th', col, i === colonne.length - 1 ? 'num' : '');
    th.scope = 'col';
    testa.append(th);
  });
  const thead = document.createElement('thead');
  thead.append(testa);
  const corpo = document.createElement('tbody');
  righe.forEach((r) => {
    const tr = document.createElement('tr');
    r.forEach((cella, i) => tr.append(elemento('td', cella, i === r.length - 1 ? 'num' : '')));
    corpo.append(tr);
  });
  t.append(thead, corpo);
  scorrevole.append(t);
  blocco.append(titoloTabella(titolo), scorrevole);
  return blocco;
}

function sezioneDettaglio(c) {
  const d = c.dettaglio;
  if (!d) return null;
  const dett = elemento('details', null, 'costi-dett');
  dett.append(elemento('summary', 'Dettaglio per modello e per sessione (settimana)'));
  if (d.guasto) {
    dett.append(mancante('guasta', 'Non osservabile', 'Dettaglio:', d.guasto));
    return dett;
  }
  if (!d.modelli.length) {
    dett.append(elemento('p', 'Nessun consumo nella settimana.', 'costi-manca'));
    return dett;
  }
  dett.append(tabella('Costo per modello', ['Modello', 'Costo'], d.modelli.map((m) => [
    d.stimati.includes(m.modello) ? `${m.modello} (a prezzo stimato)` : m.modello, importo(m.costo)])));
  // Il titolo e' quello che Claude Code registra per la sessione; senza, un'etichetta neutra, mai l'id.
  dett.append(tabella('Sessioni più costose', ['Sessione', 'Costo'], d.sessioni.map((s, i) => [
    s.titolo || `Sessione senza titolo (${i + 1}ª per costo)`, importo(s.costo)])));
  return dett;
}

function fonteEdEta(c) {
  const p = elemento('p', null, 'costi-fonte');
  const fonti = [];
  if (c.eta.soglie !== null) fonti.push(['Soglie di costo', c.eta.soglie]);
  if (c.eta.token !== null) fonti.push(['Conteggio dei token', c.eta.token]);
  fonti.forEach(([nome, secondi], i) => {
    if (i) p.append(' · ');
    p.append(`${nome}: `, elementoEta('letto', secondi));
  });
  return fonti.length ? p : null;
}

function costruisci(stato) {
  const c = costiDaPannelli((stato && stato.panels) || []);
  const pannello = elemento('div', null, 'pannello costi-pannello');
  pannello.dataset.p = 'cos';
  // Il nome del settore e' gia' nella barra: il titolo del pannello resta per chi legge con la tecnologia assistiva.
  const titolo = elemento('h3', 'Costi e consumi', 'solo-lettori');
  titolo.id = 't-costi';
  pannello.setAttribute('aria-labelledby', 't-costi');
  pannello.setAttribute('role', 'region');
  pannello.append(titolo,
    sottotitolo(titolo, 'st-costi', 'Stime a prezzo di listino, non una fattura: spesa e consumi di questa macchina contro le soglie.', pannello));
  // «Dato stantio» vicino agli importi che invecchiano, non in fondo.
  if (c.datato) {
    const d = elemento('p', null, 'costi-datato');
    d.append(segno('stantia', 'Dato stantio'), ' La lettura ha più di 90 secondi: gli importi possono essere già cambiati.');
    pannello.append(d);
  }

  if (c.nessunaFonte) {
    const s = sezione('Nessun importo da mostrare', 'costi-nulla');
    s.append(mancante(null, '', 'Non c’è un solo importo leggibile:', 'qui sotto il perché di ogni fonte'));
    s.append(mancante(c.soglie.spenta ? 'spenta' : 'guasta', c.soglie.spenta ? 'Spente per scelta' : 'Non osservabile', 'Soglie di costo:', c.soglie.spenta || c.soglie.guasto));
    s.append(mancante('guasta', 'Non osservabile', 'Conteggio dei token:', c.token.guasto));
    pannello.append(s);
    const attr = sezioneAttribuzione(c);
    if (attr) pannello.append(attr);
  } else {
    pannello.append(sezioneSoglie(c), sezioneConsumi(c));
    [sezioneAttribuzione(c), sezioneNote(c), sezioneAffidabilita(c), sezioneDettaglio(c)].forEach((x) => { if (x) pannello.append(x); });
  }
  const fonte = fonteEdEta(c);
  if (fonte) pannello.append(fonte);
  return pannello;
}

export function renderizza(stato) {
  if (!contenitore) return;
  const bozza = document.createElement(contenitore.tagName);
  bozza.append(costruisci(stato));
  riconciliaFigli(contenitore, bozza);
  aggiornaScorrevoli();
  contenitore.dataset.letto = '';
}
