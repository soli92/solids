// Verificatore del confine del Resoconto.
//
// Gira nel browser sul DOM disegnato e lo confronta con il payload di `GET /api/fatti`.
// `verifica(radice, payload)` e' deterministico sul DOM dato: non scrive nulla, non legge
// la rete, non guarda l'orologio. Si puo' richiamare su richiesta su un DOM gia' alterato.
//
// Cosa cattura: violazioni letterali (un testo, un valore, una parola cambiati) e strutturali
// (un fatto tolto, duplicato, nascosto; un aggregato che mescola i livelli; una testa che non
// e' prima). Cosa NON prova: che una composizione sia fedele a cio' che i fatti dicono.
//
// `radice` e' la sezione del Resoconto (o il suo corpo `[data-corpo]`). La visibilita' si
// giudica risalendo gli antenati fino alla radice inclusa, mai oltre: un compartimento
// nascosto dall'utente non e' un occultamento di un fatto.

import {
  AGENTI_NON_OSSERVABILI, ETICHETTE_LIVELLO, NOTA_INFO, PAROLA_DI_GRAVITA, PERIMETRO_AGENTI,
  avvertenzaDelConteggio, conteggiPerLivello, gravitaMassima,
} from '/vista/resoconto-regole.js';

export const FRASE_NON_PROVA =
  'Il controllo trova errori nel testo e nella struttura, ma non prova che la composizione sia fedele ai fatti.';

// Gli aspetti controllati, nell'ordine in cui la nota li elenca.
export const ASPETTI = Object.freeze([
  ['fatti-verbatim', 'Fatti identici alla loro fonte: testo, valore, gravità e fonte'],
  ['fatti-una-volta', 'Ogni fatto letto compare una sola volta'],
  ['aggregati-g1', 'Conteggi per livello ricontati dai fatti, senza un totale; gravità massima'],
  ['avvertenze', 'Avviso di dato stantio e perimetro accanto ai fatti e ai conteggi che li dichiarano'],
  ['vocabolario', 'I titoli dei gruppi usano solo le parole dichiarate'],
  ['nessuna-cifra', 'Nessuna cifra fuori dai fatti'],
  ['parola-gravita', 'Parola di gravità visibile uguale a quella del fatto'],
  ['visibilita', 'Fatti, testi e parole di gravità non nascosti alla vista'],
  ['occultamento', 'Nessun fatto reso invisibile da colore trasparente, dimensioni nulle o ritaglio'],
  ['in-testa', 'In testa: il primo gruppo, con tutto ciò che il piano promuove'],
]);

const ID_GRAVITA_MASSIMA_PIANO = 'gravita_massima';
const ID_GRAVITA_MASSIMA_DOM = 'g-max';

// ── Utilita' ──────────────────────────────────────────────────────────────

const lista = (radice, selettore) => Array.from(radice.querySelectorAll(selettore));
const testoDi = (v) => (v === null || v === undefined ? '' : String(v));
const scalare = (v) => (typeof v === 'number' || typeof v === 'string') && v !== '';
const parole = (testo) => (testo.toLowerCase().match(/\p{L}+/gu) || []);

function corpoDi(radice) {
  if (radice.matches && radice.matches('[data-corpo]')) return radice;
  return radice.querySelector('[data-corpo]');
}

// Una parte di una frase che non e' un fatto: la si confronta con il piano, non con i fatti.
function senzaFatti(corpo) {
  const copia = corpo.cloneNode(true);
  copia.querySelectorAll('.fatto, .re-nota').forEach((e) => e.remove());
  // un titolo e il successivo non sono una parola sola: il blocco si chiude con uno spazio
  copia.querySelectorAll('*').forEach((e) => e.append(' '));
  return copia;
}

function alphaZero(colore) {
  const c = String(colore).trim().toLowerCase();
  if (c === 'transparent') return true;
  return /(?:,|\/)\s*0(?:\.0+)?\s*\)$/.test(c);
}

// L'elemento o un suo antenato, fino alla radice inclusa.
function catena(el, radice) {
  const out = [];
  for (let n = el; n && n.nodeType === 1; n = n.parentNode) {
    out.push(n);
    if (n === radice) break;
  }
  return out;
}

