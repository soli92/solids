import type { ValueReading } from "./types";

/**
 * The words of «Valori letti». The values come from the server with the names of their own data (file states,
 * levels, configuration entries, git terms); here they become words of the console, in the shown text only.
 * Whole phrases come before single words. Upper case levels are matched as written, the rest ignores case.
 */
const TABLE: Array<[RegExp, string]> = [
  [/\bReport PM del coordinamento\b/g, "Rapporto sul coordinamento"],
  [/\bcalcolato dal motore\b/gi, "calcolato dal programma di coordinamento"],
  [/\bdalla verifica L0\b/gi, "dal controllo di base"],
  [/\bil kanban locale\b/gi, "la lavagna locale dei compiti"],
  [/\bnel kanban\b/gi, "nella lavagna dei compiti"],
  [/\bdei task dello sprint\b/gi, "delle attività dello sprint"],
  [/\bdei task\b/gi, "delle attività"],
  [/\bvoci di config non allineate\b/gi, "voci di configurazione non allineate"],
  [/\bfile del kanban non committati\b/gi, "file delle attività non ancora salvati"],
  [/\bcommit non pushati\b/gi, "modifiche salvate ma non pubblicate"],
  [/\bcommit misurato\b/gi, "versione misurata"],
  [/\bverifica L0\b/gi, "controllo di base"],
  [/\bworking tree \(anche non committato\)/gi, "copia di lavoro, anche con modifiche non salvate"],
  [/\bTSK illeggibili\b/g, "attività illeggibili"],
  [/\bTask per stato\b/g, "Attività per stato"],
  [/^fonte$/gi, "origine della misura"],
  [/^task$/gi, "attività"],
  [/^in_corso$/, "in corso"],
  [/^senza_notizie$/, "senza notizie"],
  [/^uuid$/, "Sessione"],
  [/^agent$/, "Agente"],
  [/^domain$/, "Area"],
  [/^started_at$/, "Inizio"],
  [/^ttl_min$/, "Scade dopo (min)"],
  [/^operator$/, "Operatore"],
  [/^kind$/, "Tipo"],
  [/^age_minutes$/, "Aperta da (min)"],
  [/\bsuperseded\b/gi, "superati"],
  [/\bfatti\b/gi, "completati"],
  [/\bERRORE\b/g, "errori"],
  [/\bAVVISO\b/g, "avvisi"],
  [/\bINFO\b/g, "informazioni"],
  [/\bkanban\b/gi, "lavagna dei compiti"],
  [/\btask\b/gi, "attività"],
];

/** The singular of the unit of a list: «1 sessione», never «1 sessioni». The server's own singular wins. */
const SINGULARS: Record<string, string> = { sessioni: "sessione", "sub-agenti": "sub-agente", agenti: "agente" };

/** Column labels of the tables of values: technical keys become words; a key not listed stays as it is. */
export const COLUMNS: Record<string, string> = {
  task_id: "Attività", agent: "Agente", session: "Sessione", status: "Stato", start_ts: "Inizio", end_ts: "Fine",
  seconds: "Durata (s)", silence_seconds: "Senza notizie da (s)", readings: "Pagine lette", goal: "obiettivo",
  progress: "avanzamento", deadline: "scadenza", warnings: "avvisi", epic: "epica", facts: "fatti", level: "livello",
  warning: "avviso", at: "quando", type: "tipo", tool: "strumento", target: "su",
};

export function inSentence(text: string | null | undefined): string {
  if (typeof text !== "string") return text ?? "";
  return TABLE.reduce((t, [pattern, next]) => t.replace(pattern, next), text);
}

function inValue(value: unknown): unknown {
  if (typeof value === "string") return inSentence(value);
  if (Array.isArray(value)) return value.map(inValue);
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [inSentence(k), inValue(v)]));
  }
  return value;
}

/** The same reading with label, unit and value in the words of the console. */
export function inWords(reading: ValueReading): ValueReading {
  const singular = reading.unit ? SINGULARS[reading.unit] : undefined;
  const detail = singular && !reading.detail?.singular ? { ...reading.detail, singular } : reading.detail;
  return { ...reading, detail, label: inSentence(reading.label), unit: inSentence(reading.unit), value: inValue(reading.value) };
}
