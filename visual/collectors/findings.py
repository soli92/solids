"""Candidate findings of the voice review, read from `<transcript>.estrattore.json`.

It is written by the block extractor (`voice/review/estrattore.py`, schema `stato_vuoto`/`elabora_blocco`)
next to the transcript, outside the repo. Here it is only read.

Two levels, for two recipients:
- the collector (`FindingsCollector`) ends up in `/api/state` and in the channel: it carries ONLY counts
  per state and the age of the last block, never meeting text;
- `observable_candidates()` serves the `/api/rilievi` endpoint (`visual/api/findings.py`), which has to
  show text and quote so that a person can confirm or discard them.

"I could not read" is not "no findings": with the source absent or unreadable the answer is
not observable with the reason, never an empty list. An empty list holds only if the extractor
ran and proposed nothing.

The age of the last block is the mtime of the state file: the extractor rewrites it atomically
on every block.
"""
from __future__ import annotations

import json
import time

from visual.collectors.review_listening import SUFFIX, latest_state
from visual.collectors.base import Collector, Reading

EXTRACTOR_SUFFIX = ".estrattore.json"
#: Fields of a candidate the API exposes, as (name in the extractor state file, name served).
#: The extractor state file keeps its own keys: only the served names are part of the dashboard contract.
#: `parlante` is always "non attribuito" by construction.
FIELDS = (("id", "id"), ("testo", "text"), ("citazione", "quote"), ("ora", "time"),
          ("classe_proposta", "proposed_class"), ("motivazione", "rationale"), ("stato", "status"),
          ("cn", "cn"), ("da_testo_scartato", "from_discarded_text"))


def _unobservable(reason: str, source: str) -> dict:
    return {"observable": False, "reason": reason, "source": source, "candidates": None,
            "last_block_age_s": None}


def observable_candidates() -> dict:
    """State of the candidates of the last listening session.

    `observable: true` with `candidates` (possibly empty, if the extractor ran and proposed
    nothing), or `observable: false` with `reason` and `candidates: null`.
    """
    listening_state = latest_state()
    if listening_state is None:
        return _unobservable("nessuna sessione di ascolto: nessun file di stato nella cartella delle review",
                             "<trascrizione>.estrattore.json")
    name = listening_state.name[: -len(SUFFIX)] + EXTRACTOR_SUFFIX
    path = listening_state.with_name(name)
    if not path.is_file():
        return _unobservable(f"l'estrattore non è girato: manca {name} accanto alla trascrizione", name)
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        raw = d["candidati"]
        age = max(0.0, time.time() - path.stat().st_mtime)
        candidates = [{**{new: c.get(old) for old, new in FIELDS},
                       "speaker_unattributed": c.get("parlante") == "non attribuito"}
                      for c in raw]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return _unobservable(f"lo stato dell'estrattore ({name}) non è leggibile", name)
    return {"observable": True, "reason": None, "source": name, "candidates": candidates,
            "last_block_age_s": round(age, 1), "cursor": d.get("cursore")}


class FindingsCollector(Collector):
    key = "rilievi"
    title = "Rilievi proposti"
    description = "Candidati a rilievo estratti dalla review vocale, in attesa di conferma."
    source = "<trascrizione>.estrattore.json (SOLI_REVIEW_DIR)"
    refresh_seconds = 0.5

    def collect(self) -> list[Reading]:
        r = observable_candidates()
        if not r["observable"]:
            return [Reading.unavailable(self.key, r["source"], r["reason"], label="Rilievi proposti")]
        per_status: dict = {}
        for c in r["candidates"]:
            per_status[c["status"]] = per_status.get(c["status"], 0) + 1
        # Time (from the transcript) of the first candidate still to be decided: the Overview notice
        # says "since when" (TSK-1246). In the extractor's order, which is the order of the proposal.
        first = next((c.get("time") for c in r["candidates"] if c["status"] == "proposto"), None)
        return [Reading.ok(self.key, per_status.get("proposto", 0), r["source"], unit="candidati",
                           label="Rilievi proposti", empty="nessun rilievo proposto",
                           data_at=time.time() - r["last_block_age_s"],
                           by_status=per_status, total=len(r["candidates"]),
                           last_block_age_s=r["last_block_age_s"], first_proposed_now=first)]
