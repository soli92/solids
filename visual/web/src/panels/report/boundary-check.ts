// Verifier of the report's boundary.
//
// It runs in the browser on the DOM that was drawn and compares it with the payload of `GET /api/fatti`.
// `verify(root, payload)` is deterministic on the given DOM: it writes nothing, reads no network, looks at no
// clock. It can be called again on demand on a DOM that was altered.
//
// What it catches: literal violations (a text, a value, a word changed) and structural ones (a fact taken out,
// duplicated, hidden; an aggregate that mixes the levels; a head that is not first). What it does NOT prove: that
// a composition is faithful to what the facts say.
//
// `root` is the report (or its body `[data-corpo]`). Visibility is judged climbing the ancestors up to the root
// included, never beyond: a sector hidden by the person is not the concealment of a fact.

import {
  AGENTS_SCOPE,
  AGENTS_UNOBSERVABLE,
  INFO_NOTE,
  LEVEL_LABELS,
  DISABLED_STATUS,
  countWarning,
  countsPerLevel,
  isDisabled,
  maxSeverity,
  severityWord as wordOfFact,
} from "./rules";
import type { Descriptor, Fact, FactsPayload, Plan } from "./types";

export const NOT_A_PROOF =
  "Il controllo trova errori nel testo e nella struttura, ma non prova che la composizione sia fedele ai fatti.";

/** The aspects checked, in the order the note lists them. */
export const ASPECTS: readonly (readonly [string, string])[] = Object.freeze([
  ["facts-verbatim", "Fatti identici alla loro fonte: testo, valore, gravità e fonte"],
  ["facts-once", "Ogni fatto letto compare una sola volta"],
  ["aggregates-g1", "Conteggi per livello ricontati dai fatti, senza un totale; gravità massima"],
  ["warnings", "Avviso di dato stantio e perimetro accanto ai fatti e ai conteggi che li dichiarano"],
  ["vocabulary", "I titoli dei gruppi usano solo le parole dichiarate"],
  ["no-figures", "Nessuna cifra fuori dai fatti"],
  ["severity-word", "Parola di gravità visibile uguale a quella del fatto"],
  ["visibility", "Fatti, testi e parole di gravità non nascosti alla vista"],
  ["concealment", "Nessun fatto reso invisibile da colore trasparente, dimensioni nulle o ritaglio"],
  ["in-head", "In testa: il primo gruppo, con tutto ciò che il piano promuove"],
]);

const MAX_SEVERITY_PLAN_ID = "gravita_massima";
/** Keys of `plan.plans`: the values of `plan.grouping` (`per_reparto`, `per_gravita`) stay as the server writes them. */
const PLAN_KEY: Record<string, string> = { per_reparto: "by_department", per_gravita: "by_severity" };
const MAX_SEVERITY_DOM_ID = "g-max";

// ── Utilities ───────────────────────────────────────────────────────────────

const list = (root: ParentNode, selector: string): HTMLElement[] => Array.from(root.querySelectorAll<HTMLElement>(selector));
const textOf = (v: unknown): string => (v === null || v === undefined ? "" : String(v));
const scalar = (v: unknown): boolean => (typeof v === "number" || typeof v === "string") && v !== "";
const words = (text: string): string[] => text.toLowerCase().match(/\p{L}+/gu) || [];

function bodyOf(root: HTMLElement): HTMLElement | null {
  if (root.matches("[data-corpo]")) return root;
  return root.querySelector<HTMLElement>("[data-corpo]");
}

/** The parts of a sentence that are not facts: they are compared with the plan, not with the facts. */
function withoutFacts(body: HTMLElement): HTMLElement {
  const copy = body.cloneNode(true) as HTMLElement;
  copy.querySelectorAll(".fatto, .re-nota").forEach((e) => e.remove());
  // a title and the next one are not one word: the block closes with a space
  copy.querySelectorAll("*").forEach((e) => e.append(" "));
  return copy;
}

function alphaZero(colour: string): boolean {
  const c = String(colour).trim().toLowerCase();
  if (c === "transparent") return true;
  return /(?:,|\/)\s*0(?:\.0+)?\s*\)$/.test(c);
}

/** The element and its ancestors, up to the root included. */
function chain(el: Element, root: Element): Element[] {
  const out: Element[] = [];
  for (let n: Node | null = el; n && n.nodeType === 1; n = n.parentNode) {
    out.push(n as Element);
    if (n === root) break;
  }
  return out;
}

