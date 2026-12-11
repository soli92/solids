import type { PanelDefinition } from "@/panels/registry";
import type { ChannelView } from "@/lib/use-channel";
import {
  SCOPE_SENTENCE,
  readSource,
  type FlowArc,
  type FlowNode,
  type RunningAgent,
  type SessionFlow,
} from "./reading";
import { useHeld } from "./use-held";
import { Arcs, Legend, Nodes, RunningNow, Sessions } from "./sections";

/**
 * The flow of the agents: who is running now (sub-agent transcripts), the agents of the event store grouped by
 * state, who launched whom and the sequence per session. Every datum carries its source and its age; a source
 * that cannot be read says «non osservabile» with its reason, a capability that is switched off says «spenta».
 * Nothing is deduced: an arc exists only where an event carries its parent.
 */
function AgentFlowPanel({ channel }: { channel: ChannelView }) {
  const panels = channel.snapshot?.panels ?? [];
  const settled = channel.snapshot !== null;
  const nodes = useHeld(readSource<FlowNode>(panels, "flusso", "flusso.nodi", settled));
  const arcs = useHeld(readSource<FlowArc>(panels, "flusso", "flusso.archi", settled));
  const live = useHeld(readSource<number>(panels, "flusso", "flusso.in_corso", settled));
  const sessions = useHeld(readSource<SessionFlow>(panels, "flussi_sessioni", "flussi_sessioni", settled));
  const running = useHeld(readSource<RunningAgent>(panels, "subagenti_in_corso", "subagenti_in_corso", settled));
  return (
    <div id="flusso-corpo" className="flex flex-col gap-4">
      <p className="sd-type-body-small text-on-surface-variant" data-fl-perimetro="">
        Perimetro: {SCOPE_SENTENCE}.
      </p>
      <RunningNow source={running} channel={channel} />
      <Nodes source={nodes} live={live} channel={channel} />
      <Arcs source={arcs} nodes={nodes} channel={channel} />
      <Sessions source={sessions} channel={channel} />
      <Legend />
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "agent-flow",
  sector: "agent-flow",
  order: 10,
  title: "Agenti, sub-agenti e chi ha lanciato chi",
  Component: AgentFlowPanel,
};
