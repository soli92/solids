import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { Chat, ChatEvent, ChatHeader, ChatLiveIndicator, ChatMessages, useChat } from "@/components/ui/chat";
import { SourceLine } from "@/features/source-line";
import { StateMark } from "@/features/state-mark";
import { ageSeconds, humanAge, channelStaleNote } from "@/lib/age";
import type { SourceStatus } from "@/lib/source-status";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import type { ConsoleLine, ConsoleSource } from "./types";
import { CONSOLE_PATH, useConsole } from "./use-console";

/** The level of a line in words: the word carries the level, the colour of the component only reinforces it. */
const LEVEL_WORD: Record<ConsoleLine["level"], string> = {
  debug: "dettaglio",
  info: "info",
  success: "fatto",
  warning: "attenzione",
  error: "errore",
};

/** The state of a source in the one sign of the plancia: switched off is not a fault. */
const SOURCE_MARK: Record<ConsoleSource["state"], { status: SourceStatus; word: string }> = {
  ok: { status: "ok", word: "letta" },
  empty: { status: "ok", word: "nessuna riga" },
  off: { status: "spenta", word: "spenta" },
  broken: { status: "assente", word: "non osservabile" },
};

const PERIMETER =
  "gli eventi del turno avviato dalla plancia, gli strumenti chiamati dalla sessione che lo esegue, i sub-agenti " +
  "avviati e finiti e gli ultimi eventi del registro";

const pad = (n: number) => String(n).padStart(2, "0");

