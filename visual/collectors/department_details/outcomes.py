"""Qualità department, "outcomes" shape: the outcomes of the review reports and of the latest lint, by severity.

Sources, both read from disk and never written:

- `code_quality/reports/`: one outcome per report, the verdict. If the `.json` version exists
  that one is read (`verdict` field, `findings[].severity`); a `.md` without a `.json` twin is
  read by looking for the verdict line. A report that cannot be read does not take down the
  others: it is counted as malformed and declared.
- `wiki/lint/YYYY-MM-DD-lint-report.md`: the latest by date in the name. The `errors` and
  `warnings` counts of the frontmatter are two outcomes (error, warning); a level at zero is
  not a reading. The lint does not write the INFOs in the frontmatter: they are not counted.

Severity mapping, declared here and in the payload (`severity_rule`):

- verdict: reject -> errore, conditional -> avviso, pass -> info;
- lint: ERROR -> errore, WARNING -> avviso;
- finding severity (count only, in `data`): high/critical -> errore, medium -> avviso,
  low/info -> info.

No total without severity: the counts are always split by level. Absent source or with
nothing readable: `non_osservabile` with the reason, never zero.
"""
from __future__ import annotations

import json
import pathlib
import re
import time
from datetime import datetime, timezone

DEPARTMENT = "qualita"
SHAPE = "esiti"
SOURCE = "code_quality/reports/*.json|*.md + wiki/lint/*-lint-report.md"

# Severity ids are served values (the frontend compares them): not translated.
SEVERITIES = ("errore", "avviso", "info")
VERDICT_SEVERITY = {"reject": "errore", "conditional": "avviso", "pass": "info"}
LINT_SEVERITY = {"errors": "errore", "warnings": "avviso"}
FINDING_SEVERITY = {"critical": "errore", "high": "errore", "medium": "avviso",
                    "low": "info", "info": "info"}
SEVERITY_RULE = ("verdetto CQRL: reject -> errore, conditional -> avviso, pass -> info; "
                 "lint: ERROR -> errore, WARNING -> avviso; "
                 "severità dei finding (solo conteggio): high -> errore, medium -> avviso, "
                 "low/info -> info")
#: Beyond this age of the most recent datum, the outcomes are no longer a measure of now.
STALE_AFTER = 14 * 24 * 3600

_REPORTS = pathlib.Path("code_quality") / "reports"
_LINT = pathlib.Path("wiki") / "lint"
_LINT_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-lint-report\.md$")
_VERDICT = "|".join(VERDICT_SEVERITY)
_VERDICT_LINE = re.compile(rf"^\W*Verdict\W{{0,6}}({_VERDICT})\b", re.I)
_VERDICT_ONLY = re.compile(rf"^\W*({_VERDICT})\b", re.I)
_HEADING = re.compile(r"^\W*Verdict\W*$", re.I)
_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def _epoch(value: str) -> float | None:
    try:
        d = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def _day_epoch(day: str) -> float | None:
    """A day without a time is midnight UTC: the age is approximated to the day."""
    return _epoch(day + "T00:00:00+00:00")


