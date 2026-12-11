// Pure rules of the report: severity is never flattened, stale readings carry their warning, negatives carry
// their scope, the running-agents count says what it cannot see, and `info` is the declared default level.
//
// No DOM, no network, no clock: they take the payload of `GET /api/fatti` (and, where needed, the agent counts)
// and return descriptors, plain objects and strings. The markup is made elsewhere. No rule recomputes the
// severity of a fact: it respects it, even when the reading is the one that declares it.
// Imports are relative and extensionless so the module can also be run by Node as it is.

import type { Descriptor, Fact, FactsPayload, RuleContext } from "./types";

// ---- fixed phrases ----------------------------------------------------------------------

export const INFO_DEFAULT_PHRASE = "Un fatto senza etichetta di gravità è di livello info: è il livello di partenza.";
/** What «Informazioni: N» counts (like Errori and Avvisi): the value the sources declare, one for every other fact. */
export const INFO_COUNT_PHRASE =
  "Il numero «Informazioni» somma i valori che le fonti dichiarano e conta uno per ogni altro fatto: " +
  "non è il numero delle righe.";
export const INFO_NOTE = `${INFO_DEFAULT_PHRASE} ${INFO_COUNT_PHRASE}`;
export const AGENTS_SCOPE =
  "lanci meno terminati, letti dal registro degli eventi di questa factory " +
  "(non vede altre sessioni né i loro gate)";
export const NEGATIVE_SCOPE_PREFIX = "perimetro: ";
export const NEGATIVE_SCOPE_SUFFIX = " non vede altre sessioni né i loro gate";
export const PARTIAL_COUNT = "conteggio parziale";
export const UNOBSERVABLE_SIGNALS = "Segnalazioni: non osservabili finché la fonte non è leggibile";
export const DEPARTMENT_UNOBSERVABLE = "in corso: non osservabile";
export const AGENTS_UNOBSERVABLE = "Agenti in corso: non osservabile";
export const NO_SIGNALS = "Segnalazioni (avviso, errore, fonte guasta): nessuna";
/** Status of a fact whose capability is switched off by configuration: a choice, not a fault (TSK-1369). */
export const DISABLED_STATUS = "spenta";
/** What «Capability spente: N» counts: never a signal, never among the broken sources. */
export const DISABLED_NOTE = "Una capability spenta nella configurazione è una scelta, non un guasto: non conta tra le fonti guaste.";
export const MAX_SEVERITY_LABEL = "Gravità massima tra i fatti letti";
export const LEVEL_LABELS: Readonly<Record<string, string>> = Object.freeze({
  avviso: "Avvisi",
  errore: "Errori",
  non_osservabile: "Fonti guaste",
  info: "Informazioni",
  spenta: "Capability spente",
});
export const SEVERITY_WORD: Readonly<Record<string, string>> = Object.freeze({
  info: "",
  avviso: "avviso",
  errore: "errore",
  non_osservabile: "fonte guasta",
});
const SCALE = ["info", "avviso", "errore"];

// ---- common pieces ----------------------------------------------------------------------

const facts = (payload: FactsPayload | null | undefined): Fact[] => payload?.facts ?? [];

/** The scope phrase that goes with a negative (no signals, zero events...). */
export function negativeScope(fact: Fact | undefined): string {
  const source = fact?.scope?.source;
  const read = source ? `letto da ${source},` : "letto dalla fonte dichiarata,";
  return `${NEGATIVE_SCOPE_PREFIX}${read}${NEGATIVE_SCOPE_SUFFIX}`;
}

/** Whether a fact is a capability switched off by configuration. */
export const isDisabled = (fact: { status?: string | null } | undefined): boolean => fact?.status === DISABLED_STATUS;

/** Severity word of a fact: empty for `info` (zero «info» labels); «spenta» for a switched-off capability, never «fonte guasta». */
export function severityWord(fact: { severity?: string | null; status?: string | null } | undefined): string {
  if (isDisabled(fact)) return DISABLED_STATUS;
  return SEVERITY_WORD[fact?.severity ?? ""] || "";
}

