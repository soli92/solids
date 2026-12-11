import { KeptDetails } from "@/features/kept-details";
import { StateMark } from "@/features/state-mark";
import { ageSeconds } from "@/lib/age";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { SCOPE } from "./scope";
import { MARK_STATUS, SEVERITY, type DataStatus, type Group, type Row, type RowStatus } from "./types";
import { useDataStatus } from "./use-data-status";
import { agoText, ValueView } from "./value-view";
import { inSentence, inWords } from "./words";

/** Beyond this age a datum is also said with its own age (the same threshold as the overview). */
const DATED_S = 90;
const SEPARATOR = " + ";

const NAMES: Record<RowStatus, [string, string]> = {
  letta: ["osservabile", "osservabili"],
  stantia: ["stantia", "stantie"],
  guasta: ["non osservabile", "non osservabili"],
  spenta: ["spenta", "spente"],
  in_lettura: ["in lettura", "in lettura"],
};
const name = (status: RowStatus, n: number) => NAMES[status][n === 1 ? 0 : 1];

function countByStatus(rows: Row[]): Record<RowStatus, number> {
  const per = Object.fromEntries(SEVERITY.map((s) => [s, 0])) as Record<RowStatus, number>;
  rows.forEach((r) => {
    per[r.status] = (per[r.status] || 0) + 1;
  });
  return per;
}

/** The outcome of a group is its worst state with how many sources carry it; slow sources alone stay neutral. */
export function groupOutcome(rows: Row[]): { status: RowStatus; text: string } {
  const per = countByStatus(rows);
  const worst = SEVERITY.find((s) => per[s]) ?? "letta";
  if (worst === "letta") return { status: "letta", text: rows.length === 1 ? "osservabile" : "tutte osservabili" };
  return { status: worst, text: `${per[worst]} ${name(worst, per[worst])}` };
}

function groupSummary(rows: Row[]): string {
  const per = countByStatus(rows);
  const parts = SEVERITY.filter((s) => per[s]).map((s) => `${per[s]} ${name(s, per[s])}`);
  return `${parts.join(", ")} su ${rows.length}.`;
}

function Count({ id, title, value, note, extra }: { id: string; title: string; value: string; note: string; extra?: string | null }) {
  return (
    <li data-conteggio={id} className="grid content-start rounded-corner-medium bg-surface-container px-4 py-3">
      <span className="sd-type-label-large text-on-surface-variant">{title}</span>
      <strong className="sd-type-headline-small text-on-surface">{value}</strong>
      <span className="sd-type-body-small text-on-surface-variant">{note}</span>
      {extra ? <span className="sd-type-body-small text-on-surface-variant">{extra}</span> : null}
    </li>
  );
}

/** Never a number and its negation: with sources still being read the faults are «N finora». */
function Counts({ data }: { data: DataStatus }) {
  const reading = data.loading.count;
  const observable = data.rows.length - data.failures.count - data.disabled.count - reading;
  return (
    <ul aria-label="Conteggi delle fonti" className="grid grid-cols-[repeat(auto-fit,minmax(min(11rem,100%),1fr))] gap-2">
      <Count id="osservabili" title="Osservabili" value={String(observable)} note="fonti che si leggono, anche con dati stantii" />
      <Count
        id="guasti"
        title="Non osservabili"
        value={data.failures.complete ? String(data.failures.count) : `${data.failures.count} finora`}
        note="guasto: la fonte non si riesce a leggere"
        extra={reading ? `più ${reading} ancora in lettura` : null}
      />
      <Count id="spenti" title="Spente" value={String(data.disabled.count)} note="scelta di configurazione, non un guasto" />
      <Count id="stantie" title="Stantie" value={String(data.stale_sources.count)} note="letta da troppo tempo" />
      <Count id="in_lettura" title="In lettura" value={String(reading)} note={`lettura lenta, non un guasto fino a ${data.loading_limit_s} s`} />
    </ul>
  );
}

