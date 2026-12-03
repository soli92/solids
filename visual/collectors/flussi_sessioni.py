"""Flussi per sessione — la sequenza di sub-agenti di ogni sessione, dall'event store.

Fonte: `analytics/events/<YYYY-MM>.jsonl` (la stessa di `flusso.py`, di cui si riusa il
parser incrementale). Un flusso = gli eventi `sub_agent_dispatched`, `started`, `finished`,
`aborted` con lo stesso `parent_id`, in ordine di `ts`: sequenza di agenti, durata, esito.

Limite dichiarato nel payload: `parent_id` e' la SESSIONE, non l'agente intermedio. Un
sub-agente lanciato da un sub-agente compare nello stesso flusso del padre, in sequenza.

Il collettore non assegna colori (li sceglie la vista) e non inventa archi verso la wiki:
una pagina compare solo se l'evento la nomina in `extras.wiki_page` (stringa o lista).
"""
from __future__ import annotations

import re
import time

from visual.collectors.base import Collector, Reading
from visual.collectors.flusso import BUDGET_SECONDS, FlussoCollector, _ts

LANCI = {"sub_agent_dispatched", "started"}
FINALI = {"finished", "aborted"}
#: Dato piu' vecchio di cosi' = stantio (dichiarato, non nascosto).
DATO_STANTIO_DOPO = 24 * 3600
LIMITE = ("parent_id è la sessione, non l'agente intermedio: un sub-agente lanciato da un "
          "altro sub-agente compare nello stesso flusso, senza gerarchia tra i due")
NOTA_WIKI = "il flusso non nomina pagine della wiki"
LABEL = "Flussi per sessione"


def _hook_spento(root) -> bool:
    """True solo se `analytics.subagent_hook.enabled: false` e' scritto esplicitamente."""
    try:
        testo = (root / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    in_analytics = in_blocco = False
    for riga in testo.splitlines():
        if not riga.strip() or riga.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z_]", riga):
            in_analytics = bool(re.match(r"^analytics:\s*(#.*)?$", riga))
            in_blocco = False
            continue
        if not in_analytics:
            continue
        if re.match(r"^  subagent_hook:\s*(#.*)?$", riga):
            in_blocco = True
            continue
        if re.match(r"^  [A-Za-z_]", riga):
            in_blocco = False
            continue
        if in_blocco:
            m = re.match(r"^\s+enabled:\s*[\"']?(\w+)", riga)
            if m:
                return m.group(1).lower() == "false"
    return False


def _di_subagente(evento: dict) -> bool:
    """Un lancio o una terminazione di SUB-AGENTE, non un evento qualsiasi con quello stato.

    `started`/`finished` li scrivono anche altri produttori: nel repo reale, al 2026-11-23,
    31 righe `session-aggregate`/`finished` (aggregati di sessione, non lanci). Contarle
    come «lanci senza parent_id» darebbe una ragione falsa. Si riconosce un evento di
    sub-agente dal tipo (`task_type: sub-agent`, quello che scrive l'hook), dallo stato
    `sub_agent_dispatched` o dalla sessione padre (`parent_id`).
    """
    if evento.get("state") not in LANCI | FINALI:
        return False
    return (evento.get("task_type") == "sub-agent" or evento.get("state") == "sub_agent_dispatched"
            or bool(evento.get("parent_id")))


def _letture(evento: dict) -> list[dict]:
    """`extras.letture` (TSK-1261): `[{pagina, ts}]` in ordine; solo le voci con i due campi stringa."""
    extras = evento.get("extras")
    raw = extras.get("letture") if isinstance(extras, dict) else None
    if not isinstance(raw, list):
        return []
    return [{"pagina": x["pagina"], "ts": x["ts"]} for x in raw
            if isinstance(x, dict) and isinstance(x.get("pagina"), str) and isinstance(x.get("ts"), str)]


def _pagine(evento: dict) -> list[str]:
    extras = evento.get("extras")
    raw = extras.get("wiki_page") if isinstance(extras, dict) else None
    if isinstance(raw, str):
        raw = [raw]
    return [p for p in raw if isinstance(p, str) and p.strip()] if isinstance(raw, list) else []


