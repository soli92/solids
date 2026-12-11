"""Rilascio department, "gate" shape: the release gate steps, read from the skill that declares them.

The steps are not written here. Number and text come from the `## Step N — <text>` headings
of `.claude/skills/release-validation-gate.md`; for each one the module looks at the sources the
step names (RUN-REPORT, GATE-REPORT, CHANGELOG) against the latest tag, and declares the outcome
with the word: `fatto`, `mancante`, `non_osservabile`.

Step 2 (validation of the RUN-REPORT schema) is executed by the skill; this module does not
recompute it and so declares it `non_osservabile`, with the reason. For the same reason the count
of step 3 counts the RUN-REPORTs with `pre_check_status: pass` and `review_status: pass`
without having validated the schema: the reason of the step says so.

The module writes nothing: it reads files and queries git read-only, with a timeout.
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

DEPARTMENT = "rilascio"
SHAPE = "gate"
SOURCE = ".claude/skills/release-validation-gate.md + validation/ + CHANGELOG.md + git tag"

#: Beyond this age of the gate's latest datum (gate report or, in its absence, the last
#: tag), the reading is "stale". Declared constant, not decided by the client.
STALE_AFTER = 30 * 24 * 3600
GIT_TIMEOUT = 5
#: Only the release tags (`vX.Y.Z`): a working tag is not a gate.
RELEASE_TAG = "v[0-9]*"
SKILL = ".claude/skills/release-validation-gate.md"
SEVERITY_RULE = ("esito mancante -> avviso; esito fatto -> info; esito non_osservabile -> avviso "
                 "(la scala errore/avviso/info del contratto non ha un livello fuori scala: "
                 "l'esito resta non_osservabile e non è mai info). Nessuna lettura è errore: "
                 "provvisoria, da confermare dal committente")
_SEVERITY = {"fatto": "info", "mancante": "avviso", "non_osservabile": "avviso"}
_STEP = re.compile(r"^## Step (\d+) — (.+?)\s*$", re.M)


def _answer(status: str, reason: str | None, data_at: float | None = None,
            readings: list | None = None, data: dict | None = None) -> dict:
    ok = status in ("leggibile", "stantia")
    return {"department": DEPARTMENT, "shape": SHAPE, "source": SOURCE, "status": status, "reason": reason,
            "data_at": data_at,
            "age_seconds": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "readings": readings if ok and readings else [], "data": data if ok and data else {},
            "severity_rule": SEVERITY_RULE}


def _frontmatter(text: str) -> dict:
    """The top-level `key: value` pairs of the frontmatter, without YAML."""
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    out: dict = {}
    for line in (m.group(1).splitlines() if m else []):
        c = re.match(r"([A-Za-z_]+):\s*(.*?)\s*$", line)
        if c and c.group(2) not in (">-", ">", "|"):
            out[c.group(1)] = c.group(2).strip("'\"")
    return out


def _epoch(value) -> float | None:
    """Epoch from `YYYY-MM-DD` or ISO-8601; `None` if it cannot be dated."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2}))?", str(value or ""))
    if not m:
        return None
    import calendar
    y, mo, d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    try:
        return float(calendar.timegm((y, mo, d, h, mi, s)))
    except (ValueError, OverflowError):
        return None


def _gate_config(text: str) -> dict:
    """`release_governance.battle_test_gate`: `enabled`, `mode`, `min_run_reports`."""
    state, out = 0, {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        name = line.strip().split(":")[0]
        if state == 0 and indent == 0:
            state = 1 if name == "release_governance" else 0
        elif state >= 1 and indent == 0:
            break
        elif state == 1 and indent == 2 and name == "battle_test_gate":
            state = 2
        elif state == 2 and indent <= 2:
            state = 1 if name != "battle_test_gate" else 2
        elif state == 2:
            c = re.match(r"\s+([a-z_]+):\s*([^#\n]*)", line)
            if c:
                out[c.group(1)] = c.group(2).strip().strip("'\"")
    return out


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                       timeout=GIT_TIMEOUT, check=True)
    return r.stdout.strip()


def _run_reports(root: Path) -> list:
    """All the RUN-REPORTs present: `[(path, frontmatter)]`. An unreadable file raises."""
    base = root / "validation" / "runs"
    if not base.is_dir():
        return []
    files = sorted(base.glob("RUN-REPORT*.md")) + sorted(base.glob("*/RUN-REPORT.md"))
    return [(f, _frontmatter(f.read_text(encoding="utf-8"))) for f in files]


def _step_reading(number: int, text: str, outcome: str, reason: str, source: str,
                  data_at: float | None, age_of: str = "dato") -> dict:
    return {"age_of": age_of, "text": text, "agent": None, "source": source, "severity": _SEVERITY[outcome],
            "data_at": data_at,
            "age_seconds": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "number": number, "outcome": outcome, "reason": reason}


def read(root: Path) -> dict:
    """Reading of the release gate. Never raises: a failure is a datum."""
    try:
        return _read(Path(root))
    except Exception as e:  # noqa: BLE001 - the contract forbids raising
        return _answer("non_osservabile", f"lettura non riuscita: {type(e).__name__}: {e}")


