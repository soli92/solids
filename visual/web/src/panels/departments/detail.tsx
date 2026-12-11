import { Age, Provenance, Quote, SeverityMark } from "./parts";
import { NO_DEPARTMENT, NO_READING, STATE_WORD, partial, type Composed, type DetailsRead, type ListRead } from "./read";
import { ReadingList, ShapeBody } from "./shapes";
import { SEVERITIES } from "./types";

export const DETAIL_ID = "departments-detail";
export const DETAIL_HEADING_ID = "departments-detail-heading";

type OkList = Extract<ListRead, { ok: true }>;

const GLYPH: Record<string, string> = { errore: "■", avviso: "▲" };
const META = "sd-type-body-small text-on-surface-variant [overflow-wrap:anywhere]";
const SECTION_TITLE = "sd-type-title-small text-on-surface";

export function inProgressText(c: Composed["entry"]): string {
  if (c.in_progress === null || c.in_progress === undefined) return "in corso: non osservabile";
  // A zero carries its scope: it is «0 in this factory», not «0 in the world».
  const note = c.in_progress_stale ? " (stantio)" : c.in_progress === 0 ? " (questa factory)" : "";
  return `in corso: ${c.in_progress}${note}`;
}

export function countsText(c: Composed): string {
  const p = partial(c);
  const parts = SEVERITIES.filter((s) => c.counts[s] > 0).map((s) => `${s} ${c.counts[s]}`);
  if (c.shapeStale && c.shape) parts.push("dettaglio stantio");
  if (parts.length) return parts.join(" · ") + (p ? ` · dettaglio ${STATE_WORD[p]}` : "");
  if (p) return `dettaglio ${STATE_WORD[p]}`;
  return "nessuna lettura nelle fonti lette";
}

function Counts({ c }: { c: Composed }) {
  const p = partial(c);
  return (
    <ul aria-label="Letture per gravità" data-conteggi className="flex flex-wrap gap-1">
      {SEVERITIES.map((s) => (
        <li
          key={s}
          data-s={s}
          className={`sd-type-label-large rounded-corner-extra-small border px-2 whitespace-nowrap ${
            c.counts[s] ? "border-current font-bold" : "border-dotted border-outline-variant text-on-surface-variant"
          } ${c.counts[s] && s === "avviso" ? "text-sd-warning-text" : ""} ${c.counts[s] && s === "errore" ? "border-2 text-sd-danger-text" : ""}`}
        >
          {GLYPH[s] ? <span aria-hidden="true">{GLYPH[s]} </span> : null}
          {`${s} ${c.counts[s]}`}
        </li>
      ))}
      {p ? <li className="sd-type-label-large text-sd-warning-text">{`conteggio parziale: il dettaglio è ${STATE_WORD[p]}`}</li> : null}
    </ul>
  );
}

function InProgress({ c, list }: { c: Composed; list: OkList }) {
  const e = c.entry;
  const unobservable = e.in_progress === null || e.in_progress === undefined;
  const source = list.detail.in_progress_source || "registro degli eventi";
  const text = inProgressText(e).replace(/^in corso/, "In corso");
  return (
    <p data-in-corso={unobservable ? "non-osservabile" : String(e.in_progress)} className="sd-type-body-medium text-on-surface">
      <strong>{text}</strong>{" "}
      <span className={META}>
        {unobservable ? (
          `${e.in_progress_reason || "registro degli eventi non leggibile"} · fonte: ${source}`
        ) : (
          <>
            {`${e.in_progress_scope} · fonte: ${source} · `}
            <Age prefix="dato di" seconds={list.reading.data_age_seconds} of="list" />
            {e.in_progress_reason ? ` · stantio: ${e.in_progress_reason}` : ""}
          </>
        )}
        {list.reading.stale ? (
          <>
            {" · "}
            <strong>lettura stantia</strong> <Age prefix="letta" seconds={list.reading.age_seconds} of="list" />
          </>
        ) : null}
      </span>
    </p>
  );
}

