import { useEffect, useRef, useState } from "react";
import { MessageSquare } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Chat,
  ChatComposer,
  ChatEmpty,
  ChatMessage,
  ChatMessageContent,
  ChatMessages,
  type ChatMessageStatus,
} from "@/components/ui/chat";
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { SourceLine } from "@/features/source-line";
import { ConfirmDialog, type PendingConfirmation } from "@/panels/commands/confirm-dialog";
import type { CommandAction } from "@/panels/commands/types";
import { announce } from "@/lib/announce";
import type { ChannelView } from "@/lib/use-channel";
import type { ThreadMessage, ThreadOutcome } from "./types";
import { CHAT_PATH, post, useConversation } from "./use-conversation";
import { humanAgo } from "@/lib/age";

/** What the confirmation dialog names: a message is a free text for the session, like an unclassified command. */
const MESSAGE_ACTION: CommandAction = { directive: "", name: "messaggio alla factory", status: "acceso", class: "messaggio" };

/** The message in the dialog: long texts are cut, the consequence stays the first thing read. */
const ARGUMENT_MAX = 200;

const COST_NOTE =
  "Ogni messaggio è una sessione della factory e consuma token. Il filo resta in memoria della plancia: si perde al riavvio.";

/** The state of a message in words; the colour of the component only reinforces it. */
function statusSentence(m: ThreadMessage, nowMs: number): string {
  switch (m.status) {
    case "in coda":
      return "In coda: parte quando finisce l'azione in corso.";
    case "in corso":
      // the thread has the time it was sent, not the time it started: the sentence says which one it is
      return `In corso, inviato ${humanAgo(nowMs / 1000 - m.sent_at)}.`;
    case "fatta":
      return "Fatta.";
    case "fermata":
      return "Fermata.";
    case "errore":
      return `Errore: ${m.error ?? "la sessione non ha detto quale"}.`;
    default:
      return m.status;
  }
}

// Not `streaming` while running: the reply arrives whole, and the component's streaming caret would sit alone under
// the state, an empty block that reads as broken (UX/UI review of TSK-1408, F4). `aria-busy` says it instead.
const componentStatus = (m: ThreadMessage): ChatMessageStatus => (m.status === "errore" ? "error" : "complete");

const finished = (m: ThreadMessage) => m.status !== "in coda" && m.status !== "in corso";

/**
 * What the header button says while the sheet is closed, in words (UX/UI review of TSK-1408, F1): a question of the
 * session, messages running or queued, replies that arrived since the sheet was last open. Empty when nothing is.
 */
export function triggerParts(messages: ThreadMessage[], seen: ReadonlySet<string>): string[] {
  const parts: string[] = [];
  if (messages.some((m) => m.question && !finished(m))) parts.push("la sessione ti chiede qualcosa");
  const running = messages.filter((m) => m.status === "in corso").length;
  const queued = messages.filter((m) => m.status === "in coda").length;
  if (running) parts.push(`${running} in corso`);
  if (queued) parts.push(`${queued} in coda`);
  const ready = messages.filter((m) => finished(m) && !seen.has(m.id)).length;
  if (ready) parts.push(ready === 1 ? "1 risposta da leggere" : `${ready} risposte da leggere`);
  return parts;
}

const canStop = (m: ThreadMessage) => m.status === "in coda" || m.status === "in corso";

/**
 * The outcome of a send, in words. An accepted message is added to the log, which says it with its state: the outcome
 * says only what the log does not, the position in the queue, or nothing (a11y review of TSK-1408, 06b: said twice).
 */
function sendSentence(code: number, outcome: ThreadOutcome | null): { text: string | null; accepted: boolean } {
  switch (outcome?.status) {
    case "avviato":
      return { text: null, accepted: true };
    case "in-coda":
      return { text: `Posizione ${outcome.position} nella coda.`, accepted: true };
    case "non-disponibile":
      return { text: `Conversazione non disponibile: ${outcome.reason}`, accepted: false };
    case "occupato":
      return { text: `Non posso inviarlo adesso: ${outcome.reason}`, accepted: false };
    default:
      return { text: `Il messaggio non è partito: esito ${code}${outcome ? `, ${outcome.status}` : ""}.`, accepted: false };
  }
}

