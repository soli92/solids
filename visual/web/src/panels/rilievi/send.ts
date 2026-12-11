import type { ActionOutcome, ActionRequest, Decision } from "./types";

export class ActionError extends Error {
  constructor(
    readonly kind: "network" | "service",
    readonly code?: number,
  ) {
    super(kind);
  }
}

/**
 * The only write the console makes: it asks the server to run the directive. The server owns the single
 * write point, which refuses a file changed since it was read; this page never touches a file.
 */
export async function postAction(request: ActionRequest): Promise<{ code: number; outcome: ActionOutcome }> {
  let response: Response;
  try {
    response = await fetch("/api/rilievi/azione", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  } catch {
    throw new ActionError("network");
  }
  let outcome: ActionOutcome | null = null;
  try {
    outcome = (await response.json()) as ActionOutcome;
  } catch {
    /* body is not JSON: the status code decides */
  }
  if (outcome === null || response.status >= 500) throw new ActionError("service", response.status);
  return { code: response.status, outcome };
}

export function errorSentence(error: unknown, action: Decision): string {
  if (error instanceof ActionError && error.kind === "network") {
    return `Non riesco a raggiungere la plancia: l'azione «${action}» potrebbe non essere partita. Controlla la connessione e riprova.`;
  }
  if (error instanceof ActionError) {
    return `Il servizio ha risposto con un errore (${error.code}): l'azione «${action}» non è stata eseguita. Riprova fra poco.`;
  }
  return `Si è verificato un errore imprevisto: l'azione «${action}» potrebbe non essere stata eseguita. Ricarica la pagina.`;
}

const ENDING = " Rilievi tutti decisi: la trascrizione è stata cancellata.";

/** The sentence for the person, from the code and body of the answer. A refusal always carries its reason. */
export function outcomeSentence(action: Decision, code: number, outcome: ActionOutcome): { text: string; problem: boolean } {
  if (code === 200 && outcome.result) {
    const done = outcome.result;
    const end = done.deleted ? ENDING : "";
    if (action === "scarta") return { text: `Scartato: ${done.reason}.${end}`, problem: false };
    const label = action === "riclassifica" ? `Riclassifica in ${done.class}` : "Conferma";
    const minutes = done.cn ? `nel verbale come ${done.cn}, classe ${done.class}` : `classe ${done.class}`;
    return { text: `${label} eseguita: ${minutes}.${end}`, problem: false };
  }
  const reason = outcome.reason || `risposta ${code}`;
  if (outcome.status === "conflitto") {
    return { text: `Non eseguita, un altro scrittore ha cambiato il file: ${reason}`, problem: true };
  }
  if (outcome.status === "non-disponibile") {
    return { text: `Azione non eseguita, la situazione è cambiata dopo la lettura: ${reason}`, problem: true };
  }
  return { text: `Azione rifiutata: ${reason}`, problem: true };
}
