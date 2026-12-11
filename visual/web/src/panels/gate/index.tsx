import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/button";
import { REASON_ID } from "@/features/channel-status";
import { KeptDetails } from "@/features/kept-details";
import { StateMark } from "@/features/state-mark";
import { SourceLine } from "@/features/source-line";
import { ageSeconds, panelAgeSeconds } from "@/lib/age";
import { announce } from "@/lib/announce";
import type { HeldPanel } from "@/lib/channel-types";
import { keptId } from "@/lib/keys";
import type { ChannelView } from "@/lib/use-channel";
import type { PanelDefinition } from "@/panels/registry";
import { gateMemory, useGateMemory } from "./gate-memory";
import { LIMIT_MEMORY, LIMIT_SESSION, SOURCE, readCostNotice, readGate, type CostNotice } from "./reading";

const SCOPE = "gate";
const ANSWERS = ["Sì", "No"] as const;

/** The answer goes through the answer route as a `submit()` to the runtime: there is no shortcut that closes the gate here. */
async function postAnswer(text: string): Promise<{ status: string; reason?: string }> {
  let response: Response;
  try {
    response = await fetch("/api/rispondi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
  } catch {
    throw new Error(
      "Non riesco a raggiungere la plancia: la risposta potrebbe non essere partita. Controlla la connessione e riprova.",
    );
  }
  let body: { status?: string; reason?: string } | null = null;
  try {
    body = (await response.json()) as { status?: string; reason?: string };
  } catch {
    /* body is not JSON: the code decides */
  }
  if (body === null || response.status >= 500) {
    throw new Error(
      `Il servizio ha risposto con un errore (${response.status}): la risposta non è stata eseguita. Riprova fra poco.`,
    );
  }
  return { status: String(body.status ?? ""), reason: body.reason };
}

/** The cost-alert notices, with the source and age of that reading; «spenta» when the capability is off. */
function CostLine({ notice, channel }: { notice: CostNotice; channel: ChannelView }) {
  const stale = channel.commandsEnabled ? null : "stantio: canale non connesso";
  let text: string;
  if (notice.kind === "pending") {
    const n = notice.count;
    text = `${n === 1 ? "1 avviso di costo non preso in carico" : `${n} avvisi di costo non presi in carico`}.`;
  } else if (notice.kind === "none") text = "Avvisi di costo: nessuno in attesa.";
  else if (notice.kind === "off") text = "Avvisi di costo: spenta.";
  else text = `Avvisi di costo: non osservabile: ${notice.reason}`;
  return (
    <div data-costi={notice.kind === "pending" ? notice.count : undefined} data-costi-stato={notice.kind}>
      <p className="sd-type-body-medium text-on-surface">
        {text}{" "}
        {notice.kind === "pending" ? (
          <a href="#reparti" className="text-on-surface underline focus-ring">
            Apri i costi
          </a>
        ) : null}
      </p>
      <SourceLine
        source={notice.panel.source}
        ageS={notice.kind === "off" ? null : panelAgeSeconds(notice.panel as HeldPanel, channel.nowMs)}
        note={stale}
      />
    </div>
  );
}

function GatePanel({ channel }: { channel: ChannelView }) {
  const reading = readGate(channel);
  const { outcome, inFlight } = useGateMemory();
  const outcomeRef = useRef<HTMLParagraphElement>(null);
  const focusOutcome = useRef(false);

  useEffect(() => {
    gateMemory.reconcile(reading.question);
  }, [reading.question]);

  // The outcome shows while its question is still the one read, or the question is gone.
  const sent = outcome?.answer && (!reading.question || reading.question === outcome.question) ? outcome : null;
  useEffect(() => {
    if (sent && focusOutcome.current) {
      focusOutcome.current = false;
      outcomeRef.current?.focus();
    }
  }, [sent]);

  const answer = async (voice: string) => {
    if (!reading.canAnswer || inFlight) return;
    const question = reading.question;
    gateMemory.setInFlight(true);
    try {
      const result = await postAnswer(voice);
      if (result.status === "avviato") {
        focusOutcome.current = true;
        gateMemory.setOutcome({ answer: voice, question, questionGone: false });
        announce(`Risposta «${voice}» inviata come submit(): la domanda non è più in attesa da questa plancia.`);
      } else {
        gateMemory.setOutcome({
          error: `Risposta rifiutata: ${result.reason || result.status}`,
          question,
          questionGone: false,
        });
      }
    } catch (problem) {
      gateMemory.setOutcome({ error: (problem as Error).message, question, questionGone: false });
    } finally {
      gateMemory.setInFlight(false);
    }
  };

  const receivedAtMs = channel.snapshot?.receivedAtMs;
  const age = receivedAtMs === undefined ? null : ageSeconds(0, receivedAtMs, channel.nowMs);
  const stale =
    reading.status === "stantio"
      ? `stantio: canale ${channel.status === "caduto" ? "caduto" : "in riconnessione"} da ${channel.notConnectedForS} s`
      : null;
  const cost = readCostNotice(channel.snapshot?.panels ?? []);
  const atRest = !reading.question && reading.status !== "assente" && !sent;

  return (
    <div
      id="gate-corpo"
      data-stantio-canale={stale ?? undefined}
      className="flex flex-col gap-3 rounded-corner-medium bg-surface-container px-4 py-3"
    >
      <div>
        <StateMark status={reading.status} />
      </div>
      {cost ? <CostLine notice={cost} channel={channel} /> : null}
      {reading.status === "assente" ? (
        <p className="sd-type-body-medium text-on-surface">
          Non osservabile: {reading.reason}. La plancia non può dire se c’è una domanda in attesa.
        </p>
      ) : reading.status === "in-lettura" ? (
        <p className="sd-type-body-medium text-on-surface">In attesa del primo dato: nessuna lettura ancora ricevuta.</p>
      ) : sent ? (
        <p id="gate-esito" ref={outcomeRef} tabIndex={-1} className="sd-type-body-medium text-on-surface">
          Risposta «{sent.answer}» inviata come submit(): la domanda non è più in attesa da questa plancia
        </p>
      ) : reading.question ? (
        <>
          <p className="sd-type-body-large text-on-surface">Domanda: {reading.question}</p>
          <div className="flex flex-wrap gap-2">
            {ANSWERS.map((voice) => (
              <Button
                key={voice}
                id={voice === "Sì" ? "gate-si" : "gate-no"}
                type="button"
                data-risp={voice}
                aria-disabled={reading.canAnswer ? undefined : true}
                aria-describedby={reading.canAnswer ? undefined : channel.commandsEnabled ? "gate-ragione" : REASON_ID}
                data-canale-bloccato={channel.commandsEnabled ? undefined : ""}
                onClick={() => void answer(voice)}
              >
                {voice}
              </Button>
            ))}
          </div>
          {reading.answerBlock ? (
            <p id="gate-ragione" className="sd-type-body-medium text-on-surface">
              {reading.answerBlock}
            </p>
          ) : null}
          {outcome?.error ? (
            <p role="alert" className="sd-type-body-medium text-on-surface">
              {outcome.error}
            </p>
          ) : null}
        </>
      ) : (
        <p className="sd-type-body-medium text-on-surface">Nessun gate in attesa.</p>
      )}
      <SourceLine source={SOURCE} ageS={reading.status === "in-lettura" ? null : age} note={stale} />
      {atRest ? (
        // At rest one line is enough: the two limits stay, behind a group that is closed by default.
        <KeptDetails id={keptId(SCOPE, "limits")} summary="Cosa la plancia non vede">
          <p className="sd-type-body-small text-on-surface-variant">{LIMIT_SESSION}</p>
          <p className="sd-type-body-small text-on-surface-variant">{LIMIT_MEMORY}</p>
        </KeptDetails>
      ) : (
        <>
          <p className="sd-type-body-small text-on-surface-variant">{LIMIT_SESSION}</p>
          <p className="sd-type-body-small text-on-surface-variant">{LIMIT_MEMORY}</p>
        </>
      )}
    </div>
  );
}

export const panel: PanelDefinition = {
  id: "gate",
  sector: "overview",
  order: 5,
  title: "Serve qualcuno?",
  Component: GatePanel,
};