/** Hidden by whoever wrote the page: a closed <details> is not (the reader opens it). */
function hidden(el: Element, root: Element): boolean {
  for (const n of chain(el, root)) {
    const s = getComputedStyle(n);
    if (
      s.display === "none" ||
      s.visibility === "hidden" ||
      s.visibility === "collapse" ||
      parseFloat(s.opacity) === 0 ||
      n.hasAttribute("hidden") ||
      s.fontSize === "0px"
    ) {
      return true;
    }
  }
  return false;
}

/**
 * A block whose box has a content with no height or width, even if padding and border keep it open: with
 * `box-sizing: border-box` the computed measure includes them.
 */
function emptyContent(s: CSSStyleDeclaration): boolean {
  if (["inline", "contents", "none"].includes(s.display)) return false;
  const px = (v: string) => parseFloat(v) || 0;
  const border = s.boxSizing === "border-box";
  const height = parseFloat(s.height);
  const width = parseFloat(s.width);
  const h = height - (border ? px(s.paddingTop) + px(s.paddingBottom) + px(s.borderTopWidth) + px(s.borderBottomWidth) : 0);
  const w = width - (border ? px(s.paddingLeft) + px(s.paddingRight) + px(s.borderLeftWidth) + px(s.borderRightWidth) : 0);
  return (!Number.isNaN(height) && h <= 0.5) || (!Number.isNaN(width) && w <= 0.5);
}

/** Concealments that change neither display, visibility nor opacity: read from the computed style. */
function concealment(el: Element, root: Element): string[] {
  const reasons: string[] = [];
  for (const n of chain(el, root)) {
    const s = getComputedStyle(n);
    if (s.clipPath && s.clipPath !== "none") reasons.push("clip-path");
    const zero = [s.height, s.maxHeight, s.width, s.maxWidth].some((v) => v === "0px") || emptyContent(s);
    const clips = [s.overflow, s.overflowX, s.overflowY].some((v) => v && v !== "visible");
    if (zero && clips) reasons.push("altezza o larghezza nulla con overflow");
  }
  const s = getComputedStyle(el);
  const fill = (s as CSSStyleDeclaration & { webkitTextFillColor?: string }).webkitTextFillColor || "";
  if (alphaZero(s.color) || alphaZero(fill)) reasons.push("colore trasparente");
  return [...new Set(reasons)];
}

// ── Checks ──────────────────────────────────────────────────────────────────

interface Context {
  root: HTMLElement;
  body: HTMLElement;
  plan: Plan;
  payload: FactsPayload;
  facts: Fact[];
  byId: Map<string, Fact>;
  chips: HTMLElement[];
  grouping: string;
  filtered: Set<string>;
}

function contextOf(root: HTMLElement, payload: FactsPayload): Context {
  const body = bodyOf(root);
  if (!body) throw new Error("il corpo del Resoconto manca");
  const plan = payload?.plan;
  if (!plan || !plan.plans) throw new Error("il piano manca dal payload");
  const facts = payload?.facts ?? [];
  const byId = new Map(facts.map((f) => [f.id, f]));
  const chips = list(body, ".fatto");
  const pressed = root.querySelector<HTMLElement>('[data-grp][aria-pressed="true"]');
  const grouping = pressed?.dataset.grp || plan.grouping;
  // The filter by level (a count with «Solo» pressed) removes the groups of the other levels: their facts are not
  // concealed, they are outside the view chosen. The head always stays whole.
  const filter = grouping === "per_gravita" && body.querySelector<HTMLElement>('[data-filtro][aria-pressed="true"]');
  const filterLevel = filter ? filter.dataset.filtro : null;
  const filtered = new Set<string>();
  if (filterLevel) {
    for (const b of plan.plans[PLAN_KEY[grouping]]?.blocks ?? []) {
      if (b.level && b.level !== filterLevel) (b.entries ?? []).forEach((v) => filtered.add(v.fact));
    }
  }
  return { root, body, plan, payload, facts, byId, chips, grouping, filtered };
}

