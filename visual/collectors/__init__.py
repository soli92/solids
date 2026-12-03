"""Collettori read-only, uno per fonte. Nessuno apre un file in scrittura."""
from visual.collectors.ascolto_review import AscoltoReviewCollector
from visual.collectors.base import Collector, Reading
from visual.collectors.coordinamento import CoordinamentoCollector
from visual.collectors.cost_alert import CostAlertCollector
from visual.collectors.events import EventStoreCollector
from visual.collectors.flussi_sessioni import FlussiSessioniCollector
from visual.collectors.flusso import FlussoCollector
from visual.collectors.kanban import SprintCollector
from visual.collectors.rilievi import RilieviCollector
from visual.collectors.reparti import RepartiCollector
from visual.collectors.reparti_letture import RepartiLettureCollector
from visual.collectors.sessione import SessioneCollector
from visual.collectors.sessions import SessionCollector
from visual.collectors.subagenti_in_corso import SubagentiInCorsoCollector
from visual.collectors.tokens import TokenLedgerCollector

# UNICA fonte dell'elenco dei collettori (la plancia importa questo, non ne ha uno suo).
# L'ordine e' quello dei riquadri in pagina, dalla domanda piu' urgente: «cosa sta
# succedendo adesso» viene prima di «cosa e' stato registrato».
ALL_COLLECTORS = (SessioneCollector, EventStoreCollector, FlussoCollector, SubagentiInCorsoCollector,
                  FlussiSessioniCollector,
                  RepartiCollector, RepartiLettureCollector,
                  SprintCollector,
                  CoordinamentoCollector, SessionCollector, TokenLedgerCollector,
                  CostAlertCollector, AscoltoReviewCollector, RilieviCollector)

__all__ = ["Collector", "Reading", "EventStoreCollector", "FlussoCollector", "FlussiSessioniCollector", "RepartiCollector", "RepartiLettureCollector", "SprintCollector",
           "TokenLedgerCollector", "CoordinamentoCollector", "CostAlertCollector", "SessioneCollector", "SessionCollector",
           "AscoltoReviewCollector", "RilieviCollector", "SubagentiInCorsoCollector", "ALL_COLLECTORS"]
