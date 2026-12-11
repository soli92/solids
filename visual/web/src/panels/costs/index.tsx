// The costs panel: what the factory's work costs and the consumption behind it, read from the cost
// collectors that arrive on the channel. Nothing is computed here: amounts, thresholds, reliability and the
// breakdowns come from the readings, and what cannot be read says which source is missing and why (never 0).
// Read only: taking a notice in charge stays with the session.
import { KeptDetails } from "@/features/kept-details";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import type { HeldPanel } from "@/lib/channel-types";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import { StateMark } from "@/features/state-mark";
import type { PanelDefinition } from "@/panels/registry";
import { formatAmount, formatWhole } from "./format";
import { BlockSource, Block, CostTable, Missing, SCOPE } from "./parts";
import { readCosts, STALE_AFTER_S, type Attribution, type CostsReading, type PeriodReading } from "./reading";

const PERIOD_NAME = { session: "Sessione", daily: "Giorno", weekly: "Settimana" } as const;
const WINDOW = { session: "la sessione in corso", daily: "da mezzanotte", weekly: "dal lunedì" } as const;
const ACTION: Record<string, string> = { warn: "avvisa", escalate: "passa a una persona" };
const RELIABILITY: Record<string, string> = { affidabile: "affidabile", sottostima: "sottostima", "non verificabile": "non verificabile" };

function hours(s: number): string {
  if (s < 90) return `${s} s`;
  if (s < 5400) return `${Math.round(s / 60)} min`;
  return `${Math.round(s / 3600)} h`;
}

function PeriodCard({ item }: { item: PeriodReading }) {
  const { period, value, detail } = item;
  const amount = formatAmount(value, detail.exact_cost);
  const measuredZero = amount !== null && (detail.exact_cost === 0 || (detail.exact_cost === undefined && value === 0));
  const threshold = typeof detail.threshold_usd === "number" ? `${formatWhole(detail.threshold_usd)} USD` : null;
  const share = typeof detail.ratio === "number" ? `${formatWhole(detail.ratio * 100)}% della soglia` : null;
  const fill = Math.min(100, Math.max(0, (detail.ratio ?? 0) * 100));
  return (
    <li
      data-periodo={period}
      data-superata={detail.breached ? "true" : "false"}
      className="flex flex-col gap-1 rounded-corner-medium bg-surface-container-high px-4 py-3"
    >
      <h5 className="sd-type-title-small text-on-surface">{PERIOD_NAME[period]}</h5>
      <p data-costi-importo className="sd-type-headline-small text-on-surface tabular-nums">
        {amount ?? "non letto"}
      </p>
      <p data-costi-verdetto>
        {detail.breached ? <StateMark status="assente" word="Soglia superata" /> : <StateMark status="ok" word="Sotto la soglia" />}
      </p>
      {measuredZero ? (
        <p className="sd-type-body-medium text-on-surface">Nessun consumo {period === "session" ? "nella sessione" : "nel periodo"}.</p>
      ) : null}
      <p className="sd-type-body-medium text-on-surface">
        {[share, threshold ? `soglia di ${threshold}` : null].filter(Boolean).join(", ") || "soglia non dichiarata"}
      </p>
      {/* Decoration only: every fact is in the words next to it. Past 100% it stays full and the figure tells the truth. */}
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-surface-variant">
        <div
          className={`h-full ${detail.breached ? "border-2 border-dashed border-sd-danger bg-sd-danger/40" : "bg-primary"}`}
          style={{ width: `${fill}%` }}
        />
      </div>
      <p className="sd-type-body-small text-on-surface-variant">Conta {WINDOW[period]}.</p>
    </li>
  );
}

function Thresholds({ reading, ageS, note }: { reading: CostsReading; ageS: number | null; note: string | null }) {
  const t = reading.thresholds;
  if (t.unreadable) {
    return (
      <Block id="soglie" title="Soglie di spesa">
        <Missing unreadable={t.unreadable} intro="Soglie di costo:" />
      </Block>
    );
  }
  const actions = [...new Set(t.periods.filter((p) => p.detail.breached && p.detail.action).map((p) => p.detail.action as string))];
  return (
    <Block id="soglie" title="Soglie di spesa">
      {t.periods.length === 0 ? (
        <p data-costi-manca="sin-soglie" className="sd-type-body-medium text-on-surface">
          <strong>Nessuna soglia configurata.</strong> Il controllo è acceso ma non ha regole: senza soglia non c’è un importo per
          periodo.
        </p>
      ) : (
        <ul aria-label="Costo per periodo contro la soglia" className="grid gap-3 sm:grid-cols-3">
          {t.periods.map((p) => (
            <PeriodCard key={p.period} item={p} />
          ))}
        </ul>
      )}
      {actions.length ? (
        <p data-costi-azione className="sd-type-body-medium text-on-surface">
          {actions.length === 1 ? "Per i periodi superati l’azione prevista è" : "Per i periodi superati le azioni previste sono"}:{" "}
          {actions.map((a) => ACTION[a] ?? a).join(" oppure ")}.
        </p>
      ) : null}
      <p data-pendenti={t.pending === null ? "ignoti" : String(t.pending)} className="sd-type-body-medium text-on-surface">
        {t.pending === null ? (
          "Gli avvisi da prendere in carico non sono leggibili."
        ) : t.pending === 0 ? (
          "Nessun avviso da prendere in carico."
        ) : (
          <>
            <strong>{t.pending === 1 ? "1 avviso di costo da prendere in carico." : `${t.pending} avvisi di costo da prendere in carico.`}</strong>{" "}
            Si prendono in carico chiedendolo alla sessione: la plancia non scrive.
          </>
        )}
      </p>
      <BlockSource source={reading.sources.thresholds} ageS={ageS} note={note} />
    </Block>
  );
}

