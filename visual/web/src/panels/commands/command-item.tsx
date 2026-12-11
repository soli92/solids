import { useRef, useState } from "react";
import { CommandButton } from "@/features/command-button";
import { reportOutcome } from "@/lib/announce";
import { keptId } from "@/lib/keys";
import { useKeptValue } from "@/lib/kept-ui";
import { cn } from "@/lib/utils";
import { classSentence, safeId, withStop } from "./search";
import type { CommandAction } from "./types";

export const NOTE_ID = "commands-note";

/** Why a command cannot be started now, or null. Channel first, then the command itself, then the runtime. */
export function blockReason(
  action: CommandAction,
  channel: { commandsEnabled: boolean; reason: string },
  write: { available: boolean; reason: string | null | undefined },
  ownReasonId: string,
): { text: string; reasonId: string | undefined } | null {
  if (!channel.commandsEnabled) return { text: channel.reason, reasonId: undefined };
  if (action.status !== "acceso") {
    return { text: action.reason || `Il comando è ${action.status}.`, reasonId: ownReasonId };
  }
  if (!write.available) {
    return {
      text: `I comandi non sono disponibili: ${write.reason || "la sessione non risponde."}`,
      reasonId: NOTE_ID,
    };
  }
  return null;
}

/** The tag that tells, to those who see, that the command asks for confirmation. Text, never colour alone. */
function ClassTag({ action }: { action: CommandAction }) {
  if (!action.hard_to_undo) return null;
  const unclassified = action.class === "non-classificato";
  return (
    <span
      aria-hidden="true"
      data-classe-tag={unclassified ? "non-classificato" : "conferma"}
      className={cn(
        "sd-type-label-medium ml-2 rounded-corner-small px-2 py-0.5",
        unclassified
          ? "bg-destructive-container text-destructive-container-foreground"
          : "bg-surface-container-highest text-on-surface",
      )}
    >
      {unclassified ? "non classificato" : "conferma"}
    </span>
  );
}

/**
 * One command: its button, what it does, the argument field when it takes one, and why it is off when it is.
 * `scope` keeps the ids of the same command apart between the highlighted list and the full catalogue.
 */
export function CommandItem({
  action,
  scope,
  channel,
  write,
  onStart,
}: {
  action: CommandAction;
  scope: "ev" | "tc";
  channel: { commandsEnabled: boolean; reason: string };
  write: { available: boolean; reason: string | null | undefined };
  onStart: (action: CommandAction, argument: string, trigger: HTMLElement) => void;
}) {
  const base = `cmd-${safeId(action.directive)}`;
  const itemId = `${scope}-${base}`;
  const [argument, setArgument] = useKeptValue(keptId("commands", `arg:${scope}:${action.directive}`));
  const [error, setError] = useState("");
  const field = useRef<HTMLInputElement>(null);
  const block = blockReason(action, channel, write, `${itemId}-reason`);
  const takesArgument = Boolean(action.argument) && action.status === "acceso";
  const isOn = action.status === "acceso";

  const press = (trigger: HTMLElement) => {
    const value = argument.trim();
    if (action.required && !value) {
      setError(`Scrivi l'argomento: ${action.name} non parte senza.`);
      field.current?.focus({ preventScroll: true });
      return;
    }
    setError("");
    onStart(action, value, trigger);
  };

  const helpId = `${itemId}-help`;
  const errorId = `${itemId}-error`;

  return (
    <li
      data-cella-comando=""
      data-direttiva-voce={action.directive}
      data-stato={action.status}
      data-classe={action.class || ""}
      className="flex flex-col gap-2 rounded-corner-medium bg-surface-container px-4 py-3"
    >
      <div className="flex flex-wrap items-center gap-2">
        <CommandButton
          id={`${itemId}-btn`}
          data-direttiva={action.directive}
          variant="tonal"
          className="h-12 min-h-12 min-w-12"
          commandsEnabled={block === null}
          reasonId={block?.reasonId}
          aria-describedby={`${itemId}-desc`}
          onBlockedClick={() => block && reportOutcome(`${action.name}: ${block.text}`)}
          onClick={(event) => press(event.currentTarget)}
        >
          <span>{action.name}</span>
          {isOn ? <ClassTag action={action} /> : null}
        </CommandButton>
        {isOn ? null : (
          <span data-segno-stato={action.status} className="sd-type-label-large text-on-surface">
            {action.status}
          </span>
        )}
      </div>
      <p id={`${itemId}-desc`} className="sd-type-body-medium text-on-surface-variant">
        {action.name !== action.directive ? <code>{action.directive}</code> : null}
        {action.name !== action.directive ? " " : null}
        {isOn ? `${withStop(action.description || "")} ${classSentence(action)}` : action.description || ""}
      </p>
      {takesArgument && action.argument ? (
        <div className="flex flex-col gap-1">
          <label htmlFor={`${itemId}-arg`} className="sd-type-label-large text-on-surface">
            {`Argomento: ${String(action.argument.name).replace(/\s*\|\s*/g, " o ")}`}
            <span className="text-on-surface-variant">{action.required ? " (obbligatorio)" : " (facoltativo)"}</span>
          </label>
          <input
            ref={field}
            type="text"
            id={`${itemId}-arg`}
            data-argomento={action.directive}
            autoComplete="off"
            spellCheck={false}
            required={action.required || undefined}
            value={argument}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? `${errorId} ${helpId}` : helpId}
            onChange={(event) => {
              setArgument(event.target.value);
              if (error && event.target.value.trim()) setError("");
            }}
            onKeyDown={(event) => {
              if (event.key !== "Enter") return;
              event.preventDefault();
              document.getElementById(`${itemId}-btn`)?.click();
            }}
            className="sd-type-body-large min-h-12 w-full max-w-md rounded-corner-small border border-outline bg-surface px-4 text-on-surface focus-ring"
          />
          <p id={helpId} className="sd-type-body-small text-on-surface-variant">
            Sintassi: <code>{action.argument.description}</code>. Scrivi tutto in questo campo, separato da spazi.
          </p>
          <p id={errorId} hidden={!error} className="sd-type-body-medium text-destructive">
            {error}
          </p>
        </div>
      ) : null}
      {!isOn ? (
        <p id={`${itemId}-reason`} data-ragione="" className="sd-type-body-medium text-on-surface">
          {action.reason || `Il comando è ${action.status}.`}
        </p>
      ) : null}
    </li>
  );
}
