import { useCallback, useRef, useState, type ReactNode } from "react";
import { KeptDetails } from "@/features/kept-details";
import { OutcomeLog } from "@/features/announcer";
import { reportOutcome, resetOutcomes } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import { useKeptOpen, useKeptValue } from "@/lib/kept-ui";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { CommandItem, NOTE_ID } from "./command-item";
import { ConfirmDialog, type PendingConfirmation } from "./confirm-dialog";
import { Queue } from "./queue";
import { byFamily, matches } from "./search";
import { errorSentence, outcomeSentence, postCommand, startedSentence } from "./send";
import type { CommandAction, ConcurrencyState, WriteState } from "./types";
import { humanAgo } from "@/lib/age";

const SCOPE = "commands";
const NO_ACTIONS: CommandAction[] = [];

const ACCEPTED_NOTE =
  "«Acceso» vuol dire che la chiave di configurazione del comando è vera: non che il comando funzioni.";

function statusNote(write: WriteState | undefined): string {
  if (!write) return "Verifica dei comandi in corso…";
  if (!write.write_available) return `Comandi non disponibili — ${write.unavailable_reason || "la sessione non risponde."}`;
  const waiting = (write.queue ?? []).filter((entry) => entry.status === "in coda").length;
  if (write.current_turn) {
    return `Un'azione è in corso${waiting ? `, ${waiting} in coda` : ""}. Puoi avviarne altre: vanno in coda e partono in ordine di arrivo.`;
  }
  return "Coda vuota: i comandi si possono avviare.";
}

