"""PM coordination report — reuse of `tools/coordinamento/run.py` (EP-070).

The existing engine is the only author of the numbers: here it is invoked, not rewritten.
Every number that reaches the page has already passed the L0 check — the second independent
implementation that `run.py` runs before producing the SUMMARY. If L0 finds a mismatch the
engine exits with 1, and the panel says "nessun numero mostrato" instead of showing the last
good one as if it were current.

**Why not on every cycle.** The pipeline costs seconds (measured: 4.5 s on the working
tree, 12 s on a commit, kanban of this factory). Relaunching it every 5 s would mean
paying for it forever, for a number that changes at the speed of an edited `status:`.
It is relaunched when the **fingerprint** of what the engine reads changes — HEAD, the
kanban files, the operator config, the store, `factory.config.yaml`, the date — and between
one change and the next the last measure is reused, re-dated: the READING is fresh (the
fingerprint has just been checked), the DATUM carries the age of its source.

**Where the engine writes.** `run.py` produces snapshot, measure and HTML view in an output
folder. The dashboard hands it a **temporary folder outside the repo**: no file of the
factory changes, not even in `deliverables/` (gitignored, but the factory's). It is the same
boundary as the token ledger: the subprocess is a factory tool with its own outputs, the
dashboard reads the outcome.

**What it does not see.** The work of another session appears only when it arrives in this
working tree (or in HEAD, with `fonte: commit`): visibility is at the push cycle, so
minutes — as for all the kanban coordination (EP-064).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

from visual.collectors.base import Collector, ReadFailure, Reading

#: The commit can cost 12 s on this kanban, and grows with the kanban. The margin is
#: wide because a premature timeout would produce a "not observable" panel
#: intermittently, which is worse than a slow one.
TIMEOUT = 90
RUN_PY = "tools/coordinamento/run.py"
CONFIG_DIR = "analytics/coordinamento"
SOURCES = ("worktree", "commit")

# The state lives in the MODULE, not in the instance: `Dashboard.observe()` builds new
# collectors on every cycle, and a fingerprint held on `self` would be lost every 5 s — that
# is, the pipeline would always restart, which is exactly what the fingerprint exists to avoid.
_LOCK = threading.Lock()
_RUN_LOCK = threading.Lock()
_LATEST: dict[str, dict] = {}


def outputs_directory(root: Path) -> Path:
    """Temporary folder per root, outside the repo. It does not create it: `run.py` does."""
    base = (os.environ.get("TMPDIR") or os.environ.get("TEMP") or os.environ.get("TMP")
            or "/tmp")
    fingerprint = hashlib.sha1(str(root.resolve()).encode("utf-8")).hexdigest()[:10]
    return Path(base) / f"plancia-coordinamento-{fingerprint}"


def run_directory(root: Path) -> Path:
    """Output folder of the CURRENT process only, inside the root's one.

    Several processes observe the same repo (dashboards, sessions, pytest): a common folder
    makes them all write the same files and the engine exits with 1. The module locks are
    `threading.Lock`: they do not hold across processes. So each process has its own
    `p<pid>` subfolder; inside the process `_RUN_LOCK` already serializes the runs.

    Cleanup: the dashboard deletes nothing (an invariant verified by a test: no collector
    writes or removes). The folders sit under the system temp folder, which recycles them;
    growth is bounded by the distinct pids (a reused pid reuses its folder) and inside each
    the engine writes one subfolder per day, with files of a few KB.
    """
    return outputs_directory(root) / f"p{os.getpid()}"


def current_view(root: Path) -> Path | None:
    """The HTML view of the last successful measure, if it still exists and is ours."""
    with _LOCK:
        outcome = (_LATEST.get(str(root.resolve())) or {}).get("outcome") or {}
    html = (outcome.get("summary") or {}).get("html")
    if not html:
        return None
    path = Path(html).resolve()
    if run_directory(root).resolve() not in path.parents or not path.is_file():
        return None
    return path


def _git(root: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              timeout=10, stdin=subprocess.DEVNULL, encoding="utf-8",
                              errors="replace")
    except subprocess.TimeoutExpired:
        raise ReadFailure("git non ha risposto entro 10 s") from None
    except OSError:
        raise ReadFailure("git non e' eseguibile su questa macchina") from None
    return done.stdout.strip() if done.returncode == 0 else ""


def _mtime(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


class CoordinationCollector(Collector):
    key = "coordinamento"
    title = "Avanzamento delle attività"
    description = ("Report PM del coordinamento: avanzamento per obiettivo ed epica, calcolato "
                   "dal motore e ricontrollato dalla verifica L0. Si aggiorna quando cambia il "
                   "kanban locale; il lavoro di altre sessioni compare solo quando viene "
                   "pubblicato, quindi dopo qualche minuto.")
    source = RUN_PY
    deadline_seconds = 1.0
    #: How often the FINGERPRINT is re-checked — a cost of a few tens of milliseconds.
    #: The real pipeline starts only if the fingerprint has changed.
    refresh_seconds = 15.0

    # -- resolution ------------------------------------------------------------
    def _settings(self) -> tuple[Path | None, str, str | None]:
        """(operator config, source, reason if the config is missing)."""
        from visual.config import load
        cfg = load(self.root)
        source = cfg.coordination_source if cfg.coordination_source in SOURCES else "worktree"
        if cfg.coordination_config:
            path = (self.root / cfg.coordination_config).resolve()
            if not path.is_file():
                return None, source, (f"visual_channel.coordinamento.config indica "
                                      f"{cfg.coordination_config}, che non esiste")
            return path, source, None
        operator = _git(self.root, "config", "user.name")
        if operator:
            candidate = self.root / CONFIG_DIR / f"config-{operator}.json"
            if candidate.is_file():
                return candidate, source, None
        return None, source, (
            f"nessuna config operatore: copia {CONFIG_DIR}/config-esempio.json in "
            f"{CONFIG_DIR}/config-{operator or '<operatore>'}.json, oppure indicala in "
            f"visual_channel.coordinamento.config")

    def _fingerprint(self, config: Path, source: str) -> tuple:
        """Everything that, by changing, changes the measure. Only `stat`, no reading."""
        try:
            kanban_root = json.loads(config.read_text(encoding="utf-8")).get(
                "kanban_root", "management/kanban")
        except (OSError, json.JSONDecodeError):
            kanban_root = "management/kanban"
        kanban = None
        if source == "worktree":
            # Count AND maximum: a deletion lowers the count even when the most recent
            # file stays the same.
            times = [_mtime(p) for p in (self.root / kanban_root).rglob("*.md")]
            kanban = (len(times), max(times, default=0))
        operator = config.stem.removeprefix("config-")
        store = self.root / CONFIG_DIR / operator / "da_assegnare.yaml"
        return (source, _git(self.root, "rev-parse", "HEAD"), kanban, _mtime(config),
                _mtime(store), _mtime(self.root / "factory.config.yaml"),
                date.today().isoformat())

    # -- execution -------------------------------------------------------------
    def _run(self, config: Path, source: str, fingerprint: tuple) -> dict:
        engine = self.root / RUN_PY
        if not engine.is_file():
            return {"reason": f"{RUN_PY} non presente in questa factory"}
        command = [sys.executable, str(engine), "--config", str(config),
                   "--uscite", str(run_directory(self.root)), "--fonte", source]
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT,
                                  cwd=str(self.root), stdin=subprocess.DEVNULL,
                                  encoding="utf-8", errors="replace",
                                  env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        except subprocess.TimeoutExpired:
            return {"reason": f"il motore non ha risposto entro {TIMEOUT}s"}

        lines = (done.stdout or "").splitlines()
        stop = next((r for r in reversed(lines) if r.startswith("STOP")), None)
        if done.returncode != 0:
            if stop and "verifica_l0" in stop:
                return {"reason": "la verifica L0 ha trovato uno scostamento fra motore e "
                                  "ricalcolo: nessun numero mostrato"}
            error = (done.stderr or "").strip().splitlines()
            detail = stop or (error[-1] if error else "nessun messaggio")
            return {"reason": f"il motore è uscito con {done.returncode}: {detail}"}
        if stop:   # pm_report gate off: exit 0 and no output
            return {"reason": stop.removeprefix("STOP:").strip()}
        # `RIEPILOGO ` is the line the engine prints (its own contract, not renamed).
        line = next((r for r in reversed(lines) if r.startswith("RIEPILOGO ")), None)
        if line is None:
            return {"reason": "il motore non ha prodotto il RIEPILOGO"}
        try:
            summary = json.loads(line.removeprefix("RIEPILOGO "))
        except json.JSONDecodeError:
            return {"reason": "RIEPILOGO del motore non leggibile come JSON"}

        if source == "worktree":
            data_at = (fingerprint[2][1] / 1e9) if fingerprint[2] and fingerprint[2][1] else None
        else:
            when = _git(self.root, "log", "-1", "--format=%ct", summary["kanban_commit"])
            data_at = float(when) if when.isdigit() else None
        return {"summary": summary, "data_at": data_at, "measured_at": time.time()}

    def collect(self) -> list[Reading]:
        config, source, reason = self._settings()
        if config is None:
            return [Reading.unavailable(self.key, self.source, reason or "config assente")]
        fingerprint = self._fingerprint(config, source)
        key = str(self.root.resolve())
        # Two locks, not one. `_RUN_LOCK` serializes the pipeline: two open tabs must not
        # launch two of them on the same fingerprint, and the second finds the measure ready.
        # `_LOCK` protects only the dictionary: if it also covered the execution, the view
        # route would stay hung for all the seconds of a measure in progress.
        with _RUN_LOCK:
            with _LOCK:
                latest = _LATEST.get(key)
            if latest is None or latest["fingerprint"] != fingerprint:
                latest = {"fingerprint": fingerprint, "outcome": self._run(config, source, fingerprint)}
                with _LOCK:
                    _LATEST[key] = latest
        outcome = latest["outcome"]
        if "summary" not in outcome:
            return [Reading.unavailable(self.key, self.source, outcome["reason"])]
        return self._readings(outcome, config, source)

    # -- rendering -------------------------------------------------------------
    def _readings(self, outcome: dict, config: Path, source: str) -> list[Reading]:
        # `r` is the engine's summary: its keys (`obiettivi`, `avanzamento_pct`, ...) are the
        # tool's own contract and are read as they are. The keys of the dicts built below
        # are served (and shown as table headings), so they stay as they are.
        r, data_at = outcome["summary"], outcome["data_at"]
        read_source = f"{RUN_PY} --config {config.name} --fonte {source}"
        pct = lambda v: "non misurato" if v is None else f"{v}%"  # noqa: E731

        goals, epics, warnings = [], [], []
        for o in r.get("obiettivi", []):
            goals.append({
                "goal": o["nome"],
                "progress": (pct(o.get("avanzamento_pct")) if o.get("misurato")
                             else "non misurato"),
                "deadline": o.get("data_target") or "—",
                "giorni lavorativi rimasti": o.get("giorni_lavorativi_rimasti", "—"),
                "warnings": len(o.get("avvisi", [])),
            })
            for e in o.get("epiche", []):
                epics.append({
                    "epic": e["id"], "goal": o["nome"],
                    "facts": f"{e['fatto']} su {e['base']}", "progress": pct(e.get("pct")),
                    "in attesa di prerequisito": e.get("in_attesa_prerequisito", 0),
                    "chiusi senza esito": e.get("chiusi_senza_esito", 0),
                })
            for a in o.get("avvisi", []):
                warnings.append({"goal": o["nome"], "level": a.get("livello", "—"),
                                 "warning": a.get("testo", a.get("codice", "—"))})

        provenance = {
            "commit misurato": r.get("kanban_commit", "?"),
            "fonte": "working tree (anche non committato)" if source == "worktree" else "commit",
            "file del kanban non committati": r.get("non_committati", 0),
            "commit non pushati": r.get("non_pushati", 0),
            "verifica L0": "superata",
        }
        quality = {
            "voci di config non allineate": r.get("config_non_allineata", 0),
            "TSK illeggibili": r.get("tsk_illeggibili", 0),
            "anomalie del dato": r.get("qualita_dato", 0),
        }
        per_level = r.get("qualita_dato_per_livello")
        if isinstance(per_level, dict):
            levels = {k: per_level.get(k, "livello non disponibile")
                      for k in ("ERRORE", "AVVISO", "INFO")}
        else:   # field absent: never INFO as a fallback, severity is not invented
            levels = {k: "livello non disponibile" for k in ("ERRORE", "AVVISO", "INFO")}
        level_quality = {
            "total": r.get("qualita_dato", 0),
            "available": isinstance(per_level, dict),
            "by_code": r.get("qualita_dato_per_codice") or {},
            "descriptions": r.get("qualita_dato_descrizioni") or {},
        }
        common = {"data_at": data_at}
        return [
            Reading.ok("coordinamento.obiettivi", goals, read_source, unit="obiettivi",
                       singular="obiettivo", rows=None, label="Avanzamento per obiettivo",
                       empty="nessun obiettivo in config", **common),
            Reading.ok("coordinamento.epiche", epics, read_source, unit="epiche",
                       singular="epica", rows=None, label="Avanzamento per epica",
                       empty="nessuna epica misurata nel perimetro", **common),
            Reading.ok("coordinamento.avvisi", warnings, read_source, unit="avvisi",
                       singular="avviso", rows=None, label="Avvisi dalle regole",
                       empty="nessun avviso dalle regole", **common),
            Reading.ok("coordinamento.provenienza", provenance, read_source,
                       label="Provenienza della misura", **common),
            Reading.ok("coordinamento.qualita", quality, read_source,
                       label="Qualità del dato", **common),
            Reading.ok("coordinamento.qualita_livelli", levels, read_source,
                       label="Anomalie del dato per livello", **level_quality, **common),
            Reading.ok("coordinamento.vista", "Apri il report completo", read_source,
                       label="Report completo", href="/coordinamento/vista", **common),
        ]