class FlussiSessioniCollector(Collector):
    key = "flussi_sessioni"
    source = "analytics/events/*.jsonl"
    titolo = LABEL
    descrizione = ("Sequenza di sub-agenti per sessione, dagli eventi dell'hook: durata ed esito "
                   "sono quelli registrati, nessun collegamento è dedotto.")

    def __init__(self, root) -> None:
        super().__init__(root)
        self._parser = FlussoCollector(root)

    def _nonoss(self, motivo: str, stato: str = "non_osservabile") -> Reading:
        return Reading(self.key, None, self.source, time.time(), False, motivo,
                       detail={"stato": stato, "limite": LIMITE}, label=LABEL)

    def collect(self) -> list[Reading]:
        if _hook_spento(self.root):
            return [self._nonoss("spenta: analytics.subagent_hook.enabled è false in "
                                 "factory.config.yaml, nessun evento di sub-agente viene scritto",
                                 "spenta")]
        folder = self.root / "analytics" / "events"
        files = sorted(folder.glob("*.jsonl")) if folder.is_dir() else []
        if not files:
            return [self._nonoss("registro degli eventi assente: analytics/events non contiene file "
                                 "*.jsonl, la registrazione non è mai stata scritta")]
        deadline = time.monotonic() + BUDGET_SECONDS
        eventi: list[dict] = []
        malformate = 0
        parziale = False
        for path in files[-2:]:
            try:
                letti, bad, p = self._parser._leggi(path, deadline)
            except OSError as problem:
                return [self._nonoss(f"registro degli eventi illeggibile ({path.name}): {problem}")]
            eventi += letti
            malformate += bad
            parziale = parziale or p
        if not eventi:
            return [self._nonoss(f"registro degli eventi illeggibile: {malformate} righe malformate "
                                 "e nessun evento valido")]

        sub = [e for e in eventi if _di_subagente(e)]
        comuni = dict(malformate=malformate, parziale=parziale, limite=LIMITE)
        if not sub:
            ragione = ("registro degli eventi presente ma senza eventi di sub-agente; possibile causa: "
                       "hook non eseguito dal client")
            return [Reading.ok(self.key, [], self.source, unit="flussi", label=LABEL,
                               vuoto=f"nessun flusso registrato: {ragione}",
                               stato="vuoto", ragione=ragione, **comuni)]

        senza_sessione = sum(1 for e in sub if not e.get("parent_id"))
        sub = [e for e in sub if e.get("parent_id")]
        if not sub:
            ragione = (f"{senza_sessione} eventi di lancio/terminazione senza parent_id: "
                       "senza la sessione non si raggruppano in un flusso")
            return [Reading.ok(self.key, [], self.source, unit="flussi", label=LABEL,
                               vuoto=f"nessun flusso registrato: {ragione}", stato="vuoto",
                               ragione=ragione, senza_sessione=senza_sessione, **comuni)]
        sub.sort(key=lambda e: str(e.get("ts", "")))
        sessioni: dict[str, dict[str, dict]] = {}
        for e in sub:
            agenti = sessioni.setdefault(e["parent_id"], {})
            a = agenti.setdefault(str(e.get("task_id")), {
                "task_id": str(e.get("task_id")), "agente": e.get("actor_id"),
                "lanciato_ts": None, "terminato_ts": None, "esito": "in_corso",
                "_l": None, "_t": None, "_pagine": [], "_letture": []})
            ts, stato = e.get("ts"), e.get("state")
            if stato in LANCI:
                if a["lanciato_ts"] is None:
                    a["lanciato_ts"], a["_l"] = ts, _ts(ts)
                a["terminato_ts"], a["_t"], a["esito"] = None, None, "in_corso"  # rilancio
            else:
                a["terminato_ts"], a["_t"], a["esito"] = ts, _ts(ts), stato
            for p in _pagine(e):
                if p not in a["_pagine"]:
                    a["_pagine"].append(p)
            a["_letture"] += _letture(e)

        flussi = []
        for sid, agenti in sessioni.items():
            lista = sorted(agenti.values(), key=lambda a: (a["_l"] is None, a["_l"] or 0.0))
            for a in lista:
                a["durata_secondi"] = (round(a["_t"] - a["_l"], 3)
                                       if a["_t"] is not None and a["_l"] is not None else None)
                # TSK-1261: pagine e letture per agente (il gap dichiarato in TSK-1120), solo percorsi e ore
                a["pagine_wiki"] = list(a["_pagine"])
                a["letture"] = list(a["_letture"])
            inizi = [a["_l"] for a in lista if a["_l"] is not None]
            fini = [a["_t"] for a in lista if a["_t"] is not None]
            esiti = {a["esito"] for a in lista}
            esito = ("aborted" if "aborted" in esiti else "in_corso" if "in_corso" in esiti
                     else "finished")
            pagine = []
            for a in lista:
                pagine += [p for p in a["_pagine"] if p not in pagine]
            flussi.append({
                "sessione": sid,
                "sequenza": [a["agente"] for a in lista],
                "agenti": [{k: v for k, v in a.items() if not k.startswith("_")} for a in lista],
                "inizio_ts": min((a["lanciato_ts"] for a in lista if a["lanciato_ts"]), default=None),
                "fine_ts": max((a["terminato_ts"] for a in lista if a["terminato_ts"]), default=None),
                "durata_secondi": (round(max(fini) - min(inizi), 3)
                                   if inizi and fini and esito != "in_corso" else None),
                "esito": esito,
                "pagine_wiki": pagine,
                "nota_wiki": None if pagine else NOTA_WIKI,
                "_fine": max(fini + inizi, default=0.0),
            })
        flussi.sort(key=lambda f: f["inizio_ts"] or "")
        ultimo = max((f.pop("_fine") for f in flussi), default=0.0) or None
        stantio = ultimo is not None and time.time() - ultimo > DATO_STANTIO_DOPO
        return [Reading.ok(self.key, flussi, self.source, unit="flussi", label=LABEL,
                           vuoto="nessun flusso registrato", data_at=ultimo,
                           stato="stantia" if stantio else "leggibile",
                           ragione=(f"ultimo evento oltre {DATO_STANTIO_DOPO // 3600} ore fa"
                                    if stantio else None),
                           senza_sessione=senza_sessione, **comuni)]
