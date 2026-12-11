"""Deterministic rule-based composer of the Report: from facts to the plan.

The composer chooses the LAYOUT, never the statements. Given the state (the facts of
`visual.facts`) it produces a plan: the order of the blocks, the facts by `id` and the linking
words. It does not write a fact, does not introduce a number, does not drop a severity level,
does not write «all is well» nor an unobserved negative.

Rules, written here and declared in the plan (`rules`):
- grouping: «by severity» if at least one fact read is above `info` or a source is not
  observable, otherwise «by department»;
- promotion: the first block, `testa` (head), carries the maximum severity, every fact at that
  level (if above `info`), every unobservable source and the fall of the channel; it holds for
  both groupings. A capability switched off by configuration is not a failed source: it is not
  promoted and it sits in a closed block of its own (TSK-1369);
- order: decreasing severity, then `id` (maintainer decision, DECISIONI EP-122, TSK-1247): the
  age of the reading does NOT count, because it changes at every reading and reshuffled facts of
  equal severity between two readings, making the panel jump under the reader's eyes (TSK-963).
  No time, no chance, no set iterated without ordering: same facts, same plan.

The only words of the plan are those of `VOCABULARY` (frames and links). The plan is a data
structure: no model at runtime.
"""
from __future__ import annotations

import re
from typing import Iterable, Mapping

from visual.collectors.departments import _load_departments
from visual.facts import DISABLED, SCALE, UNOBSERVABLE, facts_from_panels

DEPARTMENTS = _load_departments()                   # slug -> long name, from the lint
DEPARTMENT_ORDER = tuple(DEPARTMENTS)

BY_DEPARTMENT = "per_reparto"
BY_SEVERITY = "per_gravita"
#: Keys of `plans` in the served plan: the values of `grouping` stay Italian, the keys do not.
PLAN_KEY = {BY_DEPARTMENT: "by_department", BY_SEVERITY: "by_severity"}
MAX_SEVERITY_ID = "gravita_massima"

#: Words of the links between facts.
LINKS = ("e", "inoltre", "ancora", "poi")

#: Panel -> department, for the readings that do not declare the `reparto` field.
#: PROVISIONAL, to be confirmed by the client; a panel not listed goes to the default.
PANEL_DEPARTMENT = {
    "coordinamento": "qualita",
    "events": "esercizio",
    "sessions": "esercizio",
    "sessione": "esercizio",
    "flusso": "esercizio",
    "reparti": "governo",
    "tokens": "governo",
    "cost_alert": "governo",
    "sprint": "prodotto",
}
DEFAULT_DEPARTMENT = "governo"

_RANK = {"info": 0, "avviso": 1, "errore": 2, UNOBSERVABLE: 3}
_SERIOUS = ("avviso", "errore", UNOBSERVABLE)

FRAME_HEAD = "In testa:"
FRAME_AGGREGATES = "Segnalazioni per livello e agenti:"
FRAME_INFO = "Informazioni"
FRAME_INFO_OTHER = "Mostra le altre informazioni"
LEVEL_FRAME = {"errore": "Errori", "avviso": "Avvisi"}
FRAME_DISABLED = "Capability spente"
#: Level of the block of the switched-off capabilities: the report's filter hides it like the others.
DISABLED_LEVEL = "spenta"


def department_frame(slug: str) -> str:
    return "Per " + DEPARTMENTS[slug].lower() + " risulta:"


def department_other_frame(slug: str) -> str:
    return "Altri fatti di " + DEPARTMENTS[slug]


def level_frame(severity: str) -> str:
    return LEVEL_FRAME[severity]


def _words(text: str) -> list:
    return [m.lower() for m in re.findall(r"[^\W\d_]+|\d+", text)]


_BASE = ("in testa altri fatti gravità massima letta fonti fonte non osservabili osservabile "
         "segnalazioni per livello agenti reparto risulta inoltre e ancora poi con dal più "
         "recente livello informativo info avviso errore guasta riepilogo canale del la il lo "
         "di a da dei delle degli").split()
#: Words of the group titles (one row per fact): approved by the maintainer with the other
#: changes to the rendering of the plan (DECISIONI EP-122, TSK-1247 Q3).
_GROUP_WORDS = ("altre avvisi dalla errori già gli guaste informazione informazioni le mostra nessun "
                "nessuna restanti segnalazione sono").split()
#: Words of the block of the switched-off capabilities (TSK-1369, maintainer decision of 2026-12-10).
_DISABLED_WORDS = ("capability", "spente")
#: The only words allowed in the frames and in the links of the plan.
VOCABULARY = tuple(sorted(set(_BASE) | set(_GROUP_WORDS) | set(_DISABLED_WORDS) | {w for n in DEPARTMENTS.values() for w in _words(n)}))