/** One source in a line; a composed source (three origins or more) says the count and keeps the list on request. */
function SourceOfRow({ row }: { row: Row }) {
  const parts = (row.source ?? "").split(SEPARATOR).map((x) => x.trim()).filter(Boolean);
  if (parts.length < 3) {
    return (
      <p data-fonte-riga className="sd-type-body-small wrap-anywhere text-on-surface-variant">
        {row.source ? `Fonte: ${row.source}` : "Fonte: non dichiarata"}
      </p>
    );
  }
  return (
    <KeptDetails
      id={keptId(SCOPE, `source:${row.key}`)}
      data-fonte-riga=""
      summary={
        <span className="sd-type-body-small text-on-surface-variant underline underline-offset-4">
          Fonte: {parts.length} origini<span className="sr-only"> di {row.title ?? row.key}: mostra l&apos;elenco</span>
        </span>
      }
    >
      <ul className="sd-type-body-small list-disc ps-6 text-on-surface-variant">
        {parts.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>
    </KeptDetails>
  );
}

function RowView({ row, receivedAtMs, nowMs }: { row: Row; receivedAtMs: number; nowMs: number }) {
  const age = ageSeconds(row.age_seconds, receivedAtMs, nowMs);
  const dataAge = ageSeconds(row.data_age_seconds, receivedAtMs, nowMs);
  const parts = [`letta: ${age === null ? "età non osservabile" : agoText(age)}`];
  if (row.status === "in_lettura" && row.loading_for_s !== null) parts.push(`in lettura da ${Math.round(row.loading_for_s)} s`);
  if (dataAge !== null && dataAge > DATED_S) parts.push(`dato di ${agoText(dataAge)}`);
  // The reason of a stale source repeats its age: the age says it.
  const reason = row.status === "stantia" ? "" : row.reason ?? "";
  const missing = row.missing_readings_reasons.filter(Boolean).join("; ") || "alcune letture mancano";
  return (
    <li data-fonte={row.key} data-stato={row.status} className="border-t border-outline-variant py-3">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <span className="sd-type-body-medium break-words font-bold text-on-surface">{row.title ?? row.key}</span>
        <StateMark status={MARK_STATUS[row.status]} word={row.word} />
      </div>
      {reason ? <p data-ragione className="sd-type-body-small break-words text-on-surface">{reason}</p> : null}
      {row.partial ? <p data-parziale className="sd-type-body-small text-on-surface-variant">Letta in parte: {missing}</p> : null}
      <p data-eta-riga className="sd-type-body-small text-on-surface-variant">{parts.join(" · ")}</p>
      <SourceOfRow row={row} />
      {row.values.length ? (
        <KeptDetails
          id={keptId(SCOPE, `values:${row.key}`)}
          data-fonte={row.key}
          data-valori=""
          summary={
            <span className="underline underline-offset-4">
              Valori letti<span className="sr-only"> di {row.title ?? row.key}</span>
            </span>
          }
        >
          <dl className="grid grid-cols-1 gap-2 border-s-2 border-outline-variant ps-3">
            {row.description ? (
              <div>
                <dt className="sd-type-body-small text-on-surface-variant">Cosa mostra</dt>
                <dd className="sd-type-body-small m-0 text-on-surface">{inSentence(row.description)}</dd>
              </div>
            ) : null}
            {row.values.map((value, index) => {
              const words = inWords(value);
              return (
                <div key={value.key ?? value.label ?? `#${index}`}>
                  <dt className="sd-type-body-small text-on-surface-variant">{words.label ?? words.key}</dt>
                  <dd className="m-0 min-w-0 break-words">
                    <ValueView reading={words} sourceKey={row.key} index={index} nowMs={nowMs} />
                  </dd>
                </div>
              );
            })}
          </dl>
        </KeptDetails>
      ) : null}
    </li>
  );
}

function GroupCard({ group, rows, receivedAtMs, nowMs }: { group: Group; rows: Row[]; receivedAtMs: number; nowMs: number }) {
  const outcome = groupOutcome(rows);
  const titleId = `data-status-g-${group.id}`;
  return (
    <li className="min-w-0">
      <section
        data-gruppo={group.id}
        data-esito={outcome.status}
        aria-labelledby={titleId}
        className="grid grid-cols-1 gap-2 rounded-corner-large bg-surface-container p-4"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
          <h4 id={titleId} className="sd-type-title-medium text-on-surface">{group.title}</h4>
          <StateMark status={MARK_STATUS[outcome.status]} word={outcome.text} />
        </div>
        <p data-domanda className="sd-type-body-medium text-on-surface-variant">{group.question}</p>
        <p data-sintesi className="sd-type-body-medium text-on-surface">{groupSummary(rows)}</p>
        <ul aria-label={`Fonti di ${group.title}`} className="grid grid-cols-1">
          {rows.map((row) => (
            <RowView key={row.key} row={row} receivedAtMs={receivedAtMs} nowMs={nowMs} />
          ))}
        </ul>
      </section>
    </li>
  );
}

/**
 * Which sources can be observed, and which cannot and why. A source switched off by configuration (`spenta`)
 * is counted apart from a fault (`non osservabile`, always with its reason, never 0); every line carries its
 * source and its age. The lines are not computed here: they come from `/api/stato-dati`, which classifies the
 * same readings as the channel. Only the outcome of a group (its worst state) is computed here.
 */
function DataStatusPanel({ channel }: { channel: ChannelView }) {
  const { data, receivedAtMs, neverRead, refreshFailed } = useDataStatus(channel);
  const staleFor = channel.commandsEnabled ? null : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const stale = refreshFailed || staleFor !== null;
  return (
    <div
      data-stato-dati
      data-letto={data ? "" : undefined}
      data-stantio={refreshFailed ? "true" : undefined}
      data-stantio-canale={staleFor ?? undefined}
      className="flex flex-col gap-3"
    >
      <a
        href="#panoramica"
        className="sd-type-body-medium inline-flex min-h-12 items-center self-start text-on-surface underline underline-offset-4 focus-ring"
      >
        Torna alla Panoramica
      </a>
      {neverRead ? (
        <p role="status" data-errore className="sd-type-body-medium rounded-corner-medium border border-sd-danger p-3 text-on-surface">
          Lo stato dei dati non è osservabile: il servizio non risponde.
        </p>
      ) : null}
      {refreshFailed && data ? (
        <p role="status" data-errore className="sd-type-body-medium rounded-corner-medium border border-sd-danger p-3 text-on-surface">
          Lo stato dei dati non si aggiorna: il servizio non risponde. Sotto, l&apos;ultima lettura riuscita, di{" "}
          {agoText(Math.max(0, (channel.nowMs - receivedAtMs) / 1000))}.
        </p>
      ) : null}
      {!data && !neverRead ? <p data-attesa className="sd-type-body-medium text-on-surface">Lettura in corso…</p> : null}
      {data ? (
        <>
          <Counts data={data} />
          <ul aria-label="Gruppi di dati" data-stantio-letto={stale ? "true" : undefined} className="grid grid-cols-[repeat(auto-fill,minmax(min(22rem,100%),1fr))] items-start gap-4">
            {/* The order is the server's: the cards do not jump at every read. */}
            {data.groups.map((group) => {
              const rows = data.rows.filter((r) => r.group === group.id);
              return rows.length ? <GroupCard key={group.id} group={group} rows={rows} receivedAtMs={receivedAtMs} nowMs={channel.nowMs} /> : null;
            })}
          </ul>
        </>
      ) : null}
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "data-status",
  sector: "data-status",
  order: 10,
  title: "Fonti per gruppo",
  Component: DataStatusPanel,
};
