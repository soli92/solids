// Le parole di «Valori letti» (settore Stato dei dati). I valori arrivano dal server con i nomi
// dei propri dati (stati dei file, livelli, voci di configurazione, termini di git): qui diventano
// parole della plancia, solo nel testo mostrato. Le chiavi e i valori dell'API non cambiano.
//
// L'elenco e' ordinato: le frasi intere prima delle parole. Il maiuscolo dei livelli si cerca
// com'e' scritto (ERRORE, AVVISO, INFO) e le altre voci senza badare alle maiuscole.

export const TABELLA = [
  [/\bReport PM del coordinamento\b/g, 'Rapporto sul coordinamento'],
  [/\bcalcolato dal motore\b/gi, 'calcolato dal programma di coordinamento'],
  [/\bdalla verifica L0\b/gi, 'dal controllo di base'],
  [/\bil kanban locale\b/gi, 'la lavagna locale dei compiti'],
  [/\bnel kanban\b/gi, 'nella lavagna dei compiti'],
  [/\bdei task dello sprint\b/gi, 'delle attività dello sprint'],
  [/\bdei task\b/gi, 'delle attività'],
  [/\bvoci di config non allineate\b/gi, 'voci di configurazione non allineate'],
  [/\bfile del kanban non committati\b/gi, 'file delle attività non ancora salvati'],
  [/\bcommit non pushati\b/gi, 'modifiche salvate ma non pubblicate'],
  [/\bcommit misurato\b/gi, 'versione misurata'],
  [/\bverifica L0\b/gi, 'controllo di base'],
  [/\bworking tree \(anche non committato\)/gi, 'copia di lavoro, anche con modifiche non salvate'],
  [/\bTSK illeggibili\b/g, 'attività illeggibili'],
  [/\bTask per stato\b/g, 'Attività per stato'],
  [/^fonte$/gi, 'origine della misura'],
  [/^task$/gi, 'attività'],
  [/^in_corso$/, 'in corso'],
  [/^senza_notizie$/, 'senza notizie'],
  [/^uuid$/, 'Sessione'],
  [/^agent$/, 'Agente'],
  [/^domain$/, 'Area'],
  [/^started_at$/, 'Inizio'],
  [/^ttl_min$/, 'Scade dopo (min)'],
  [/^operator$/, 'Operatore'],
  [/^kind$/, 'Tipo'],
  [/^age_minutes$/, 'Aperta da (min)'],
  [/\bsuperseded\b/gi, 'superati'],
  [/\bfatti\b/gi, 'completati'],
  [/\bERRORE\b/g, 'errori'],
  [/\bAVVISO\b/g, 'avvisi'],
  [/\bINFO\b/g, 'informazioni'],
  [/\bkanban\b/gi, 'lavagna dei compiti'],
  [/\btask\b/gi, 'attività'],
];

// Il singolare dell'unita' di un elenco: «1 sessione», mai «1 sessioni». Se il server lo dichiara, vale il suo.
const SINGOLARI = { sessioni: 'sessione', 'sub-agenti': 'sub-agente', agenti: 'agente' };

export function inFrase(testo, tabella = TABELLA) {
  if (typeof testo !== 'string') return testo;
  return tabella.reduce((t, [modello, nuovo]) => t.replace(modello, nuovo), testo);
}

function inValore(v, tabella) {
  if (typeof v === 'string') return inFrase(v, tabella);
  if (Array.isArray(v)) return v.map((x) => inValore(x, tabella));
  if (v && typeof v === 'object') {
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [inFrase(k, tabella), inValore(x, tabella)]));
  }
  return v;
}

// Il testo di «Cosa mostra» di una fonte, nelle parole della plancia.
export const inDescrizione = (testo, tabella = TABELLA) => inFrase(testo, tabella);

// La stessa lettura con etichetta, unita' e valore nelle parole della plancia.
export function inParole(lettura, tabella = TABELLA) {
  const singolare = SINGOLARI[lettura.unit];
  const detail = singolare && !(lettura.detail && lettura.detail.singolare)
    ? { ...lettura.detail, singolare } : lettura.detail;
  return { ...lettura, detail, label: inFrase(lettura.label, tabella), unit: inFrase(lettura.unit, tabella),
           value: inValore(lettura.value, tabella) };
}
