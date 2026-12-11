"""Detail readings of the Departments — the four shapes of direction C, in a single panel.

One reading per department that has a shape (US-456 AC14): Governo "threshold", Qualità "outcomes",
Rilascio "gate", Conoscenza "documents". Each shape is a module of
`visual/collectors/department_details/` with `read(root) -> dict` (TSK-1136..1139): here no
computation is redone, the four outcomes are collected as they declare them.

Why a separate collector and not inside `DepartmentsCollector`: two shapes are slow (the gate
queries git, up to 5 s under load; the documents build the wiki graph, 14-17 s cold). Inside the
Departments they would hold "in progress" still too, which must remain a measure of now. Here they
are re-read every `refresh_seconds`, and a slow reading stays in flight and updates the cache when
it finishes (`Dashboard.observe`): the page shows the last successful one, with its age.

The dominant datum of each shape is computed with the same function and the same provisional rule
as the Departments (`departments._dominant`): the composition does not choose severity.
"""
from __future__ import annotations

from visual.collectors.base import Collector, Reading
from visual.collectors.department_details import documents, outcomes, gate, threshold
from visual.collectors.departments import _dominant

SHAPES = (threshold, outcomes, gate, documents)


class DepartmentReadingsCollector(Collector):
    key = "reparti_letture"
    source = " + ".join(m.SOURCE for m in SHAPES)
    title = "Letture di dettaglio dei reparti"
    description = ("Soglia per Governo, esiti per Qualità, gate per Rilascio, documenti per "
                   "Conoscenza: ciascuna con la sua fonte, la sua età e la gravità che dichiara.")
    #: The slow shapes are not re-read on every cycle: the last successful reading is served.
    refresh_seconds = 120.0

    def collect(self) -> list[Reading]:
        per_department: dict[str, dict] = {}
        for module in SHAPES:
            outcome = module.read(self.root)          # does not raise: a failure is a datum
            outcome = dict(outcome, dominant=_dominant(outcome.get("readings") or []))
            per_department[module.DEPARTMENT] = outcome
        dates = [e["data_at"] for e in per_department.values() if e.get("data_at")]
        return [Reading.ok(
            self.key, per_department, self.source, unit="reparti", label=self.title,
            empty="nessuna lettura di dettaglio",
            data_at=max(dates) if dates else None,
            statuses={slug: e["status"] for slug, e in per_department.items()},
        )]