RULES = {
    "selection": "Per gravità se almeno un fatto letto è sopra info o una fonte non è osservabile; "
                 "altrimenti per reparto. Una capability spenta non è una fonte guasta.",
    "grouping": "Per reparto: un blocco per reparto, i fatti sopra info in chiaro e gli "
                "altri chiusi. Per gravità: un blocco per livello, dal più grave; delle "
                "informazioni resta in vista la prima, le altre in un blocco chiuso. Le "
                "capability spente stanno in un blocco chiuso a parte. Un fatto per riga.",
    "promotion": "In testa, in entrambi i raggruppamenti: la gravità massima, ogni fatto a "
                 "quel livello, ogni fonte non osservabile e la caduta del canale.",
    "order": "Gravità decrescente, poi per identificativo: l'ordine non cambia da una lettura "
             "all'altra se non cambiano i fatti.",
    "limit": "Il piano dispone i fatti per identificativo: non li riscrive, non aggiunge "
             "numeri, non toglie un livello di gravità.",
}


class InvalidPlan(ValueError):
    """The plan omits a fact, or contains a number or a word outside the vocabulary."""


# -- department ---------------------------------------------------------------------------
def _declared_departments(panels: Iterable[Mapping]) -> dict:
    """(panel, reading) -> slug, from the reading's `reparto` field if valid."""
    out = {}
    for p in panels:
        for r in p.get("readings") or []:
            if r.get("reparto") in DEPARTMENTS:
                out[(p.get("key"), r.get("key"))] = r["reparto"]
    return out


def _fact_department(fid: str, declared: Mapping) -> str:
    panel, _, rest = fid.partition(":")
    rest = rest.split("#")[0]
    for candidate in (rest, rest.rsplit(":", 1)[0]):
        if (panel, candidate) in declared:
            return declared[(panel, candidate)]
    return PANEL_DEPARTMENT.get(panel, DEFAULT_DEPARTMENT)


# -- composition --------------------------------------------------------------------------
def _key(f: Mapping):
    return (-_RANK.get(f["severity"], 0), f["id"])


def _key_id(f: Mapping):
    return f["id"]


def _disabled(f: Mapping) -> bool:
    return f.get("status") == DISABLED


def _serious(f: Mapping) -> bool:
    return f["severity"] in _SERIOUS and not f.get("negative") and not _disabled(f)


def _entries(ids: list, links: tuple | None) -> list:
    entries = []
    for i, fid in enumerate(ids):
        link = None if (i == 0 or not links) else links[(i - 1) % len(links)]
        entries.append({"link": link, "fact": fid})
    return entries


def _block(kind, frame, ids, *, department=None, closed=False, links=None, **extra):
    b = {"type": kind, "frame": frame, "department": department, "closed": closed,
         "entries": _entries(ids, links)}
    b.update(extra)
    return b


def _head(payload: Mapping, facts: list) -> tuple:
    highest = payload.get("max_severity")
    highest = highest if highest in ("avviso", "errore") else None   # `info` is not promoted
    chosen = []
    for f in facts:
        if f["id"] in payload["unobservable"] or f.get("kind") == "canale" \
                or str(f["id"]).startswith("canale:") \
                or (highest and f["severity"] == highest and not f.get("negative")):
            chosen.append(f)
    chosen.sort(key=_key)
    ids = [MAX_SEVERITY_ID] + [f["id"] for f in chosen]
    return _block("testa", FRAME_HEAD, ids), {f["id"] for f in chosen}


def _plan_by_department(payload, facts, in_head, head, declared) -> dict:
    blocks = [head]
    agg = sorted(a["id"] for a in payload["aggregates"] if a["id"] not in in_head)
    if agg:
        blocks.append(_block("aggregati", FRAME_AGGREGATES, agg))
    rest = [f for f in facts if f["id"] not in in_head]
    for slug in DEPARTMENT_ORDER:
        theirs = sorted((f for f in rest if _fact_department(f["id"], declared) == slug),
                        key=_key)
        flagged = [f for f in theirs if f["severity"] != "info" and not f.get("negative")
                   and not _disabled(f)]
        others = [f for f in theirs if f not in flagged]
        if flagged:
            blocks.append(_block("reparto", department_frame(slug),
                                 [f["id"] for f in flagged], department=slug))
        if others:
            frame = department_other_frame(slug) if flagged else DEPARTMENTS[slug]
            blocks.append(_block("reparto", frame, [f["id"] for f in others],
                                 department=slug, closed=True))
    return {"blocks": blocks}


def _plan_by_severity(payload, facts, in_head, head) -> dict:
    blocks = [head]
    agg = sorted(a["id"] for a in payload["aggregates"] if a["id"] not in in_head)
    if agg:
        blocks.append(_block("aggregati", FRAME_AGGREGATES, agg))
    rest = [f for f in facts if f["id"] not in in_head]
    for level in ("errore", "avviso"):
        at_level = sorted((f for f in rest if f["severity"] == level and not f.get("negative")),
                          key=_key_id)
        if at_level:
            blocks.append(_block("livello", level_frame(level), [f["id"] for f in at_level],
                                 level=level))
    seen = {v["fact"] for b in blocks for v in b["entries"]}
    off = sorted((f for f in rest if f["id"] not in seen and _disabled(f)), key=_key_id)
    seen |= {f["id"] for f in off}
    info = sorted((f for f in rest if f["id"] not in seen), key=_key_id)
    if info:
        # the first by identifier stays in view, the others in a closed block (a serious fact
        # is never here: the serious ones are in the head or in the levels)
        blocks.append(_block("info", FRAME_INFO, [info[0]["id"]], level="info"))
        if len(info) > 1:
            blocks.append(_block("info_altre", FRAME_INFO_OTHER, [f["id"] for f in info[1:]],
                                 closed=True, level="info"))
    if off:
        blocks.append(_block("spente", FRAME_DISABLED, [f["id"] for f in off],
                             closed=True, level=DISABLED_LEVEL))
    return {"blocks": blocks}


