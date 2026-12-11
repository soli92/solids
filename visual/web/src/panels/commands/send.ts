import type { SendOutcome } from "./types";

export class SendError extends Error {
  constructor(
    readonly kind: "network" | "service",
    readonly code?: number,
  ) {
    super(kind);
  }
}

/** The only request a command makes: it asks the runtime to queue the directive. Nothing else is written. */
export async function postCommand(
  text: string,
  confirm: boolean,
): Promise<{ code: number; outcome: SendOutcome }> {
  let response: Response;
  try {
    response = await fetch("/api/invia", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, confirm }),
    });
  } catch {
    throw new SendError("network");
  }
  let outcome: SendOutcome | null = null;
  try {
    outcome = (await response.json()) as SendOutcome;
  } catch {
    /* body is not JSON: the status code decides */
  }
  if (outcome === null || response.status >= 500) throw new SendError("service", response.status);
  return { code: response.status, outcome };
}

export function errorSentence(error: unknown, what: string): string {
  if (error instanceof SendError && error.kind === "network") {
    return `Non riesco a raggiungere la plancia: ${what} potrebbe non essere partito. Controlla la connessione e riprova.`;
  }
  if (error instanceof SendError) {
    return `Il servizio ha risposto con un errore (${error.code}): ${what} non è stato eseguito. Riprova fra poco.`;
  }
  return `Si è verificato un errore imprevisto: ${what} potrebbe non essere stato eseguito. Ricarica la pagina.`;
}

/** What the person is told for an answer that is not «started» and not a request for confirmation. */
export function outcomeSentence(
  name: string,
  code: number,
  outcome: SendOutcome,
): { text: string; problem: boolean } {
  switch (outcome.status) {
    case "in-coda":
      return {
        text: `«${name}» è in coda (posizione ${outcome.position}): parte quando finisce l'azione in corso.`,
        problem: false,
      };
    case "non-disponibile":
      return { text: `Comandi non disponibili: ${outcome.reason}`, problem: true };
    case "occupato":
      return { text: `Non posso avviarlo adesso: ${outcome.reason}`, problem: true };
    case "argomento-mancante":
      return { text: `Manca l'argomento: ${outcome.reason}`, problem: true };
    default:
      return { text: `Esito ${code}: ${outcome.status}`, problem: true };
  }
}

export const startedSentence = (name: string): string =>
  `Avviato: ${name}. Lo stato del comando è nella coda qui sotto.`;

/** The consequence comes from the server; backticks of its source text are not pronounced: they become quotes. */
export const spokenConsequence = (consequence: string | undefined): string =>
  String(consequence ?? "").replace(/`([^`]*)`/g, "«$1»");