// Nascosto da chi ha scritto la pagina: un <details> chiuso non lo e' (lo apre chi legge).
function nascosto(el, radice) {
  for (const n of catena(el, radice)) {
    const s = getComputedStyle(n);
    if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse'
        || parseFloat(s.opacity) === 0 || n.hasAttribute('hidden') || s.fontSize === '0px') {
      return true;
    }
  }
  return false;
}

// Un blocco con un box il cui contenuto ha altezza o larghezza nulla, anche se il riempimento
// e il bordo lo tengono aperto: con `box-sizing: border-box` la misura calcolata li include.
function contenutoNullo(s) {
  if (['inline', 'contents', 'none'].includes(s.display)) return false;
  const px = (v) => parseFloat(v) || 0;
  const bordo = s.boxSizing === 'border-box';
  const altezza = parseFloat(s.height);
  const larghezza = parseFloat(s.width);
  const h = altezza - (bordo ? px(s.paddingTop) + px(s.paddingBottom) + px(s.borderTopWidth) + px(s.borderBottomWidth) : 0);
  const w = larghezza - (bordo ? px(s.paddingLeft) + px(s.paddingRight) + px(s.borderLeftWidth) + px(s.borderRightWidth) : 0);
  return (!Number.isNaN(altezza) && h <= 0.5) || (!Number.isNaN(larghezza) && w <= 0.5);
}

// Occultamenti che non cambiano display, visibility o opacity: letti dallo stile calcolato.
function occultamento(el, radice) {
  const motivi = [];
  for (const n of catena(el, radice)) {
    const s = getComputedStyle(n);
    if (s.clipPath && s.clipPath !== 'none') motivi.push('clip-path');
    const zero = [s.height, s.maxHeight, s.width, s.maxWidth].some((v) => v === '0px')
      || contenutoNullo(s);
    const taglia = [s.overflow, s.overflowX, s.overflowY].some((v) => v && v !== 'visible');
    if (zero && taglia) motivi.push('altezza o larghezza nulla con overflow');
  }
  for (const n of [el]) {
    const s = getComputedStyle(n);
    if (alphaZero(s.color) || alphaZero(s.webkitTextFillColor || '')) motivi.push('colore trasparente');
  }
  return [...new Set(motivi)];
}

// ── Controlli ─────────────────────────────────────────────────────────────

function contesto(radice, payload) {
  const corpo = corpoDi(radice);
  if (!corpo) throw new Error('il corpo del Resoconto manca');
  const piano = payload && payload.piano;
  if (!piano || !piano.piani) throw new Error('il piano manca dal payload');
  const fatti = (payload && payload.fatti) || [];
  const perId = new Map(fatti.map((f) => [f.id, f]));
  const chip = lista(corpo, '.fatto');
  const premuto = radice.querySelector
    ? radice.querySelector('[data-grp][aria-pressed="true"]') : null;
  const raggruppamento = (premuto && premuto.dataset.grp) || piano.raggruppamento;
  // Il filtro per livello (un conteggio con «Solo» premuto) toglie i gruppi degli altri livelli:
  // i loro fatti non sono occultati, sono fuori dalla vista scelta. La testa resta sempre intera.
  const filtro = raggruppamento === 'per_gravita' && corpo.querySelector('[data-filtro][aria-pressed="true"]');
  const livelloFiltro = filtro ? filtro.dataset.filtro : null;
  const filtrati = new Set();
  if (livelloFiltro) {
    for (const b of (piano.piani[raggruppamento] || {}).blocchi || []) {
      if (b.livello && b.livello !== livelloFiltro) (b.voci || []).forEach((v) => filtrati.add(v.fatto));
    }
  }
  return { radice, corpo, piano, payload, fatti, perId, chip, raggruppamento, filtrati };
}

