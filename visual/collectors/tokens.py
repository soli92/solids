"""Token ledger — reuse of `tools/analytics/statusline-ledger.py --json` (EP-022/EP-059).

The existing tool is the only authorized reader of the transcript: here it is invoked,
not rewritten. If it is not there or it fails, that is declared — a degradation already
foreseen by the tool itself (exit 0 with an empty line).

`stdin=DEVNULL` is NOT tidiness: it is necessary. `statusline-ledger.py` is a Claude Code
statusline and reads its own JSON input **from stdin**; if stdin stays open — which is what
happens to a subprocess launched by a service — the read never sees EOF and the process
**never terminates**. From the terminal the defect does not show (stdin gives EOF at once),
so it only shows in service, and it shows as intermittent slowness rather than as a hang: the
panel came out "not observable" at random, which is worse than coming out broken every time.
Measured: open pipe -> timeout beyond 6 s; `DEVNULL` -> 0.10 s.

It holds for anyone in the factory who invokes this tool from a subprocess.
"""
from __future__ import annotations

import json
import subprocess
import sys

from visual.collectors.base import Collector, Reading
from visual.collectors.cost_words import rewrite_reasons

# The real cost with stdin closed is ~0.1 s. The margin is wide because the tool reads
# the transcript and grows with the session, not because it is expected to be slow.
TIMEOUT = 10


def _readable_reason(reason: str | None) -> str:
    """The ledger's reason in interface words (TSK-971): the tool talks about "transcript",
    the dashboard does not — the glossary does not define it and a user does not know what it is."""
    if not reason:
        return "il conteggio dei token non ha dati"
    if "transcript" in reason:
        return "nessuna registrazione della sessione da cui contare i token"
    return reason


class TokenLedgerCollector(Collector):
    key = "tokens"
    title = "Costo della sessione"
    description = "Token e costo riportati da Claude Code."
    deadline_seconds = 1.0
    # The ledger re-reads the transcript: it costs seconds. Re-reading it on every 5 s cycle
    # would mean paying for it forever, for a number that changes slowly.
    refresh_seconds = 30.0
    source = "tools/analytics/statusline-ledger.py --json"

    def collect(self) -> list[Reading]:
        return rewrite_reasons(self._collect())

    def _collect(self) -> list[Reading]:
        tool = self.root / "tools/analytics/show-session-tokens.py"
        if not tool.is_file():
            return [Reading.unavailable(self.key, self.source,
                                        "show-session-tokens.py non presente")]

        try:
            done = subprocess.run([sys.executable, str(tool), "--json"], capture_output=True,
                                  text=True, timeout=TIMEOUT, cwd=str(self.root),
                                  stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")   # see the docstring: mandatory
        except subprocess.TimeoutExpired:
            return [Reading.unavailable(self.key, self.source, f"il ledger non ha risposto entro {TIMEOUT}s")]

        payload = (done.stdout or "").strip()
        if not payload:
            return [Reading.unavailable(self.key, self.source,
                                        "il conteggio dei token è vuoto: spento o nessuna sessione")]
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return [Reading.unavailable(self.key, self.source, "il ledger non ha restituito JSON")]

        # `disponibile` / `ragione`: keys of the JSON the tool prints (its own contract, not renamed).
        if not data.get("disponibile"):
            return [Reading.unavailable(self.key, self.source, _readable_reason(data.get("ragione")))]

        labels = {"input": "Token in ingresso", "output": "Token in uscita",
                  "cost_usd": "Costo stimato (USD)",
                  "cache_savings_usd": "Risparmio da cache (USD)"}
        # A `None` value is NOT a reading: it is an absence, and presenting it as a datum is
        # exactly what this panel forbids. The defect was real and visible on the page —
        # "Costo stimato (USD): null" with the panel declaring itself observable — because the
        # previous source (`statusline-ledger.py`) reads the session context from stdin, and a
        # service must close it to avoid hanging: it answered `null` on every field, and the
        # collector packed those `null`s into `Reading.ok`.
        readings = [Reading.ok(f"tokens.{name}", data[name], self.source,
                               label=label)
                    for name, label in labels.items()
                    if data.get(name) is not None]
        if not readings:
            return [Reading.unavailable(self.key, self.source,
                                        "il ledger ha risposto senza alcun valore")]
        return readings
