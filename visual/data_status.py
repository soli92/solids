"""Data status: one row per source, with an explicit state.

Pure functions: they receive the list of panels (the shape of `panels` in `/api/state` and of
the `panel` messages of the push channel) and return the payload. The same computation serves
the HTTP route and the client that receives the panels from the channel: no second reading path.

States of a source (the values are shown to people and compared by the frontend: they stay Italian):

- `letta`       at least one reading available and none stale;
- `stantia`     available but read more than `stale_after_seconds` ago: carries the age;
- `guasta`      no reading available and the source is not off: carries the reason;
- `spenta`      the capability is off in the configuration: carries the reason, it is NOT a failure;
- `in_lettura`  a reading is in flight and there is no value yet: carries for how many seconds
                (`loading_for_s` of the panel). Beyond `LOADING_LIMIT_S` the source is `guasta`: a
                reading that never ends does not stay neutral forever (TSK-1250 D4).

Off is not failed: the two counts are separate. `failures.count` is never a «0» when
some source is still loading: `failures.complete` declares it.
"""
from __future__ import annotations

from typing import Iterable, Mapping

READ, STALE, FAILED, DISABLED, LOADING = "letta", "stantia", "guasta", "spenta", "in_lettura"
STATES = (READ, STALE, FAILED, DISABLED, LOADING)

#: The word a person reads, declared here: the view does not compose it.
WORDS = {READ: "osservabile", STALE: "stantia", FAILED: "non osservabile",
         DISABLED: "spenta", LOADING: "in lettura"}

#: Panel -> `factory.config.yaml` block that turns it on. A capability that is off makes the
#: panel unobservable by choice, not by failure. Declared list, not deduced from the
#: text of a reason.
PANEL_CAPABILITY = {"cost_alert": "cost_alert"}

#: The reason of every source that can be off by choice, as a sentence for people: no
#: configuration keys or paths.
DISABLED_REASON = {"cost_alert": "Il controllo dei costi è spento nella configurazione."}

#: Beyond these seconds a source still «loading» is a visible failure (TSK-1250 D4,
#: maintainer decision of 2026-11-27).
LOADING_LIMIT_S = 60

#: The groups of the Data status section (TSK-1250 D3): the question the data answers and
#: where to intervene if it is failed. Fixed order, not by severity. A new source without a
#: group ends up in «Altre fonti» and a test flags it: the list is kept here, by hand.
#: `title` and `question` are shown to people (Italian); `sources` are collector keys.
GROUPS = (
    {"id": "adesso", "title": "Adesso",
     "question": "Cosa succede ora, su questa macchina.",
     "sources": ("sessione", "sessions", "subagenti_in_corso")},
    {"id": "attivita", "title": "Attività e agenti",
     "question": "Cosa è stato fatto, e da chi.",
     "sources": ("events", "flusso", "flussi_sessioni", "reparti", "reparti_letture")},
    {"id": "avanzamento", "title": "Avanzamento del lavoro",
     "question": "A che punto sono lo sprint e le attività.",
     "sources": ("sprint", "coordinamento")},
    {"id": "costi", "title": "Costi",
     "question": "Quanto è stato speso, e contro quali soglie.",
     "sources": ("tokens", "cost_alert")},
    {"id": "review", "title": "Review vocale",
     "question": "L'ascolto della review e i rilievi proposti.",
     "sources": ("ascolto_review", "rilievi")},
)
OTHER_GROUP = {"id": "altre", "title": "Altre fonti",
               "question": "Fonti che non hanno ancora un gruppo.", "sources": ()}
_GROUP_OF = {k: g["id"] for g in GROUPS for k in g["sources"]}

#: The sources that open «Valori letti» (PROPOSTA.md of TSK-1250 §3, approved): only those whose
#: non-scalar values have no other home in the plancia. Flow, Flows per session, Departments and
#: department detail readings have their own section: repeating them here was a wall of technical
#: keys (visual oracle iter 1, D1 and D2). Declared list, not deduced.
WITH_READ_VALUES = frozenset({"sessione", "events", "sprint", "coordinamento", "sessions", "subagenti_in_corso"})


def disabled_from_config(panels: Iterable[Mapping], active: Iterable[str]) -> dict:
    """`{panel key: reason}` for the panels whose capability is not among the active ones."""
    active = set(active)
    disabled = {}
    for p in panels:
        block = PANEL_CAPABILITY.get(p.get("key"))
        if block and block not in active:
            disabled[p["key"]] = DISABLED_REASON.get(p["key"]) or (
                f"La fonte «{p.get('title') or p['key']}» è spenta nella configurazione.")
    return disabled


def _declared_disabled(p: Mapping, disabled: Mapping) -> str | None:
    """Reason for being off if the panel is off and unobservable; otherwise None."""
    if p.get("observable"):
        return None
    if p.get("key") in disabled:
        return disabled[p["key"]]
    readings = p.get("readings") or []
    if p.get("disabled") is True or (readings and all(r.get("disabled") is True for r in readings)):
        return next((r.get("reason") for r in readings if r.get("reason")), "spenta")
    return None