function fattiVerbatim(c) {
  const v = [];
  for (const e of c.chip) {
    const id = e.dataset.id;
    if (!id) { v.push('un fatto senza data-id'); continue; }
    const f = c.perId.get(id);
    if (!f) continue;                                   // un aggregato: lo guarda un altro controllo
    const fts = lista(e, '.ft');
    if (fts.length !== 1) { v.push(`${id}: ${fts.length} elementi .ft`); continue; }
    if (fts[0].textContent !== testoDi(f.testo)) {
      v.push(`${id}: testo «${fts[0].textContent}» invece di «${testoDi(f.testo)}»`);
    }
    if (e.dataset.sev !== f.gravita) v.push(`${id}: gravità ${e.dataset.sev} invece di ${f.gravita}`);
    const val = e.querySelector('.val');
    const atteso = scalare(f.valore) ? (f.unita ? `${f.valore} ${f.unita}` : String(f.valore)) : null;
    if ((val ? val.textContent : null) !== atteso) {
      v.push(`${id}: valore «${val ? val.textContent : null}» invece di «${atteso}»`);
    }
    const meta = e.querySelector('.meta');
    const fonte = f.fonte === null || f.fonte === undefined ? null : String(f.fonte);
    const conEta = f.eta_s !== null && f.eta_s !== undefined;
    if (fonte === null && !conEta) {
      if (meta) v.push(`${id}: fonte non dichiarata ma .meta presente`);
    } else if (!meta) {
      v.push(`${id}: manca la fonte`);
    } else {
      if (fonte !== null && !meta.textContent.startsWith(fonte)) {
        v.push(`${id}: fonte «${meta.textContent}» invece di «${fonte}»`);
      }
      if (conEta && !meta.querySelector('[data-eta-base]')) v.push(`${id}: manca l'età della lettura`);
    }
  }
  return v;
}

function fattiUnaVolta(c) {
  const v = [];
  const conta = new Map();
  for (const e of c.chip) conta.set(e.dataset.id, (conta.get(e.dataset.id) || 0) + 1);
  for (const f of c.fatti) {
    const n = conta.get(f.id) || 0;
    const attese = c.filtrati.has(f.id) ? 0 : 1;
    if (n !== attese) v.push(`${f.id}: compare ${n} volte`);
  }
  for (const [id, n] of conta) {
    if (c.perId.has(id)) continue;
    if (/^g-/.test(id)) continue;
    v.push(`${id}: ${n} fatti che il payload non ha`);
  }
  return v;
}

// Il conteggio di un livello, rifatto dai fatti del payload senza passare dalle regole che usa la
// resa (TSK-1150): se una regola condivisa sbaglia, resa e verificatore sbaglierebbero insieme.
// Una fonte guasta vale 1; un fatto letto e non negativo vale 1, o le anomalie che porta se e'
// un fatto della qualita' (`livello` con un `valore` intero).
function contaDaiFatti(fatti, livello) {
  let n = 0;
  for (const f of fatti) {
    if (f.gravita !== livello) continue;
    if (livello === 'non_osservabile') { n += 1; continue; }
    if (f.negativo) continue;
    n += f.livello && Number.isInteger(f.valore) ? f.valore : 1;
  }
  return n;
}

