"""Read-only collectors, one per source. None of them opens a file for writing."""
from visual.collectors.review_listening import ReviewListeningCollector
from visual.collectors.base import Collector, Reading
from visual.collectors.coordination import CoordinationCollector
from visual.collectors.cost_alert import CostAlertCollector
from visual.collectors.events import EventStoreCollector
from visual.collectors.session_flows import SessionFlowsCollector
from visual.collectors.flow import FlowCollector
from visual.collectors.kanban import SprintCollector
from visual.collectors.findings import FindingsCollector
from visual.collectors.departments import DepartmentsCollector
from visual.collectors.department_readings import DepartmentReadingsCollector
from visual.collectors.current_session import CurrentSessionCollector
from visual.collectors.sessions import SessionCollector
from visual.collectors.running_subagents import RunningSubagentsCollector
from visual.collectors.tokens import TokenLedgerCollector

# The SINGLE source of the collectors list (the dashboard imports this, it has none of its own).
# The order is that of the panels on the page, from the most urgent question: "what is
# happening now" comes before "what has been recorded".
ALL_COLLECTORS = (CurrentSessionCollector, EventStoreCollector, FlowCollector, RunningSubagentsCollector,
                  SessionFlowsCollector,
                  DepartmentsCollector, DepartmentReadingsCollector,
                  SprintCollector,
                  CoordinationCollector, SessionCollector, TokenLedgerCollector,
                  CostAlertCollector, ReviewListeningCollector, FindingsCollector)

__all__ = ["Collector", "Reading", "EventStoreCollector", "FlowCollector", "SessionFlowsCollector", "DepartmentsCollector", "DepartmentReadingsCollector", "SprintCollector",
           "TokenLedgerCollector", "CoordinationCollector", "CostAlertCollector", "CurrentSessionCollector", "SessionCollector",
           "ReviewListeningCollector", "FindingsCollector", "RunningSubagentsCollector", "ALL_COLLECTORS"]
