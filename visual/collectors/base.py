"""`Reading` — the type that prevents showing a number without its provenance.

US-281 asks for three things that an ordinary dashboard forgets one at a time:
every number declares its source, every number declares its age, and an unreadable
source produces "not observable" and **never** a zero.

They are guaranteed by the type rather than by discipline: there is no constructor that
returns a value without `source`, and the only way to say "I do not know" is
`Reading.unavailable(...)`, which carries `value=None` — not `0`. A zero in the output
can then only come from a measure that is really zero.
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


log = logging.getLogger("visual.collectors")


class ReadFailure(Exception):
    """A failure already explained in words: its text is the reason that goes on the page."""


class MissingSource(ReadFailure, FileNotFoundError):
    """The source file is missing: the sentence names a path RELATIVE to the root."""


def failure_reason(problem: BaseException, name: str) -> str:
    """The reason on the page for an unexpected exception.

    An explained failure (`ReadFailure`) carries its own sentence. For every other one the raw
    Python text (type name, machine paths) stays in the server log: the page gets a sentence
    without jargon.
    """
    if isinstance(problem, ReadFailure):
        return str(problem)
    log.warning("lettura di %s non riuscita: %s: %s", name, type(problem).__name__, problem)
    return f"{name}: lettura non riuscita (dettaglio nel log del server)"


def disabled_in_config(root: Path, section: str, block: str) -> bool:
    """True only if `<section>.<block>.enabled: false` is explicitly written in
    factory.config.yaml. It is read BEFORE any work of the source: a disabled capability
    is "off", not a failure, even when its tool would be slow (off is not a failure).
    No dependencies: same line-based reading as `session_flows._hook_disabled`."""
    try:
        text = (Path(root) / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    in_section = in_block = False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z_]", line):
            in_section = bool(re.match(rf"^{section}:\s*(#.*)?$", line))
            in_block = False
            continue
        if not in_section:
            continue
        if re.match(rf"^  {block}:\s*(#.*)?$", line):
            in_block = True
            continue
        if re.match(r"^  [A-Za-z_]", line):
            in_block = False
            continue
        if in_block:
            m = re.match(r"^\s+enabled:\s*[\"']?(\w+)", line)
            if m:
                return m.group(1).lower() == "false"
    return False


@dataclass(frozen=True)
class Reading:
    """A measure, with provenance and age. Never a bare number."""

    key: str
    value: Any
    source: str
    observed_at: float
    available: bool = True
    reason: str | None = None
    unit: str = ""
    detail: dict = field(default_factory=dict)
    #: When the DATA dates from, not the reading. They are two different ages and mixing them up is
    #: the defect this line exists to close: this repo's event store had been still for two days and
    #: the dashboard showed it as "read 0 s ago" — true, and useless. Whoever looked saw a fresh
    #: source over a dead datum. `None` = the collector cannot date what it read, which is different
    #: from "it has just happened".
    data_at: float | None = None

    #: What an element is called when there are none: "nessuna sessione attiva" and not
    #: "nessuna sessioni". The grammatical agreement cannot be deduced from `unit` in the plural,
    #: and composing it in the frontend produces exactly that error.
    empty: str = ""
    #: What this measure is called for a person. It lives in the type for the same reason
    #: provenance does: if the label lived in the frontend, a new measure would appear on the
    #: page with its own variable name — which is exactly what happened, with `events.by_state`
    #: and `sprint.tsk_by_status` read by a human. Whoever produces the measure knows what it is
    #: called; whoever draws it does not.
    label: str = ""

    @classmethod
    def ok(cls, key: str, value: Any, source: str, *, unit: str = "", label: str = "",
           empty: str = "", data_at: float | None = None, **detail: Any) -> "Reading":
        return cls(key, value, source, time.time(), True, None, unit, detail,
                   data_at, empty, label or key)

    @classmethod
    def unavailable(cls, key: str, source: str, reason: str, *, label: str = "") -> "Reading":
        # value=None, never 0: "not observable" and "zero" must not be able to collide.
        return cls(key, None, source, time.time(), False, reason, label=label or key)

    def age_seconds(self) -> float:
        """How long ago the READING was made."""
        return max(0.0, time.time() - self.observed_at)

    def data_age_seconds(self) -> float | None:
        """How long ago the DATA dates from. `None` if the collector cannot date it."""
        return None if self.data_at is None else max(0.0, time.time() - self.data_at)

    def is_stale(self, after_seconds: int) -> bool:
        return self.available and self.age_seconds() > after_seconds

    def as_dict(self, stale_after: int) -> dict:
        return {
            "key": self.key,
            "value": self.value,
            "source": self.source,
            "observed_at": self.observed_at,
            "age_seconds": round(self.age_seconds(), 1),
            "available": self.available,
            "reason": self.reason,
            "unit": self.unit,
            "stale": self.is_stale(stale_after),
            "data_age_seconds": (None if self.data_age_seconds() is None
                                 else round(self.data_age_seconds(), 1)),
            "label": self.label or self.key,
            "empty_label": self.empty,
            "detail": self.detail,
        }


class Collector:
    """One collector per source. `read()` never raises: a failure is a `Reading`.

    Fail-open in reading (a broken panel does not take down the others), fail-loud in the
    content (the panel says *why* it could not read).

    `deadline_seconds` exists because "broken" is not the only way of not answering.
    A SLOW collector is indistinguishable from a broken one for whoever looks at the page,
    and if the readings are sequential it blocks the others too: the token ledger, which
    launches a subprocess, held the whole view still for twenty seconds and the only symptom
    was an empty page. The deadline turns slowness into what we already know how to treat —
    a `Reading.unavailable` with its reason.
    """

    key = "collector"
    source = "?"
    #: Title of the panel and the line that explains what one is looking at. Same reason as `label`.
    #: Both are shown to people, so the values stay in Italian.
    title = "Fonte"
    description = ""

    #: How long the view waits for THIS collector before declaring it unreachable.
    #: It is an individual deadline, measured from the start of the request: a patient collector
    #: must not be able to impose its wait on all the others.
    deadline_seconds = 2.0

    #: How often to really re-read. `0` = always. For an expensive source the last successful
    #: reading is served — which is NOT a lie, because `Reading` carries `observed_at` with it:
    #: the view shows it with its true age and marks it stale by itself.
    #: It is the reason why provenance lives in the type and not in a convention.
    refresh_seconds = 0.0

    def __init__(self, root: Path) -> None:
        self.root = root

    def read(self) -> list[Reading]:
        try:
            return self.collect()
        except Exception as problem:  # noqa: BLE001 — a failure is a datum, not a crash
            return [Reading.unavailable(self.key, self.source, failure_reason(problem, self.key))]

    def collect(self) -> list[Reading]:
        raise NotImplementedError

    # -- shared helpers, read-only ----------------------------------------------
    def _require(self, relative: str) -> Path:
        path = self.root / relative
        if not path.exists():
            raise MissingSource(f"{relative} non esiste sotto la radice della factory")
        return path