function stopSentence(outcome: ThreadOutcome | null): string {
  if (outcome?.status === "fermata") return "Messaggio fermato: tolto dalla coda prima di partire.";
  if (outcome?.status === "in-arresto") return `Fermo richiesto: ${outcome.reason}.`;
  return `Fermo non riuscito: ${outcome?.reason ?? "la plancia non ha risposto"}.`;
}

function continuitySentence(supported: boolean | null, reason: string | null): string {
  if (supported === true) return "I messaggi di questo filo continuano la stessa sessione della factory.";
  return `Nessun seguito fra i messaggi: ${reason ?? "non dichiarato"}.`;
}

/** A short excerpt of the text of a message: it tells apart two messages sent in the same minute. */
const excerpt = (text: string) => {
  const one = text.replace(/\s+/g, " ").trim();
  return one.length > 40 ? `${one.slice(0, 40)}…` : one;
};

/** Which message, in words: its time and the start of its text. */
const which = (m: ThreadMessage) => `«${excerpt(m.text)}» delle ${clock(m.sent_at)}`;

const clock = (at: number) => {
  const d = new Date(at * 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

function Reply({ message, nowMs, onStop }: { message: ThreadMessage; nowMs: number; onStop: (m: ThreadMessage) => void }) {
  return (
    <ChatMessage
      from="assistant"
      name="Factory"
      status={componentStatus(message)}
      aria-busy={message.status === "in corso" || undefined}
      wrap={false}
      data-messaggio={message.id}
      data-stato-messaggio={message.status}
    >
      <ChatMessageContent>
        <p className="sd-type-label-large text-on-surface" data-stato-parole="">
          {statusSentence(message, nowMs)}
        </p>
        {message.steps.length ? (
          <details data-passi={message.steps.length}>
            <summary className="flex min-h-12 w-fit cursor-pointer items-center focus-ring">{`Passi della sessione (${message.steps.length})`}</summary>
            <ol className="list-decimal pl-6">
              {message.steps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ol>
          </details>
        ) : null}
        {message.question ? (
          <p data-domanda="">
            {`La sessione chiede: ${message.question} Rispondi con un nuovo messaggio.`}
          </p>
        ) : null}
        {message.reply ? (
          <div className="whitespace-pre-wrap [overflow-wrap:anywhere]" data-risposta="">
            {message.reply}
          </div>
        ) : null}
      </ChatMessageContent>
      {canStop(message) ? (
        <Button
          type="button"
          variant="outline"
          size="sm"
          // text-on-surface, not the outline variant's text-primary (under 7:1); the border keeps the outline colour
          className="mt-2 min-h-12 w-fit text-on-surface"
          data-ferma={message.id}
          aria-label={`Ferma il messaggio ${which(message)}`}
          onClick={() => onStop(message)}
        >
          Ferma
        </Button>
      ) : null}
    </ChatMessage>
  );
}

/**
 * The conversation with the factory (EP-134, ADR-EP134-001), reachable from every sector through the header.
 * A message is a turn of the plancia's one queue: it is confirmed like any text outside the catalogue, it waits
 * behind a running command, it can be stopped. The thread lives in the plancia's memory; nothing is written here.
 */
export function ConversationSheet({ channel }: { channel: ChannelView }) {
  const [open, setOpen] = useState(false);
  const { reading, last, refresh } = useConversation(open);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<PendingConfirmation | null>(null);
  const [said, setSaid] = useState<{ text: string; problem: boolean; n: number } | null>(null);
  const pendingText = useRef<string | null>(null);
  // Messages whose state the person saw with the sheet open: finished ones not in here are «da leggere».
  const [seen, setSeen] = useState<ReadonlySet<string>>(() => new Set());
  const composer = useRef<HTMLTextAreaElement>(null);
  const title = useRef<HTMLHeadingElement>(null);
  // The handlers outlive a render: they read the channel as it is when they run.
  const live = useRef(channel);
  live.current = channel;

  const body = last?.body ?? null;
  const unreachable = reading !== null && reading.body === null;
  const messages = body?.messages ?? [];
  const connected = channel.commandsEnabled;
  const ageS = last ? Math.max(0, Math.round((channel.nowMs - last.receivedAtMs) / 1000)) : null;

  // `n` alternates an invisible mark at the end, so the same outcome twice in a row is still a change, still said.
  const say = (text: string, problem = false) => setSaid((was) => ({ text, problem, n: (was?.n ?? 0) + 1 }));
  const esito = useRef<HTMLParagraphElement>(null);

  // A change of state decided by the session is said (a11y review of TSK-1408, 02): the log only announces added
  // nodes, not a state that changes in place. Open, in the sheet's status region; closed, in the page's.
  const previous = useRef<Map<string, string> | null>(null);
  useEffect(() => {
    if (!body) return;
    const before = previous.current;
    previous.current = new Map(body.messages.map((m) => [m.id, m.status]));
    if (!before) return;
    const changed = body.messages.filter((m) => before.has(m.id) && before.get(m.id) !== m.status);
    if (!changed.length) return;
    const text = changed.map((m) => `Messaggio ${which(m)}: ${statusSentence(m, Date.now())}`).join(" ");
    const problem = changed.some((m) => m.status === "errore");
    if (open) say(text, problem);
    else announce(text);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [body]);

  // With the sheet open every finished message is seen; the first read marks what was already there as seen, so a
  // reload does not call old replies new.
  const firstRead = useRef(true);
  useEffect(() => {
    if (!body) return;
    const all = firstRead.current || open;
    firstRead.current = false;
    if (!all) return;
    const ids = body.messages.filter(finished).map((m) => m.id);
    setSeen((was) => (ids.every((id) => was.has(id)) ? was : new Set([...was, ...ids])));
  }, [body, open]);
  const parts = open ? [] : triggerParts(messages, seen);

  const send = async (text: string, confirm: boolean) => {
    if (!live.current.commandsEnabled) {
      setDraft(text);
      say("Il canale degli aggiornamenti non è connesso: il messaggio non è stato inviato. Riprova quando torna.", true);
      return;
    }
    try {
      const { code, outcome } = await post(CHAT_PATH, { text, confirm });
      if (outcome?.status === "conferma-richiesta") {
        pendingText.current = text;
        const argument = text.length > ARGUMENT_MAX ? `${text.slice(0, ARGUMENT_MAX)}…` : text;
        setPending({ action: MESSAGE_ACTION, argument, consequence: String(outcome.consequence ?? "") });
        return;
      }
      const sentence = sendSentence(code, outcome);
      if (!sentence.accepted) setDraft(text);
      if (sentence.text === null) setSaid(null);
      else say(sentence.text, !sentence.accepted);
    } catch {
      setDraft(text);
      say("Non riesco a raggiungere la plancia: il messaggio potrebbe non essere partito. Il testo è di nuovo nel campo.", true);
    }
    void refresh();
  };

  const stop = async (message: ThreadMessage) => {
    try {
      const { outcome } = await post(`${CHAT_PATH}/ferma`, { message: message.id });
      say(stopSentence(outcome), outcome?.status !== "fermata" && outcome?.status !== "in-arresto");
    } catch {
      say("Non riesco a raggiungere la plancia: il fermo potrebbe non essere arrivato.", true);
    }
    // the pressed button goes away with the state: the focus goes to the outcome, not to the sheet (a11y 07)
    esito.current?.focus();
    void refresh();
  };

  const startOver = async () => {
    try {
      const { outcome } = await post(`${CHAT_PATH}/nuovo`, {});
      if (outcome?.status === "nuovo-filo") say("Nuovo filo: il prossimo messaggio apre una sessione nuova.");
      else say(`Nuovo filo non aperto: ${outcome?.reason ?? "la plancia non ha risposto"}.`, true);
    } catch {
      say("Non riesco a raggiungere la plancia: il filo non è cambiato.", true);
    }
    void refresh();
  };

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <button
          type="button"
          id="conversazione-btn"
          aria-label={parts.length ? `Conversazione con la factory: ${parts.join(", ")}` : "Conversazione con la factory"}
          data-stato-filo={parts.length ? parts.join(", ") : undefined}
          className="inline-flex min-h-12 min-w-12 items-center justify-center gap-2 rounded-corner-full px-3 text-on-surface state-layer focus-ring"
        >
          <MessageSquare aria-hidden="true" className="size-6 shrink-0" />
          {/* the first part in words beside the icon; narrow, a dot (its presence, not its colour) and the name say it */}
          {parts.length ? (
            <>
              <span aria-hidden="true" className="sd-type-label-large max-md:hidden">
                {parts[0]}
              </span>
              <span aria-hidden="true" className="size-2.5 rounded-corner-full bg-on-surface md:hidden" />
            </>
          ) : null}
        </button>
      </SheetTrigger>
      <SheetContent
        side="right"
        id="conversazione"
        closeLabel="Chiudi la conversazione"
        className="flex w-full flex-col gap-3 overflow-y-auto sm:max-w-2xl"
        data-pronto={reading ? "true" : undefined}
        onOpenAutoFocus={(event) => {
          event.preventDefault();
          title.current?.focus();
        }}
      >
        <SheetTitle ref={title} tabIndex={-1}>
          Conversazione con la factory
        </SheetTitle>
        <SheetDescription className="sd-type-body-medium text-on-surface">
          Ogni messaggio parte dopo la tua conferma, nella stessa coda dei comandi.
        </SheetDescription>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <p
            id="conversazione-seguito"
            className="sd-type-body-small text-on-surface-variant"
            data-seguito={body ? String(body.continuity.supported) : undefined}
          >
            {body ? continuitySentence(body.continuity.supported, body.continuity.reason) : "Lettura del filo in corso."}
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="min-h-12 text-on-surface"
            id="conversazione-nuovo"
            aria-describedby="conversazione-nuovo-nota"
            disabled={!messages.length}
            onClick={() => void startOver()}
          >
            Nuovo filo
          </Button>
          <p id="conversazione-nuovo-nota" className="sd-type-body-small text-on-surface-variant">
            Nuovo filo: i messaggi qui sotto spariscono e il prossimo apre una sessione nuova.
          </p>
        </div>
        {/* always mounted: the page outside the sheet is hidden while it is open, so its outcomes are said here */}
        <p
          id="conversazione-esito"
          ref={esito}
          tabIndex={-1}
          role="status"
          className={said ? "sd-type-body-medium text-on-surface" : "sr-only"}
          data-problema={said?.problem ? "" : undefined}
        >
          {unreachable ? `Non osservabile: ${reading?.reason}.` : said ? `${said.text}${said.n % 2 ? "" : "\u200b"}` : ""}
        </p>
        <SourceLine
          source={CHAT_PATH}
          ageS={ageS}
          note={unreachable ? "ultima lettura riuscita" : null}
        />
        <Chat className="min-h-96 flex-1 rounded-corner-medium border border-outline-variant" data-conversazione="">
          {/* a floor for the log: at 400% zoom the composer would take the whole box (a11y review of TSK-1408, 01) */}
          <ChatMessages className="min-h-40" id="conversazione-messaggi" role="region" aria-label="Messaggi della conversazione" scrollToBottomLabel="Vai all'ultimo messaggio">
            {messages.length === 0 ? (
              <ChatEmpty
                title="Nessun messaggio"
                description="Scrivi alla factory: la sessione risponde qui, con i passi che fa."
              />
            ) : (
              messages.map((m) => (
                <div key={m.id} className="flex flex-col gap-4">
                  <ChatMessage from="user" name="Tu" timestamp={clock(m.sent_at)}>
                    <span className="whitespace-pre-wrap [overflow-wrap:anywhere]">{m.text}</span>
                  </ChatMessage>
                  <Reply message={m} nowMs={channel.nowMs} onStop={(msg) => void stop(msg)} />
                </div>
              ))
            )}
          </ChatMessages>
          <ChatComposer
            ref={composer}
            value={draft}
            onValueChange={setDraft}
            onSubmit={(text) => void send(text, false)}
            disabled={!connected}
            placeholder="Scrivi un messaggio alla factory"
            sendLabel="Invia il messaggio"
            // focused, the field scrolls fully into view with a margin, not cut at the bottom (a11y review, 08)
            textareaProps={{ className: "scroll-my-6" }}
            hint={
              <span id="conversazione-costo">
                {connected ? COST_NOTE : `Canale non connesso: non si possono inviare messaggi. ${COST_NOTE}`}
              </span>
            }
          />
        </Chat>
        <ConfirmDialog
          pending={pending}
          onConfirm={() => {
            const text = pendingText.current;
            pendingText.current = null;
            setPending(null);
            if (text) void send(text, true);
          }}
          onCancel={() => {
            const text = pendingText.current;
            if (text === null) return;
            pendingText.current = null;
            setPending(null);
            setDraft(text);
            say("Messaggio non inviato: il testo è di nuovo nel campo.");
          }}
          returnFocus={() => composer.current?.focus()}
        />
      </SheetContent>
    </Sheet>
  );
}
