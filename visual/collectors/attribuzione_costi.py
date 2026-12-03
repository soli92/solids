"""Costo per TSK, epica e reparto, dal registro degli eventi del mese.

Nessun prezzo si calcola qui: ogni importo e' l'output di `tools/analytics/compute-agentic-cost.py`.
Qui si elencano gli eventi del mese, si chiama lo strumento (per un TSK, per un agente, per il
totale) e si sommano i suoi numeri per epica e per reparto. Cio' che non ha un TSK o un agente non
e' attribuito e si conta in eventi, non in costo: il totale dello strumento si dichiara a parte,
perche' la somma dei gruppi non coincide con esso.

Il risultato si ricalcola solo se cambia il file degli eventi (data di modifica e dimensione).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from visual.collectors.base import Reading

TIMEOUT = 10
MAX_RIGHE = 10
# Tetto alle chiamate allo strumento per una lettura: oltre, si dice che l'elenco e' troncato.
MAX_CHIAMATE = 60
RE_TSK = re.compile(r"^(?:[A-Z]+-)?TSK-\d+$")
CHIAVE = "cost_alert.attribuzione"
ETICHETTA = "Costo per task, epica e reparto (mese corrente)"

_CACHE: dict = {}


def ordina(lista):
    """Le righe di un gruppo dalla piu' costosa, al massimo `MAX_RIGHE`."""
    return sorted(lista, key=lambda r: -r["costo"])[:MAX_RIGHE]


def _non_disponibile(source, ragione):
    return Reading.unavailable(CHIAVE, source, ragione, label=ETICHETTA)


def _costo(root: Path, filtro: dict, task_id: str | None = None):
    comando = [sys.executable, str(root / "tools/analytics/compute-agentic-cost.py"),
               "--filter", json.dumps(filtro)]
    if task_id:
        comando += ["--task-id", task_id]
    try:
        done = subprocess.run(comando, capture_output=True, text=True, timeout=TIMEOUT, cwd=str(root),
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        dati = json.loads((done.stdout or "").strip() or "{}")
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError):
        return None
    if done.returncode != 0 or not isinstance(dati, dict) or not isinstance(dati.get("cost"), (int, float)):
        return None
    return dati


def _epiche(root: Path, ids: list) -> dict:
    """TSK -> epica, dal campo `epic:` del file del TSK nel kanban."""
    trovati = {}
    base = root / "management" / "kanban"
    # Un solo passaggio sul kanban per tutti gli id, invece di un `rglob` per ciascuno.
    cercati = set(ids)
    indice: dict = {}
    for f in base.rglob("*.md"):
        if f.stem in cercati:
            indice.setdefault(f.stem, []).append(f)
    for i in ids:
        for f in indice.get(i, ()):
            try:
                testa = f.read_text(encoding="utf-8").split("---", 2)[1]
            except (OSError, IndexError):
                continue
            m = re.search(r"^epic:\s*[\"']?([^\s\"']+)", testa, re.M)
            if m:
                trovati[i] = m.group(1)
                break
    return trovati


def _agenti_e_reparti(root: Path):
    from visual.collectors.reparti import RepartiCollector, _carica_reparti
    reparti = _carica_reparti()
    try:
        assegnati, _, _ = RepartiCollector(root)._mappa(reparti)
    except Exception:  # noqa: BLE001 — senza la mappa degli agenti, nessun reparto: lo si dice
        return {}, reparti
    return {a: s for a, s in assegnati.items() if s}, reparti