def _read(root: Path) -> dict:
    cfg_path = root / "factory.config.yaml"
    try:
        cfg = _gate_config(cfg_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        return _answer("non_osservabile", f"factory.config.yaml non leggibile: {e}")
    if cfg.get("enabled", "").lower() != "true":
        return _answer("spenta", "release_governance.battle_test_gate.enabled non è true "
                                 "in factory.config.yaml")
    try:
        minimum = int(cfg.get("min_run_reports", ""))
    except ValueError:
        return _answer("non_osservabile", "release_governance.battle_test_gate.min_run_reports "
                                          "assente o non numerico in factory.config.yaml")

    try:
        skill = (root / SKILL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return _answer("non_osservabile", f"{SKILL} non leggibile: {e}")
    steps = [(int(n), t) for n, t in _STEP.findall(skill)]
    if not steps:
        return _answer("non_osservabile", f"{SKILL} non dichiara passi `## Step N — ...`")

    try:
        tag = _git(root, "describe", "--tags", "--abbrev=0", "--match", RELEASE_TAG)
        tag_at = float(_git(root, "log", "-1", "--format=%ct", tag))
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return _answer("non_osservabile", f"ultimo tag non leggibile con git: {type(e).__name__}")

    outcomes = {n: _outcome(root, n, tag, minimum) for n, _ in steps}
    readings = [_step_reading(n, t, *_dated(outcomes[n], tag_at)) for n, t in steps]

    gate_dir = root / "validation" / "release-gates" / tag
    bypass = None
    if (gate_dir / "BYPASS.md").is_file():
        fm = _frontmatter((gate_dir / "BYPASS.md").read_text(encoding="utf-8"))
        bypass = {"present": True, "source": f"validation/release-gates/{tag}/BYPASS.md",
                  "reason": fm.get("reason"), "adr": fm.get("adr"),
                  "data_at": _epoch(fm.get("bypassed_at"))}
    gate_at = None
    if (gate_dir / "GATE-REPORT.md").is_file():
        gate_at = _epoch(_frontmatter((gate_dir / "GATE-REPORT.md").read_text(
            encoding="utf-8")).get("generated_at"))
    data_at = gate_at if gate_at is not None else tag_at
    data = {"tag": tag, "tag_data_at": tag_at, "min_run_reports": minimum,
            "mode": cfg.get("mode") or None, "bypass": bypass or {"present": False},
            "steps": [{k: l[k] for k in ("number", "text", "outcome", "source", "age_seconds", "age_of")}
                      for l in readings]}
    stale = time.time() - data_at > STALE_AFTER
    return _answer("stantia" if stale else "leggibile",
                   f"ultimo dato del gate di {tag} più vecchio di {STALE_AFTER // 86400} giorni"
                   if stale else None, data_at, readings, data)


def _dated(outcome: tuple, tag_at: float) -> tuple:
    """Adds the date to an outcome and declares WHAT the age is of: the datum read or, if the
    source carries no date of its own, the tag the step concerns (never the file's mtime:
    in a checkout it is the checkout time)."""
    e, reason, source, data_at = outcome
    return (e, reason, source, data_at, "dato") if data_at is not None \
        else (e, reason, source, tag_at, "tag")


def _outcome(root: Path, n: int, tag: str, minimum: int) -> tuple:
    """`(outcome, reason, source, data_at)` of step `n` against the latest tagged version."""
    gate = f"validation/release-gates/{tag}"
    try:
        if n == 1 or n == 3:
            everything = _run_reports(root)
            mine = [(f, fm) for f, fm in everything if fm.get("framework_version") == tag]
            source = "validation/runs/"
            dates = [_epoch(fm.get("completed_at")) for _, fm in mine]
            data_at = max([d for d in dates if d is not None], default=None)
            if n == 1:
                return (("fatto" if mine else "mancante"),
                        f"{len(mine)} RUN-REPORT con framework_version {tag}", source, data_at)
            valid = [1 for _, fm in mine if fm.get("pre_check_status") == "pass"
                     and fm.get("review_status") == "pass"]
            return (("fatto" if len(valid) >= minimum else "mancante"),
                    f"{len(valid)} su {minimum} RUN-REPORT con pre_check_status e review_status "
                    f"pass (schema non ricalcolato)", source, data_at)
        if n == 2:
            return ("non_osservabile", "la validazione dello schema la esegue la skill; "
                    "il pannello non la ricalcola", SKILL, None)
        if n == 4:
            p = root / gate / "GATE-REPORT.md"
            if not p.is_file():
                return ("mancante", f"{gate}/GATE-REPORT.md assente", gate + "/", None)
            fm = _frontmatter(p.read_text(encoding="utf-8"))
            return ("fatto", f"GATE-REPORT presente, verdict {fm.get('verdict') or 'non dichiarato'}",
                    f"{gate}/GATE-REPORT.md", _epoch(fm.get("generated_at")))
        if n == 5:
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            if re.search(rf"^## Validation evidence \({re.escape(tag)}\)", text, re.M):
                return ("fatto", f"sezione «Validation evidence ({tag})» presente",
                        "CHANGELOG.md", None)
            return ("mancante", f"sezione «Validation evidence ({tag})» assente",
                    "CHANGELOG.md", None)
    except (OSError, UnicodeDecodeError) as e:
        return ("non_osservabile", f"fonte non leggibile: {type(e).__name__}", "validation/", None)
    return ("non_osservabile", "passo non previsto dal modulo: nessuna fonte da leggere",
            SKILL, None)