/** `info` sits in a closed block when grouped by severity. */
export const inClosedBlock = (fact: Fact | undefined): boolean => Boolean(fact) && fact?.severity === "info";

/** Whether the source of the agent counts is unreadable: decided by the caller, who knows which source feeds them. */
export const sourceUnreadable = (ctx: RuleContext | undefined): boolean => ctx?.unreadable === true;

/** Ids of the facts whose source is broken: off the scale, never a level. A switched-off capability is not one. */
export const unobservableIds = (payload: FactsPayload | null | undefined): string[] =>
  facts(payload)
    .filter((f) => f.severity === "non_osservabile" && !isDisabled(f))
    .map((f) => f.id);

/** Ids of the facts whose capability is switched off by configuration: counted apart from the broken sources. */
export const disabledIds = (payload: FactsPayload | null | undefined): string[] =>
  facts(payload)
    .filter(isDisabled)
    .map((f) => f.id);

/** Warning of a count that depends on stale sources: the oldest fact's, verbatim, plus «conteggio parziale». */
export function countWarning(payload: FactsPayload | null | undefined): string | null {
  const stale = facts(payload).filter((f) => f.stale);
  if (!stale.length) return null;
  const worst = stale.reduce((a, b) => ((b.stale?.minutes ?? 0) > (a.stale?.minutes ?? 0) ? b : a));
  return `${worst.stale?.warning} · ${PARTIAL_COUNT}`;
}

function unobservableDescriptor(id: string, text: string, ids: string[]): Descriptor {
  return {
    id,
    aggregate: true,
    state: "non_osservabile",
    severity: "non_osservabile",
    count: null,
    text,
    warning: null,
    negative: false,
    scope: null,
    unobservableSources: ids,
  };
}

function count(payload: FactsPayload, descr: Descriptor): Descriptor {
  const d: Descriptor = { aggregate: true, warning: countWarning(payload), ...descr };
  if (d.negative && !d.scope) d.scope = AGENTS_SCOPE;
  return d;
}

// ---- G1: signals per level, maximum severity --------------------------------------------

/** What a level fact weighs in a count: the anomalies the quality source carries, one for every other fact. */
const weight = (f: Fact): number => (f.level && Number.isInteger(f.value) ? (f.value as number) : 1);

/**
 * One descriptor per level (Avvisi, Errori, Fonti guaste), never a total. A negative (count zero) does not count
 * in the level. A source that is not observable does not cancel the counts read from the others: it makes them
 * partial and carries its ids. No fact read: a single «non osservabili» descriptor.
 */
export function signalsPerLevel(payload: FactsPayload): Descriptor[] {
  const all = facts(payload);
  const broken = unobservableIds(payload);
  if (!all.some((f) => f.status === "letto")) {
    return [unobservableDescriptor("g-seg", UNOBSERVABLE_SIGNALS, broken)];
  }
  const stale = countWarning(payload);
  const partial = broken.length ? `${PARTIAL_COUNT}: fonti non osservabili ${broken.join(", ")}` : null;
  const warning = [stale, partial].filter(Boolean).join(" · ") || null;
  const out: Descriptor[] = [];
  for (const level of ["avviso", "errore"]) {
    const read = all.filter((f) => f.severity === level && !f.negative);
    if (!read.length) continue;
    const n = read.reduce((t, f) => t + weight(f), 0);
    out.push({
      id: `g-seg-${level}`,
      aggregate: true,
      level,
      severity: level,
      count: n,
      ids: read.map((f) => f.id),
      text: `${LEVEL_LABELS[level]}: ${n}`,
      warning,
      partial: Boolean(warning),
      unobservableSources: broken,
      negative: false,
      scope: null,
    });
  }
  if (broken.length) {
    out.push({
      id: "g-seg-non_osservabile",
      aggregate: true,
      level: "non_osservabile",
      severity: "non_osservabile",
      count: broken.length,
      ids: broken,
      text: `${LEVEL_LABELS.non_osservabile}: ${broken.length}`,
      warning: stale,
      partial: false,
      unobservableSources: broken,
      negative: false,
      scope: null,
    });
  }
  if (!out.length) {
    out.push({
      id: "g-seg-0",
      aggregate: true,
      level: "*",
      severity: null,
      count: 0,
      ids: [],
      text: NO_SIGNALS,
      warning,
      partial: Boolean(warning),
      unobservableSources: broken,
      negative: true,
      scope: negativeScope(all.find((f) => f.negative)),
    });
  }
  return out;
}

