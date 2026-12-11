import { useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { announce } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import { useKeptValue } from "@/lib/kept-ui";
import { cn } from "@/lib/utils";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { Block, SCOPE, blockKey, type RowContext } from "./block";
import { verify, type CheckResult } from "./boundary-check";
import { BoundaryNote } from "./boundary-note";
import { LEVEL_LABELS } from "./rules";
import {
  BY_DEPARTMENT,
  BY_SEVERITY,
  agentsFromPanels,
  buildStructure,
  channelToDeclare,
  withChannel,
  type ChannelState,
  type ReportStructure,
} from "./structure";
import { useFacts } from "./use-facts";
import type { FactsPayload } from "./types";

const GROUPINGS = [
  [BY_DEPARTMENT, "Per reparto"],
  [BY_SEVERITY, "Per gravità"],
] as const;

/** The phrase every fact carries while the channel is not connected, written once on the fact of the channel. */
function channelPhrase(channel: ChannelView): string {
  return `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
}

interface View {
  payload: FactsPayload | null;
  structure: ReportStructure | null;
  /** Why the report cannot be drawn: the facts are not readable or the plan does not hold together. */
  problem: string | null;
}

/**
 * The report: the composer's plan drawn as groups of rows, one row per fact. Nothing here writes a claim: the text
 * of a fact is its source's, frames and links are the plan's, the scope phrases are the constants of `rules.ts`.
 * The grouping button and the «Solo» filter are only state of the view, kept by id.
 */
function ReportPanel({ channel }: { channel: ChannelView }) {
  const read = useFacts(channel.snapshot);
  const [groupingChoice, setGrouping] = useKeptValue(keptId(SCOPE, "grouping"));
  const [filterChoice, setFilter] = useKeptValue(keptId(SCOPE, "filter"));
  const everConnected = useRef(false);
  if (channel.status === "connesso") everConnected.current = true;

  const { agents, unreadable } = agentsFromPanels(channel.snapshot?.panels);
  const wasConnected = everConnected.current;
  const channelState: ChannelState = {
    state: channel.status,
    sinceS: channel.notConnectedForS,
    everConnected: wasConnected,
  };
  const phrase = channel.status === "connesso" ? null : channelPhrase(channel);
  const declared = channelToDeclare(channelState);

  const view = useMemo<View>(() => {
    if (!read.payload) return { payload: null, structure: null, problem: read.problem };
    try {
      const state: ChannelState = { state: channel.status, sinceS: channel.notConnectedForS, everConnected: wasConnected };
      const payload = withChannel(read.payload, state, declared ? phrase : null);
      const grouping = GROUPINGS.some(([key]) => key === groupingChoice) ? groupingChoice : null;
      const structure = buildStructure(payload, { grouping, agents, unreadable, filter: filterChoice || null });
      return { payload, structure, problem: null };
    } catch (problem) {
      return { payload: null, structure: null, problem: problem instanceof Error ? problem.message : String(problem) };
    }
  }, [read.payload, read.problem, channel.status, channel.notConnectedForS, wasConnected, declared, phrase, groupingChoice, filterChoice, agents, unreadable]);

  // The verifier looks at the DOM that was drawn, after every render; the result changes state only when it differs,
  // so this does not loop.
  const rootRef = useRef<HTMLDivElement>(null);
  const getRoot = useCallback(() => rootRef.current, []);
  const [check, setCheck] = useState<CheckResult | null>(null);
  useLayoutEffect(() => {
    const el = rootRef.current;
    const next = el && view.payload && view.structure ? verify(el, view.payload) : null;
    setCheck((prev) => (JSON.stringify(prev) === JSON.stringify(next) ? prev : next));
  });

  const structure = view.structure;
  const shownGrouping = structure?.grouping ?? null;
  const activeFilter = structure?.filter ?? null;
  const settled = read.settled;

  const toggleFilter = (level: string) => {
    const next = activeFilter === level ? "" : level;
    setFilter(next);
    announce(next ? `Filtro attivo: solo ${LEVEL_LABELS[next]}.` : "Filtro tolto: tutti i gruppi.");
  };
  const row: RowContext = {
    readAtMs: read.readAtMs,
    nowMs: channel.nowMs,
    staleChannel: phrase,
    channelPhrase: declared ? phrase : null,
    filter: activeFilter,
    onFilter: toggleFilter,
  };

  return (
    <div ref={rootRef} className="resoconto flex min-w-0 flex-col gap-3" data-resoconto-pronto={settled ? "" : undefined}>
      <p id="st-resoconto" className="sd-type-body-large text-on-surface-variant">
        I fatti sulla factory, per reparto o per gravità. Il testo di ogni fatto è quello della sua fonte.
      </p>
      {/* Always rendered, whatever the data: the buttons the person reaches are never unmounted by a restart. */}
      <div role="group" aria-label="Raggruppamento del Resoconto" className="re-controllo flex flex-wrap gap-2">
        {GROUPINGS.map(([key, label]) => (
          <Button
            key={key}
            type="button"
            size="sm"
            variant="outline"
            data-grp={key}
            aria-pressed={shownGrouping === key}
            // pressed: a thicker border and bold text (the shape morph of the toggle is the third cue), never the colour alone
            className="text-on-surface aria-pressed:border-[length:var(--sd-border-width-thick)] aria-pressed:font-bold"
            onClick={() => setGrouping(key)}
          >
            {label}
          </Button>
        ))}
        <Button
          type="button"
          size="sm"
          variant="ghost"
          className="re-togli text-on-surface"
          hidden={!activeFilter}
          onClick={() => {
            setFilter("");
            announce("Filtro tolto: tutti i gruppi.");
          }}
        >
          {activeFilter ? `Mostra tutto (ora solo ${LEVEL_LABELS[activeFilter]})` : "Mostra tutto"}
        </Button>
      </div>
      <div data-corpo="" className="re min-w-0" aria-busy={settled ? undefined : true}>
        {view.problem !== null ? (
          <p
            data-non-osservabile=""
            className={cn(
              "re-p re-guasto max-w-[72ch] border-s-[length:var(--sd-border-width-thick)] border-double border-sd-danger px-2 py-1 sd-type-body-medium text-on-surface wrap-anywhere",
            )}
          >
            non osservabile: {view.problem}
          </p>
        ) : structure ? (
          <>
            {structure.blocks.map((block) => (
              <Block key={blockKey(block)} block={block} row={row} />
            ))}
            <p data-info-default="" className="re-nota mb-2 mt-1 max-w-[72ch] sd-type-body-small text-on-surface-variant">
              {structure.infoNote}
            </p>
          </>
        ) : null}
      </div>
      <BoundaryNote result={check} root={getRoot} payload={view.payload} />
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "report",
  sector: "overview",
  order: 8,
  title: "Resoconto",
  Component: ReportPanel,
};
