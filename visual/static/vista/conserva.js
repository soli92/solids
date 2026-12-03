// Conservazione dello stato di chi sta usando la pagina durante un ridisegno.
//
// `conserva(ridisegna)` fotografa, prima di una resa, cio' che la persona ha fatto e che il
// renderer non conosce: l'elemento col fuoco (e la selezione dentro un campo), il valore dei
// campi, i gruppi `<details>` aperti, lo scorrimento. Dopo la resa rimette a posto solo cio'
// che e' cambiato. Se la riconciliazione ha lasciato tutto com'era, non scrive nulla.
//
// Gli elementi si riconoscono per CHIAVE, non per posizione: `riconciliaFigli` e' posizionale,
// quindi un nodo che compare prima di un altro sposta le identita'. La chiave e' `id`,
// altrimenti `data-chiave`, altrimenti `data-direttiva` (i comandi); per un `<details>` senza
// nessuna delle tre, il testo del suo `<summary>`. Un elemento senza chiave non si conserva:
// meglio non fare nulla che rimettere il fuoco sul nodo sbagliato.

const CAMPI = 'input, textarea, select';
// Gli elementi che possono avere il fuoco e avere una chiave.
// `[data-etichetta]`: le regioni che scorrono (TSK-1174). La chiave la produce `chiaveBase`; senza
// il selettore qui il ripristino non la ritrovava mai su un nodo nuovo.
const CON_CHIAVE = '[id], [data-chiave], [data-direttiva], details > summary, [data-etichetta]';
const SCORREVOLI = '.scorrevole, .pannello, [data-conserva-scorrimento]';

// L'ambito e' l'antenato piu' vicino con un `id`: lo stesso comando compare in due posti della
// pagina (i pulsanti rapidi e il catalogo) e non sono lo stesso elemento.
function ambitoDi(el) {
  const a = el.parentElement && el.parentElement.closest('[id]');
  return a ? a.id : '';
}

function chiaveBase(el) {
  if (el.id) return `#${el.id}`;
  // Il sommario di un gruppo si riconosce dal gruppo che lo contiene.
  if (el.tagName === 'SUMMARY' && el.parentElement && el.parentElement.tagName === 'DETAILS') {
    const gruppo = chiaveBase(el.parentElement);
    return gruppo === null ? null : `sommario:${gruppo}`;
  }
  if (el.dataset && el.dataset.chiave) return `chiave:${el.dataset.chiave}`;
  if (el.dataset && el.dataset.direttiva) return `direttiva:${el.dataset.direttiva}`;
  if (el.tagName === 'DETAILS') {
    const testa = el.querySelector(':scope > summary');
    if (testa) return `riassunto:${testa.textContent.trim()}`;
  }
  if (el.dataset && el.dataset.etichetta) return `etichetta:${el.dataset.etichetta}`;
  return null;
}

function chiaveDi(el) {
  const base = chiaveBase(el);
  return base === null ? null : `${ambitoDi(el)}|${base}`;
}

// Tutte le chiavi dei nodi che corrispondono, in un Map. Due nodi con la stessa chiave non si
// distinguono: il primo vince, gli altri non si toccano.
function mappa(selettore) {
  const m = new Map();
  document.querySelectorAll(selettore).forEach((el) => {
    const k = chiaveDi(el);
    if (k !== null && !m.has(k)) m.set(k, el);
  });
  return m;
}

function fotografia() {
  const attivo = document.activeElement;
  const fuoco = attivo && attivo !== document.body ? chiaveDi(attivo) : null;
  const selezione = fuoco && attivo.matches && attivo.matches(CAMPI) && typeof attivo.selectionStart === 'number'
    ? { da: attivo.selectionStart, a: attivo.selectionEnd, verso: attivo.selectionDirection } : null;
  const valori = new Map();
  mappa(CAMPI).forEach((el, k) => {
    if (el.type === 'checkbox' || el.type === 'radio') valori.set(k, { spunta: el.checked });
    else valori.set(k, { valore: el.value });
  });
  const aperti = new Map();
  mappa('details').forEach((el, k) => aperti.set(k, el.open));
  const scorrimenti = new Map();
  mappa(SCORREVOLI).forEach((el, k) => scorrimenti.set(k, [el.scrollLeft, el.scrollTop]));
  return { riferimento: fuoco ? attivo : null, fuoco, selezione, valori, aperti, scorrimenti, finestra: [window.scrollX, window.scrollY] };
}

function ripristina(prima) {
  const dopo = mappa(CAMPI);
  prima.valori.forEach((v, k) => {
    const el = dopo.get(k);
    if (!el) return;
    if ('spunta' in v) { if (el.checked !== v.spunta) el.checked = v.spunta; }
    else if (el.value !== v.valore) el.value = v.valore;
  });
  mappa('details').forEach((el, k) => {
    if (prima.aperti.has(k) && el.open !== prima.aperti.get(k)) el.open = prima.aperti.get(k);
  });
  mappa(SCORREVOLI).forEach((el, k) => {
    const s = prima.scorrimenti.get(k);
    if (s && (el.scrollLeft !== s[0] || el.scrollTop !== s[1])) { el.scrollLeft = s[0]; el.scrollTop = s[1]; }
  });
  if (prima.fuoco) {
    // Se il nodo col fuoco e' ancora lui E porta ancora la stessa chiave, non si tocca nulla. Un
    // nodo che ha la stessa posizione ma un'altra chiave e' un'altra cosa (la struttura e'
    // posizionale): il fuoco segue la chiave.
    const ancoraLui = document.activeElement === prima.riferimento && chiaveDi(prima.riferimento) === prima.fuoco;
    const el = ancoraLui ? prima.riferimento : mappa(CON_CHIAVE).get(prima.fuoco);
    if (el && document.activeElement !== el) el.focus({ preventScroll: true });
    if (el && prima.selezione && typeof el.setSelectionRange === 'function' &&
        (el.selectionStart !== prima.selezione.da || el.selectionEnd !== prima.selezione.a)) {
      try { el.setSelectionRange(prima.selezione.da, prima.selezione.a, prima.selezione.verso || 'none'); } catch { /* tipo senza selezione */ }
    }
  }
  if (window.scrollX !== prima.finestra[0] || window.scrollY !== prima.finestra[1]) {
    window.scrollTo(prima.finestra[0], prima.finestra[1]);
  }
}

// Il fuoco «sospeso» fra una resa e l'altra (TSK-1174, gemello di TSK-1152). Un elemento col
// fuoco puo' uscire dal DOM per UNA resa e tornare alla successiva come nodo nuovo: dopo un
// riavvio del server il primo stato porta un riquadro provvisorio («lettura in corso»), e la
// regione che scorre torna solo con la lettura vera. Alla resa N il fuoco cade su BODY e la
// fotografia della N+1 non ha piu' nulla da ripristinare. La chiave resta qui finche' l'elemento
// torna; si lascia andare se la persona agisce (un clic, o il fuoco che va altrove).
let sospeso = null;
const senzaFuoco = () => !document.activeElement || document.activeElement === document.body;
document.addEventListener('pointerdown', () => { sospeso = null; }, true);

export function conserva(ridisegna) {
  const prima = fotografia();
  if (!prima.fuoco && sospeso && senzaFuoco()) prima.fuoco = sospeso;
  try {
    return ridisegna();
  } finally {
    ripristina(prima);
    sospeso = prima.fuoco && senzaFuoco() ? prima.fuoco : null;
  }
}