def _verdict_md(text: str) -> tuple[str, str] | None:
    """(verdict, verbatim line) from the markdown, or None. The verdict line or, under
    a lone "Verdict" heading, the first non-empty line that starts with the verdict."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _VERDICT_LINE.match(line)
        if m:
            return m.group(1).lower(), line.strip()
        if _HEADING.match(line):
            for after in lines[i + 1:i + 4]:
                if after.strip():
                    m = _VERDICT_ONLY.match(after)
                    if m:
                        return m.group(1).lower(), after.strip()
                    break
    return None


def _date_md(text: str) -> float | None:
    for line in text.splitlines()[:12]:
        m = _DATE.search(line)
        if m:
            return _day_epoch(m.group(1))
    return None


def _report_json(path: pathlib.Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError("radice non è un oggetto")
    verdict = str(d.get("verdict", "")).strip().lower()
    if verdict not in VERDICT_SEVERITY:
        raise ValueError(f"verdetto assente o fuori scala: {d.get('verdict')!r}")
    text = d.get("verdict_rationale")
    if not isinstance(text, str) or not text.strip():
        summary = d.get("summary")
        text = summary.get("rationale") if isinstance(summary, dict) else None
    if not isinstance(text, str) or not text.strip():
        text = str(d["verdict"])
    finding = {g: 0 for g in SEVERITIES}
    for f in d.get("findings") or []:
        level = FINDING_SEVERITY.get(str(f.get("severity", "")).lower()) if isinstance(f, dict) else None
        if level:
            finding[level] += 1
    when = _epoch(d["generated_at"]) if isinstance(d.get("generated_at"), str) else None
    return {"verdict": verdict, "text": text.strip(), "data_at": when, "finding": finding}


def _report_md(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    found = _verdict_md(text)
    if found is None:
        raise ValueError("riga del verdetto non trovata")
    return {"verdict": found[0], "text": found[1], "data_at": _date_md(text),
            "finding": None}


def _reading(text, source, severity, when, now, **fields) -> dict:
    return {"text": text, "agent": None, "source": source, "severity": severity,
            "data_at": when,
            "age_seconds": None if when is None else round(max(0.0, now - when), 1),
            **fields}


def _read_reports(root: pathlib.Path, now: float):
    """(readings, verdict count, finding count, read, malformed, directory_present)."""
    directory = root / _REPORTS
    if not directory.is_dir():
        return [], None, None, 0, [], False
    readings, verdicts, finding = [], {g: 0 for g in SEVERITIES}, {g: 0 for g in SEVERITIES}
    malformed, read = [], 0
    by_name: dict[str, pathlib.Path] = {}
    for p in sorted(directory.iterdir()):
        if p.is_file() and p.suffix in (".json", ".md"):
            if p.stem not in by_name or p.suffix == ".json":
                by_name[p.stem] = p
    for stem, p in by_name.items():
        rel = p.relative_to(root).as_posix()
        try:
            r = _report_json(p) if p.suffix == ".json" else _report_md(p)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            malformed.append({"source": rel, "reason": str(exc)})
            continue
        read += 1
        g = VERDICT_SEVERITY[r["verdict"]]
        verdicts[g] += 1
        if r["finding"]:
            for level, n in r["finding"].items():
                finding[level] += n
        readings.append(_reading(r["text"], rel, g, r["data_at"], now,
                                 report=stem, verdict=r["verdict"]))
    return readings, verdicts, finding, read, malformed, True


def _read_lint(root: pathlib.Path, now: float):
    """(readings, count, reason_if_unreadable) of the latest lint report."""
    directory = root / _LINT
    if not directory.is_dir():
        return [], None, f"{_LINT.as_posix()} assente"
    names = sorted(p.name for p in directory.iterdir() if p.is_file() and _LINT_NAME.match(p.name))
    if not names:
        return [], None, f"nessun report di lint in {_LINT.as_posix()}"
    p = directory / names[-1]
    rel = p.relative_to(root).as_posix()
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0].strip() != "---":
            raise ValueError("frontmatter assente")
        fm: dict[str, tuple[str, str]] = {}
        for line in lines[1:]:
            if line.strip() == "---":
                break
            key, sep, value = line.partition(":")
            if sep:
                fm[key.strip()] = (key.strip() + ": " + value.strip(), value.strip())
        else:
            raise ValueError("frontmatter non chiuso")
        count, readings = {}, []
        when = _day_epoch(_LINT_NAME.match(p.name).group(1))
        for key, g in LINT_SEVERITY.items():
            if key not in fm:
                raise ValueError(f"campo {key} assente")
            verbatim_line, value = fm[key]
            n = int(value)
            count[g] = n
            if n:
                readings.append(_reading(verbatim_line, rel, g, when, now, report=p.name))
        return readings, count, None
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return [], None, f"{rel} illeggibile: {exc}"


def _closed(status: str, reason: str, data_at=None, now=None) -> dict:
    return {"department": DEPARTMENT, "shape": SHAPE, "source": SOURCE, "status": status,
            "reason": reason, "data_at": data_at,
            "age_seconds": None if data_at is None else round(max(0.0, now - data_at), 1),
            "readings": [], "data": {}, "severity_rule": SEVERITY_RULE}


def read(root: pathlib.Path) -> dict:
    """Outcomes by severity of Qualità. Never raises: a failure is a datum."""
    now = time.time()
    try:
        root = pathlib.Path(root)
        readings, verdicts, finding, read_count, malformed, present = _read_reports(root, now)
        lint_readings, lint_count, lint_reason = _read_lint(root, now)
        readings += lint_readings
        if not readings and lint_count is None and not read_count:
            reasons = []
            if not present:
                reasons.append(f"{_REPORTS.as_posix()} assente")
            elif malformed:
                reasons.append(f"{len(malformed)} report in {_REPORTS.as_posix()}, nessuno leggibile")
            else:
                reasons.append(f"{_REPORTS.as_posix()} senza report")
            reasons.append(lint_reason)
            return _closed("non_osservabile", "; ".join(reasons))
        dates = [l["data_at"] for l in readings if l["data_at"] is not None]
        recent = max(dates) if dates else None
        readings.sort(key=lambda l: (l["data_at"] is None, -(l["data_at"] or 0), l["source"]))
        data = {
            "cqrl": {"verdicts": verdicts, "finding": finding, "reports_read": read_count,
                     "reports_malformed": len(malformed)} if present else None,
            "lint": lint_count,
            "malformed": malformed,
        }
        stale = recent is not None and now - recent > STALE_AFTER
        reason = None
        if stale:
            reason = (f"il dato più recente ha {round((now - recent) / 86400, 1)} giorni; "
                      f"soglia {STALE_AFTER // 86400}")
        parts = []
        if malformed:
            parts.append(f"{len(malformed)} report illeggibili, non contati")
        if lint_reason:
            parts.append(f"lint: {lint_reason}")
        if parts:
            reason = "; ".join(([reason] if reason else []) + parts)
        return {"department": DEPARTMENT, "shape": SHAPE, "source": SOURCE,
                "status": "stantia" if stale else "leggibile", "reason": reason,
                "data_at": recent,
                "age_seconds": None if recent is None else round(max(0.0, now - recent), 1),
                "readings": readings, "data": data, "severity_rule": SEVERITY_RULE}
    except Exception as exc:  # noqa: BLE001 - the contract: a failure is a datum
        return _closed("non_osservabile", f"lettura fallita: {type(exc).__name__}: {exc}")