/** A `<details>` that stays open while `forced` (a search that only finds items inside it) and keeps what the person chose. */
function ForcedDetails({ id, forced, summary, children }: { id: string; forced: boolean; summary: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useKeptOpen(id);
  return (
    <details
      id={id.replace(/\W+/g, "-")}
      data-chiave={id}
      open={open || forced}
      onToggle={(event) => {
        if (!forced) setOpen(event.currentTarget.open);
      }}
    >
      <summary className="sd-type-label-large flex min-h-12 cursor-pointer items-center text-on-surface focus-ring">{summary}</summary>
      {children}
    </details>
  );
}

function Families({
  families,
  scope,
  render,
}: {
  families: Map<string, CommandAction[]>;
  scope: string;
  render: (action: CommandAction) => ReactNode;
}) {
  return [...families].map(([family, actions], index) => (
    <section key={family} aria-labelledby={`${scope}-fam-${index}`} className="flex flex-col gap-2">
      <h4 id={`${scope}-fam-${index}`} className="sd-type-title-small text-on-surface">{`${family} (${actions.length})`}</h4>
      <ul className="flex flex-col gap-2">{actions.map(render)}</ul>
    </section>
  ));
}

/**
 * Commands: the highlighted ones, the whole catalogue with a search, the queue of what this console sent, and
 * the log of outcomes. The state and the reason of each command come from the server (`write.commands`).
 * Every send is a `POST /api/invia`, which the runtime turns into a queued `submit()`: nothing is written here.
 */
function CommandsPanel({ channel }: { channel: ChannelView }) {
  const write = channel.snapshot?.write as WriteState | undefined;
  const concurrency = channel.snapshot?.concurrency as ConcurrencyState | undefined;
  const [query, setQuery] = useKeptValue(keptId(SCOPE, "filter"));
  const [pending, setPending] = useState<PendingConfirmation | null>(null);
  const trigger = useRef<HTMLElement | null>(null);
  // The send handlers outlive a render: they read the channel as it is when the answer arrives.
  const live = useRef(channel);
  live.current = channel;
  const pendingRef = useRef<PendingConfirmation | null>(null);

  const catalogue = write?.commands ?? NO_ACTIONS;
  const actions = write?.actions ?? NO_ACTIONS;
  const highlighted = actions.filter((action) => action.highlighted !== false);
  const channelInfo = { commandsEnabled: channel.commandsEnabled, reason: channel.reason };
  const writeInfo = { available: write?.write_available === true, reason: write?.unavailable_reason };

  const send = useCallback(async (action: CommandAction, argument: string, confirm: boolean) => {
    if (!live.current.commandsEnabled) {
      reportOutcome(
        `Il canale degli aggiornamenti non è connesso: «${action.name}» non è stato inviato. Riprova quando il canale torna.`,
        true,
      );
      return;
    }
    if (!confirm) resetOutcomes();
    try {
      const { code, outcome } = await postCommand(argument ? `${action.directive} ${argument}` : action.directive, confirm);
      if (outcome.status === "conferma-richiesta") {
        const next = { action, argument, consequence: String(outcome.consequence ?? "") };
        pendingRef.current = next;
        setPending(next);
        return;
      }
      pendingRef.current = null;
      setPending(null);
      if (outcome.status === "avviato") {
        resetOutcomes();
        reportOutcome(startedSentence(action.name));
      } else {
        const sentence = outcomeSentence(action.name, code, outcome);
        reportOutcome(sentence.text, sentence.problem);
      }
    } catch (problem) {
      pendingRef.current = null;
      setPending(null);
      reportOutcome(errorSentence(problem, `«${action.name}»`), true);
    }
  }, []);

  const start = (action: CommandAction, argument: string, from: HTMLElement) => {
    trigger.current = from;
    void send(action, argument, false);
  };

  const found = catalogue.filter((action) => matches(action, query));
  const on = found.filter((action) => action.status === "acceso");
  const off = found.filter((action) => action.status !== "acceso");
  const startable = catalogue.filter((action) => action.status === "acceso").length;
  const searching = query.trim() !== "";
  const countText = catalogue.length === 0
    ? write
      ? "Nessun comando nel catalogo: CAPABILITIES.md non è leggibile."
      : "Lettura dei comandi in corso…"
    : searching
      ? found.length
        ? `${found.length} su ${catalogue.length} comandi corrispondono a «${query.trim()}».`
        : `Nessun comando corrisponde a «${query.trim()}».`
      : `${catalogue.length} comandi.`;

  const item = (scope: "ev" | "tc") => (action: CommandAction) => (
    <CommandItem key={action.directive} action={action} scope={scope} channel={channelInfo} write={writeInfo} onStart={start} />
  );

  return (
    <div className="flex flex-col gap-4" data-pronto={write ? "true" : undefined}>
      <p id={NOTE_ID} className="sd-type-body-medium text-on-surface">
        {statusNote(write)}
      </p>
      <ul id="azioni" aria-label="Comandi in evidenza" className="flex flex-col gap-2">
        {highlighted.map(item("ev"))}
      </ul>
      <OutcomeLog />
      {concurrency?.warning ? (
        <p id="concorrenza" className="sd-type-body-medium text-on-surface">
          {`${concurrency.warning} ${typeof concurrency.observation_age_s === "number" ? `Osservato ${humanAgo(concurrency.observation_age_s)}.` : "Età dell'osservazione: non osservabile."}`}
        </p>
      ) : null}
      <div className="flex flex-col gap-2">
        <h4 id="commands-all-title" className="sd-type-title-small text-on-surface">Tutti i comandi</h4>
        <p className="sd-type-body-medium text-on-surface-variant">Il catalogo dei comandi, con ricerca per nome.</p>
        <KeptDetails
          id={keptId(SCOPE, "all")}
          summary={catalogue.length ? `Mostra tutti i comandi: ${catalogue.length}, ${startable} si possono avviare` : "Mostra tutti i comandi"}
        >
          <div className="flex flex-col gap-3 pb-2">
            <p className="sd-type-body-medium text-on-surface-variant">{ACCEPTED_NOTE}</p>
            {/* Always rendered, whatever the data: the field the person types in is never unmounted by a restart. */}
            <div className="flex flex-col gap-1">
              <label htmlFor="cerca-comando" className="sd-type-label-large text-on-surface">Cerca un comando</label>
              <input
                type="search"
                id="cerca-comando"
                autoComplete="off"
                spellCheck={false}
                aria-controls="elenco-comandi"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="sd-type-body-large min-h-12 w-full max-w-md rounded-corner-small border border-outline bg-surface px-4 text-on-surface focus-ring"
              />
            </div>
            <p id="conteggio-comandi" role="status" className="sd-type-body-medium text-on-surface">{countText}</p>
            <div id="elenco-comandi" data-risultati={found.length} data-totale={catalogue.length} className="flex flex-col gap-4">
              <Families families={byFamily(on)} scope="on" render={item("tc")} />
              {off.length ? (
                <ForcedDetails
                  id={keptId(SCOPE, "off")}
                  forced={searching && on.length === 0}
                  summary={`Spenti e non verificabili (${off.length}): non si possono avviare, ognuno dice perché`}
                >
                  <div className="flex flex-col gap-4">
                    <Families families={byFamily(off)} scope="off" render={item("tc")} />
                  </div>
                </ForcedDetails>
              ) : null}
            </div>
          </div>
        </KeptDetails>
      </div>
      <Queue queue={write?.queue ?? []} nowMs={channel.nowMs} />
      <ConfirmDialog
        pending={pending}
        onConfirm={() => {
          const current = pendingRef.current;
          pendingRef.current = null;
          setPending(null);
          if (current) void send(current.action, current.argument, true);
        }}
        onCancel={() => {
          if (!pendingRef.current) return;
          pendingRef.current = null;
          setPending(null);
          reportOutcome("Azione annullata.");
        }}
        returnFocus={() => trigger.current?.focus()}
      />
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "commands",
  sector: "overview",
  order: 20,
  title: "Comandi",
  Component: CommandsPanel,
};