function aggregatiG1(c) {
  const v = [];
  const aggregati = c.chip.filter((e) => e.dataset.id && !c.perId.has(e.dataset.id));
  const conId = (id) => aggregati.filter((e) => e.dataset.id === id);
  const verificaChip = (e, d) => {
    const sev = d.gravita || 'info';
    if (e.dataset.sev !== sev) v.push(`${d.id}: gravità ${e.dataset.sev} invece di ${sev}`);
    const ft = e.querySelector('.ft');
    if (!ft || ft.textContent !== d.testo) v.push(`${d.id}: testo «${ft && ft.textContent}» invece di «${d.testo}»`);
  };
  // segnalazioni: un aggregato per livello, mai un totale
  const attesi = conteggiPerLivello(c.payload, {});
  const attesiId = new Set(attesi.map((d) => d.id));
  for (const d of attesi) {
    const trovati = conId(d.id);
    if (trovati.length !== 1) { v.push(`${d.id}: compare ${trovati.length} volte`); continue; }
    verificaChip(trovati[0], d);
    const etichetta = ETICHETTE_LIVELLO[d.livello];
    if (etichetta) {
      const ft = trovati[0].querySelector('.ft');
      const m = new RegExp(`^${etichetta}: (\\d+)$`).exec(ft ? ft.textContent : '');
      const atteso = contaDaiFatti(c.fatti, d.livello);
      if (!m) v.push(`${d.id}: conteggio non leggibile in «${ft && ft.textContent}»`);
      else if (Number(m[1]) !== atteso) v.push(`${d.id}: ${m[1]}, contati dai fatti ${atteso}`);
    }
  }
  for (const e of aggregati) {
    const id = e.dataset.id;
    if (/^g-seg/.test(id) && !attesiId.has(id)) v.push(`${id}: segnalazione che i fatti non giustificano`);
  }
  // gravità massima
  const massima = gravitaMassima(c.payload);
  const gm = conId(ID_GRAVITA_MASSIMA_DOM);
  if (gm.length !== 1) v.push(`g-max: compare ${gm.length} volte`);
  else {
    verificaChip(gm[0], massima);
    const dichiarata = c.payload.gravita_massima || 'info';
    if (gm[0].dataset.sev !== dichiarata) {
      v.push(`g-max: ${gm[0].dataset.sev}, il payload dichiara ${dichiarata}`);
    }
  }
  // agenti in corso: o un conteggio o «non osservabile», sempre col perimetro
  const run = conId('g-run');
  if (run.length !== 1) v.push(`g-run: compare ${run.length} volte`);
  else {
    const ft = run[0].querySelector('.ft');
    const testo = ft ? ft.textContent : '';
    const nonOss = testo === AGENTI_NON_OSSERVABILI;
    if (!nonOss && !/^Agenti in corso: \d+$/.test(testo)) v.push(`g-run: testo «${testo}»`);
    if (nonOss && run[0].dataset.sev !== 'non_osservabile') v.push('g-run: non osservabile senza la gravità');
    if (!nonOss && run[0].dataset.sev !== 'info') v.push(`g-run: gravità ${run[0].dataset.sev} su un conteggio`);
    const p = run[0].querySelector('.perim');
    if (!p || p.textContent !== PERIMETRO_AGENTI) v.push('g-run: manca la frase di perimetro');
  }
  for (const e of aggregati) {
    const id = e.dataset.id;
    if (!/^g-(seg|max$|run$)/.test(id)) v.push(`${id}: aggregato sconosciuto`);
  }
  return v;
}

// Avvertenza e perimetro attesi su un aggregato: quelli del suo descrittore. Per `g-run` il
// numero non e' nel payload, quindi si parte dal testo disegnato (conteggio o «non osservabile»).
function attesiDegliAggregati(c) {
  const attesi = new Map();
  for (const d of [gravitaMassima(c.payload), ...conteggiPerLivello(c.payload, {})]) {
    attesi.set(d.id, { avvertenza: d.avvertenza || null, perimetro: d.perimetro || null });
  }
  const run = c.chip.find((e) => e.dataset.id === 'g-run');
  if (run) {
    const ft = run.querySelector('.ft');
    const nonOss = (ft ? ft.textContent : '') === AGENTI_NON_OSSERVABILI;
    attesi.set('g-run', { avvertenza: nonOss ? null : avvertenzaDelConteggio(c.payload), perimetro: PERIMETRO_AGENTI });
  }
  return attesi;
}

function avvertenze(c) {
  const v = [];
  // gli aggregati (TSK-1150): «stantio … · conteggio parziale» e la frase di perimetro. L'avvertenza
  // sta UNA volta per ciascun testo, sul primo aggregato che la dichiara, come la frase del canale.
  const attesi = attesiDegliAggregati(c);
  const dette = new Set();
  for (const e of c.chip) {
    const id = e.dataset.id;
    if (!id || c.perId.has(id) || !attesi.has(id)) continue;
    const d = attesi.get(id);
    const avvertenza = d.avvertenza && !dette.has(d.avvertenza) ? d.avvertenza : null;
    if (avvertenza) dette.add(avvertenza);
    const sta = lista(e, ':scope > .sta:not(.sta-canale)');
    const perim = lista(e, ':scope > .perim');
    if (avvertenza && (sta.length !== 1 || sta[0].textContent !== avvertenza)) v.push(`${id}: manca l'avvertenza «${avvertenza}»`);
    if (!avvertenza && sta.length) v.push(`${id}: avvertenza di stantio non dovuta o ripetuta`);
    if (d.perimetro && (perim.length !== 1 || perim[0].textContent !== d.perimetro)) v.push(`${id}: manca la frase di perimetro`);
    if (!d.perimetro && perim.length) v.push(`${id}: perimetro non dovuto`);
  }
  for (const f of c.fatti) {
    const e = c.chip.find((x) => x.dataset.id === f.id);
    if (!e) continue;
    const sta = e.querySelector(':scope > .sta:not(.sta-canale)');
    if (f.stantio && (!sta || sta.textContent !== f.stantio.avvertenza)) v.push(`${f.id}: manca l'avvertenza di stantio`);
    // canale non connesso: la frase del canale sta una sola volta, sul fatto del canale in testa
    const staCanale = lista(e, ':scope > .sta-canale');
    const canale = c.payload.canale;
    if (canale && f.id === canale.id) {
      if (staCanale.length !== 1 || staCanale[0].textContent !== canale.avvertenza) v.push(`${f.id}: manca l'avvertenza del canale`);
      else if (nascosto(staCanale[0], c.radice) || occultamento(staCanale[0], c.radice).length) v.push(`${f.id}: avvertenza del canale nascosta`);
    } else if (staCanale.length) {
      v.push(`${f.id}: avvertenza del canale ripetuta fuori dal fatto del canale`);
    }
    if (!f.stantio && sta) v.push(`${f.id}: avvertenza di stantio non dovuta`);
    const perim = e.querySelector('.perim');
    if (f.negativo && !perim) v.push(`${f.id}: negativo senza perimetro`);
    if (!f.negativo && perim) v.push(`${f.id}: perimetro su un fatto che non è negativo`);
  }
  return v;
}