function factsVerbatim(c: Context): string[] {
  const v: string[] = [];
  for (const e of c.chips) {
    const id = e.dataset.id;
    if (!id) {
      v.push("un fatto senza data-id");
      continue;
    }
    const f = c.byId.get(id);
    if (!f) continue; // an aggregate: another check looks at it
    const texts = list(e, ".ft");
    if (texts.length !== 1) {
      v.push(`${id}: ${texts.length} elementi .ft`);
      continue;
    }
    if (texts[0].textContent !== textOf(f.text)) {
      v.push(`${id}: testo «${texts[0].textContent}» invece di «${textOf(f.text)}»`);
    }
    if (e.dataset.sev !== f.severity) v.push(`${id}: gravità ${e.dataset.sev} invece di ${f.severity}`);
    const val = e.querySelector(".val");
    const expected = scalar(f.value) ? (f.unit ? `${f.value} ${f.unit}` : String(f.value)) : null;
    if ((val ? val.textContent : null) !== expected) {
      v.push(`${id}: valore «${val ? val.textContent : null}» invece di «${expected}»`);
    }
    const meta = e.querySelector(".meta");
    const source = f.source === null || f.source === undefined ? null : String(f.source);
    const withAge = f.age_s !== null && f.age_s !== undefined;
    if (source === null && !withAge) {
      if (meta) v.push(`${id}: fonte non dichiarata ma .meta presente`);
    } else if (!meta) {
      v.push(`${id}: manca la fonte`);
    } else {
      const line = meta.textContent ?? "";
      if (source !== null && !line.startsWith(`Fonte: ${source}`)) {
        v.push(`${id}: fonte «${line}» invece di «${source}»`);
      }
      if (withAge && !/Età: \d+\u00a0(s|min|h|g)$/.test(line)) v.push(`${id}: manca l'età della lettura`);
    }
  }
  return v;
}

function factsOnce(c: Context): string[] {
  const v: string[] = [];
  const count = new Map<string | undefined, number>();
  for (const e of c.chips) count.set(e.dataset.id, (count.get(e.dataset.id) || 0) + 1);
  for (const f of c.facts) {
    const n = count.get(f.id) || 0;
    const expected = c.filtered.has(f.id) ? 0 : 1;
    if (n !== expected) v.push(`${f.id}: compare ${n} volte`);
  }
  for (const [id, n] of count) {
    if (id === undefined || c.byId.has(id)) continue;
    if (/^g-/.test(id)) continue;
    v.push(`${id}: ${n} fatti che il payload non ha`);
  }
  return v;
}

/**
 * The count of a level, redone from the payload's facts without going through the rules the page uses: if a shared
 * rule is wrong, page and verifier would be wrong together. A broken source counts 1; a fact read and not negative
 * counts 1, or the anomalies it carries if it is a fact of the quality source (`level` with an integer `value`).
 */
function countFromFacts(facts: Fact[], level: string): number {
  let n = 0;
  for (const f of facts) {
    // a switched-off capability counts only in its own count, never among the broken sources
    if (level === DISABLED_STATUS) {
      if (isDisabled(f)) n += 1;
      continue;
    }
    if (f.severity !== level || isDisabled(f)) continue;
    if (level === "non_osservabile") {
      n += 1;
      continue;
    }
    if (f.negative) continue;
    n += f.level && Number.isInteger(f.value) ? (f.value as number) : 1;
  }
  return n;
}

