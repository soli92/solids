import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import { announce } from "@/lib/announce";
import { useKeptValue } from "@/lib/kept-ui";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import { OUTCOME_WORDS, readSource, type RunningAgent } from "@/panels/agent-flow/reading";
import { Block, RunningNow, Unavailable } from "@/panels/agent-flow/sections";
import { useHeld } from "@/panels/agent-flow/use-held";
import { clearOverlay, setLit, setPath, type Mark } from "@/panels/wiki-map/overlay";
import { ShapeMark, shapeOf, toneClass } from "@/panels/wiki-map/overlay-layer";
import { useWikiMap } from "@/panels/wiki-map/store";
import type { PanelDefinition } from "@/panels/registry";
import { PLAYBACK_MS, TICK_MS, VISIBLE_FLOWS, buildTimeline, litAt, playbackDuration, type Flow, type PageRead } from "./playback";

const SCOPE = "wiki-flows";
const BUTTON =
  "sd-type-label-large inline-flex min-h-12 min-w-12 items-center justify-center rounded-corner-full border border-outline px-4 text-on-surface state-layer focus-ring";

interface PathAgent {
  task_id: string;
  agent: string;
  session: string;
  readings: PageRead[];
}

/** Agents with the pages they read, in order: the running ones and those of the recorded flows. */
function pathAgents(flows: Flow[], running: RunningAgent[]): PathAgent[] {
  const found = new Map<string, PathAgent>();
  for (const f of flows) {
    for (const a of f.agents ?? []) {
      if (a.task_id && (a.readings ?? []).length) {
        found.set(a.task_id, { task_id: a.task_id, agent: a.agent ?? "agente non registrato", session: String(f.session ?? "").slice(0, 8), readings: a.readings! });
      }
    }
  }
  for (const a of running) {
    const readings = (a.readings ?? []) as PageRead[];
    if (readings.length) found.set(a.task_id, { task_id: a.task_id, agent: a.agent, session: String(a.session ?? ""), readings });
  }
  return [...found.values()];
}

function FlowIcon({ index }: { index: number }) {
  return (
    <svg viewBox="0 0 64 24" aria-hidden="true" focusable="false" className="h-6 w-16 shrink-0">
      <ShapeMark shape={shapeOf(index)} cx={13} cy={12} r={9} className={`fill-surface stroke-[2.5] ${toneClass(index)}`} />
      <text x={13} y={15.6} textAnchor="middle" className="fill-on-surface text-[10px] font-bold">
        {index + 1}
      </text>
      <line x1={26} y1={12} x2={62} y2={12} strokeWidth={2} className={toneClass(index)} />
    </svg>
  );
}