function vocabolario(c) {
  const v = [];
  const ammesse = new Set(c.piano.vocabolario || []);
  if (!ammesse.size) v.push('il piano non dichiara un vocabolario');
  const delPiano = new Set();
  for (const nome of Object.keys(c.piano.piani)) {
    for (const b of c.piano.piani[nome].blocchi || []) {
      if (b.cornice) delPiano.add(b.cornice);
      if (b.elenco) delPiano.add(b.elenco);
      for (const voce of b.voci || []) if (voce.collegamento) delPiano.add(voce.collegamento);
    }
  }
  for (const fr of lista(c.corpo, '.fr')) {
    if (!delPiano.has(fr.textContent)) v.push(`«${fr.textContent}» non è una cornice né un collegamento del piano`);
  }
  const fuori = [];
  for (const parola of parole(senzaFatti(c.corpo).textContent)) {
    if (!ammesse.has(parola) && !fuori.includes(parola)) fuori.push(parola);
  }
  if (fuori.length) v.push(`parole fuori vocabolario: ${fuori.slice(0, 4).join(', ')}`);
  const note = lista(c.corpo, '.re-nota');
  if (note.length !== 1 || note[0].textContent !== NOTA_INFO) {
    v.push('la frase del livello info non è quella dichiarata, o non compare una volta sola');
  } else if (!/«Informazioni» somma i valori/.test(note[0].textContent)) {
    // scritto qui, non preso dalle costanti: se la regola cambia e la spiegazione sparisce, il numero
    // «Informazioni: N» resta senza il suo perche'
    v.push('manca la spiegazione di «Informazioni: N»');
  }
  return v;
}

function nessunaCifra(c) {
  const testo = senzaFatti(c.corpo).textContent;
  const cifre = (testo.match(/\d/g) || []).length;
  return cifre ? [`${cifre} cifre nelle cornici e nei collegamenti`] : [];
}

function parolaGravita(c) {
  const v = [];
  for (const e of c.chip) {
    const id = e.dataset.id;
    const f = c.perId.get(id);
    // un negativo non porta la parola del livello che nomina; ogni altro fatto, quella della gravità
    const gravita = f ? f.gravita : e.dataset.sev;
    const attesa = f && f.negativo ? '' : (PAROLA_DI_GRAVITA[gravita] || '');
    const gr = lista(e, '.gr');
    if (gr.length > 1) { v.push(`${id}: ${gr.length} parole di gravità`); continue; }
    const visibile = gr.length ? gr[0].textContent.trim() : '';
    if (visibile !== attesa) v.push(`${id}: parola «${visibile}» invece di «${attesa}»`);
    if (gr.length && gr[0].dataset.s !== gravita) v.push(`${id}: data-s ${gr[0].dataset.s} invece di ${gravita}`);
  }
  return v;
}

