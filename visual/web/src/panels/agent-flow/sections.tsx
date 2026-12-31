import { useEffect, useRef, type ReactNode } from "react";
import { SourceLine } from "@/features/source-line";
import { ageSeconds, humanAgo, channelStaleNote } from "@/lib/age";
import { announce } from "@/lib/announce";
import type { ChannelView } from "@/lib/use-channel";
import { Group } from "./group";
import {
  EVENT_SOURCE,
  OUTCOME_WORDS,
  RUNNING_WORDS,
  duration,
  eventAge,
  newestTs,
  parseTs,
  stateWord,
  type FlowArc,
  type FlowNode,
  type RunningAgent,
  type SessionFlow,
  type Source,
} from "./reading";

const STATE_ORDER = ["in corso", "bloccato", "interrotto", "finito"];

/** A block that sits under a heading of the panel; the heading names it for assistive technology. */
export function Block({ id, title, children, stale }: { id: string; title: string; children: ReactNode; stale?: string | null }) {
  return (
    <section data-flusso={id} aria-labelledby={`fl-${id}`} data-stantio-canale={stale ?? undefined} className="flex flex-col gap-2">
      <h4 id={`fl-${id}`} className="sd-type-title-medium text-on-surface">
        {title}
      </h4>
      {children}
    </section>
  );
}

/** What a source that cannot give its data says: never a zero, never an empty list that looks like «nothing happened». */
export function Unavailable({ source, subject, nowMs }: { source: Source<unknown>; subject: string; nowMs: number }) {
  if (source.state === "loading") {
    return <p className="sd-type-body-medium text-on-surface">In attesa del primo dato: nessuna lettura ancora ricevuta.</p>;
  }
  const off = source.state === "off";
  return (
    <div data-fl-stato={source.state} className="flex flex-col gap-1">
      <p className="sd-type-body-medium text-on-surface" data-fl-valore="">
        {off ? `${subject}: spenta` : `${subject}: non osservabile`}
      </p>
      <p className="sd-type-body-medium text-on-surface" data-fl-ragione="">
        {source.reason}
        {off ? ". Spento non è un guasto: è una scelta della configurazione." : ""}
      </p>
      {source.panel ? (
        <SourceLine source={source.reading?.source ?? source.panel.source} ageS={source.reading ? ageSeconds(source.reading.age_seconds, source.panel.receivedAtMs, nowMs) : null} />
      ) : null}
    </div>
  );
}

function staleNote(channel: ChannelView): string | null {
  return channel.commandsEnabled
    ? null
    : channelStaleNote(channel.status, channel.notConnectedForS);
}

function Age({ seconds, label }: { seconds: number | null; label: string }) {
  return <span className="sd-type-body-small text-on-surface-variant">{seconds === null ? "età non databile" : `${label} ${humanAgo(seconds)}`}</span>;
}

function RowSource({ source, ageS }: { source: string; ageS: number | null }) {
  return <SourceLine source={source} ageS={ageS} className="[overflow-wrap:anywhere]" />;
}

/* ----------------------------------------------------------------- running sub-agents */