function Consumption({ reading, ageS, note }: { reading: CostsReading; ageS: number | null; note: string | null }) {
  const c = reading.consumption;
  if (c.unreadable) {
    return (
      <Block id="consumi" title="Consumi della sessione mostrata">
        <Missing unreadable={c.unreadable} intro="Conteggio dei token:" />
      </Block>
    );
  }
  // The token count's cost shows only when the thresholds do not already give the session cost: they may differ,
  // and a card must carry one amount only.
  const sessionCostElsewhere = reading.thresholds.periods.some((p) => p.period === "session");
  const rows: [string, string | null][] = [];
  if (c.input !== undefined) rows.push(["Token in ingresso", formatWhole(c.input)]);
  if (c.output !== undefined) rows.push(["Token in uscita", formatWhole(c.output)]);
  if (c.cacheSavingsUsd !== undefined) rows.push(["Risparmio da cache (stima)", formatAmount(c.cacheSavingsUsd)]);
  if (c.costUsd !== undefined && !sessionCostElsewhere) rows.push(["Costo stimato della sessione", formatAmount(c.costUsd)]);
  return (
    <Block id="consumi" title="Consumi della sessione mostrata">
      <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 sd-type-body-medium text-on-surface">
        {rows.map(([name, value]) => (
          <div key={name} className="contents">
            <dt>{name}</dt>
            <dd className="tabular-nums">{value ?? "non osservabile"}</dd>
          </div>
        ))}
      </dl>
      <BlockSource source={reading.sources.tokens} ageS={ageS} note={note} />
    </Block>
  );
}

function AttributionBlock({ a, panel, nowMs, note }: { a: Attribution; panel: HeldPanel | undefined; nowMs: number; note: string | null }) {
  const title = "Costo per task, epica e reparto";
  const received = panel?.receivedAtMs ?? nowMs;
  const readingAge = ageSeconds(a.readingAgeS, received, nowMs);
  if (a.unreadable) {
    return (
      <Block id="attribuzione" title={title}>
        <Missing unreadable={a.unreadable} intro={`${title}:`} />
        <BlockSource source={a.source} ageS={readingAge} note={note} />
      </Block>
    );
  }
  const total = formatAmount(a.total);
  const dataAge = ageSeconds(a.dataAgeS, received, nowMs);
  const groups: [string, string, string, typeof a.byTsk, string | undefined][] = [
    ["task", "Per task", "Task", a.byTsk, a.reasons.tsk],
    ["epica", "Per epica (somma dei costi dei task)", "Epica", a.byEpic, a.reasons.epic],
    ["reparto", "Per reparto (somma dei costi degli agenti)", "Reparto", a.byDepartment, a.reasons.department],
  ];
  return (
    <Block id="attribuzione" title={title}>
      <p className="sd-type-body-medium text-on-surface">
        Mese corrente ({a.period}), {formatWhole(a.events)} eventi. Fonte: registro degli eventi del mese e strumento dei costi.
        {dataAge !== null ? ` Dato di ${hours(dataAge)} fa.` : ""}
      </p>
      <p className="sd-type-body-medium text-on-surface">
        {total ? `Totale dello strumento: ${total}. ` : ""}La somma dei gruppi non coincide con il totale: {formatWhole(a.unattributedTsk)} eventi
        non hanno un task e {formatWhole(a.unattributedDepartment)} non hanno un agente con un reparto.
      </p>
      {groups.map(([id, heading, column, rows, reason]) =>
        rows.length ? (
          <CostTable key={id} id={id} title={heading} firstColumn={column} rows={rows} />
        ) : (
          <div key={id} data-costi-tabella={id} className="flex flex-col gap-1">
            <h5 className="sd-type-title-small text-on-surface">{heading}</h5>
            <p className="sd-type-body-medium text-on-surface">
              <strong>Nessuna riga.</strong> {reason ?? "ragione non dichiarata"}
            </p>
          </div>
        ),
      )}
      {a.truncated ? <p className="sd-type-body-small text-on-surface-variant">L’elenco è troncato: ci sono più voci di quante se ne leggano per volta.</p> : null}
      {a.withoutCost > 0 ? (
        <p className="sd-type-body-small text-on-surface-variant">Lo strumento non ha dato il costo di {a.withoutCost} task.</p>
      ) : null}
      <p className="sd-type-body-small text-on-surface-variant">Si mostrano al massimo 10 righe per gruppo, dalla più costosa.</p>
      <BlockSource source={a.source} ageS={readingAge} note={note} extra={dataAge !== null ? `dato di ${hours(dataAge)} fa` : undefined} />
    </Block>
  );
}