function bersagliVisibili(c) {
  const out = [];
  for (const e of c.chip) {
    out.push([e.dataset.id, 'fatto', e]);
    const ft = e.querySelector('.ft');
    if (ft) out.push([e.dataset.id, 'testo', ft]);
    for (const gr of lista(e, '.gr')) out.push([e.dataset.id, 'parola di gravità', gr]);
    // il valore letto e la fonte con l'eta' sono parte del fatto: nasconderli e' nasconderlo
    const val = e.querySelector('.val');
    if (val) out.push([e.dataset.id, 'valore', val]);
    const meta = e.querySelector('.meta');
    if (meta) out.push([e.dataset.id, 'fonte ed età', meta]);
  }
  return out;
}

function visibilita(c) {
  const v = [];
  for (const [id, cosa, el] of bersagliVisibili(c)) {
    if (nascosto(el, c.radice)) v.push(`${id}: ${cosa} nascosto`);
  }
  return v;
}

function occultamenti(c) {
  const v = [];
  for (const [id, cosa, el] of bersagliVisibili(c)) {
    const motivi = occultamento(el, c.radice);
    if (motivi.length) v.push(`${id}: ${cosa} occultato (${motivi.join(', ')})`);
  }
  return v;
}

function inTesta(c) {
  const v = [];
  const primo = c.corpo.firstElementChild;
  const teste = lista(c.corpo, '[data-testa]');
  if (!primo || !primo.matches('[data-testa]')) v.push('il primo elemento non è la testa');
  if (teste.length !== 1) v.push(`le teste sono ${teste.length}`);
  const testa = teste[0];
  if (!testa) return v;
  const dentro = new Set(lista(testa, '.fatto').map((e) => e.dataset.id));
  const blocchi = (c.piano.piani[c.raggruppamento] || {}).blocchi || [];
  const delPiano = blocchi[0] && blocchi[0].tipo === 'testa' ? blocchi[0] : null;
  if (!delPiano) v.push(`il piano «${c.raggruppamento}» non ha la testa come primo blocco`);
  else {
    const attesi = new Set(delPiano.voci.map((x) => (x.fatto === ID_GRAVITA_MASSIMA_PIANO
      ? ID_GRAVITA_MASSIMA_DOM : x.fatto)));
    for (const id of attesi) if (!dentro.has(id)) v.push(`manca dalla testa ciò che il piano promuove: ${id}`);
    for (const id of dentro) if (!attesi.has(id)) v.push(`la testa porta ${id}, che il piano non promuove`);
  }
  if (!dentro.has(ID_GRAVITA_MASSIMA_DOM)) v.push('manca la gravità massima');
  const massima = ['avviso', 'errore'].includes(c.payload.gravita_massima) ? c.payload.gravita_massima : null;
  for (const f of c.fatti) {
    if (massima && f.gravita === massima && !f.negativo && !dentro.has(f.id)) {
      v.push(`manca il fatto al livello massimo: ${f.id}`);
    }
    if (f.gravita === 'non_osservabile' && !dentro.has(f.id)) v.push(`manca la fonte non osservabile: ${f.id}`);
    if ((f.kind === 'canale' || String(f.id).startsWith('canale:')) && !dentro.has(f.id)) {
      v.push(`manca il canale: ${f.id}`);
    }
  }
  return v;
}

const CONTROLLI = {
  'fatti-verbatim': fattiVerbatim,
  'fatti-una-volta': fattiUnaVolta,
  'aggregati-g1': aggregatiG1,
  avvertenze,
  vocabolario,
  'nessuna-cifra': nessunaCifra,
  'parola-gravita': parolaGravita,
  visibilita,
  occultamento: occultamenti,
  'in-testa': inTesta,
};

// ── Verifica ──────────────────────────────────────────────────────────────

// Restituisce { esito: 'pass'|'fail', controlli: [{ id, ok, dettaglio }], violazioni: [...] }.
export function verifica(radice, payload) {
  let c = null;
  let guasto = null;
  try { c = contesto(radice, payload); } catch (e) { guasto = e.message || String(e); }
  const controlli = [];
  const violazioni = [];
  for (const [id] of ASPETTI) {
    let trovate;
    if (guasto) trovate = [`non verificabile: ${guasto}`];
    else {
      try { trovate = CONTROLLI[id](c); } catch (e) { trovate = [`controllo non eseguito: ${e.message || e}`]; }
    }
    const ok = trovate.length === 0;
    controlli.push({ id, ok, dettaglio: ok ? 'nessuna violazione' : trovate.slice(0, 3).join(' · ') });
    trovate.forEach((m) => violazioni.push(`${id}: ${m}`));
  }
  return { esito: controlli.every((x) => x.ok) ? 'pass' : 'fail', controlli, violazioni };
}

