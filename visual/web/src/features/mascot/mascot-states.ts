import type { FactoryStateId } from "@/lib/factory-state";

export type FaceName = "sleepy" | "blink" | "surprised" | "delighted" | "dizzy" | "bashful" | "wink" | "sparkle" | "heart";

/** Nine states -> nine faces -> nine sentences. The table is declared, not implicit: no state without its text. */
export const MASCOT_STATES: Record<FactoryStateId, { face: FaceName; text: string }> = {
  inattivo: { face: "sleepy", text: "Nessun lavoro in corso." },
  "in-lavorazione": { face: "blink", text: "La factory sta lavorando." },
  "attesa-risposta": { face: "surprised", text: "La factory attende una tua risposta." },
  concluso: { face: "delighted", text: "Il lavoro si è concluso." },
  errore: { face: "dizzy", text: "Il lavoro si è chiuso con un errore." },
  "non-osservabile": { face: "bashful", text: "Alcune fonti di dati non sono osservabili." },
  stantio: { face: "wink", text: "Alcuni dati non sono aggiornati." },
  "scrittura-off": { face: "sparkle", text: "Sola lettura: il servizio che esegue i comandi non risponde." },
  concorrenza: { face: "heart", text: "Un'altra sessione è attiva sul repo." },
};