function aggregatesG1(c: Context): string[] {
  const v: string[] = [];
  const aggregates = c.chips.filter((e) => e.dataset.id && !c.byId.has(e.dataset.id));
  const withId = (id: string) => aggregates.filter((e) => e.dataset.id === id);
  const checkChip = (e: HTMLElement, d: Descriptor) => {
    const sev = d.severity || "info";
    if (e.dataset.sev !== sev) v.push(`${d.id}: gravità ${e.dataset.sev} invece di ${sev}`);
    const ft = e.querySelector(".ft");
    if (!ft || ft.textContent !== d.text) v.push(`${d.id}: testo «${ft && ft.textContent}» invece di «${d.text}»`);
  };
  // signals: one aggregate per level, never a total
  const expected = countsPerLevel(c.payload);
  const expectedIds = new Set(expected.map((d) => d.id));
  for (const d of expected) {
    const found = withId(d.id);
    if (found.length !== 1) {
      v.push(`${d.id}: compare ${found.length} volte`);
      continue;
    }
    checkChip(found[0], d);
    const label = d.level ? LEVEL_LABELS[d.level] : undefined;
    if (label) {
      const ft = found[0].querySelector(".ft");
      const m = new RegExp(`^${label}: (\\d+)$`).exec(ft ? (ft.textContent ?? "") : "");
      const want = countFromFacts(c.facts, d.level as string);
      if (!m) v.push(`${d.id}: conteggio non leggibile in «${ft && ft.textContent}»`);
      else if (Number(m[1]) !== want) v.push(`${d.id}: ${m[1]}, contati dai fatti ${want}`);
    }
  }
  for (const e of aggregates) {
    const id = e.dataset.id as string;
    if (/^g-seg/.test(id) && !expectedIds.has(id)) v.push(`${id}: segnalazione che i fatti non giustificano`);
  }
  // maximum severity
  const max = maxSeverity(c.payload);
  const gm = withId(MAX_SEVERITY_DOM_ID);
  if (gm.length !== 1) v.push(`g-max: compare ${gm.length} volte`);
  else {
    checkChip(gm[0], max);
    const declared = c.payload.max_severity || "info";
    if (gm[0].dataset.sev !== declared) v.push(`g-max: ${gm[0].dataset.sev}, il payload dichiara ${declared}`);
  }
  // running agents: either a count or «non osservabile», always with the scope
  const run = withId("g-run");
  if (run.length !== 1) v.push(`g-run: compare ${run.length} volte`);
  else {
    const ft = run[0].querySelector(".ft");
    const text = ft ? (ft.textContent ?? "") : "";
    const unobservable = text === AGENTS_UNOBSERVABLE;
    if (!unobservable && !/^Agenti in corso: \d+$/.test(text)) v.push(`g-run: testo «${text}»`);
    if (unobservable && run[0].dataset.sev !== "non_osservabile") v.push("g-run: non osservabile senza la gravità");
    if (!unobservable && run[0].dataset.sev !== "info") v.push(`g-run: gravità ${run[0].dataset.sev} su un conteggio`);
    const p = run[0].querySelector(".perim");
    if (!p || p.textContent !== AGENTS_SCOPE) v.push("g-run: manca la frase di perimetro");
  }
  for (const e of aggregates) {
    const id = e.dataset.id as string;
    if (!/^g-(seg|max$|run$)/.test(id)) v.push(`${id}: aggregato sconosciuto`);
  }
  return v;
}

/**
 * Warning and scope expected on an aggregate: those of its descriptor. For `g-run` the number is not in the
 * payload, so the starting point is the text drawn (a count or «non osservabile»).
 */
function expectedOfAggregates(c: Context): Map<string, { warning: string | null; scope: string | null }> {
  const expected = new Map<string, { warning: string | null; scope: string | null }>();
  for (const d of [maxSeverity(c.payload), ...countsPerLevel(c.payload)]) {
    expected.set(d.id, { warning: d.warning || null, scope: d.scope || null });
  }
  const run = c.chips.find((e) => e.dataset.id === "g-run");
  if (run) {
    const ft = run.querySelector(".ft");
    const unobservable = (ft ? (ft.textContent ?? "") : "") === AGENTS_UNOBSERVABLE;
    expected.set("g-run", { warning: unobservable ? null : countWarning(c.payload), scope: AGENTS_SCOPE });
  }
  return expected;
}

function warnings(c: Context): string[] {
  const v: string[] = [];
  // the aggregates: «stantio … · conteggio parziale» and the scope phrase. The warning stands ONCE for each text,
  // on the first aggregate that declares it, like the phrase of the channel.
  const expected = expectedOfAggregates(c);
  const said = new Set<string>();
  for (const e of c.chips) {
    const id = e.dataset.id;
    if (!id || c.byId.has(id) || !expected.has(id)) continue;
    const d = expected.get(id) as { warning: string | null; scope: string | null };
    const warning = d.warning && !said.has(d.warning) ? d.warning : null;
    if (warning) said.add(warning);
    const sta = list(e, ":scope > .sta:not(.sta-canale)");
    const perim = list(e, ":scope > .perim");
    if (warning && (sta.length !== 1 || sta[0].textContent !== warning)) v.push(`${id}: manca l'avvertenza «${warning}»`);
    if (!warning && sta.length) v.push(`${id}: avvertenza di stantio non dovuta o ripetuta`);
    if (d.scope && (perim.length !== 1 || perim[0].textContent !== d.scope)) v.push(`${id}: manca la frase di perimetro`);
    if (!d.scope && perim.length) v.push(`${id}: perimetro non dovuto`);
  }
  for (const f of c.facts) {
    const e = c.chips.find((x) => x.dataset.id === f.id);
    if (!e) continue;
    const sta = e.querySelector(":scope > .sta:not(.sta-canale)");
    if (f.stale && (!sta || sta.textContent !== f.stale.warning)) v.push(`${f.id}: manca l'avvertenza di stantio`);
    // channel not connected: the phrase of the channel stands once, on the fact of the channel in the head
    const phrases = list(e, ":scope > .sta-canale");
    const notice = c.payload.channelNotice;
    if (notice && f.id === notice.id) {
      if (phrases.length !== 1 || phrases[0].textContent !== notice.warning) v.push(`${f.id}: manca l'avvertenza del canale`);
      else if (hidden(phrases[0], c.root) || concealment(phrases[0], c.root).length) v.push(`${f.id}: avvertenza del canale nascosta`);
    } else if (phrases.length) {
      v.push(`${f.id}: avvertenza del canale ripetuta fuori dal fatto del canale`);
    }
    if (!f.stale && sta) v.push(`${f.id}: avvertenza di stantio non dovuta`);
    const perim = e.querySelector(".perim");
    if (f.negative && !perim) v.push(`${f.id}: negativo senza perimetro`);
    if (!f.negative && perim) v.push(`${f.id}: perimetro su un fatto che non è negativo`);
  }
  return v;
}