/**
 * «Informazioni: N»: the facts read at level `info`, counted like the other levels (a negative does not count).
 * It is not a signal, so it sits outside `signalsPerLevel`: «no signals» stays true even with information.
 * No information: no descriptor.
 */
export function information(payload: FactsPayload): Descriptor | null {
  const info = facts(payload).filter((f) => f.severity === "info" && !f.negative);
  if (!info.length) return null;
  const n = info.reduce((t, f) => t + weight(f), 0);
  return {
    id: "g-seg-info",
    aggregate: true,
    level: "info",
    severity: "info",
    count: n,
    ids: info.map((f) => f.id),
    text: `${LEVEL_LABELS.info}: ${n}`,
    warning: countWarning(payload),
    partial: false,
    unobservableSources: unobservableIds(payload),
    negative: false,
    scope: null,
  };
}

/**
 * «Capability spente: N»: the facts whose capability is switched off by configuration. Not a signal and not a
 * broken source (TSK-1369, maintainer decision of 2026-12-10): it sits outside `signalsPerLevel`, like the
 * information. None switched off: no descriptor.
 */
export function disabledCapabilities(payload: FactsPayload): Descriptor | null {
  const ids = disabledIds(payload);
  if (!ids.length) return null;
  return {
    id: "g-seg-spenta",
    aggregate: true,
    level: DISABLED_STATUS,
    severity: null,
    count: ids.length,
    ids,
    text: `${LEVEL_LABELS.spenta}: ${ids.length}`,
    warning: null,
    partial: false,
    unobservableSources: unobservableIds(payload),
    negative: false,
    scope: null,
  };
}

/** The counts per level as the page draws them: the signals, the information and the switched-off capabilities. */
export function countsPerLevel(payload: FactsPayload): Descriptor[] {
  const info = information(payload);
  const off = disabledCapabilities(payload);
  return [...signalsPerLevel(payload), ...(info ? [info] : []), ...(off ? [off] : [])];
}

/**
 * `g-max`: the highest level on the info/avviso/errore scale among the facts read that are not negative, the one
 * the facts declare (coherent with `payload.max_severity`). Sources that are not observable stay apart, never in
 * place of the level. At `info` it carries the scope.
 */
export function maxSeverity(payload: FactsPayload): Descriptor {
  const read = facts(payload).filter((f) => !f.negative && SCALE.includes(f.severity));
  const g = read.reduce((m, f) => (SCALE.indexOf(f.severity) > SCALE.indexOf(m) ? f.severity : m), "info");
  const info = g === "info";
  return {
    id: "g-max",
    aggregate: true,
    severity: g,
    text: `${MAX_SEVERITY_LABEL}: ${g}`,
    ids: read.filter((f) => f.severity === g).map((f) => f.id),
    unobservableSources: unobservableIds(payload),
    warning: countWarning(payload),
    negative: info,
    scope: info ? negativeScope(facts(payload).find((f) => f.negative)) : null,
  };
}

// ---- G4/G5/G6: running agents and departments --------------------------------------------

/** `n`: number of agents running (launches minus finished), given by whoever knows it. Unreadable: «non osservabile», never 0. */
export function agentsRunning(payload: FactsPayload, n: number | null | undefined, ctx?: RuleContext): Descriptor {
  if (sourceUnreadable(ctx) || n === null || n === undefined) {
    return { ...unobservableDescriptor("g-run", AGENTS_UNOBSERVABLE, []), scope: AGENTS_SCOPE };
  }
  return count(payload, {
    id: "g-run",
    count: n,
    text: `Agenti in corso: ${n}`,
    severity: null,
    negative: n === 0,
    scope: AGENTS_SCOPE,
  });
}