def leggi(root: Path, source_file: str = "analytics/events/{mese}.jsonl") -> Reading:
    mese = time.strftime("%Y-%m")
    rel = source_file.format(mese=mese)
    source = f"{rel} + tools/analytics/compute-agentic-cost.py"
    file = root / rel
    if not file.is_file():
        return _non_disponibile(source, f"il registro degli eventi di {mese} non esiste: nessun evento registrato questo mese")
    st = file.stat()
    firma = (str(file), st.st_mtime, st.st_size)
    if _CACHE.get("firma") == firma:
        return _CACHE["lettura"]
    if not (root / "tools/analytics/compute-agentic-cost.py").is_file():
        return _non_disponibile(source, "lo strumento dei costi non è presente")

    eventi = []
    try:
        for riga in file.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                e = json.loads(riga)
            except json.JSONDecodeError:
                continue
            if isinstance(e, dict):
                eventi.append(e)
    except OSError:
        return _non_disponibile(source, f"il registro degli eventi di {mese} non è leggibile")
    if not eventi:
        return _non_disponibile(source, f"il registro degli eventi di {mese} non contiene eventi")

    anno, m = (int(x) for x in mese.split("-"))
    fine = f"{anno + (m == 12):04d}-{(m % 12) + 1:02d}-01T00:00:00Z"
    periodo = {"period": {"from": f"{mese}-01T00:00:00Z", "to": fine}}
    del_mese = [e for e in eventi if f"{mese}-01T" <= str(e.get("ts", "")) < fine]
    if not del_mese:
        return _non_disponibile(source, f"nessun evento di {mese} nel registro")

    id_tsk = sorted({e["task_id"] for e in del_mese if RE_TSK.match(str(e.get("task_id", "")))})
    n_sessione = sum(1 for e in del_mese if str(e.get("task_id", "")).startswith("session:"))
    n_senza_tsk = sum(1 for e in del_mese if not RE_TSK.match(str(e.get("task_id", ""))))
    agenti, reparti = _agenti_e_reparti(root)
    attori = sorted({e["actor_id"] for e in del_mese if e.get("actor_id") in agenti})
    n_senza_agente = sum(1 for e in del_mese if e.get("actor_id") not in agenti)

    chiamate = 0
    troncato = False
    per_tsk, guasti = [], []
    for i in id_tsk:
        if chiamate >= MAX_CHIAMATE:
            troncato = True
            break
        chiamate += 1
        d = _costo(root, periodo, i)
        (per_tsk if d else guasti).append({"id": i, "costo": d["cost"]} if d else i)
    per_agente = []
    for a in attori:
        if chiamate >= MAX_CHIAMATE:
            troncato = True
            break
        chiamate += 1
        d = _costo(root, {**periodo, "actor_id": a})
        if d:
            per_agente.append((a, d["cost"]))
    totale = _costo(root, periodo)

    epiche = _epiche(root, [r["id"] for r in per_tsk])
    per_epica: dict = {}
    for r in per_tsk:
        ep = epiche.get(r["id"])
        if ep:
            v = per_epica.setdefault(ep, {"epica": ep, "costo": 0.0, "tsk": 0})
            v["costo"] += r["costo"]
            v["tsk"] += 1
    per_reparto: dict = {}
    for a, c in per_agente:
        v = per_reparto.setdefault(agenti[a], {"reparto": reparti.get(agenti[a], agenti[a]), "costo": 0.0, "agenti": 0})
        v["costo"] += c
        v["agenti"] += 1

    ragioni = {}
    if not per_tsk:
        ragioni["tsk"] = (f"nessun evento del mese porta il codice di un’attività: {n_sessione} eventi di sessione"
                          + (f", {n_senza_tsk - n_sessione} di altro tipo" if n_senza_tsk > n_sessione else ""))
    if not per_epica:
        ragioni["epica"] = ragioni.get("tsk") or "nessuna attività con un’epica sulla lavagna dei compiti"
    if not per_reparto:
        ragioni["reparto"] = (f"nessun evento del mese ha come autore un agente con un reparto: "
                              f"{n_senza_agente} eventi senza un agente noto")
    lettura = Reading.ok(
        CHIAVE, len(per_tsk), source, unit="attività", label=ETICHETTA, data_at=st.st_mtime,
        periodo=mese, eventi=len(del_mese), per_tsk=ordina(per_tsk), per_epica=ordina(list(per_epica.values())),
        per_reparto=ordina(list(per_reparto.values())), ragioni=ragioni,
        non_attribuiti_tsk=n_senza_tsk, non_attribuiti_reparto=n_senza_agente,
        totale=(totale or {}).get("cost"), valuta=(totale or {}).get("currency"),
        senza_costo=guasti, troncato=troncato)
    _CACHE.update(firma=firma, lettura=lettura)
    return lettura
