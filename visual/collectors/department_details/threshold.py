"""Governo department, "threshold" shape: the cost rules against the measured cost.

The measured value and the verdict (exceeded or not) are those of
`tools/analytics/cost_alert.py check --json`, the same as the `cost_alert` collector: the
computations are not redone here. The verbatim text of the rule is the rule's block in
`analytics/alert-rules.yaml`, copied as it is.

FIXED severity, decided by the client (2026-11-23): threshold exceeded = `avviso`, below threshold =
`info`. It does not depend on the rule's `action`.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import time
from datetime import datetime

DEPARTMENT = "governo"
SHAPE = "soglia"
SOURCE = "tools/analytics/cost_alert.py check --json + analytics/alert-rules.yaml"

# Like the `cost_alert` collector: the weekly check re-reads the transcripts.
TIMEOUT = 15
#: Beyond this age of the verdict (`generated_at`) the reading is "stale".
STALE_AFTER = 15 * 60
SEVERITY_RULE = ("soglia di costo superata: avviso; sotto soglia: info "
                 "(committente, 2026-11-23); non derivata dall'action della regola")
UNIT = "USD"
PERIOD = {"session": "sessione", "daily": "giorno", "weekly": "settimana", "monthly": "mese"}


def _outcome(root, status, reason, data_at=None, readings=None, data=None) -> dict:
    return {
        "department": DEPARTMENT, "shape": SHAPE, "source": SOURCE, "status": status, "reason": reason,
        "data_at": data_at,
        "age_seconds": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
        "readings": readings or [], "data": data or {}, "severity_rule": SEVERITY_RULE,
    }


def _rule_blocks(text: str) -> list[str]:
    """The `- period: ...` blocks under `rules:`, verbatim (comment lines excluded)."""
    out, cur, inside = [], None, False
    for line in text.splitlines():
        if re.match(r"^rules:\s*$", line):
            inside = True
            continue
        if not inside:
            continue
        if line.startswith("  - "):
            if cur:
                out.append(cur)
            cur = [line]
        elif cur is not None and line.startswith("    ") and line.strip():
            cur.append(line)
        elif line.strip() and not line.startswith(" ") and not line.startswith("#"):
            break
        elif cur is not None and (not line.strip() or line.lstrip().startswith("#")):
            if not line.strip() or not line.startswith("  "):
                if cur:
                    out.append(cur)
                    cur = None
    if cur:
        out.append(cur)
    return ["\n".join(b) for b in out]


def _rule_text(blocks: list[str], r: dict) -> str | None:
    period = re.compile(rf"period:\s*{re.escape(str(r.get('period')))}\b")
    threshold = r.get("threshold_usd")
    for b in blocks:
        m = re.search(r"threshold_usd:\s*([0-9.]+)", b)
        if period.search(b) and m and threshold is not None and float(m.group(1)) == float(threshold):
            return b
    return None


def _epoch(iso) -> float | None:
    try:
        return datetime.fromisoformat(str(iso)).timestamp()
    except (ValueError, TypeError):
        return None


def read(root: pathlib.Path) -> dict:
    """Never raises: a failure is a datum."""
    try:
        return _read(pathlib.Path(root))
    except Exception as exc:  # noqa: BLE001 — the detail reading must not break the dashboard
        return _outcome(root, "non_osservabile", f"lettura non riuscita: {type(exc).__name__}: {exc}")


def _read(root: pathlib.Path) -> dict:
    tool = root / "tools/analytics/cost_alert.py"
    if not tool.is_file():
        return _outcome(root, "non_osservabile", "tools/analytics/cost_alert.py non presente")
    try:
        done = subprocess.run([sys.executable, str(tool), "check", "--json"],
                              capture_output=True, text=True, timeout=TIMEOUT, cwd=str(root),
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return _outcome(root, "non_osservabile", f"cost_alert.py non ha risposto entro {TIMEOUT}s")
    try:
        v = json.loads((done.stdout or "").strip() or "{}")
        if not isinstance(v, dict):
            raise ValueError("not an object")
    except (json.JSONDecodeError, ValueError):
        return _outcome(root, "non_osservabile", "cost_alert.py non ha restituito JSON")
    if not v.get("enabled"):
        reason = "analytics.cost_alert.enabled è false: capability spenta"
        # the tool's note is appended only if it adds something: on the real repo it repeated the sentence
        notes = [str(n) for n in v.get("notes") or [] if "enabled" not in str(n)]
        if notes:
            reason += " (" + "; ".join(notes) + ")"
        return _outcome(root, "spenta", reason)

    results = v.get("results")
    if not isinstance(results, list) or not results:
        return _outcome(root, "non_osservabile", "cost_alert.py non ha valutato nessuna regola")

    when = _epoch(v.get("generated_at"))
    try:
        rules_txt = (root / "analytics/alert-rules.yaml").read_text(encoding="utf-8")
        blocks = _rule_blocks(rules_txt)
    except OSError:
        blocks = []
    rules_source = "analytics/alert-rules.yaml"
    age = None if when is None else round(max(0.0, time.time() - when), 1)

    readings, data = [], []
    for r in results:
        exceeded = bool(r.get("breached"))
        period = PERIOD.get(r.get("period"), str(r.get("period")))
        rule = _rule_text(blocks, r)
        measure = (f"{period}: {r['cost_usd']:.2f} {UNIT} su soglia {r['threshold_usd']:.2f} {UNIT}"
                   f" ({'superata' if exceeded else 'sotto soglia'})")
        text = f"{rule}\n→ {measure}" if rule else measure
        readings.append({
            "text": text, "agent": None, "source": f"{SOURCE}",
            "severity": "avviso" if exceeded else "info", "data_at": when, "age_seconds": age,
            "value": r["cost_usd"], "threshold": r["threshold_usd"], "unit": UNIT,
            "period": r.get("period"), "exceeded": exceeded, "rule_source": rules_source,
            "rule_text": rule, "action": r.get("action"),
        })
        data.append({"value": r["cost_usd"], "threshold": r["threshold_usd"], "unit": UNIT,
                     "period": r.get("period")})

    status, reason = "leggibile", None
    if age is not None and age > STALE_AFTER:
        status, reason = "stantia", f"verdetto di {int(age // 60)} min fa (oltre {STALE_AFTER // 60} min)"
    return {**_outcome(root, status, reason, when, readings), "data": {"rules": data}}