export function RunningNow({ source, channel }: { source: Source<RunningAgent>; channel: ChannelView }) {
  const stale = staleNote(channel);
  const detail = (source.reading?.detail ?? {}) as { in_progress?: number; cycle_seconds?: number };
  const running = detail.in_progress ?? 0;
  const before = useRef<number | null>(null);
  useEffect(() => {
    if (source.state !== "ok") return;
    if (before.current !== null && before.current !== running) {
      announce(running === 1 ? "1 sub-agente in corso." : `${running} sub-agenti in corso.`, "action", { flow: true });
    }
    before.current = running;
  }, [source.state, running]);

  const panel = source.panel;
  const readAge = panel && source.reading ? ageSeconds(source.reading.age_seconds, panel.receivedAtMs, channel.nowMs) : null;
  return (
    <Block id="adesso" title="Sub-agenti adesso" stale={stale}>
      {source.state !== "ok" ? (
        <Unavailable source={source} subject="Sub-agenti adesso" nowMs={channel.nowMs} />
      ) : (
        <>
          <p className="sd-type-body-medium text-on-surface" data-fl-adesso={running}>
            {source.items.length === 0
              ? `Nessun sub-agente in corso. ${source.emptyLabel ?? ""}`
              : running === 1
                ? "1 sub-agente in corso."
                : `${running} sub-agenti in corso.`}
          </p>
          <SourceLine
            source={source.reading?.source ?? panel?.source}
            ageS={readAge}
            note={`ciclo di lettura ${typeof detail.cycle_seconds === "number" ? `${detail.cycle_seconds} s` : "non dichiarato"}`}
          />
          <ul aria-label="Sub-agenti in corso e recenti" className="flex flex-col gap-2">
            {source.items.map((agent) => {
              const since =
                agent.status === "finito"
                  ? `finito ${duration(agent.seconds === undefined ? undefined : ageSeconds(agent.seconds, panel!.receivedAtMs, channel.nowMs))} fa`
                  : agent.status === "senza_notizie"
                    ? `senza notizie da ${duration(agent.silence_seconds === undefined ? undefined : ageSeconds(agent.silence_seconds, panel!.receivedAtMs, channel.nowMs))}`
                    : `in corso da ${duration(agent.seconds === undefined ? undefined : ageSeconds(agent.seconds, panel!.receivedAtMs, channel.nowMs))}`;
              const pages = (agent.readings ?? []).length;
              return (
                <li
                  key={agent.task_id}
                  data-agente={agent.agent}
                  data-fl-sub={agent.status}
                  className="rounded-corner-small bg-surface-container px-3 py-2"
                >
                  <p className="sd-type-body-medium text-on-surface [overflow-wrap:anywhere]">
                    <strong>{agent.agent}</strong> · {RUNNING_WORDS[agent.status] ?? agent.status}
                  </p>
                  <p className="sd-type-body-small text-on-surface-variant">
                    {since} · sessione {agent.session ?? "non dichiarata"} ·{" "}
                    {pages === 1 ? "1 pagina della wiki letta" : `${pages} pagine della wiki lette`}
                  </p>
                  <RowSource source={source.reading?.source ?? panel?.source ?? "non dichiarata"} ageS={agent.seconds === undefined || !panel ? null : ageSeconds(agent.status === "senza_notizie" ? agent.silence_seconds : agent.seconds, panel.receivedAtMs, channel.nowMs)} />
                </li>
              );
            })}
          </ul>
        </>
      )}
    </Block>
  );
}

/* ----------------------------------------------------------------- nodes */

const stateKey = (n: FlowNode) => (n.in_progress ? "in corso" : n.status ? stateWord(n.status) : "stato non registrato");

export function Nodes({ source, live, channel }: { source: Source<FlowNode>; live: Source<number>; channel: ChannelView }) {
  const stale = staleNote(channel);
  const last = newestTs(source.items);
  const sourceName = source.reading?.source ?? EVENT_SOURCE;
  if (source.state !== "ok") {
    return (
      <Block id="nodi" title="Agenti nel flusso" stale={stale}>
        <Unavailable source={source} subject="Agenti nel flusso" nowMs={channel.nowMs} />
      </Block>
    );
  }
  const alive = source.items.filter((n) => n.in_progress).length;
  const discordant = live.state === "ok" && typeof live.reading?.value === "number" && live.reading.value !== alive;
  const byState = new Map<string, FlowNode[]>();
  for (const node of source.items) {
    const key = stateKey(node);
    byState.set(key, [...(byState.get(key) ?? []), node]);
  }
  const keys = [...byState.keys()].sort((a, b) => {
    const ia = STATE_ORDER.indexOf(a);
    const ib = STATE_ORDER.indexOf(b);
    return (ia < 0 ? STATE_ORDER.length : ia) - (ib < 0 ? STATE_ORDER.length : ib) || a.localeCompare(b);
  });
  return (
    <Block id="nodi" title="Agenti nel flusso" stale={stale}>
      <p
        className="sd-type-body-large text-on-surface"
        data-fl-contatore=""
        data-accesi={alive}
        data-totale={source.items.length}
        data-discordante={discordant ? "si" : undefined}
      >
        {alive === 1 ? "1 agente in corso" : `${alive} agenti in corso`} in questo momento, su {source.items.length} nel registro
      </p>
      <SourceLine source={sourceName} ageS={source.panel && source.reading ? ageSeconds(source.reading.age_seconds, source.panel.receivedAtMs, channel.nowMs) : null} />
      {source.items.length === 0 ? (
        <p className="sd-type-body-medium text-on-surface">{source.emptyLabel ?? "nessun agente"}</p>
      ) : (
        <div className="flex flex-col gap-3">
          {keys.map((key) => {
            const members = (byState.get(key) ?? []).slice().sort((a, b) => (parseTs(b.ts) ?? -Infinity) - (parseTs(a.ts) ?? -Infinity));
            const ages = members.map((n) => eventAge(n.ts, last, source, channel.nowMs)).filter((a): a is number => a !== null);
            return (
              <Group
                key={key}
                groupKey={`nodi:${key}`}
                title={key === "in corso" ? "In corso" : `Spenti: ${key}`}
                total={members.length}
                source={sourceName}
                ageS={ages.length ? Math.min(...ages) : null}
                stale={stale}
                rows={members.map((n) => (
                  <li key={n.id} data-nodo-id={n.id} data-acceso={n.in_progress ? "si" : "no"} className="rounded-corner-small bg-surface-container px-3 py-2">
                    <p className="sd-type-body-medium text-on-surface [overflow-wrap:anywhere]">
                      <strong>{n.agent || "agente non registrato"}</strong> <code>{n.id}</code>{" "}
                      <span className="sd-type-label-large">
                        {n.in_progress ? "in corso" : `spento: ${n.status ? stateWord(n.status) : "stato non registrato"}`}
                      </span>{" "}
                      <Age seconds={eventAge(n.ts, last, source, channel.nowMs)} label="evento" />
                    </p>
                    <RowSource source={sourceName} ageS={eventAge(n.ts, last, source, channel.nowMs)} />
                  </li>
                ))}
              />
            );
          })}
        </div>
      )}
    </Block>
  );
}

