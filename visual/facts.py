"""Facts of the Report: text, severity, source, age, verbatim from the collectors.

Pure functions over the list of panels (shape of `/api/state` and of the `panel` messages).
The module does NOT compose texts and does NOT introduce numbers: `text` is the label (or the
reason) declared by the collector, `value` and `unit` are those of the reading. The only words
written here are in the `MODULE_TEXTS` dictionary, carried in the payload.

Severity:
- `coordinamento.qualita_livelli`: the engine's `ERRORE/AVVISO/INFO` scale, one fact per
  level (`errore`, `avviso`, `info`). The view does not deduce a level from a code.
- other sources (tokens, costs, sessions, sprint...): PROVISIONAL RULE, declared in the payload:
  `info` as the default, or the level the reading itself declares in `detail.severity`.
  To be confirmed by the client (open Question 5).
- unreadable source: `non_osservabile`, which is not on the scale and is never `info`.

Stable id: `<panel>:<reading>` (plus `:<level>` for quality).
"""
from __future__ import annotations

from typing import Iterable, Mapping

from visual.data_status import DISABLED, FAILED, LOADING, STALE, classify  # noqa: F401

QUALITY = "coordinamento.qualita_livelli"
LEVELS = ("ERRORE", "AVVISO", "INFO")
#: ascending order of severity; `non_osservabile` is off the scale and is reported apart
SCALE = ("info", "avviso", "errore")
UNOBSERVABLE = "non_osservabile"
DEFAULT_SEVERITY = "info"

SEVERITY_RULE = {
    "coordination": {"quality_levels": "scala del motore ERRORE/AVVISO/INFO, un fatto per livello"},
    "other_sources": "provvisoria: `info` salvo il livello dichiarato dalla lettura in "
                   "`detail.gravita`; da confermare dal committente (Domanda aperta 5)",
    "unreadable_source": "non_osservabile: fuori scala, mai info",
    "cost_threshold": "soglia di costo superata: avviso; sotto soglia: info (committente, 2026-11-23)",
}

#: Readings that in the Report represent an aggregate of the view, and therefore do not become a
#: fact: the same number, from the same source, would appear twice. `g-run` («Agenti in corso»)
#: is computed from `flusso.in_corso` and carries the perimeter sentence (TSK-1176, client
#: 2026-11-24). With the source failed the collector emits a single `flusso` reading, which stays
#: an «unobservable» fact. The payload declares it in `in_aggregates`.
IN_AGGREGATES = {"flusso.in_corso": "g-run"}

#: The only words written by this module, all structural.
MODULE_TEXTS = {
    "stale": "stantio: lettura di {n} min fa",
}


def _is_empty(value) -> bool:
    return value == 0 or value == [] or value == {} or value == ""


def _scope(r: Mapping) -> dict:
    return {"source": r.get("source"), "reading": r.get("key"),
            "observed_at": r.get("observed_at"), "age_s": r.get("age_seconds")}


def _stale(r: Mapping) -> dict | None:
    if not (r.get("available") and r.get("stale")):
        return None
    n = max(1, round((r.get("age_seconds") or 0) / 60))
    return {"minutes": n, "warning": MODULE_TEXTS["stale"].format(n=n)}


def _fact(id_: str, text, severity: str, r: Mapping, **extra) -> dict:
    return {"id": id_, "text": text, "severity": severity, "source": r.get("source"),
            "age_s": r.get("age_seconds"), "data_age_s": r.get("data_age_seconds"),
            "stale": _stale(r), **extra}


def _declared_severity(r: Mapping) -> str:
    g = (r.get("detail") or {}).get("severity")
    return g if g in SCALE else DEFAULT_SEVERITY