export interface Department {
  id: string;
  name: string;
  n: number | null;
}

/** Unreadable source: «in corso: non osservabile», never 0. */
export function departmentRunning(payload: FactsPayload, department: Department, ctx?: RuleContext): Descriptor {
  const id = `d-${department.id}`;
  if (sourceUnreadable(ctx) || department.n === null || department.n === undefined) {
    return unobservableDescriptor(id, `${department.name}: ${DEPARTMENT_UNOBSERVABLE}`, []);
  }
  return count(payload, {
    id,
    count: department.n,
    text: `Agenti in corso in ${department.name}: ${department.n}`,
    severity: null,
    negative: department.n === 0,
    scope: department.n === 0 ? AGENTS_SCOPE : null,
  });
}

/** «Reparti senza agenti in corso»: a negative, with the scope. Unreadable: no list. */
export function departmentsWithoutAgents(
  payload: FactsPayload,
  departments: Department[],
  ctx?: RuleContext,
): Descriptor | null {
  if (sourceUnreadable(ctx)) {
    return unobservableDescriptor("g-zero", `Reparti senza agenti in corso: ${DEPARTMENT_UNOBSERVABLE}`, []);
  }
  const zero = departments.filter((r) => r.n === 0);
  if (!zero.length) return null;
  return count(payload, {
    id: "g-zero",
    count: zero.length,
    ids: zero.map((r) => r.id),
    severity: null,
    text: `Reparti senza agenti in corso: ${zero.map((r) => r.name).join(", ")}`,
    negative: true,
    scope: AGENTS_SCOPE,
  });
}

// ---- a single fact, by severity (G7) ----------------------------------------------------

export interface FactDescriptor {
  id: string;
  text: string;
  severity: string;
  word: string;
  warning: string | null;
  negative: boolean;
  scope: string | null;
  unobservable: boolean;
  value: unknown;
}

export function factDescriptor(f: Fact): FactDescriptor {
  return {
    id: f.id,
    text: f.text,
    severity: f.severity,
    word: severityWord(f),
    warning: f.stale ? f.stale.warning : null,
    negative: Boolean(f.negative),
    scope: f.negative ? negativeScope(f) : null,
    unobservable: f.severity === "non_osservabile" && !isDisabled(f),
    value: f.value === undefined ? null : f.value,
  };
}

/**
 * Grouping «by severity»: the levels above info in plain sight (highest first), the `info` facts in a closed
 * block, the switched-off capabilities in a closed block of their own. A negative is not in the level it names.
 */
export function bySeverity(payload: FactsPayload) {
  const levels: { severity: string; word: string; facts: FactDescriptor[] }[] = [];
  for (const g of ["non_osservabile", "errore", "avviso"]) {
    const l = facts(payload)
      .filter((f) => f.severity === g && !f.negative && !isDisabled(f))
      .map(factDescriptor);
    if (l.length) levels.push({ severity: g, word: SEVERITY_WORD[g], facts: l });
  }
  const info = facts(payload).filter((f) => inClosedBlock(f) || (f.negative && f.severity === "info"));
  const off = facts(payload).filter(isDisabled);
  return {
    levels,
    info: { open: false, note: INFO_DEFAULT_PHRASE, facts: info.map(factDescriptor) },
    disabled: { open: false, note: DISABLED_NOTE, facts: off.map(factDescriptor) },
  };
}

/** The whole report as descriptors, in the order the page uses them. */
export function reportDescriptors(
  payload: FactsPayload,
  ctx?: RuleContext & { departments?: Department[] },
): (Descriptor | FactDescriptor)[] {
  const c = ctx ?? {};
  const departments = c.departments ?? [];
  const out: (Descriptor | FactDescriptor)[] = [maxSeverity(payload), ...countsPerLevel(payload), agentsRunning(payload, c.agents, c)];
  const zero = departmentsWithoutAgents(payload, departments, c);
  if (zero) out.push(zero);
  departments.forEach((r) => out.push(departmentRunning(payload, r, c)));
  facts(payload).forEach((f) => out.push(factDescriptor(f)));
  return out;
}
