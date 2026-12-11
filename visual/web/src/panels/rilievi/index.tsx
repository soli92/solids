import { useCallback, useRef, useState } from "react";
import { ScrollRegion } from "@/features/scroll-region";
import { SourceLine } from "@/features/source-line";
import { ageSeconds } from "@/lib/age";
import { announce, reportOutcome, resetOutcomes } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { CandidateItem } from "./candidate-item";
import { emptyMessage, readListening } from "./listening";
import { errorSentence, outcomeSentence, postAction } from "./send";
import type { Candidate, Decision } from "./types";
import { useRilievi } from "./use-rilievi";

const ACTIONS_NOTE_ID = "ril-azioni-stato";

interface Said {
  text: string;
  problem: boolean;
}

/**
 * Candidate findings proposed by the voice review, with the three decisions. This is the one panel that
 * writes, and it never writes by itself: each decision is a `POST /api/rilievi/azione`, run by the server's
 * single write point, which refuses a file changed after it was read (shown here with its reason, never
 * overwritten). A source that cannot be read says «non osservabile» with the reason: never an empty list.
 */
function RilieviPanel({ channel }: { channel: ChannelView }) {
  const { reading, candidates, refresh } = useRilievi(channel);
  const [flying, setFlying] = useState<ReadonlySet<string>>(new Set());
  const [said, setSaid] = useState<ReadonlyMap<string, Said>>(new Map());
  const live = useRef(channel);
  live.current = channel;
  const trigger = useRef<HTMLElement | null>(null);

  const decide = useCallback(
    async (candidate: Candidate, action: Decision, extra: { class?: string; reason?: string }, from: HTMLElement) => {
      if (!live.current.commandsEnabled) return;
      trigger.current = from;
      resetOutcomes();
      setFlying((current) => new Set(current).add(candidate.id));
      let outcome: Said;
      try {
        const { code, outcome: answer } = await postAction({ action, id: candidate.id, ...extra });
        outcome = outcomeSentence(action, code, answer);
        // What the candidate is now is said by the source: read again at once.
        if (code === 200) await refresh();
      } catch (problem) {
        outcome = { text: errorSentence(problem, action), problem: true };
      }
      setFlying((current) => {
        const next = new Set(current);
        next.delete(candidate.id);
        return next;
      });
      setSaid((current) => new Map(current).set(candidate.id, outcome));
      reportOutcome(outcome.text, outcome.problem);
      announce(outcome.text);
    },
    [refresh],
  );

  const listening = readListening(channel.snapshot?.panels);
  const connected = channel.commandsEnabled;
  const staleNote = connected
    ? null
    : `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`;
  const actions = reading?.actions ?? { available: false, reason: "stato delle azioni non letto", minutes: null };

  let state: "in-lettura" | "non-osservabile" | "con-candidati" | "nessuno" | "fermo" | "pausa";
  let message = "";
  if (!reading) {
    state = "in-lettura";
    message = "Lettura dei rilievi in corso.";
  } else if (!reading.observable || !connected) {
    state = "non-osservabile";
    const why = reading.observable ? `dati della plancia non aggiornati (${channel.reason})` : reading.reason;
    message =
      `Non osservabile: ${why}. La plancia non può dire se ci sono rilievi da confermare.` +
      (candidates.length ? " L'elenco qui sotto è l'ultimo letto: le azioni sono disattivate." : "");
  } else if ((reading.candidates ?? []).length === 0) {
    state = listening.key === "fermo" ? "fermo" : listening.key === "pausa" ? "pausa" : "nessuno";
    message = emptyMessage(listening.key);
  } else {
    state = "con-candidati";
    message =
      listening.key === "fermo"
        ? "Ascolto fermo: questi sono gli ultimi rilievi proposti."
        : listening.key === "pausa"
          ? "Ascolto in pausa: questi sono i rilievi proposti finora."
          : "";
  }

  const ageS = reading ? ageSeconds(reading.observable ? reading.last_block_age_s : null, reading.receivedAtMs, channel.nowMs) : null;
  const actionsNote = reading && !actions.available && state === "con-candidati" ? `Azioni disattivate: ${actions.reason}.` : "";
  const source = reading?.source ?? "<trascrizione>.estrattore.json";

  return (
    <div className="flex flex-col gap-3" data-stato={state} data-ascolto={listening.key} data-pronto={reading ? "true" : undefined}>
      <p id="ril-ascolto" className="sd-type-body-medium text-on-surface">{listening.sentence}</p>
      {/* Always rendered: the state of the source and the reason actions are off are stable nodes. */}
      <p id="ril-msg" hidden={!message} data-ragione={state === "non-osservabile" ? "" : undefined} className="sd-type-body-medium text-on-surface">
        {message}
      </p>
      <p id={ACTIONS_NOTE_ID} hidden={!actionsNote} className="sd-type-body-medium text-on-surface">{actionsNote}</p>
      {reading ? (
        <SourceLine
          source={source}
          ageS={ageS}
          note={ageS === null ? null : "età dell'ultimo blocco elaborato"}
          className="max-w-prose"
        />
      ) : null}
      <ScrollRegion id={keptId("rilievi", "scroll")} label="Rilievi candidati" className="max-h-[32rem]">
        <ul id="ril-lista" aria-label="Rilievi candidati" hidden={candidates.length === 0} className="flex flex-col gap-2">
          {candidates.map((candidate) => (
            <CandidateItem
              key={candidate.id}
              candidate={candidate}
              source={source}
              ageS={ageS}
              note={staleNote}
              channel={{ commandsEnabled: connected && state !== "non-osservabile", reason: connected ? "I dati non sono aggiornati." : channel.reason }}
              actions={actions}
              actionsNoteId={ACTIONS_NOTE_ID}
              inFlight={flying.has(candidate.id)}
              outcome={said.get(candidate.id)?.text ?? ""}
              problem={said.get(candidate.id)?.problem ?? false}
              onDecide={(c, action, extra, from) => void decide(c, action, extra, from)}
            />
          ))}
        </ul>
      </ScrollRegion>
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "rilievi",
  sector: "agent-flow",
  order: 30,
  title: "Rilievi candidati",
  Component: RilieviPanel,
};