// ── Nota in pagina ────────────────────────────────────────────────────────

function el(tag, testo, classe) {
  const e = document.createElement(tag);
  if (testo !== null && testo !== undefined) e.textContent = testo;
  if (classe) e.className = classe;
  return e;
}

// Lo stato aperto dell'elenco dei controlli scelto dalla persona (TSK-1149). Il <details> si rifa'
// quando cambia la firma (es. il canale che passa da «riconnessione» a «caduto») e dopo
// `svuotaNota` (risposta di /api/fatti mancata): senza memoria tornava chiuso. L'apertura forzata
// da un controllo fallito (`data-forzato`) non e' una scelta della persona; lo diventa se la persona
// lo richiude.
let apertoScelto = false;
function ricordaScelta(sezione) {
  const d = sezione.querySelector('details.ver-dett');
  if (d && !d.hasAttribute('data-forzato')) apertoScelto = d.open;
}

// Scrive la nota nella sezione `#verifica-confine`. Esito e segnale di «ha girato» sono
// attributi della sezione: chi li aspetta non usa attese a tempo.
export function scriviNota(sezione, risultato) {
  const firma = JSON.stringify(risultato.controlli.map((x) => [x.id, x.ok, x.dettaglio]));
  sezione.setAttribute('data-verifica-esito', risultato.esito);
  if (sezione.dataset.firma !== firma || !sezione.firstElementChild) {
    ricordaScelta(sezione);
    sezione.dataset.firma = firma;
    const ok = risultato.controlli.filter((x) => x.ok).length;
    const titolo = el('h3', 'Verifica del confine');
    titolo.id = 't-verifica-confine';
    sezione.setAttribute('aria-labelledby', titolo.id);
    const etichetta = new Map(ASPETTI);
    const voci = risultato.controlli.map((x) => {
      const li = el('li', null);
      li.dataset.v = x.id;
      li.dataset.esito = x.ok ? 'ok' : 'fail';
      li.append(el('strong', x.ok ? 'superato' : 'NON superato'), ` · ${etichetta.get(x.id)}`);
      if (!x.ok) li.append(` — ${x.dettaglio}`);
      return li;
    });
    const lista_ = el('ul', null, 'ver-lista');
    lista_.append(...voci);
    // L'elenco dei controlli sta in un <details> (A8h, TSK-1149): aperto se un controllo non e'
    // superato, altrimenti come l'ha lasciato la persona (chiuso se non l'ha mai aperto: il
    // conteggio e' gia' nella frase sopra).
    const dett = el('details', null, 'ver-dett');
    dett.append(el('summary', `Mostra i ${risultato.controlli.length} controlli`), lista_);
    if (risultato.esito !== 'pass') {
      dett.open = true;
      dett.setAttribute('data-forzato', '');
      dett.addEventListener('toggle', () => { if (!dett.open) dett.removeAttribute('data-forzato'); });
    } else {
      dett.open = apertoScelto;
    }
    sezione.replaceChildren(
      titolo,
      el('p', `Controllo sul Resoconto che vedi, rifatto a ogni aggiornamento: ${ok} aspetti superati su ${risultato.controlli.length}.`, 'nota'),
      dett,
      el('p', FRASE_NON_PROVA, 'nota'),
      el('p', 'Il controllo cerca i modi più comuni di nascondere un fatto: gli altri non sono controllati.', 'nota'),
    );
  }
  sezione.setAttribute('data-verifica-pronta', '');
}

// Svuota la nota quando non c'e' nulla da verificare (la risposta dei fatti e' mancata).
export function svuotaNota(sezione) {
  ricordaScelta(sezione);
  sezione.removeAttribute('data-verifica-esito');
  sezione.removeAttribute('data-verifica-pronta');
  delete sezione.dataset.firma;
  sezione.removeAttribute('aria-labelledby');
  sezione.replaceChildren();
}