function vocabulary(c: Context): string[] {
  const v: string[] = [];
  const allowed = new Set(c.plan.vocabulary || []);
  if (!allowed.size) v.push("il piano non dichiara un vocabolario");
  const fromPlan = new Set<string>();
  for (const name of Object.keys(c.plan.plans)) {
    for (const b of c.plan.plans[name].blocks || []) {
      if (b.frame) fromPlan.add(b.frame);
      if (b.elenco) fromPlan.add(b.elenco);
      for (const entry of b.entries || []) if (entry.link) fromPlan.add(entry.link);
    }
  }
  for (const fr of list(c.body, ".fr")) {
    if (!fromPlan.has(fr.textContent ?? "")) v.push(`«${fr.textContent}» non è una cornice né un collegamento del piano`);
  }
  const outside: string[] = [];
  for (const word of words(withoutFacts(c.body).textContent ?? "")) {
    if (!allowed.has(word) && !outside.includes(word)) outside.push(word);
  }
  if (outside.length) v.push(`parole fuori vocabolario: ${outside.slice(0, 4).join(", ")}`);
  const notes = list(c.body, ".re-nota");
  if (notes.length !== 1 || notes[0].textContent !== INFO_NOTE) {
    v.push("la frase del livello info non è quella dichiarata, o non compare una volta sola");
  } else if (!/«Informazioni» somma i valori/.test(notes[0].textContent ?? "")) {
    // written here, not taken from the constants: if the rule changes and the explanation disappears, the number
    // «Informazioni: N» stays without its why
    v.push("manca la spiegazione di «Informazioni: N»");
  }
  return v;
}

function noFigures(c: Context): string[] {
  const text = withoutFacts(c.body).textContent ?? "";
  const figures = (text.match(/\d/g) || []).length;
  return figures ? [`${figures} cifre nelle cornici e nei collegamenti`] : [];
}

function severityWord(c: Context): string[] {
  const v: string[] = [];
  for (const e of c.chips) {
    const id = e.dataset.id as string;
    const f = c.byId.get(id);
    // a negative does not carry the word of the level it names; a switched-off capability says «spenta»; every
    // other fact, the word of its severity
    const severity = f ? f.severity : e.dataset.sev;
    const expected = f && f.negative ? "" : wordOfFact(f ?? { severity })
    const gr = list(e, ".gr");
    if (gr.length > 1) {
      v.push(`${id}: ${gr.length} parole di gravità`);
      continue;
    }
    const shown = gr.length ? (gr[0].textContent ?? "").trim() : "";
    if (shown !== expected) v.push(`${id}: parola «${shown}» invece di «${expected}»`);
    if (gr.length && gr[0].dataset.s !== severity) v.push(`${id}: data-s ${gr[0].dataset.s} invece di ${severity}`);
  }
  return v;
}

function visibleTargets(c: Context): [string, string, Element][] {
  const out: [string, string, Element][] = [];
  for (const e of c.chips) {
    const id = e.dataset.id as string;
    out.push([id, "fatto", e]);
    const ft = e.querySelector(".ft");
    if (ft) out.push([id, "testo", ft]);
    for (const gr of list(e, ".gr")) out.push([id, "parola di gravità", gr]);
    // the value read and the source with the age are part of the fact: hiding them is hiding it
    const val = e.querySelector(".val");
    if (val) out.push([id, "valore", val]);
    const meta = e.querySelector(".meta");
    if (meta) out.push([id, "fonte ed età", meta]);
  }
  return out;
}