/* ----------------------------------------------------------------- arcs */

export function Arcs({ source, nodes, channel }: { source: Source<FlowArc>; nodes: Source<FlowNode>; channel: ChannelView }) {
  const stale = staleNote(channel);
  const sourceName = source.reading?.source ?? EVENT_SOURCE;
  if (source.state !== "ok") {
    return (
      <Block id="archi" title="Chi ha lanciato chi" stale={stale}>
        <Unavailable source={source} subject="Chi ha lanciato chi" nowMs={channel.nowMs} />
      </Block>
    );
  }
  if (source.items.length === 0) {
    const count = nodes.state === "ok" ? nodes.items.length : null;
    return (
      <Block id="archi" title="Chi ha lanciato chi" stale={stale}>
        <p className="sd-type-body-medium text-on-surface" data-fl-senza-archi="">
          {count
            ? `Nessun collegamento: i ${count} agenti del registro non portano un padre (parent_id), e un collegamento nasce solo da quel campo. `
            : "Nessun collegamento: nessun evento registrato porta un padre (parent_id), e un collegamento nasce solo da quel campo. "}
          La parentela non è dedotta dal tempo né dal nome: se l’hook che registra i lanci dei sub-agenti non scrive il padre, qui non compare
          nulla. Non è un flusso vuoto: è un collegamento non registrato.
        </p>
        <SourceLine source={sourceName} ageS={source.panel && source.reading ? ageSeconds(source.reading.age_seconds, source.panel.receivedAtMs, channel.nowMs) : null} />
      </Block>
    );
  }
  const last = newestTs(source.items);
  const byParent = new Map<string, FlowArc[]>();
  for (const arc of source.items) byParent.set(arc.from, [...(byParent.get(arc.from) ?? []), arc]);
  const parents = [...byParent.entries()].sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0]));
  return (
    <Block id="archi" title="Chi ha lanciato chi" stale={stale}>
      <p className="sd-type-body-small text-on-surface-variant">Raggruppati per chi ha lanciato.</p>
      <div className="flex flex-col gap-3">
        {parents.map(([parent, children]) => {
          const sorted = children.slice().sort((a, b) => (parseTs(b.ts) ?? -Infinity) - (parseTs(a.ts) ?? -Infinity));
          const ages = sorted.map((a) => eventAge(a.ts, last, source, channel.nowMs)).filter((a): a is number => a !== null);
          return (
            <Group
              key={parent}
              groupKey={`archi:${parent}`}
              title={
                <>
                  <code>{parent}</code> ha lanciato
                </>
              }
              total={sorted.length}
              source={sourceName}
              ageS={ages.length ? Math.min(...ages) : null}
              stale={stale}
              note={
                children[0].parent_in_log ? null : (
                  <p className="sd-type-body-small text-on-surface-variant" data-fl-nota="">
                    padre non presente nel registro
                  </p>
                )
              }
              rows={sorted.map((a) => (
                <li key={`${a.from}>${a.to}`} data-arco-da={a.from} data-arco-a={a.to} className="rounded-corner-small bg-surface-container px-3 py-2">
                  <p className="sd-type-body-medium text-on-surface [overflow-wrap:anywhere]">
                    → <code>{a.to}</code> <Age seconds={eventAge(a.ts, last, source, channel.nowMs)} label="evento" />
                  </p>
                  <RowSource source={sourceName} ageS={eventAge(a.ts, last, source, channel.nowMs)} />
                </li>
              ))}
            />
          );
        })}
      </div>
    </Block>
  );
}

