import * as React from "react";
import { Paperclip, RefreshCw, Sparkles, ThumbsUp, Terminal } from "lucide-react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  Chat,
  ChatCodeBlock,
  ChatComposer,
  ChatCopyButton,
  ChatEmpty,
  ChatEvent,
  ChatHeader,
  ChatLiveIndicator,
  ChatMessage,
  ChatMessages,
  ChatSuggestion,
  ChatSuggestions,
  ChatThinking,
  ChatToolCall,
  ChatToolCallSection,
} from "@/components/ui/chat";
import type { ChatEventLevel, ChatToolStatus } from "@/components/ui/chat";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Chat",
  parameters: { layout: "fullscreen" },
} satisfies Meta;
export default meta;

const REPLY =
  "Certo. Il componente Chat segue l'ultimo messaggio finché resti in fondo: se scorri in alto smette di seguire e compare il pulsante per tornare all'ultimo.\n\nPuoi comporre i pezzi liberamente: messaggi, chiamate a strumenti, blocchi di codice ed eventi.";

type Msg =
  | { id: number; from: "user" | "assistant"; text: string; status?: "streaming" | "complete" }
  | { id: number; from: "tool"; name: string; summary: string; status: ChatToolStatus };

/** Streams a reply word by word, like a model would. */
function useFakeAgent() {
  const [messages, setMessages] = React.useState<Msg[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [thinking, setThinking] = React.useState(false);
  const timers = React.useRef<number[]>([]);

  const stop = React.useCallback(() => {
    timers.current.forEach((t) => window.clearTimeout(t));
    timers.current = [];
    setThinking(false);
    setLoading(false);
    setMessages((m) =>
      m.map((x) =>
        x.from === "assistant" && x.status === "streaming"
          ? { ...x, status: "complete" }
          : x.from === "tool" && x.status === "running"
            ? { ...x, status: "error" }
            : x
      )
    );
  }, []);

  React.useEffect(() => stop, [stop]);

  const send = React.useCallback((text: string) => {
    const base = Date.now();
    const at = (ms: number, fn: () => void) => timers.current.push(window.setTimeout(fn, ms));
    setLoading(true);
    setThinking(true);
    setMessages((m) => [...m, { id: base, from: "user", text }]);
    at(700, () => {
      setThinking(false);
      setMessages((m) => [
        ...m,
        { id: base + 1, from: "tool", name: "search_docs", summary: "query: \"chat auto-scroll\"", status: "running" },
      ]);
    });
    at(1500, () => {
      setMessages((m) =>
        m.map((x) => (x.id === base + 1 && x.from === "tool" ? { ...x, status: "success" } : x))
      );
      setMessages((m) => [...m, { id: base + 2, from: "assistant", text: "", status: "streaming" }]);
      const words = REPLY.split(/(\s+)/);
      words.forEach((_, i) =>
        at(1500 + i * 25, () => {
          const done = i === words.length - 1;
          setMessages((m) =>
            m.map((x) =>
              x.id === base + 2 && x.from === "assistant"
                ? { ...x, text: words.slice(0, i + 1).join(""), status: done ? "complete" : "streaming" }
                : x
            )
          );
          if (done) setLoading(false);
        })
      );
    });
  }, []);

  return { messages, loading, thinking, send, stop };
}

const SUGGESTIONS = ["Come funziona l'auto-scroll?", "Mostrami un esempio di codice", "Riassumi le varianti"];

export const Assistente: StoryObj = {
  render: () => {
    const { messages, loading, thinking, send, stop } = useFakeAgent();
    return (
      <Chat className="h-[640px] w-full">
        <ChatHeader>
          <Sparkles className="size-5 text-primary" />
          <span>Assistente</span>
        </ChatHeader>
        <ChatMessages>
          {messages.length === 0 && (
            <ChatEmpty
              icon={<Sparkles />}
              title="Come posso aiutarti?"
              description="Scrivi un messaggio o parti da un suggerimento."
            >
              <ChatSuggestions>
                {SUGGESTIONS.map((s) => (
                  <ChatSuggestion key={s} onSelect={send}>
                    {s}
                  </ChatSuggestion>
                ))}
              </ChatSuggestions>
            </ChatEmpty>
          )}
          {messages.map((m) =>
            m.from === "tool" ? (
              <ChatToolCall key={m.id} name={m.name} summary={m.summary} status={m.status}>
                <ChatToolCallSection label="Input">{"{ \"query\": \"chat auto-scroll\" }"}</ChatToolCallSection>
                <ChatToolCallSection label="Output">3 risultati in wiki/components/chat.md</ChatToolCallSection>
              </ChatToolCall>
            ) : (
              <ChatMessage
                key={m.id}
                from={m.from}
                status={m.status}
                avatar={
                  m.from === "assistant" ? (
                    <Avatar className="size-8">
                      <AvatarFallback>AI</AvatarFallback>
                    </Avatar>
                  ) : undefined
                }
                actions={
                  m.from === "assistant" ? (
                    <>
                      <ChatCopyButton value={m.text} />
                      <Button variant="ghost" size="icon-sm" aria-label="Utile">
                        <ThumbsUp />
                      </Button>
                      <Button variant="ghost" size="icon-sm" aria-label="Rigenera">
                        <RefreshCw />
                      </Button>
                    </>
                  ) : undefined
                }
              >
                {m.from === "assistant"
                  ? m.text.split("\n\n").map((p, i) => <p key={i}>{p}</p>)
                  : m.text}
              </ChatMessage>
            )
          )}
          {thinking && <ChatThinking />}
        </ChatMessages>
        <ChatComposer
          autoFocus
          loading={loading}
          onSubmit={send}
          onStop={stop}
          placeholder="Scrivi un messaggio…"
          sendLabel="Invia"
          stopLabel="Interrompi"
          toolbar={
            <Button type="button" variant="ghost" size="icon-sm" aria-label="Allega file">
              <Paperclip />
            </Button>
          }
          hint="Invio per inviare, Maiusc+Invio per andare a capo, Esc per interrompere."
        />
      </Chat>
    );
  },
};

const SCRIPT: { level: ChatEventLevel; source: string; text: string }[] = [
  { level: "info", source: "planner", text: "Ricevuto TSK-812: aggiungere il componente Chat" },
  { level: "debug", source: "planner", text: "contesto: 14 file, 38k token" },
  { level: "info", source: "fe-dev", text: "Leggo src/components/ui/button.tsx" },
  { level: "info", source: "fe-dev", text: "Scrivo src/components/ui/chat.tsx (+812 righe)" },
  { level: "warning", source: "lint", text: "classe non usata: [&_h4]:mt-4" },
  { level: "info", source: "fe-dev", text: "Eseguo npm run build" },
  { level: "success", source: "build", text: "dist/ generato in 2.4s" },
  { level: "error", source: "storybook", text: "Timeout del render dopo 30s, nuovo tentativo" },
  { level: "success", source: "storybook", text: "build completata" },
];

type ConsoleRow =
  | { id: number; kind: "event"; at: Date; level: ChatEventLevel; source: string; text: string }
  | { id: number; kind: "tool"; at: Date; name: string; summary: string; status: ChatToolStatus; ms?: number }
  | { id: number; kind: "user"; text: string };

export const ConsoleAgentica: StoryObj = {
  render: () => {
    const [rows, setRows] = React.useState<ConsoleRow[]>([]);
    const [running, setRunning] = React.useState(true);
    const seq = React.useRef(0);

    React.useEffect(() => {
      if (!running) return;
      const t = window.setInterval(() => {
        const n = seq.current++;
        const id = n * 10;
        if (n % 4 === 3) {
          setRows((r) => [
            ...r,
            { id, kind: "tool", at: new Date(), name: "bash", summary: "npm run test:tokens", status: "running" },
          ]);
          window.setTimeout(
            () =>
              setRows((r) =>
                r.map((x) =>
                  x.id === id && x.kind === "tool" ? { ...x, status: n % 8 === 7 ? "error" : "success", ms: 900 } : x
                )
              ),
            900
          );
        } else {
          const e = SCRIPT[n % SCRIPT.length];
          setRows((r) => [...r, { id, kind: "event", at: new Date(), ...e }]);
        }
      }, 450);
      return () => window.clearInterval(t);
    }, [running]);

    return (
      <Chat variant="console" className="h-[520px] w-full">
        <ChatHeader>
          <Terminal className="size-4 text-primary" />
          <span className="font-medium">agent://fe-dev</span>
          <ChatLiveIndicator status={running ? "live" : "idle"} className="ml-auto">
            {running ? "in ascolto" : "in pausa"}
          </ChatLiveIndicator>
          <Button size="xs" variant="ghost" onClick={() => setRunning((r) => !r)}>
            {running ? "Pausa" : "Riprendi"}
          </Button>
        </ChatHeader>
        <ChatMessages>
          {rows.map((r) =>
            r.kind === "event" ? (
              <ChatEvent key={r.id} level={r.level} timestamp={r.at} source={r.source}>
                {r.text}
              </ChatEvent>
            ) : r.kind === "tool" ? (
              <ChatToolCall
                key={r.id}
                timestamp={r.at}
                name={r.name}
                summary={r.summary}
                status={r.status}
                meta={r.ms ? (r.ms / 1000).toFixed(1) + "s" : undefined}
              >
                {r.status !== "running" && (
                  <ChatToolCallSection label="stdout">
                    {r.status === "error" ? "✗ 1 token senza contrasto AA" : "✓ 214 token validi"}
                  </ChatToolCallSection>
                )}
              </ChatToolCall>
            ) : (
              <ChatMessage key={r.id} from="user">
                {r.text}
              </ChatMessage>
            )
          )}
          {running && <ChatThinking>lavoro in corso…</ChatThinking>}
        </ChatMessages>
        <ChatComposer
          placeholder="Invia un comando all'agente…"
          onSubmit={(text) => setRows((r) => [...r, { id: Date.now(), kind: "user", text }])}
        />
      </Chat>
    );
  },
};

export const Stati: StoryObj = {
  render: () => (
    <Chat className="h-[720px] w-full">
      <ChatMessages>
        <ChatMessage from="system">Conversazione iniziata alle 10:42</ChatMessage>
        <ChatMessage from="user" name="Tu" timestamp={new Date(2026, 11, 11, 10, 42, 5)}>
          Mi mostri un hook React per il debounce?
        </ChatMessage>
        <ChatMessage from="assistant" name="Assistente">
          <p>
            Ecco una versione minima, con <code>useEffect</code> e un timer:
          </p>
          <ChatCodeBlock
            language="tsx"
            code={
              "function useDebounce<T>(value: T, ms = 300) {\n  const [v, setV] = React.useState(value)\n  React.useEffect(() => {\n    const t = setTimeout(() => setV(value), ms)\n    return () => clearTimeout(t)\n  }, [value, ms])\n  return v\n}"
            }
          />
          <ul>
            <li>il timer si azzera a ogni cambio di valore;</li>
            <li>la pulizia evita aggiornamenti dopo lo smontaggio.</li>
          </ul>
        </ChatMessage>
        <ChatToolCall name="read_file" summary="src/hooks/use-debounce.ts" status="pending" />
        <ChatToolCall name="edit_file" summary="src/hooks/use-debounce.ts" status="running" />
        <ChatToolCall name="run_tests" summary="vitest use-debounce" status="success" meta="1.2s" open>
          <ChatToolCallSection label="Output">✓ 4 test superati</ChatToolCallSection>
        </ChatToolCall>
        <ChatToolCall name="deploy" summary="preview" status="error" meta="0.3s">
          <ChatToolCallSection label="Errore">403: token scaduto</ChatToolCallSection>
        </ChatToolCall>
        <ChatMessage from="assistant" status="error">
          La generazione si è interrotta: limite di richieste raggiunto.
        </ChatMessage>
        <ChatMessage from="assistant" status="streaming">
          <p>Sto scrivendo la risposta</p>
        </ChatMessage>
      </ChatMessages>
      <ChatComposer loading onStop={() => {}} placeholder="Scrivi un messaggio…" />
    </Chat>
  ),
};