function DetailGroup({ reading }: { reading: CostsReading }) {
  const d = reading.detail;
  if (!d) return null;
  return (
    <KeptDetails id={keptId(SCOPE, "group:detail")} summary="Dettaglio per modello e per sessione (settimana)">
      {d.unreadable ? (
        <Missing unreadable={d.unreadable} intro="Dettaglio:" />
      ) : d.models.length === 0 ? (
        <p className="sd-type-body-medium text-on-surface">Nessun consumo nella settimana.</p>
      ) : (
        <div className="flex flex-col gap-3 pb-2">
          <CostTable
            id="modelli"
            title="Costo per modello"
            firstColumn="Modello"
            rows={d.models.map((m) => ({ key: m.model, name: m.estimated ? `${m.model} (a prezzo stimato)` : m.model, cost: m.cost }))}
          />
          {/* A session has no identity of its own on the channel: its place in the cost order is its key. */}
          <CostTable
            id="sessioni"
            title="Sessioni più costose"
            firstColumn="Sessione"
            rows={d.sessions.map((s, i) => ({
              key: String(i),
              name: s.title ?? `Sessione senza titolo (${i + 1}ª per costo)`,
              cost: s.cost,
            }))}
          />
        </div>
      )}
    </KeptDetails>
  );
}

function CostsPanel({ channel }: { channel: ChannelView }) {
  const snapshot = channel.snapshot;
  const reading = readCosts(snapshot?.panels ?? []);
  const note = channel.commandsEnabled
    ? null
    : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const age = (declared: number | null, panel: HeldPanel | undefined) =>
    ageSeconds(declared, panel?.receivedAtMs ?? channel.nowMs, channel.nowMs);
  // The age shown keeps growing between messages: the declared age plus the time since the message arrived.
  const thresholdsAge = age(reading.ageS.thresholds, reading.panels.alert);
  const tokensAge = age(reading.ageS.tokens, reading.panels.tokens);
  const stale = [thresholdsAge, tokensAge].some((a) => a !== null && a > STALE_AFTER_S);

  return (
    <div id="costi-corpo" data-stantio-canale={note ?? undefined} className="flex flex-col gap-4 rounded-corner-medium bg-surface-container px-4 py-3">
      <p className="sd-type-body-medium text-on-surface">
        Stime a prezzo di listino, non una fattura: spesa e consumi di questa macchina contro le soglie.
      </p>
      {!snapshot ? (
        <p className="sd-type-body-medium text-on-surface">In attesa del primo dato: nessuna lettura ancora ricevuta.</p>
      ) : (
        <>
          {/* «Stale» next to the amounts that age, not at the bottom. */}
          {stale ? (
            <p data-costi-stantio className="sd-type-body-medium text-on-surface">
              <StateMark status="stantio" /> La lettura ha più di {STALE_AFTER_S} secondi: gli importi possono essere già cambiati.
            </p>
          ) : null}
          {reading.noFigure ? (
            <Block id="nulla" title="Nessun importo da mostrare">
              <p className="sd-type-body-medium text-on-surface">
                <strong>Non c’è un solo importo leggibile:</strong> qui sotto il perché di ogni fonte.
              </p>
              <Missing unreadable={reading.thresholds.unreadable!} intro="Soglie di costo:" />
              <Missing unreadable={reading.consumption.unreadable!} intro="Conteggio dei token:" />
              {reading.attribution ? (
                <AttributionBlock a={reading.attribution} panel={reading.panels.alert} nowMs={channel.nowMs} note={note} />
              ) : null}
              <SourceLine source={reading.sources.thresholds} ageS={thresholdsAge} note={note} />
              <SourceLine source={reading.sources.tokens} ageS={tokensAge} note={note} />
            </Block>
          ) : (
            <>
              <Thresholds reading={reading} ageS={thresholdsAge} note={note} />
              <Consumption reading={reading} ageS={tokensAge} note={note} />
              {reading.attribution ? (
                <AttributionBlock a={reading.attribution} panel={reading.panels.alert} nowMs={channel.nowMs} note={note} />
              ) : null}
              {reading.notes.length ? (
                <Block id="note" title="Cosa questi numeri non coprono">
                  <ul className="list-disc ps-5 sd-type-body-medium text-on-surface">
                    {reading.notes.map((n) => (
                      <li key={n}>{n}</li>
                    ))}
                  </ul>
                </Block>
              ) : null}
              {reading.reliability ? (
                <Block id="affidabilita" title="Affidabilità della misura">
                  <p className="sd-type-body-medium text-on-surface">
                    <strong>{RELIABILITY[reading.reliability.value] ?? reading.reliability.value}</strong>
                    {reading.reliability.reason ? `: ${reading.reliability.reason}` : ""}
                  </p>
                </Block>
              ) : null}
              <DetailGroup reading={reading} />
            </>
          )}
        </>
      )}
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "costs",
  sector: "departments",
  order: 50,
  title: "Costi e consumi",
  Component: CostsPanel,
};
