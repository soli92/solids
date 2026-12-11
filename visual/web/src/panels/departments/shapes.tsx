import type { Composed } from "./read";
import { Age, Provenance, Quote, SeverityMark, numberIt } from "./parts";
import { SEVERITIES, type DepartmentReading, type Shape } from "./types";

const OUTCOME_WORD: Record<string, string> = { fatto: "fatto", mancante: "mancante", non_osservabile: "non osservabile" };
const OUTCOME_GLYPH: Record<string, string> = { fatto: "✓", mancante: "✕", non_osservabile: "…" };
const ORIGIN_WORD: Record<string, string> = { declared: "dichiarate", derived: "derivate" };

const BODY = "sd-type-body-medium text-on-surface";
const BOX = "rounded-corner-small border border-outline-variant bg-surface px-3 py-2";

/** Readings taken as they come: value text, severity, source and age. */
export function ReadingList({ readings, base }: { readings: DepartmentReading[]; base: number | null | undefined }) {
  return (
    <ul className="flex flex-col gap-2">
      {readings.map((r, i) => (
        <li key={`${r.source}#${i}`} data-gravita-lettura={r.severity} className={BOX}>
          <p className={`${BODY} whitespace-pre-line [overflow-wrap:anywhere]`}>
            <SeverityMark severity={r.severity} /> <Quote text={r.text} source={r.source} />
          </p>
          <Provenance source={r.source} seconds={typeof r.age_seconds === "number" ? r.age_seconds + (base ?? 0) : null} of="shape" />
        </li>
      ))}
    </ul>
  );
}

/** Threshold: the value is never changed, the threshold sits at the right edge of the bar. */
export function ThresholdShape({ shape, base }: { shape: Shape; base: number }) {
  return (
    <div className="flex flex-col gap-2">
      {shape.readings.map((r, i) => {
        const value = r.value ?? 0;
        const threshold = r.threshold ?? 0;
        const pct = threshold > 0 ? Math.round((value / threshold) * 100) : null;
        return (
          <div key={`${r.period}#${i}`} data-superata={String(!!r.exceeded)} className={`${BOX} flex flex-col gap-1`}>
            <p className={`${BODY} whitespace-pre-line [overflow-wrap:anywhere]`}>
              <SeverityMark severity={r.severity} /> <Quote text={r.text} source={r.source} />
            </p>
            <div aria-hidden="true" data-barra className="relative h-4 rounded-corner-extra-small border border-outline bg-surface-container">
              <span className="absolute inset-y-0 left-0 bg-primary/60" style={{ width: `${pct === null ? 0 : Math.min(pct, 100)}%` }} />
              <i className="absolute -inset-y-1 right-0 w-[3px] bg-sd-danger" />
            </div>
            <span className="sd-type-body-small text-on-surface-variant">
              {`${numberIt(value)} su soglia ${numberIt(threshold)} ${r.unit ?? ""}${pct === null ? "" : ` (${pct} %)`} · ${r.exceeded ? "superata" : "sotto soglia"} · soglia al bordo destro`}
            </span>
            <Provenance source={r.source} seconds={typeof r.age_seconds === "number" ? r.age_seconds + base : null} of="shape" />
          </div>
        );
      })}
    </div>
  );
}

function CountRow({ title, counts }: { title: string; counts?: Record<string, number> }) {
  return (
    <tr>
      <th scope="row" className="border border-outline-variant px-2 py-1 text-left font-medium whitespace-nowrap">{title}</th>
      {SEVERITIES.map((s) => (
        <td key={s} className="border border-outline-variant px-2 py-1 text-right tabular-nums">
          {counts && counts[s] !== undefined ? counts[s] : "—"}
        </td>
      ))}
    </tr>
  );
}

const CELL = "border border-outline-variant px-2 py-1 text-left align-top [overflow-wrap:anywhere]";
// The severity is one word and does not wrap (an auto layout squeezed it to one letter per line).
const FIRST_CELL = "border border-outline-variant px-2 py-1 text-left align-top whitespace-nowrap";

