"""Flusso degli agenti — nodi e archi costruiti dall'event store.

Fonte: `analytics/events/<YYYY-MM>.jsonl`, la stessa di `events.py`. Un nodo e' un
`task_id`; un arco va da `parent_id` al `task_id` che ne e' stato lanciato. Gli archi
nascono SOLO da un `parent_id` valorizzato: dove il campo manca non si deduce una
parentela dal tempo o dal nome, perche' un arco inventato sembra un fatto.

Lancio = `sub_agent_dispatched` o `started`; terminazione = `finished`, `aborted`,
`blocked`. «In corso» = nodo con un lancio e nessuna terminazione successiva. Un nodo
con sola terminazione (es. i riepiloghi di sessione) esiste ma non e' mai «in corso».

Lettura incrementale: per ogni file si ricorda l'offset dell'ultima riga completa gia'
letta e si rileggono solo i byte nuovi; se il file si accorcia si riparte da zero.
"""
from __future__ import annotations

import json
import time
from datetime import datetime

from visual.collectors.base import Collector, Reading

LANCI = {"sub_agent_dispatched", "started"}
TERMINAZIONI = {"finished", "aborted", "blocked"}
#: Tetto di tempo della sola lettura dei file, sotto `deadline_seconds`: oltre, si
#: restituisce quanto letto dichiarando che e' parziale.
BUDGET_SECONDS = 1.5


def _ts(raw: object) -> float | None:
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None


class FlussoCollector(Collector):
    key = "flusso"
    source = "analytics/events/*.jsonl"
    titolo = "Flusso degli agenti"
    descrizione = ("Chi ha lanciato chi, ricostruito dal registro degli eventi: compaiono solo i "
                   "lanci registrati con il loro padre, nessuna parentela è dedotta.")

    def __init__(self, root) -> None:
        super().__init__(root)
        # nome file -> (offset, eventi validi, righe malformate)
        self._cache: dict[str, tuple[int, list[dict], int]] = {}

    def _leggi(self, path, deadline: float) -> tuple[list[dict], int, bool]:
        offset, events, bad = self._cache.get(path.name, (0, [], 0))
        if path.stat().st_size < offset:
            offset, events, bad = 0, [], 0
        events = list(events)
        parziale = False
        with open(path, "rb") as handle:
            handle.seek(offset)
            while True:
                if time.monotonic() > deadline:
                    parziale = True
                    break
                riga = handle.readline()
                if not riga:
                    break
                if not riga.endswith(b"\n"):
                    break  # riga in scrittura: la si rilegge al prossimo giro
                offset += len(riga)
                testo = riga.decode("utf-8", errors="replace").strip()
                if not testo:
                    continue
                try:
                    evento = json.loads(testo)
                    if not isinstance(evento, dict):
                        raise ValueError("non e' un oggetto")
                    events.append(evento)
                except ValueError:
                    bad += 1
        self._cache[path.name] = (offset, events, bad)
        return events, bad, parziale

    def collect(self) -> list[Reading]:
        folder = self.root / "analytics" / "events"
        if not folder.is_dir():
            return [Reading.unavailable(self.key, self.source,
                                        "analytics/events non esiste: la registrazione non è mai stata scritta in questo ambiente",
                                        label="Flusso degli agenti")]
        files = sorted(folder.glob("*.jsonl"))
        if not files:
            return [Reading.unavailable(self.key, self.source,
                                        "nessun file di eventi: la registrazione non è mai stata scritta",
                                        label="Flusso degli agenti")]
        deadline = time.monotonic() + BUDGET_SECONDS
        events: list[dict] = []
        malformed = 0
        parziale = False
        for path in files[-2:]:
            letti, bad, p = self._leggi(path, deadline)
            events += letti
            malformed += bad
            parziale = parziale or p
        if not events:
            return [Reading.unavailable(self.key, self.source,
                                        f"{malformed} righe malformate e nessun evento valido",
                                        label="Flusso degli agenti")]

        events.sort(key=lambda e: str(e.get("ts", "")))
        nodi: dict[str, dict] = {}
        for e in events:
            task = e.get("task_id")
            if not task:
                continue
            nodo = nodi.setdefault(task, {"id": task, "agente": e.get("actor_id"),
                                          "padre": None, "lanciato": False, "terminato": False,
                                          "stato": None, "ts": None, "_ts": None})
            stato = e.get("state")
            if e.get("parent_id"):
                nodo["padre"] = e["parent_id"]
            if stato in LANCI:
                nodo["lanciato"], nodo["terminato"] = True, False  # un rilancio riapre
            elif stato in TERMINAZIONI:
                nodo["terminato"] = True
            nodo["stato"], nodo["ts"] = stato, e.get("ts")
            nodo["_ts"] = _ts(e.get("ts"))

        lista = []
        for n in nodi.values():
            n["in_corso"] = n["lanciato"] and not n["terminato"]
            lista.append({k: v for k, v in n.items() if k not in ("_ts", "lanciato", "terminato")})
        archi = [{"da": n["padre"], "a": n["id"], "padre_nel_registro": n["padre"] in nodi,
                  "ts": n["ts"]} for n in nodi.values() if n["padre"]]
        lanci = sum(1 for n in nodi.values() if n["lanciato"])
        in_corso = sum(1 for n in lista if n["in_corso"])
        ultimo = max((n["_ts"] for n in nodi.values() if n["_ts"]), default=None)
        comuni = dict(data_at=ultimo, malformed=malformed, parziale=parziale)

        letture = [
            Reading.ok("flusso.nodi", lista, self.source, unit="agenti", label="Agenti nel flusso",
                       vuoto="nessun agente", lanci=lanci, **comuni),
            Reading.ok("flusso.archi", archi, self.source, unit="lanci", label="Chi ha lanciato chi",
                       vuoto="nessun lancio con padre registrato", **comuni),
            Reading.ok("flusso.in_corso", in_corso, self.source, unit="agenti",
                       label="Agenti in corso", vuoto="nessun agente in corso",
                       lanci=lanci, terminati=lanci - in_corso, **comuni),
        ]
        if malformed:
            letture.append(Reading.ok("flusso.malformate", malformed, self.source, unit="righe",
                                      label="Righe malformate"))
        return letture