def classify(p: Mapping, disabled: Mapping | None = None) -> dict:
    """Explicit state of a panel: `{status, reason}`."""
    disabled = disabled or {}
    readings = p.get("readings") or []
    disabled_reason = _declared_disabled(p, disabled)
    if disabled_reason is not None:
        return {"status": DISABLED, "reason": disabled_reason}
    if p.get("loading") is True and not p.get("observable"):
        since = p.get("loading_for_s")
        if since is not None and since > LOADING_LIMIT_S:
            return {"status": FAILED,
                    "reason": f"lettura in corso da {round(since)} s, oltre il limite di "
                              f"{LOADING_LIMIT_S} s: la fonte non risponde"}
        return {"status": LOADING,
                "reason": next((r.get("reason") for r in readings if r.get("reason")), None)}
    if not p.get("observable"):
        reasons = [r.get("reason") for r in readings if r.get("reason")]
        return {"status": FAILED, "reason": "; ".join(dict.fromkeys(reasons)) or "nessuna ragione dichiarata"}
    if any(r.get("available") and r.get("stale") for r in readings):
        age = max(r.get("age_seconds") or 0 for r in readings if r.get("available") and r.get("stale"))
        return {"status": STALE, "reason": f"stantio: lettura di {max(1, round(age / 60))} min fa"}
    return {"status": READ, "reason": None}


def _scalar(v) -> bool:
    return v is None or isinstance(v, (str, int, float, bool))


def _empty(v) -> bool:
    return v is None or (isinstance(v, (list, dict, str)) and not v)


def read_values(p: Mapping) -> list:
    """The readings the section opens in «Valori letti» (TSK-1250 D1, finding 2'): only for the
    sources in `WITH_READ_VALUES`, and only those available, NOT scalar and NOT empty. Scalars
    already have a home (the Report) and an empty list shows nothing: a source without values of
    this kind has no control, so nothing opens just to repeat the row."""
    if p.get("key") not in WITH_READ_VALUES:
        return []
    return [r for r in (p.get("readings") or [])
            if r.get("available") and not _scalar(r.get("value")) and not _empty(r.get("value"))]


def row(p: Mapping, disabled: Mapping | None = None) -> dict:
    readings = p.get("readings") or []
    c = classify(p, disabled)
    useful = [r for r in readings if r.get("available")] or readings
    ages = [r["age_seconds"] for r in useful if r.get("age_seconds") is not None]
    data_ages = [r["data_age_seconds"] for r in useful if r.get("data_age_seconds") is not None]
    unavailable = [r for r in readings if not r.get("available")]
    return {
        "key": p.get("key"),
        "title": p.get("title"),
        "source": p.get("source"),
        "status": c["status"],
        "word": WORDS[c["status"]],
        "reason": c["reason"],
        # the oldest reading among those that count: a source of which one part is old is
        # not announced as fresh
        "age_seconds": max(ages) if ages else None,
        "data_age_seconds": max(data_ages) if data_ages else None,
        "readings": len(readings),
        "unavailable_readings": len(unavailable),
        # source observable only in part: the reasons of the missing readings, verbatim
        "partial": c["status"] in (READ, STALE) and bool(unavailable),
        "missing_readings_reasons": [r.get("reason") for r in unavailable] if c["status"] in (READ, STALE) else [],
        "loading_for_s": p.get("loading_for_s") if p.get("loading") else None,
        "group": _GROUP_OF.get(p.get("key"), OTHER_GROUP["id"]),
        "description": p.get("description"),
        "values": read_values(p),
    }


def data_status(panels: Iterable[Mapping], disabled: Mapping | None = None) -> dict:
    """The payload: rows, with failed and disabled counted apart."""
    rows = [row(p, disabled) for p in panels]
    by_state = {s: [r["key"] for r in rows if r["status"] == s] for s in STATES}
    return {
        "rows": rows,
        "sources": len(rows),
        "by_status": {s: len(k) for s, k in by_state.items()},
        # separate: off is not failed. `complete` false = someone is still loading,
        # and then «0 failures» is not a measurement but an absence of reading.
        "failures": {"count": len(by_state[FAILED]), "sources": by_state[FAILED],
                     "complete": not by_state[LOADING]},
        "disabled": {"count": len(by_state[DISABLED]), "sources": by_state[DISABLED]},
        "stale_sources": {"count": len(by_state[STALE]), "sources": by_state[STALE]},
        "loading": {"count": len(by_state[LOADING]), "sources": by_state[LOADING]},
        "words": WORDS,
        "loading_limit_s": LOADING_LIMIT_S,
        # the groups with at least one source, in the fixed order; the outcome of the group is
        # computed by the view (TSK-1250 D6) from the states of its rows
        "groups": [{"id": g["id"], "title": g["title"], "question": g["question"]}
                   for g in (*GROUPS, OTHER_GROUP) if any(r["group"] == g["id"] for r in rows)],
    }