def _quality_facts(p: Mapping, r: Mapping) -> tuple:
    """One fact per level, in the order of the source; the aggregate carries the maximum level
    PRESENT (count > 0), never `info` by default."""
    base = f"{p['key']}:{r.get('key')}"
    value = r.get("value") or {}
    detail = r.get("detail") or {}
    integers = (detail.get("available") is True and
                all(isinstance(value.get(l), int) and not isinstance(value.get(l), bool)
                    for l in LEVELS))
    if not integers:
        # Q4: a total without level = forbidden collapse; the fact is «level not available»
        f = _fact(base, r.get("label") or r.get("key"), UNOBSERVABLE, r,
                  status="livello_non_disponibile", value=value, unit=r.get("unit"),
                  total_detail=detail.get("total"))
        return [f], {"id": base, "severity": UNOBSERVABLE, "parts": [f["id"]]}
    facts = []
    for level in LEVELS:
        n = value[level]
        extra = {"status": "letto", "level": level, "value": n, "unit": r.get("unit"),
                 "negative": n == 0}
        if n == 0:
            extra["scope"] = _scope(r)
        facts.append(_fact(f"{base}:{level}", r.get("label") or r.get("key"),
                           level.lower(), r, **extra))
    present = [f for f in facts if f["value"] > 0]
    highest = max((f["severity"] for f in present), key=SCALE.index) if present else None
    return facts, {"id": base, "severity": highest, "parts": [f["id"] for f in facts],
                   "present": [f["id"] for f in present]}


def _panel_facts(p: Mapping, disabled: Mapping) -> tuple:
    c = classify(p, disabled)
    readings = p.get("readings") or []
    facts, aggregates, seen = [], [], {}

    def ident(base: str) -> str:
        seen[base] = seen.get(base, 0) + 1
        return base if seen[base] == 1 else f"{base}#{seen[base]}"

    for r in readings:
        if r.get("key") in IN_AGGREGATES:
            continue
        base = ident(f"{p['key']}:{r.get('key')}")
        if not r.get("available"):
            status = {DISABLED: DISABLED, LOADING: LOADING}.get(c["status"], "non_osservabile")
            # text = the collector's reason, first; never a count in its place
            facts.append(_fact(base, r.get("reason"), UNOBSERVABLE, r, status=status,
                               value=None, unit=r.get("unit"), title=p.get("title")))
            continue
        if r.get("key") == QUALITY:
            fs, agg = _quality_facts(p, r)
            facts.extend(fs)
            aggregates.append(agg)
            continue
        value = r.get("value")
        extra = {"status": "letto", "value": value, "unit": r.get("unit")}
        if _is_empty(value) or (value is None):
            extra.update(negative=True, scope=_scope(r))
            text = r.get("empty_label") or r.get("label") or r.get("key")
        else:
            text = r.get("label") or r.get("key")
        facts.append(_fact(base, text, _declared_severity(r), r, **extra))
    return facts, aggregates


def facts_from_panels(panels: Iterable[Mapping], disabled: Mapping | None = None) -> dict:
    """The payload: verbatim facts, aggregates that keep the severity, declared rule."""
    disabled = disabled or {}
    panels = list(panels)  # iterated twice: facts and `in_aggregates`
    facts, aggregates = [], []
    for p in panels:
        f, a = _panel_facts(p, disabled)
        facts.extend(f)
        aggregates.extend(a)
    # indexes by severity as lists of ids, not counts: no new number. A negative (zero
    # count) does not carry the severity of its level: there is nothing of that level.
    by_severity = {g: [f["id"] for f in facts if f["severity"] == g and not f.get("negative")]
                   for g in (*reversed(SCALE), UNOBSERVABLE)}
    highest = next((g for g in reversed(SCALE) if by_severity[g]), None)
    # A capability switched off by configuration is a choice, not a fault (TSK-1369, maintainer decision of
    # 2026-12-10): it keeps its off-scale severity but stays out of `unobservable` (the failed sources, promoted
    # to the head and counted as «Fonti guaste») and is listed apart in `disabled`.
    disabled_ids = [f["id"] for f in facts if f.get("status") == DISABLED]
    return {
        "facts": facts,
        "aggregates": aggregates,
        "by_severity": by_severity,
        "max_severity": highest,
        "unobservable": [i for i in by_severity[UNOBSERVABLE] if i not in disabled_ids],
        "disabled": disabled_ids,
        "scale": list(SCALE),
        "severity_rule": SEVERITY_RULE,
        "module_texts": MODULE_TEXTS,
        "in_aggregates": {f"{p['key']}:{r.get('key')}": IN_AGGREGATES[r.get("key")]
                          for p in panels for r in (p.get("readings") or [])
                          if r.get("key") in IN_AGGREGATES},
    }