def choose_grouping(payload: Mapping) -> str:
    above_info = payload.get("max_severity") in ("avviso", "errore")
    return BY_SEVERITY if (above_info or payload.get("unobservable")) else BY_DEPARTMENT


def compose_from_facts(payload: Mapping, panels: Iterable[Mapping]) -> dict:
    """The plan from the `facts_from_panels` payload and the panels that produced it."""
    declared = _declared_departments(panels)
    facts = sorted(payload["facts"], key=_key)
    head, in_head = _head(payload, facts)
    return {
        "grouping": choose_grouping(payload),
        "rules": {"selection": RULES["selection"], "grouping": RULES["grouping"],
                  "promotion": RULES["promotion"], "order": RULES["order"],
                  "limit": RULES["limit"]},
        "vocabulary": list(VOCABULARY),
        "plans": {
            PLAN_KEY[BY_DEPARTMENT]: _plan_by_department(payload, facts, in_head, head, declared),
            PLAN_KEY[BY_SEVERITY]: _plan_by_severity(payload, facts, in_head, head),
        },
    }


def compose(panels: Iterable[Mapping], disabled: Mapping | None = None) -> dict:
    panels = list(panels)
    return compose_from_facts(facts_from_panels(panels, disabled), panels)


# -- check --------------------------------------------------------------------------------
def validate_plan(plan: Mapping, facts: Mapping) -> None:
    """Raises `InvalidPlan` if the plan does not respect the rules; otherwise returns."""
    errors = []
    by_id = {f["id"]: f for f in facts["facts"]}
    known = set(by_id) | {a["id"] for a in facts["aggregates"]} | {MAX_SEVERITY_ID}
    allowed = set(VOCABULARY)
    if plan.get("vocabulary") != list(VOCABULARY):
        errors.append("the plan's vocabulary is not the declared one")
    if plan.get("grouping") not in (BY_DEPARTMENT, BY_SEVERITY):
        errors.append("unknown grouping")
    for name in (BY_DEPARTMENT, BY_SEVERITY):
        blocks = ((plan.get("plans") or {}).get(PLAN_KEY[name]) or {}).get("blocks") or []
        if not blocks or blocks[0].get("type") != "testa":
            errors.append(f"{name}: the first block is not the head")
            continue
        seen = []
        for b in blocks:
            for word in _words(b.get("frame") or ""):
                if word not in allowed:
                    errors.append(f"{name}: word outside the vocabulary, or a number: {word!r}")
            if b.get("department") not in (None, *DEPARTMENTS):
                errors.append(f"{name}: unknown department")
            for v in b.get("entries") or []:
                if v.get("link") is not None and v["link"] not in LINKS:
                    errors.append(f"{name}: link outside the vocabulary: {v['link']!r}")
                if v.get("fact") not in known:
                    errors.append(f"{name}: unknown fact: {v.get('fact')!r}")
                    continue
                seen.append(v["fact"])
                f = by_id.get(v["fact"])
                if f is None:
                    continue
                if b.get("type") == "livello" and f["severity"] != b.get("level"):
                    errors.append(f"{name}: {f['id']} has severity {f['severity']} "
                                  f"in a {b.get('level')} block")
                if b.get("closed") and _serious(f):
                    errors.append(f"{name}: {f['id']} ({f['severity']}) in a closed block")
        head_ids = {v["fact"] for v in blocks[0].get("entries") or []}
        if MAX_SEVERITY_ID not in head_ids:
            errors.append(f"{name}: the head does not carry the maximum severity")
        highest = facts.get("max_severity")
        highest = highest if highest in ("avviso", "errore") else None
        required = set(facts.get("unobservable") or [])
        required |= {f["id"] for f in facts["facts"]
                     if (highest and f["severity"] == highest and not f.get("negative"))
                     or f.get("kind") == "canale"}
        for fid in sorted(required - head_ids):
            errors.append(f"{name}: {fid} is missing from the head")
        for fid in sorted(set(by_id) - set(seen)):
            errors.append(f"{name}: fact {fid} is missing from the plan")
        doubles = sorted({x for x in seen if seen.count(x) > 1})
        for fid in doubles:
            errors.append(f"{name}: fact {fid} appears more than once")
    if errors:
        raise InvalidPlan("; ".join(errors))