/** Time of a line; a line of another day carries its date, so times that go down across days do not look disordered. */
function clock(at: number | null, nowMs: number): string {
  if (at === null) return "--:--:--";
  const d = new Date(at * 1000);
  const now = new Date(nowMs);
  const time = `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  return d.toDateString() === now.toDateString() ? time : `${pad(d.getDate())}/${pad(d.getMonth() + 1)} ${time}`;
}

/** Stable keys: a line is the same line across reads when kind, time and text are the same. */
function keyed(lines: ConsoleLine[]): { key: string; line: ConsoleLine }[] {
  const seen = new Map<string, number>();
  return lines.map((line) => {
    const base = `${line.kind}|${line.at ?? "-"}|${line.text}`;
    const n = seen.get(base) ?? 0;
    seen.set(base, n + 1);
    return { key: n ? `${base}|${n}` : base, line };
  });
}

/**
 * «Vai all'ultima riga», owned by the panel: the component's own button turns invisible and `aria-hidden` while it
 * still holds the focus (a11y review of TSK-1405, WCAG 2.4.7). This one exists only away from the bottom and, once
 * pressed, hands the focus to the stream before it goes away.
 */
function JumpToLatest({ atBottom }: { atBottom: boolean }) {
  const { scrollToBottom } = useChat();
  if (atBottom) return null;
  return (
    <div className="border-t border-outline-variant p-2">
      <Button
        type="button"
        variant="outline"
        size="sm"
        data-console-salta=""
        onClick={() => {
          document.getElementById("console-righe")?.focus();
          scrollToBottom("smooth");
        }}
      >
        Vai all'ultima riga
      </Button>
    </div>
  );
}

/**
 * The agent console (EP-134, ADR-EP134-001): one time-ordered stream of what the turn, its session, the
 * sub-agents and the event store say, with the Chat of soli-ds in its `console` variant. Every line carries its
 * source and its age; every source says whether it was read, has nothing, is switched off or cannot be read.
 * Read-only: no line is a command.
 */
function ConsolePanel({ channel }: { channel: ChannelView }) {
  const { reading, last } = useConsole(channel);
  // Whether the reader is at the bottom, for the panel's own jump button. Scroll anchoring while following is the
  // component's job (soli-ds `useStickToBottom` switches it off at the bottom).
  const [atBottom, setAtBottom] = useState(true);
  const onScroll = useCallback((event: React.UIEvent<HTMLDivElement>) => {
    const el = event.currentTarget;
    const near = el.scrollHeight - el.scrollTop - el.clientHeight <= 4;
    setAtBottom((was) => (was === near ? was : near));
  }, []);
  const connected = channel.commandsEnabled;
  const body = last?.body ?? null;
  const unreachable = reading !== null && reading.body === null;

  let state: "in-lettura" | "non-osservabile" | "con-righe" | "vuota";
  let message = "";
  if (!reading) {
    state = "in-lettura";
    message = "Lettura della console in corso.";
  } else if (unreachable) {
    state = "non-osservabile";
    message =
      `Non osservabile: ${reading.reason}.` + (body?.lines.length ? " Le righe qui sotto sono le ultime lette." : "");
  } else if (!body?.lines.length) {
    state = "vuota";
    message = "Nessuna attività nelle fonti lette: lo stato di ciascuna è qui sotto.";
  } else {
    state = "con-righe";
  }

  const staleNote = connected
    ? unreachable
      ? "ultima lettura riuscita"
      : null
    : channelStaleNote(channel.status, channel.notConnectedForS);
  const readAgeS = last ? ageSeconds(0, last.receivedAtMs, channel.nowMs) : null;
  const live: "live" | "idle" | "error" = unreachable || !connected ? "error" : state === "con-righe" ? "live" : "idle";
  // «in ascolto» says the channel is connected, not that something is happening: the age of the newest line says
  // that, so an old stream does not pass for activity in progress.
  const newest = body?.lines.length && last ? ageSeconds(body.lines[body.lines.length - 1].age_seconds, last.receivedAtMs, channel.nowMs) : null;
  const liveWord =
    live === "error"
      ? "non aggiornata"
      : live === "live"
        ? `in ascolto${newest === null ? "" : ` · ultima riga ${humanAge(newest)} fa`}`
        : "in attesa di attività";

  return (
    <div
      id="console-corpo"
      className="flex flex-col gap-3"
      data-stato={state}
      data-pronto={reading ? "true" : undefined}
    >
      <div className="flex flex-col gap-1" data-console-perimetro="">
        <p className="sd-type-body-medium text-on-surface">Sola lettura: la console non avvia e non ferma nulla.</p>
        <details className="sd-type-body-small text-on-surface-variant">
          <summary className="w-fit cursor-pointer">Perimetro: che cosa legge</summary>
          <p className="mt-1 max-w-prose">Legge {PERIMETER}.</p>
        </details>
      </div>
      {/* always mounted, so a change of state is announced as a status message (WCAG 4.1.3) */}
      <p
        id="console-msg"
        role="status"
        className={message ? "sd-type-body-medium text-on-surface" : "sr-only"}
        data-ragione={state === "non-osservabile" ? "" : undefined}>
        {message}
      </p>
      {body ? (
        <ul id="console-fonti" aria-label="Fonti della console" className="flex flex-wrap gap-x-5 gap-y-1">
          {body.sources.map((s) => {
            const mark = SOURCE_MARK[s.state];
            return (
              <li key={s.key} data-fonte={s.key} data-stato-fonte={s.state} className="flex flex-wrap items-center gap-2">
                <span className="sd-type-label-large text-on-surface">{s.label}</span>
                <StateMark status={mark.status} word={mark.word} />
                {s.reason && s.state !== "ok" ? <span className="sd-type-body-small text-on-surface-variant">{s.reason}</span> : null}
              </li>
            );
          })}
        </ul>
      ) : null}
      <SourceLine source={`${CONSOLE_PATH} (fonti qui sopra)`} ageS={readAgeS} note={staleNote} className="max-w-prose" />
      <Chat
        variant="console"
        className={`${body?.lines.length ? "h-[28rem]" : "h-40"} rounded-corner-medium border border-outline-variant`}
        data-console-flusso=""
      >
        <ChatHeader>
          <ChatLiveIndicator status={live} data-console-ascolto={live}>
            {liveWord}
          </ChatLiveIndicator>
          {body?.dropped ? (
            <span className="text-on-surface-variant" data-console-scartate={body.dropped}>
              · mostrate le ultime {body.lines.length} righe, {body.dropped} più vecchie non mostrate
            </span>
          ) : null}
        </ChatHeader>
        <ChatMessages
          id="console-righe"
          role="region"
          aria-label="Righe della console degli agenti"
          scrollToBottomLabel={null}
          onScroll={onScroll}
        >
          {body && !body.lines.length ? (
            <p className="sd-type-body-medium p-3 text-on-surface-variant" data-console-segnaposto="">
              Nessuna riga: quando una fonte scrive, la riga compare qui.
            </p>
          ) : null}
          {keyed(body?.lines ?? []).map(({ key, line }) => {
            const ageS = last ? ageSeconds(line.age_seconds, last.receivedAtMs, channel.nowMs) : null;
            return (
              // Time, source, level and age are written in the line with visible separators, so the line reads the
              // same on screen, to a screen reader and when copied; the word «[errore]» carries the level.
              <ChatEvent key={key} level={line.level} icon={null} data-riga={line.kind}>
                <span className="tabular-nums text-on-surface-variant">{clock(line.at, channel.nowMs)}</span>
                {" · "}
                <span className="font-medium">{line.source}</span>
                {" · "}
                <span className="font-medium" data-livello={line.level}>
                  [{LEVEL_WORD[line.level]}]
                </span>{" "}
                {line.text}
                <span className="text-on-surface-variant"> · età {ageS === null ? "non osservabile" : humanAge(ageS)}</span>
              </ChatEvent>
            );
          })}
        </ChatMessages>
        <JumpToLatest atBottom={atBottom} />
      </Chat>
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "console",
  sector: "agent-flow",
  // First in the sector: the one live panel of it, with a fixed height; the agent map below is a long, static list
  // (UX/UI review of TSK-1405, F1).
  order: 5,
  title: "Console degli agenti",
  Component: ConsolePanel,
};