/* ----------------------------------------------------------------- sessions */

export function Sessions({ source, channel }: { source: Source<SessionFlow>; channel: ChannelView }) {
  const stale = staleNote(channel);
  const sourceName = source.reading?.source ?? EVENT_SOURCE;
  if (source.state !== "ok") {
    return (
      <Block id="sessioni" title="Flussi per sessione" stale={stale}>
        <Unavailable source={source} subject="Flussi per sessione" nowMs={channel.nowMs} />
      </Block>
    );
  }
  const detail = (source.reading?.detail ?? {}) as { limit?: string; status?: string; reason?: string | null };
  const flows = source.items
    .slice()
    .sort((a, b) => (parseTs(b.end_ts ?? b.start_ts) ?? -Infinity) - (parseTs(a.end_ts ?? a.start_ts) ?? -Infinity));
  const last = flows.length ? Math.max(...flows.map((f) => parseTs(f.end_ts ?? f.start_ts) ?? -Infinity)) : null;
  const lastMs = last !== null && Number.isFinite(last) ? last : null;
  const ages = flows.map((f) => eventAge(f.end_ts ?? f.start_ts, lastMs, source, channel.nowMs)).filter((a): a is number => a !== null);
  return (
    <Block id="sessioni" title="Flussi per sessione" stale={stale}>
      {detail.limit ? <p className="sd-type-body-small text-on-surface-variant">Limite: {detail.limit}.</p> : null}
      {flows.length === 0 ? (
        <>
          <p className="sd-type-body-medium text-on-surface" data-fl-nessun-flusso="">
            Nessun flusso registrato. {detail.reason ?? source.emptyLabel ?? ""}
          </p>
          <SourceLine source={sourceName} ageS={source.panel && source.reading ? ageSeconds(source.reading.age_seconds, source.panel.receivedAtMs, channel.nowMs) : null} />
        </>
      ) : (
        <>
          {detail.status === "stantia" ? (
            <p className="sd-type-body-medium text-on-surface" data-fl-stantia="">
              Dato stantio: {detail.reason ?? "ultimo evento oltre 24 ore fa"}.
            </p>
          ) : null}
          <Group
            groupKey="sessioni"
            title="Sessioni registrate"
            total={flows.length}
            source={sourceName}
            ageS={ages.length ? Math.min(...ages) : null}
            stale={stale}
            rows={flows.map((f) => {
              const age = eventAge(f.end_ts ?? f.start_ts, lastMs, source, channel.nowMs);
              return (
                <li key={f.session} data-sessione={f.session} className="rounded-corner-small bg-surface-container px-3 py-2">
                  <p className="sd-type-body-medium text-on-surface [overflow-wrap:anywhere]">
                    <code>{f.session}</code> · {OUTCOME_WORDS[f.outcome ?? ""] ?? f.outcome ?? "esito non registrato"} · durata {duration(f.duration_seconds)}
                  </p>
                  <p className="sd-type-body-small text-on-surface-variant [overflow-wrap:anywhere]">
                    {(f.sequence ?? []).map((a) => a ?? "agente non registrato").join(" → ") || "nessun agente"} ·{" "}
                    {(f.wiki_pages ?? []).length ? f.wiki_pages!.join(", ") : (f.wiki_note ?? "il flusso non nomina pagine della wiki")}
                  </p>
                  <RowSource source={sourceName} ageS={age} />
                </li>
              );
            })}
          />
        </>
      )}
    </Block>
  );
}

/* ----------------------------------------------------------------- legend */

export function Legend() {
  const rows: [string, string][] = [
    ["in corso", "lanciato e non ancora terminato"],
    ["spento: finito, interrotto, bloccato", "ha una terminazione registrata"],
    ["padre non presente nel registro", "il collegamento c’è, ma il padre non ha eventi propri"],
  ];
  return (
    <Block id="legenda" title="Legenda">
      <dl className="flex flex-col gap-1">
        {rows.map(([term, text]) => (
          <div key={term}>
            <dt className="sd-type-label-large inline text-on-surface">{term} — </dt>
            <dd className="sd-type-body-small inline text-on-surface-variant">{text}</dd>
          </div>
        ))}
      </dl>
      <p className="sd-type-body-small text-on-surface-variant">Ogni stato è scritto a parole: il colore non è l’unico segnale.</p>
    </Block>
  );
}