function Dominant({ c, list }: { c: Composed; list: OkList }) {
  const d = c.dominant;
  const rule = list.detail.rules?.dominant_data || "regola non dichiarata dalla fonte";
  return (
    <div className="rounded-corner-small border-s-4 border-outline bg-surface-container px-3 py-2">
      <p data-dominante-testa className="sd-type-body-small text-on-surface">
        <strong>Dato dominante</strong>
        {` — regola provvisoria: ${rule}`}
      </p>
      {d ? (
        <>
          <p data-dominante className="sd-type-body-medium whitespace-pre-line text-on-surface [overflow-wrap:anywhere]">
            <SeverityMark severity={d.severity} /> <Quote text={d.text} source={d.source} />
          </p>
          <Provenance source={d.source} seconds={d.baseAge} of={d.origin === "events" ? "list" : "shape"} />
        </>
      ) : (
        <p className="sd-type-body-medium text-on-surface-variant italic">{NO_READING}</p>
      )}
    </div>
  );
}

/** The detail reading as a whole is not there: the structure stays, with its state and the reason. */
function DetailMissing({ details }: { details: Exclude<DetailsRead, { kind: "ready" }> }) {
  const state = details.kind === "loading" ? "in_lettura" : "non_osservabile";
  return (
    <section data-stato={details.kind === "loading" ? "in_lettura" : "non_osservabile"} className="flex flex-col gap-1">
      <h5 className={SECTION_TITLE}>Dettaglio del reparto</h5>
      <p className="sd-type-body-medium text-on-surface">
        <strong>{STATE_WORD[state]}</strong>
        {`: ${details.reason}`}
      </p>
      {details.reading?.source ? <p className={META}>{`Fonte: ${details.reading.source}`}</p> : null}
    </section>
  );
}

const SHAPE_NAME: Record<string, string> = {
  soglia: "soglia di costo",
  esiti: "esiti per gravità",
  gate: "passi del controllo prima del rilascio",
  documenti: "documenti e relazioni",
};

function ShapeSection({ c, details }: { c: Composed; details: Extract<DetailsRead, { kind: "ready" }> }) {
  const shape = c.shape!;
  const base = details.reading.age_seconds ?? 0;
  return (
    <section data-forma={shape.shape} data-stato={shape.status} className="flex flex-col gap-2">
      <h5 className={SECTION_TITLE}>{`Dettaglio: ${SHAPE_NAME[shape.shape] ?? shape.shape}`}</h5>
      <p className="sd-type-body-small text-on-surface">
        <strong>{STATE_WORD[shape.status] ?? shape.status}</strong>
        {shape.reason ? `: ${shape.reason}` : ""}
      </p>
      {/* Two ages: the one of the datum (on each item below) and the one of the reading, renewed by the console. */}
      <p data-lettura-eta data-stantia={String(c.shapeStale)} className={META}>
        {c.shapeStale ? (
          <>
            <strong>lettura stantia</strong>
            {" · "}
          </>
        ) : null}
        <Age prefix="letta" seconds={base} of="shape" />
        {" · "}
        <Age prefix="dato di" seconds={typeof shape.age_seconds === "number" ? shape.age_seconds + base : null} of="shape" />
      </p>
      <p className={META}>{`Fonte: ${shape.source}`}</p>
      {c.shapeReadable ? (
        <>
          <p className={META}>{`Gravità: ${shape.severity_rule}`}</p>
          <ShapeBody c={c} base={base} />
        </>
      ) : null}
    </section>
  );
}

