import type { HeldPanel } from "@/lib/channel-types";

export type Listening = "attivo" | "pausa" | "fermo" | "non-osservabile" | "spenta";

const WORD: Record<string, string> = { attivo: "in ascolto", pausa: "in pausa", fermo: "fermo" };

/** The state of the listening session, from the `ascolto_review` panel of the channel. */
export function readListening(panels: HeldPanel[] | undefined): { key: Listening; sentence: string } {
  const panel = (panels ?? []).find((p) => p.key === "ascolto_review");
  if (panel?.disabled === true) return { key: "spenta", sentence: "Ascolto: spenta per configurazione." };
  const reading = panel?.readings?.[0];
  if (!reading) return { key: "non-osservabile", sentence: "Ascolto: non osservabile (stato non letto)." };
  if (!reading.available) {
    return { key: "non-osservabile", sentence: `Ascolto: non osservabile. ${reading.reason ?? ""}`.trim() };
  }
  const value = String(reading.value);
  const key = value === "attivo" || value === "pausa" || value === "fermo" ? value : "non-osservabile";
  return { key, sentence: `Ascolto: ${WORD[value] ?? value}.` };
}

/** What an empty, readable list means: the extractor ran and proposed nothing, said by the listening state. */
export function emptyMessage(key: Listening): string {
  if (key === "fermo") return "Ascolto fermo: l'estrattore ha chiuso senza proporre rilievi.";
  if (key === "pausa") return "Ascolto in pausa: nessun rilievo proposto finora.";
  if (key === "non-osservabile") return "L'estrattore è girato e non ha proposto rilievi; lo stato dell'ascolto non è osservabile.";
  return "Nessun rilievo proposto finora: l'estrattore è girato e non ha proposto nulla.";
}
