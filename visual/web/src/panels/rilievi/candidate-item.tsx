import { useRef } from "react";
import { CommandButton } from "@/features/command-button";
import { SourceLine } from "@/features/source-line";
import { KeptDetails } from "@/features/kept-details";
import { useKeptValue } from "@/lib/kept-ui";
import { keptId } from "@/lib/keys";
import { CLASSES, type Candidate, type Decision } from "./types";

const FIELD =
  "sd-type-body-large min-h-12 rounded-corner-small border border-outline bg-surface px-4 text-on-surface focus-ring";

/** Why the decisions of this candidate are off now, or null. Channel first, then the server, then the candidate. */
function blockReason(
  candidate: Candidate,
  channel: { commandsEnabled: boolean; reason: string },
  actions: { available: boolean; reason: string | null },
  inFlight: boolean,
  ownReasonId: string,
  actionsNoteId: string,
): { text: string; reasonId: string | undefined } | null {
  if (!channel.commandsEnabled) return { text: channel.reason, reasonId: undefined };
  if (!actions.available) return { text: `Azioni disattivate: ${actions.reason ?? "non disponibili"}.`, reasonId: actionsNoteId };
  if (inFlight) return { text: "Un'azione su questo rilievo è in corso.", reasonId: ownReasonId };
  if (candidate.status !== "proposto") {
    return { text: `Già deciso: stato ${candidate.status ?? "non indicato"}.`, reasonId: ownReasonId };
  }
  return null;
}

/**
 * One candidate: the paraphrased text, when it was said and by which class it was proposed, the verbatim
 * quote (in a group), its source and age, and the three decisions. The node is kept by the candidate's id,
 * so a read never replaces the field the person is typing the reason in.
 */
export function CandidateItem({
  candidate,
  source,
  ageS,
  note,
  channel,
  actions,
  actionsNoteId,
  inFlight,
  outcome,
  problem,
  onDecide,
}: {
  candidate: Candidate;
  source: string;
  ageS: number | null;
  note: string | null;
  channel: { commandsEnabled: boolean; reason: string };
  actions: { available: boolean; reason: string | null };
  actionsNoteId: string;
  inFlight: boolean;
  outcome: string;
  problem: boolean;
  onDecide: (candidate: Candidate, action: Decision, extra: { class?: string; reason?: string }, trigger: HTMLElement) => void;
}) {
  const base = `ril-${candidate.id}`;
  const [chosen, setChosen] = useKeptValue(keptId("rilievi", `class:${candidate.id}`));
  const [reason, setReason] = useKeptValue(keptId("rilievi", `reason:${candidate.id}`));
  const select = useRef<HTMLSelectElement>(null);
  const classValue = (CLASSES as readonly string[]).includes(chosen)
    ? chosen
    : (CLASSES as readonly string[]).includes(candidate.proposed_class ?? "")
      ? (candidate.proposed_class as string)
      : CLASSES[0];
  const block = blockReason(candidate, channel, actions, inFlight, `${base}-reason`, actionsNoteId);

  const button = (action: Decision, label: string, extra: () => { class?: string; reason?: string }) => (
    <CommandButton
      id={`${base}-${action}`}
      data-azione={action}
      variant="tonal"
      className="h-12 min-h-12 min-w-12"
      commandsEnabled={block === null}
      reasonId={block?.reasonId}
      aria-describedby={`${base}-meta`}
      onBlockedClick={() => {
        /* the reason is already on the page, described by the button */
      }}
      onClick={(event) => onDecide(candidate, action, extra(), event.currentTarget)}
    >
      {label}
    </CommandButton>
  );

  return (
    <li data-id={candidate.id} data-stato={candidate.status ?? ""} className="flex flex-col gap-2 rounded-corner-medium bg-surface-container px-4 py-3">
      <p className="sd-type-body-large text-on-surface">{candidate.text || "(senza testo)"}</p>
      <p id={`${base}-meta`} className="sd-type-body-medium text-on-surface-variant">
        {[
          `Ora ${candidate.time || "non indicata"}`,
          `Classe proposta ${candidate.proposed_class || "non indicata"}`,
          candidate.speaker_unattributed ? "Voce non attribuita" : "Voce attribuita",
          `Stato: ${candidate.status || "non indicato"}`,
        ].join(" · ")}
      </p>
      <SourceLine source={source} ageS={ageS} note={note} />
      <KeptDetails id={keptId("rilievi", `quote:${candidate.id}`)} summary="Citazione dalla trascrizione">
        <p data-citazione="" className="sd-type-body-medium text-on-surface pb-2">
          {candidate.quote ? `«${candidate.quote}»` : "Nessuna citazione registrata."}
        </p>
      </KeptDetails>
      <div className="flex flex-wrap items-end gap-3">
        {button("conferma", "Conferma", () => ({}))}
        <span className="flex flex-wrap items-end gap-2">
          <span className="flex flex-col gap-1">
            <label htmlFor={`${base}-class`} className="sd-type-label-large text-on-surface">Classe</label>
            <select
              ref={select}
              id={`${base}-class`}
              data-classe=""
              value={classValue}
              onChange={(event) => setChosen(event.target.value)}
              className={FIELD}
            >
              {CLASSES.map((k) => (
                <option key={k} value={k}>{k}</option>
              ))}
            </select>
          </span>
          {button("riclassifica", "Riclassifica", () => ({ class: classValue }))}
        </span>
        <span className="flex flex-wrap items-end gap-2">
          <span className="flex flex-col gap-1">
            <label htmlFor={`${base}-motivo`} className="sd-type-label-large text-on-surface">Motivo dello scarto</label>
            <input
              type="text"
              id={`${base}-motivo`}
              data-motivo=""
              autoComplete="off"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              className={FIELD}
            />
          </span>
          {button("scarta", "Scarta", () => (reason.trim() ? { reason: reason.trim() } : {}))}
        </span>
      </div>
      {block && block.reasonId === `${base}-reason` ? (
        <p id={`${base}-reason`} data-ragione="" className="sd-type-body-medium text-on-surface">{block.text}</p>
      ) : null}
      <p
        role="status"
        data-esito=""
        data-problema={problem ? "" : undefined}
        hidden={!outcome}
        className="sd-type-body-medium text-on-surface"
      >
        {outcome}
      </p>
    </li>
  );
}
