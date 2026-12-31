/** One line of `GET /api/console` (`visual/console.py`). */
export interface ConsoleLine {
  kind: string;
  level: "debug" | "info" | "success" | "warning" | "error";
  text: string;
  source: string;
  at: number | null;
  age_seconds: number | null;
}

/** The status of one source of the console: `off` is a choice, `broken` a fault. */
export interface ConsoleSource {
  key: string;
  label: string;
  state: "ok" | "empty" | "off" | "broken";
  reason: string | null;
  age_seconds: number | null;
}

export interface ConsoleReading {
  lines: ConsoleLine[];
  dropped: number;
  max_lines: number;
  sources: ConsoleSource[];
  broken: number;
  off: number;
  observed_at: number;
}

/** A read as the panel holds it: `null` body = the plancia did not answer. */
export interface HeldConsole {
  body: ConsoleReading | null;
  reason: string | null;
  receivedAtMs: number;
}
