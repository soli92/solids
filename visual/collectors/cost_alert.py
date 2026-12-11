"""Cost thresholds — reuse of `tools/analytics/cost_alert.py check --json` (cost-alert).

The tool computes costs and verdicts; here they are only shown. The verdict notes (what the
number does not cover: other machines, Cursor, models with an estimated price) go on the page
together with the numbers: without them, a partial cost reads as complete.

`stdin=DEVNULL` for the same reason as `visual.collectors.tokens`: a subprocess
launched by a service must not be left with stdin open.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from visual.collectors import cost_attribution
from visual.collectors.cost_words import to_words, rewrite_reasons
from visual.collectors.base import Collector, Reading, disabled_in_config

# The weekly check re-reads the week's transcripts: ~2 s on a loaded machine. The deadline covers
# it; the refresh avoids paying for it on every cycle.
TIMEOUT = 15
PERIOD = {"session": "Sessione", "daily": "Giorno", "weekly": "Settimana"}

# The breakdown (per model and per session) is a second call to the same tool, over the week:
# it is paid once every `refresh_seconds`, not on every cycle.
BREAKDOWN_TIMEOUT = 15
# How much of the tail of a recording is read to look for the session title: Claude Code
# rewrites it from time to time and the last one is the one that counts.
RECORDING_TAIL = 256 * 1024


def session_title(session_id):
    """The title Claude Code records for the session, if there is one; otherwise None (never the id).

    Looks for `<id>.jsonl` under the Claude Code project folders and reads the tail of the file for
    the `ai-title` record (or `custom-title`, chosen by whoever uses the session, which prevails)."""
    if not session_id or not re.fullmatch(r"[0-9A-Za-z-]{8,64}", str(session_id)):
        return None
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "projects"
    try:
        found = list(base.glob(f"*/{session_id}.jsonl"))
    except OSError:
        return None
    best = None
    for path in found:
        try:
            size = path.stat().st_size
            with open(path, "rb") as f:
                f.seek(max(0, size - RECORDING_TAIL))
                tail = f.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        chosen = {}
        for line in tail.splitlines():
            if "title" not in line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("type") == "ai-title" and r.get("aiTitle"):
                chosen["ai"] = str(r["aiTitle"])
            elif r.get("type") == "custom-title" and r.get("customTitle"):
                chosen["custom"] = str(r["customTitle"])
        title = chosen.get("custom") or chosen.get("ai")
        if title and (best is None or size > best[0]):
            best = (size, title.strip())
    return best[1] if best else None


class CostAlertCollector(Collector):
    key = "cost_alert"
    title = "Soglie di costo"
    description = "Costo dell'operatore su questa macchina contro analytics/alert-rules.yaml."
    deadline_seconds = 3.0
    refresh_seconds = 60.0
    source = "tools/analytics/cost_alert.py check --json"

    def collect(self) -> list[Reading]:
        return rewrite_reasons(self._collect())

    def _collect(self) -> list[Reading]:
        # Off is not a failure: with the capability off the tool is not launched. It used to be
        # launched to find out whether it was off, and under load its 15 s timeout turned an off
        # source into "did not answer" (TSK-1146, measure from chat D).
        if disabled_in_config(self.root, "analytics", "cost_alert"):
            return [Reading(self.key, None, self.source, time.time(), False,
                            "spenta: il controllo dei costi è spento nella configurazione",
                            detail={"status": "spenta"}, label=self.key),
                    cost_attribution.read(self.root)]
        tool = self.root / "tools/analytics/cost_alert.py"
        if not tool.is_file():
            return [Reading.unavailable(self.key, self.source, "cost_alert.py non presente")]
        try:
            done = subprocess.run([sys.executable, str(tool), "check", "--json"],
                                  capture_output=True, text=True, timeout=TIMEOUT,
                                  cwd=str(self.root), stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return [Reading.unavailable(self.key, self.source,
                                        f"cost_alert.py non ha risposto entro {TIMEOUT}s")]
        try:
            v = json.loads((done.stdout or "").strip() or "{}")
        except json.JSONDecodeError:
            return [Reading.unavailable(self.key, self.source, "cost_alert.py non ha restituito JSON")]
        if not v.get("enabled"):
            return [Reading.unavailable(self.key, self.source,
                                        "; ".join(v.get("notes") or ["capability spenta"]))]

        readings = []
        for r in v.get("results") or []:
            state = "superata" if r["breached"] else f"{r['ratio'] * 100:.0f}% della soglia"
            readings.append(Reading.ok(
                f"cost_alert.{r['period']}", round(r["cost_usd"], 2), self.source, unit="USD",
                label=f"{PERIOD.get(r['period'], r['period'])} — soglia "
                      f"{r['threshold_usd']:.0f} USD, {state} ({r['action']})",
                threshold_usd=r["threshold_usd"], breached=r["breached"], action=r["action"],
                # The amount with more decimals: at 2 a cost of 0.004 USD would arrive the same as
                # "no session". The value stays at 2 decimals for whoever reads it from the sources.
                exact_cost=round(r["cost_usd"], 4), ratio=r.get("ratio"),
                window=r.get("window") if isinstance(r.get("window"), dict) else None))
        readings.append(Reading.ok("cost_alert.pending", v.get("pending", 0), self.source,
                                   unit="alert", empty="nessun alert pendente",
                                   label="Alert da prendere in carico"))
        rel = v.get("reliability")
        if isinstance(rel, dict) and rel.get("label"):
            readings.append(Reading.ok("cost_alert.affidabilita", rel["label"], self.source,
                                       label="Affidabilità della misura",
                                       reason=to_words(rel.get("reason")), threshold=rel.get("threshold")))
        for i, note in enumerate(v.get("notes") or [], 1):
            readings.append(Reading.ok(f"cost_alert.nota_{i}", to_words(note), self.source, label="Nota"))
        readings.append(self._breakdown(tool))
        readings.append(cost_attribution.read(self.root))
        return readings

    def _breakdown(self, tool: Path) -> Reading:
        """Cost per model and the week's most expensive sessions: `cost_alert.py breakdown`.
        If it cannot be read, that is said with the reason: the rest of the costs stays valid."""
        key = "cost_alert.dettaglio"
        label = "Dettaglio per modello e per sessione (settimana)"
        try:
            done = subprocess.run([sys.executable, str(tool), "breakdown", "--period", "weekly", "--json"],
                                  capture_output=True, text=True, timeout=BREAKDOWN_TIMEOUT,
                                  cwd=str(self.root), stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            b = json.loads((done.stdout or "").strip() or "{}")
        except subprocess.TimeoutExpired:
            return Reading.unavailable(key, self.source,
                                       f"il dettaglio non ha risposto entro {BREAKDOWN_TIMEOUT}s", label=label)
        except (json.JSONDecodeError, OSError):
            return Reading.unavailable(key, self.source, "il dettaglio non è leggibile", label=label)
        if not isinstance(b, dict) or "by_model" not in b:
            return Reading.unavailable(key, self.source, "il dettaglio non è disponibile", label=label)
        models = [{"model": m, "cost": c} for m, c in (b.get("by_model") or {}).items()]
        sessions = [{"title": session_title(s.get("session_id")), "cost": s.get("cost_usd")}
                    for s in (b.get("top_sessions") or []) if isinstance(s, dict)]
        return Reading.ok(key, len(models), self.source, unit="modelli", label=label,
                          empty="nessun consumo nella settimana", models=models, sessions=sessions,
                          estimated=list(b.get("fallback_models") or []), total_cost=b.get("cost_usd"))
