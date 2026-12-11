"""Sub-agents running and recently finished, read from the transcripts on every cycle (TSK-1260, US-469).

The "Flussi" panel reads the event store, which fills up when someone launches
`tools/analytics/subagenti_transcript.py`: it is not real time. Here the transcripts are read
directly (`~/.claude/projects/<slug>/<session>/subagents/agent-*.jsonl` + `.meta.json`) of the
recently touched sessions, with the same functions of that reader (`tempi`, `leggi_meta`, `letture`):
no duplicated logic, no writes.

DECLARED reading cycle: `refresh_seconds` (2 s). The collector has no source watched in
`visual/invalidation.py`, so the dashboard re-reads it when that time elapses.

Confidentiality (US-469): only the agent type, id, times and wiki pages read come out. Never text.

States of a sub-agent (served values, compared by the frontend):
  - `in_corso`: the meta does not say `finished` and the transcript was written in the last SILENCE_S;
  - `senza_notizie`: the meta does not say `finished` but the transcript has been silent for more than
    SILENCE_S (interrupted, or the session is closed): this is declared, not passed off as "in corso";
  - `finito`: the meta says `finished`; it is shown only if it finished in the last RECENT_S.
"""
from __future__ import annotations

import importlib.util
import os
import time
from datetime import datetime
from pathlib import Path

from visual.collectors.base import Collector, Reading

#: Window of the sessions and sub-agents considered (file mtime).
RECENT_S = 10 * 60
#: Beyond this silence an unfinished sub-agent is not called "in corso".
SILENCE_S = 120
#: Variable to point to another transcripts folder (tests, different adapters).
DIRECTORY_VARIABLE = "FACTORY_TRANSCRIPTS_DIR"
LABEL = "Sub-agenti adesso"

_TOOLS = Path(__file__).resolve().parents[2] / "tools" / "analytics" / "subagenti_transcript.py"


def _reader():
    spec = importlib.util.spec_from_file_location("subagenti_transcript", _TOOLS)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _seconds(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


class RunningSubagentsCollector(Collector):
    key = "subagenti_in_corso"
    source = "~/.claude/projects/<progetto>/<sessione>/subagents/agent-*.jsonl"
    title = LABEL
    description = ("Sub-agenti al lavoro adesso e finiti negli ultimi minuti, letti dai registri delle sessioni a ogni "
                   "ciclo: tipo, da quanto, pagine della wiki lette. Nessun testo dei messaggi.")
    refresh_seconds = 2.0

    def __init__(self, root) -> None:
        super().__init__(root)
        self._module = None

    def _directory(self, reader) -> Path:
        other = os.environ.get(DIRECTORY_VARIABLE)
        return Path(other) if other else reader.harvest.transcripts_dir(reader.radice_principale())

    def collect(self) -> list[Reading]:
        reader = self._module = self._module or _reader()
        config = self.root / "factory.config.yaml"
        if not reader.hook.abilitato(config):
            return [Reading.unavailable(self.key, self.source, "spenta: analytics.subagent_hook.enabled non è "
                                        "true in factory.config.yaml", label=LABEL)]
        directory = self._directory(reader)
        if not directory.is_dir():
            return [Reading.unavailable(self.key, str(directory), f"cartella dei registri delle sessioni assente: {directory}",
                                        label=LABEL)]
        now = time.time()
        agents, latest = [], None
        for session in directory.glob("*/subagents"):
            for f in session.glob("agent-*.jsonl"):
                try:
                    mtime = f.stat().st_mtime
                except OSError:
                    continue
                if now - mtime > RECENT_S:
                    continue
                meta = reader.leggi_meta(f)
                start, end = reader.tempi(f)
                if not start or not meta.get("agentType"):
                    continue
                if meta.get("finished"):
                    state, ref = "finito", _seconds(end)
                else:
                    state, ref = ("in_corso" if now - mtime <= SILENCE_S else "senza_notizie"), _seconds(start)
                latest = max(latest or 0.0, mtime)
                agents.append({
                    "task_id": f.stem[len("agent-"):], "agent": meta["agentType"],
                    "session": session.parent.name[:8], "status": state,
                    "start_ts": reader._iso_z(start), "end_ts": reader._iso_z(end) if state == "finito" else None,
                    "seconds": round(now - ref, 1), "silence_seconds": round(now - mtime, 1),
                    # pages that exist in the wiki of the root served by the dashboard
                    "readings": [{"page": x["pagina"], "ts": x["ts"]} for x in reader.letture(f, self.root)],
                })
        order = {"in_corso": 0, "senza_notizie": 1, "finito": 2}
        agents.sort(key=lambda a: (order[a["status"]], a["seconds"]))
        running = sum(1 for a in agents if a["status"] == "in_corso")
        empty = (f"nessun sub-agente in corso né finito negli ultimi {RECENT_S // 60} minuti "
                 f"(registri delle sessioni letti in {directory})")
        return [Reading.ok(self.key, agents, str(directory), unit="sub-agenti", label=LABEL, empty=empty,
                           data_at=latest, in_progress=running, cycle_seconds=self.refresh_seconds,
                           window_seconds=RECENT_S, silence_seconds=SILENCE_S)]