function WikiFlowsPanel({ channel }: { channel: ChannelView }) {
  const panels = channel.snapshot?.panels ?? [];
  const settled = channel.snapshot !== null;
  const sessions = useHeld(readSource<Flow>(panels, "flussi_sessioni", "flussi_sessioni", settled));
  const running = useHeld(readSource<RunningAgent>(panels, "subagenti_in_corso", "subagenti_in_corso", settled));
  const map = useWikiMap(channel.nowMs, channel.status);
  const nodes = useMemo(() => (map.payload?.status === "ok" ? (map.payload.nodes ?? []) : []), [map.payload]);

  // While it plays the flows do not change under the playback: a new read waits for the end.
  const [playing, setPlaying] = useState(false);
  const frozen = useRef<Flow[] | null>(null);
  const flows = playing && frozen.current ? frozen.current : sessions.items;
  const nodeKey = nodes.map((n) => n.id).join("|");
  const signature = useMemo(() => JSON.stringify(flows) + "#" + nodeKey, [flows, nodeKey]);
  const timeline = useMemo(() => buildTimeline(flows, nodes.map((n) => n.id)), [flows, nodes]);

  const [clock, setClock] = useState({ signature: "", at: 0 });
  const at = clock.signature === signature ? clock.at : 0;
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const live = useRef({ timeline, signature, at });
  live.current = { timeline, signature, at };

  const stop = useCallback(() => {
    if (timer.current !== null) clearInterval(timer.current);
    timer.current = null;
    frozen.current = null;
    setPlaying(false);
  }, []);
  useEffect(() => stop, [stop]);

  const summary = (position: number) => {
    const lit = litAt(live.current.timeline, position);
    return { pages: new Set(lit.map((r) => r.node)).size, flows: new Set(lit.map((r) => r.flow)).size };
  };

  const play = () => {
    if (playing) {
      stop();
      announce(`Riproduzione in pausa. Pagine toccate: ${summary(at).pages}.`);
      return;
    }
    const { timeline: tl, signature: sig } = live.current;
    const from = at >= tl.length ? 0 : at;
    let midway = from >= tl.length / 2;
    const started = performance.now();
    frozen.current = flows;
    setPlaying(true);
    announce(
      `Riproduzione avviata: ${flows.length} flussi, circa ${Math.round(PLAYBACK_MS / 1000)} secondi. Il numero di pagine toccate può salire e scendere: un punto si spegne per decadimento. Il riassunto arriva a metà e alla fine, non a ogni passo.`,
    );
    setClock({ signature: sig, at: from });
    timer.current = setInterval(() => {
      const position = Math.min(tl.length, from + ((performance.now() - started) * tl.length) / PLAYBACK_MS);
      setClock({ signature: sig, at: position });
      const lit = litAt(tl, position);
      const pages = new Set(lit.map((r) => r.node)).size;
      const active = new Set(lit.map((r) => r.flow)).size;
      if (position >= tl.length) {
        stop();
        announce(`Riproduzione conclusa, pagine toccate alla fine della registrazione: ${pages} (le altre si sono spente per decadimento), ${active} flussi attivi.`);
      } else if (!midway && position >= tl.length / 2) {
        midway = true;
        announce(`A metà della riproduzione, pagine toccate: ${pages}, ${active} flussi attivi.`);
      }
    }, TICK_MS);
  };

  const step = () => {
    stop();
    const next = live.current.timeline.touches.find((t) => t.t > at + 1e-9);
    if (!next) {
      announce("Nessun altro evento nei flussi.");
      return;
    }
    setClock({ signature, at: next.t });
    announce(`Evento successivo. Pagine toccate: ${summary(next.t).pages}.`);
  };

  const rewind = () => {
    stop();
    setClock({ signature, at: 0 });
    announce("Flussi riportati all'inizio: nessuna pagina toccata.");
  };

  // The lit pages on the map.
  const lit = useMemo(() => litAt(timeline, at), [timeline, at]);
  useEffect(() => {
    const perNode = new Map<number, number>();
    const marks: Mark[] = lit.map((r) => {
      const j = perNode.get(r.node) ?? 0;
      perNode.set(r.node, j + 1);
      return { key: `${r.flow}:${r.node}`, node: r.node, shape: shapeOf(r.flow), radius: 6 + (r.level - 1) + j * 5, label: r.flow + 1, tone: r.flow % 5, level: r.level };
    });
    setLit(marks);
  }, [lit]);

  // The path of reading of one agent.
  const agents = useMemo(() => pathAgents(sessions.items, running.items), [sessions.items, running.items]);
  const [chosen, setChosen] = useKeptValue(keptId(SCOPE, "path"));
  const agent = agents.find((a) => a.task_id === chosen) ?? null;
  const indexOf = useMemo(() => new Map(nodes.map((n, i) => [n.id, i])), [nodes]);
  const onMap = agent ? agent.readings.filter((r) => indexOf.has(r.page)) : [];
  useEffect(() => {
    if (!agent) {
      setPath({ marks: [], segments: [] });
      return;
    }
    const steps = agent.readings.map((r, k) => ({ step: k + 1, node: indexOf.get(r.page) })).filter((s): s is { step: number; node: number } => s.node !== undefined);
    setPath({
      marks: steps.map((s) => ({ key: `step:${s.step}`, node: s.node, shape: "circle", radius: 7, label: s.step, tone: 0, level: 0 })),
      segments: steps.slice(1).map((s, j) => ({ step: s.step, from: steps[j].node, to: s.node })),
    });
  }, [agent, indexOf]);
  useEffect(() => clearOverlay, []);

  const [allFlows, setAllFlows] = useKeptValue(keptId(SCOPE, "all-flows"));
  const total = flows.length;
  const firstShown = allFlows === "1" ? 0 : Math.max(0, total - VISIBLE_FLOWS);

  const stale = channel.commandsEnabled ? null : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const detail = (sessions.reading?.detail ?? {}) as { limit?: string; status?: string; reason?: string | null };
  const hasPlayback = sessions.state === "ok" && timeline.touches.length > 0;
  const playLabel = playing ? "Metti in pausa" : at >= timeline.length ? "Riproduci di nuovo" : at > 0 ? "Riprendi la riproduzione" : "Riproduci";
  const readAge = sessions.panel && sessions.reading ? ageSeconds(sessions.reading.age_seconds, sessions.panel.receivedAtMs, channel.nowMs) : null;
  const lastEvent = sessions.panel && typeof sessions.reading?.data_age_seconds === "number" ? ageSeconds(sessions.reading.data_age_seconds, sessions.panel.receivedAtMs, channel.nowMs) : null;
  const distinct = new Set(lit.map((r) => r.node)).size;

  return (
    <div id="wiki-flows" data-state={sessions.state} className="flex flex-col gap-4">
      <p className="sd-type-body-medium text-on-surface-variant">Le sessioni registrate. Riproducile per vedere sulla mappa quali pagine hanno toccato.</p>

      <RunningNow source={running} channel={channel} />

      <Block id="percorso" title="Percorso di lettura" stale={stale}>
        <p className="flex flex-wrap items-center gap-2">
          <label htmlFor="wiki-flows-path" className="sd-type-body-medium text-on-surface">
            Agente
          </label>
          <select
            id="wiki-flows-path"
            value={agent ? agent.task_id : ""}
            onChange={(event) => setChosen(event.target.value)}
            className="sd-type-body-medium min-h-12 max-w-full rounded-corner-small border border-outline bg-surface px-3 text-on-surface focus-ring"
          >
            <option value="">nessuno</option>
            {agents.map((a) => (
              <option key={a.task_id} value={a.task_id}>
                {a.agent} · sessione {a.session} · {a.readings.length} letture
              </option>
            ))}
          </select>
        </p>
        <p id="wiki-flows-path-legend" className="sd-type-body-small text-on-surface-variant">
          {!agent
            ? agents.length
              ? "Scegli un agente per vedere le pagine che ha letto, in ordine."
              : "Nessun agente con pagine della wiki lette fra quelli in corso, recenti o registrati."
            : `Percorso di ${agent.agent}: ${agent.readings.length} letture. Sulla mappa ogni pagina letta porta il numero del passo e una linea la unisce alla successiva; l'elenco qui sotto è lo stesso percorso in ordine.${agent.readings.length - onMap.length ? ` ${agent.readings.length - onMap.length} letture sono di pagine non disegnate sulla mappa.` : ""}${map.layout ? "" : " La mappa non è disegnata in questa forma: vale l’elenco."}`}
        </p>
        <ol aria-label="Pagine lette, in ordine" hidden={!agent} className="flex list-decimal flex-col gap-1 pl-6">
          {(agent?.readings ?? []).map((r, k) => (
            <li key={`${k}:${r.page}`} data-pagina={r.page} className="sd-type-body-medium text-on-surface [overflow-wrap:anywhere]">
              {nodes[indexOf.get(r.page) ?? -1]?.title ?? r.page}{" "}
              <span className="sd-type-body-small text-on-surface-variant">
                {r.page} · {String(r.ts ?? "").slice(11, 19)}
                {indexOf.has(r.page) ? "" : " · non disegnata sulla mappa"}
              </span>
            </li>
          ))}
        </ol>
      </Block>

      <Block id="flussi" title="Flussi" stale={stale}>
        {sessions.state !== "ok" ? (
          <Unavailable source={sessions} subject="Flussi" nowMs={channel.nowMs} />
        ) : (
          <div id="wiki-flows-source" className="flex flex-col gap-1">
            {total === 0 ? (
              <p className="sd-type-body-medium text-on-surface">
                <strong>Nessun flusso registrato.</strong> {detail.reason ?? sessions.emptyLabel ?? ""}
              </p>
            ) : (
              <p className="sd-type-body-medium text-on-surface">
                <strong>{total} flussi registrati.</strong>
                {detail.status === "stantia" ? <strong> Dato stantio: {detail.reason ?? "ultimo evento oltre 24 ore fa"}.</strong> : null}
                {total > 0 && !hasPlayback
                  ? nodes.length === 0
                    ? " La mappa della wiki non è letta: nessuna pagina da accendere, quindi nessuna riproduzione."
                    : ` Nessun flusso nomina pagine della mappa${timeline.notOnMap ? ` (${timeline.notOnMap} nominate non sono fra le pagine disegnate)` : ""}: niente da accendere, quindi nessuna riproduzione.`
                  : null}
              </p>
            )}
            <SourceLine
              source={sessions.reading?.source ?? sessions.panel?.source}
              ageS={readAge}
              note={[lastEvent !== null ? `ultimo evento ${lastEvent} s fa` : null, detail.limit ? `limite: ${detail.limit}` : null].filter(Boolean).join(" · ") || null}
            />
          </div>
        )}

        {hasPlayback ? (
          <div className="flex flex-col gap-2">
            <div role="group" aria-label="Riproduzione dei flussi" className="flex flex-wrap gap-2">
              <button type="button" id="wiki-flows-play" className={BUTTON} onClick={play}>
                {playLabel}
              </button>
              <button type="button" id="wiki-flows-step" className={BUTTON} onClick={step}>
                Passo
              </button>
              <button type="button" id="wiki-flows-reset" className={BUTTON} onClick={rewind}>
                Dall&apos;inizio
              </button>
            </div>
            <p id="wiki-flows-count" className="sd-type-body-large text-on-surface">
              pagine toccate: {distinct}
            </p>
            <p id="wiki-flows-time" className="sd-type-body-small text-on-surface-variant">
              Tempo registrato: {Math.round(at)} s su {Math.round(timeline.length)} s. Un punto si spegne dopo {Math.round(timeline.window)} s senza nuovi tocchi.
            </p>
          </div>
        ) : null}

        <ul aria-label="Flussi registrati" id="wiki-flows-list" className="flex flex-col gap-2">
          {flows.slice(firstShown).map((f, k) => {
            const i = firstShown + k;
            const pages = f.wiki_pages?.length ? `${f.wiki_pages.length} pagine della wiki nominate` : (f.wiki_note ?? "il flusso non nomina pagine della wiki");
            return (
              <li key={f.session} data-esito={f.outcome} data-flusso-n={i + 1} className="flex items-start gap-3 rounded-corner-small bg-surface-container px-3 py-2">
                <FlowIcon index={i} />
                <span className="flex min-w-0 flex-col [overflow-wrap:anywhere]">
                  <span className="sd-type-body-medium text-on-surface">
                    <strong>Flusso {i + 1}</strong> <span className="sd-type-body-small text-on-surface-variant">sessione {f.session}</span>
                  </span>
                  <span className="sd-type-body-small text-on-surface-variant">{(f.sequence ?? []).map((a) => a ?? "agente non registrato").join(" → ") || "nessun agente"}</span>
                  <span className="sd-type-body-small text-on-surface-variant">
                    {OUTCOME_WORDS[f.outcome ?? ""] ?? f.outcome ?? "esito non registrato"} · durata {f.duration_seconds === undefined ? "non osservabile" : playbackDuration(f.duration_seconds)} · {pages}
                  </span>
                </span>
              </li>
            );
          })}
        </ul>
        {total > VISIBLE_FLOWS ? (
          <p>
            <button type="button" id="wiki-flows-all" aria-expanded={allFlows === "1"} className={BUTTON} onClick={() => setAllFlows(allFlows === "1" ? "" : "1")}>
              {allFlows === "1" ? `Mostra solo gli ultimi ${VISIBLE_FLOWS}` : `Mostra tutti i ${total} flussi`}
            </button>
          </p>
        ) : null}
      </Block>
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "wiki-flows",
  sector: "wiki-graph",
  order: 30,
  title: "Flussi",
  Component: WikiFlowsPanel,
};