/** Outcomes by severity: counts by severity (never a total without one) and the outcomes read. */
export function OutcomesShape({ shape, base }: { shape: Shape; base: number }) {
  const d = shape.data;
  const notes: string[] = [];
  if (d.cqrl) notes.push(`${d.cqrl.reports_read} report letti, ${d.cqrl.reports_malformed} illeggibili e non contati`);
  else notes.push("review: non osservabili");
  if (!d.lint) notes.push("lint: non osservabile");
  return (
    <div className="flex flex-col gap-2">
      <table data-conteggi-tabella className="sd-type-body-small w-full border-collapse">
        <caption className="sr-only">Conteggi per gravità, mai un totale senza gravità</caption>
        <thead>
          <tr>
            <th scope="col" className={CELL}>Fonte</th>
            {SEVERITIES.map((s) => (
              <th key={s} scope="col" className={CELL}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {d.cqrl ? (
            <>
              <CountRow title="Verdetti delle review" counts={d.cqrl.verdicts} />
              <CountRow title="Finding delle review" counts={d.cqrl.finding} />
            </>
          ) : null}
          {d.lint ? <CountRow title="Lint della wiki" counts={d.lint} /> : null}
        </tbody>
      </table>
      <p className="sd-type-body-small text-on-surface-variant">{notes.join(" · ")}</p>
      {(d.malformed ?? []).length ? (
        <ul className="flex flex-col gap-1">
          {d.malformed!.map((m, i) => (
            <li key={`${m.source}#${i}`} className="sd-type-body-small text-on-surface-variant [overflow-wrap:anywhere]">
              {`${m.source}: ${m.reason} (non contato)`}
            </li>
          ))}
        </ul>
      ) : null}
      <table data-esiti-letti className="sd-type-body-small w-full border-collapse">
        <caption className="sd-type-label-large pb-1 text-left text-on-surface">{`Esiti letti (${shape.readings.length})`}</caption>
        <thead>
          <tr>
            {["Gravità", "Esito", "Fonte · età"].map((h, i) => (
              <th key={h} scope="col" className={i === 0 ? FIRST_CELL : CELL}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {shape.readings.map((r, i) => (
            <tr key={`${r.source}#${i}`}>
              <td className={FIRST_CELL}><SeverityMark severity={r.severity} /></td>
              <td className={CELL}><Quote text={r.text} source={r.source} /></td>
              <td className={CELL}>
                <Provenance source={r.source} seconds={typeof r.age_seconds === "number" ? r.age_seconds + base : null} of="shape" />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The steps of the check before a release, in order, each with its outcome (word + symbol), source and age. */
export function GateShape({ shape, base }: { shape: Shape; base: number }) {
  const d = shape.data;
  const line = [`ultimo tag di release: ${d.tag}`];
  if (d.bypass?.present) line.push(`gate scavalcato con motivo dichiarato${d.bypass.reason ? `: ${d.bypass.reason}` : ""}`);
  return (
    <div className="flex flex-col gap-2">
      <p className="sd-type-body-small text-on-surface-variant">{line.join(" · ")}</p>
      <ol aria-label="Passi del controllo prima del rilascio" className="flex flex-col gap-2">
        {shape.readings.map((r, i) => (
          <li
            key={`${r.number}#${i}`}
            data-esito={r.outcome}
            className={`${BOX} grid grid-cols-[1.6rem_minmax(0,1fr)] gap-2 ${
              r.outcome === "mancante" ? "border-2 border-sd-danger" : r.outcome === "non_osservabile" ? "border-dashed" : ""
            }`}
          >
            <span aria-hidden="true" className="text-center font-bold">{OUTCOME_GLYPH[r.outcome ?? ""] ?? "…"}</span>
            <span className="block min-w-0 [overflow-wrap:anywhere]">
              <strong>{r.number}. <Quote text={r.text} source={r.source} /></strong>
              {": "}
              <span data-esito-parola className="font-bold">{OUTCOME_WORD[r.outcome ?? ""] ?? r.outcome}</span>{" "}
              <SeverityMark severity={r.severity} />
              {r.reason ? <span className="sd-type-body-small block text-on-surface-variant">{r.reason}</span> : null}
              <Provenance
                source={r.source}
                seconds={typeof r.age_seconds === "number" ? r.age_seconds + base : null}
                of="shape"
                prefix={r.age_of === "tag" ? "tag di" : "dato di"}
              />
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Documents and relations: a summary of the wiki and the log entries read. */
export function DocumentsShape({ shape, base }: { shape: Shape; base: number }) {
  const d = shape.data;
  const states = Object.entries(d.pages_by_status ?? {}).map(([s, n]) => `${s.replace(/_/g, " ")} ${n}`).join(" · ");
  const rel = d.relations ?? {};
  const origins = Object.entries(rel.by_origin ?? {}).map(([o, n]) => `${ORIGIN_WORD[o] ?? o} ${n}`).join(" · ");
  const rows: [string, string][] = [
    ["Pagine della wiki", `${d.pages_total} (${states})`],
    ["Relazioni", `${rel.total} (${origins}), ${rel.unresolved} non risolte`],
  ];
  if (rel.age_note) rows.push(["Età delle relazioni", rel.age_note]);
  if (d.last_log_entry) rows.push(["Ultima voce del registro", d.last_log_entry]);
  return (
    <div className="flex flex-col gap-2">
      <dl className="sd-type-body-small grid grid-cols-[max-content_minmax(0,1fr)] gap-x-3 gap-y-1">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-on-surface-variant">{k}</dt>
            <dd className="[overflow-wrap:anywhere]">{v}</dd>
          </div>
        ))}
      </dl>
      <ul data-documenti className="flex flex-col gap-2">
        {shape.readings.map((r, i) => (
          <li key={`${r.page}#${i}`} className={`${BOX} [overflow-wrap:anywhere]`}>
            <code className="font-bold">{r.page}</code>
            {r.title ? ` — ${r.title}` : ""}
            <span className={`${BODY} block`}>
              <SeverityMark severity={r.severity} /> <Quote text={r.text} source={r.source} />
            </span>
            {r.page_status ? <span className="sd-type-body-small text-on-surface-variant">{`stato della pagina: ${r.page_status} · `}</span> : null}
            <Provenance source={r.source} seconds={typeof r.age_seconds === "number" ? r.age_seconds + base : null} of="shape" />
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ShapeBody({ c, base }: { c: Composed; base: number }) {
  const shape = c.shape!;
  if (shape.shape === "soglia") return <ThresholdShape shape={shape} base={base} />;
  if (shape.shape === "esiti") return <OutcomesShape shape={shape} base={base} />;
  if (shape.shape === "gate") return <GateShape shape={shape} base={base} />;
  if (shape.shape === "documenti") return <DocumentsShape shape={shape} base={base} />;
  return <ReadingList readings={shape.readings} base={base} />;
}

export { Age };