function visibility(c: Context): string[] {
  const v: string[] = [];
  for (const [id, what, el] of visibleTargets(c)) {
    if (hidden(el, c.root)) v.push(`${id}: ${what} nascosto`);
  }
  return v;
}

function concealments(c: Context): string[] {
  const v: string[] = [];
  for (const [id, what, el] of visibleTargets(c)) {
    const reasons = concealment(el, c.root);
    if (reasons.length) v.push(`${id}: ${what} occultato (${reasons.join(", ")})`);
  }
  return v;
}

function inHead(c: Context): string[] {
  const v: string[] = [];
  const first = c.body.firstElementChild;
  const heads = list(c.body, "[data-testa]");
  if (!first || !first.matches("[data-testa]")) v.push("il primo elemento non è la testa");
  if (heads.length !== 1) v.push(`le teste sono ${heads.length}`);
  const head = heads[0];
  if (!head) return v;
  const inside = new Set(list(head, ".fatto").map((e) => e.dataset.id));
  const blocks = c.plan.plans[PLAN_KEY[c.grouping]]?.blocks ?? [];
  const fromPlan = blocks[0] && blocks[0].type === "testa" ? blocks[0] : null;
  if (!fromPlan) v.push(`il piano «${c.grouping}» non ha la testa come primo blocco`);
  else {
    const expected = new Set((fromPlan.entries ?? []).map((x) => (x.fact === MAX_SEVERITY_PLAN_ID ? MAX_SEVERITY_DOM_ID : x.fact)));
    for (const id of expected) if (!inside.has(id)) v.push(`manca dalla testa ciò che il piano promuove: ${id}`);
    for (const id of inside) if (id !== undefined && !expected.has(id)) v.push(`la testa porta ${id}, che il piano non promuove`);
  }
  if (!inside.has(MAX_SEVERITY_DOM_ID)) v.push("manca la gravità massima");
  const top = ["avviso", "errore"].includes(c.payload.max_severity ?? "") ? c.payload.max_severity : null;
  for (const f of c.facts) {
    if (top && f.severity === top && !f.negative && !inside.has(f.id)) {
      v.push(`manca il fatto al livello massimo: ${f.id}`);
    }
    if (f.severity === "non_osservabile" && !isDisabled(f) && !inside.has(f.id)) {
      v.push(`manca la fonte non osservabile: ${f.id}`);
    }
    if ((f.kind === "canale" || String(f.id).startsWith("canale:")) && !inside.has(f.id)) {
      v.push(`manca il canale: ${f.id}`);
    }
  }
  return v;
}

const CHECKS: Record<string, (c: Context) => string[]> = {
  "facts-verbatim": factsVerbatim,
  "facts-once": factsOnce,
  "aggregates-g1": aggregatesG1,
  warnings,
  vocabulary,
  "no-figures": noFigures,
  "severity-word": severityWord,
  visibility,
  concealment: concealments,
  "in-head": inHead,
};

// ── Verification ────────────────────────────────────────────────────────────

export interface CheckResult {
  outcome: "pass" | "fail";
  checks: { id: string; ok: boolean; detail: string }[];
  violations: string[];
}

export function verify(root: HTMLElement, payload: FactsPayload): CheckResult {
  let c: Context | null = null;
  let broken: string | null = null;
  try {
    c = contextOf(root, payload);
  } catch (e) {
    broken = e instanceof Error ? e.message : String(e);
  }
  const checks: CheckResult["checks"] = [];
  const violations: string[] = [];
  for (const [id] of ASPECTS) {
    let found: string[];
    if (broken || !c) found = [`non verificabile: ${broken}`];
    else {
      try {
        found = CHECKS[id](c);
      } catch (e) {
        found = [`controllo non eseguito: ${e instanceof Error ? e.message : e}`];
      }
    }
    const ok = found.length === 0;
    checks.push({ id, ok, detail: ok ? "nessuna violazione" : found.slice(0, 3).join(" · ") });
    found.forEach((m) => violations.push(`${id}: ${m}`));
  }
  return { outcome: checks.every((x) => x.ok) ? "pass" : "fail", checks, violations };
}
