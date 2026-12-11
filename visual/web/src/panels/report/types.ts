/**
 * Shapes of `GET /api/fatti`, the facts the report is built from. Only the keys the report reads are typed;
 * the text of a fact is the source's, never rewritten here.
 */

export interface StaleNote {
  minutes: number;
  warning: string;
}

export interface Fact {
  id: string;
  kind?: string;
  text: string;
  value?: unknown;
  unit?: string | null;
  severity: string;
  source?: string | null;
  age_s?: number | null;
  data_age_s?: number | null;
  status?: string;
  stale?: StaleNote | null;
  negative?: boolean;
  /** Only on the facts of the quality source (ERRORE / AVVISO / INFO). */
  level?: string;
  scope?: { source?: string; reading?: string; age_s?: number };
}

export interface PlanEntry {
  link?: string | null;
  fact: string;
}

export interface PlanBlock {
  type: string;
  frame?: string | null;
  elenco?: string | null;
  closed?: boolean;
  department?: string | null;
  level?: string | null;
  entries?: PlanEntry[];
}

export interface Plan {
  grouping: string;
  plans: Record<string, { blocks?: PlanBlock[] }>;
  vocabulary?: string[];
}

/** What the browser itself knows about the updates channel: the server cannot see it fall. */
export interface ChannelNotice {
  state: string;
  sinceS: number;
  warning: string | null;
  id: string;
}

export interface FactsPayload {
  facts: Fact[];
  max_severity?: string;
  unobservable?: string[];
  /** Ids of the facts whose capability is switched off by configuration (TSK-1369): not among `unobservable`. */
  disabled?: string[];
  plan: Plan;
  /** Added in memory by `withChannel`; never served. */
  channelNotice?: ChannelNotice;
}

/** What the rules need to know that the payload does not say. */
export interface RuleContext {
  agents?: number | null;
  unreadable?: boolean;
}

/** A descriptor built by the rules: a count, the maximum severity, a single fact. */
export interface Descriptor {
  id: string;
  aggregate?: boolean;
  level?: string;
  severity?: string | null;
  count?: number | null;
  ids?: string[];
  text: string;
  warning?: string | null;
  partial?: boolean;
  unobservableSources?: string[];
  negative?: boolean;
  scope?: string | null;
  state?: string;
}