function Agents({ c, list }: { c: Composed; list: OkList }) {
  const e = c.entry;
  const running = new Set((e.readings ?? []).map((r) => r.agent));
  const names = e.slug === NO_DEPARTMENT ? [...new Set([...(e.agents ?? []), ...(e.agents_not_listed ?? [])])] : (e.agents ?? []);
  const unobservable = Object.entries(list.detail.unobservable ?? {});
  return (
    <section className="flex flex-col gap-2">
      <h5 className={SECTION_TITLE}>{`Agenti (${e.agents_count})`}</h5>
      {names.length ? (
        <ul className="flex flex-wrap gap-2">
          {names.map((a) => (
            <li
              key={a}
              className={`sd-type-body-small rounded-corner-extra-small border px-2 ${running.has(a) ? "border-2 border-on-surface font-bold" : "border-outline-variant"}`}
            >
              {running.has(a) ? `${a} · in corso` : a}
            </li>
          ))}
        </ul>
      ) : (
        <p className="sd-type-body-medium text-on-surface-variant italic">
          {e.slug === NO_DEPARTMENT ? "Nessun agente senza reparto." : "Nessun agente in questo reparto."}
        </p>
      )}
      <p className={META}>
        {`${list.detail.map_source || ".claude/agents/*.md"} · ${list.detail.agents_read} file letti · `}
        <Age prefix="letto" seconds={list.reading.age_seconds} of="list" />
      </p>
      {unobservable.length && e.slug === NO_DEPARTMENT ? (
        <>
          <p className={META}>Agenti non osservabili, non contati in nessun reparto:</p>
          <ul className="flex flex-col gap-1">
            {unobservable.map(([name, reason]) => (
              <li key={name} className={META}>{`${name}: non osservabile, ${reason}`}</li>
            ))}
          </ul>
        </>
      ) : null}
    </section>
  );
}

/** The detail of the chosen department: always the same structure, whatever the readings say. */
export function Detail({
  c,
  list,
  details,
  onBack,
  headingRef,
}: {
  c: Composed | null;
  list: OkList | null;
  details: DetailsRead | null;
  onBack: () => void;
  headingRef: React.Ref<HTMLHeadingElement>;
}) {
  const events = c ? c.readings.filter((r) => r.origin === "events") : [];
  const gravity = list?.detail.rules?.non_coordination_severity ?? null;
  return (
    <div id={DETAIL_ID} role="region" aria-labelledby={DETAIL_HEADING_ID} className="flex min-w-0 flex-col gap-3 rounded-corner-medium bg-surface-container px-4 py-3">
      <button
        type="button"
        data-torna
        onClick={onBack}
        className="sd-type-label-large inline-flex min-h-12 items-center self-start text-on-surface underline focus-ring lg:hidden"
      >
        Torna all’elenco dei reparti
      </button>
      <h4 id={DETAIL_HEADING_ID} ref={headingRef} tabIndex={-1} className="sd-type-title-medium text-on-surface [overflow-wrap:anywhere]">
        {c ? `Dettaglio del reparto: ${c.entry.name}` : "Dettaglio del reparto"}
      </h4>
      <p className="sd-type-body-small text-on-surface-variant">
        Gli agenti del reparto scelto e una lettura: costo, esiti, controllo prima del rilascio o documenti.
      </p>
      {c && list && details ? (
        <>
          <Counts c={c} />
          <InProgress c={c} list={list} />
          <Dominant c={c} list={list} />
          {c.shape ? <ShapeSection c={c} details={details as Extract<DetailsRead, { kind: "ready" }>} /> : details.kind !== "ready" ? <DetailMissing details={details} /> : null}
          <section className="flex flex-col gap-2">
            <h5 className={SECTION_TITLE}>{`Letture di coordinamento (${events.length})`}</h5>
            {events.length ? (
              <ReadingListEvents readings={events} />
            ) : (
              <p className="sd-type-body-medium text-on-surface-variant italic">
                {c.shapeReadable || !partial(c) ? NO_READING : `${NO_READING}: il dettaglio è ${STATE_WORD[partial(c)!]}`}
              </p>
            )}
          </section>
          <Agents c={c} list={list} />
          <p className={`${META} mt-2`}>
            <strong>Regole provvisorie, non ancora confermate dal committente. </strong>
            {gravity ? `Gravità: ${gravity}.` : ""}
          </p>
        </>
      ) : null}
    </div>
  );
}

function ReadingListEvents({ readings }: { readings: Composed["readings"] }) {
  return (
    <ul className="flex flex-col gap-2">
      {readings.map((r, i) => (
        <li key={i} data-gravita-lettura={r.severity} className="rounded-corner-small border border-outline-variant bg-surface px-3 py-2">
          <p className="sd-type-body-medium whitespace-pre-line text-on-surface [overflow-wrap:anywhere]">
            <SeverityMark severity={r.severity} /> <Quote text={r.text} source={r.source} />
          </p>
          <Provenance source={r.source} seconds={r.baseAge} of="list" />
        </li>
      ))}
    </ul>
  );
}

export { ReadingList };
