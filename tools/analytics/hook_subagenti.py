#!/usr/bin/env python3
"""hook_subagenti.py — registra lancio e terminazione dei sub-agenti nell'event store (TSK-1134).

Hook del harness Claude Code: eventi `SubagentStart` e `SubagentStop`
(https://code.claude.com/docs/en/hooks, sezioni «SubagentStart» e «SubagentStop»). Il payload
arriva come JSON su stdin; campi usati:
  - `hook_event_name`  : "SubagentStart" | "SubagentStop" (decide lo stato dell'evento);
  - `agent_id`         : id del sub-agente  -> `task_id` dell'evento (nodo del Flusso);
  - `agent_type`       : nome dell'agente   -> `actor_id`;
  - `session_id`       : sessione che ha il sub-agente -> `parent_id`.

Il payload NON porta l'id dell'agente che ha lanciato: per un sub-agente di un sub-agente
`session_id` e' ancora la sessione principale. `parent_id` e' quindi sempre e solo quello che il
payload dice (la sessione), vuoto se manca; mai dedotto da tempo o nome. Il Flusso mostra percio'
la sessione come padre anche per i lanci annidati: e' un limite dichiarato, non un arco inventato.

Lo schema dell'evento NON e' ridefinito qui: la scrittura passa da `record-event.py` (fonte unica:
campi, PII, idempotenza, lock). Stati usati: `sub_agent_dispatched` (lancio) e `finished`
(terminazione). `aborted` non si distingue dal payload di SubagentStop, quindi non si emette.

Eventi con `agent_type` vuoto sono agenti interni del harness (suggerimenti di prompt, `/btw`):
non sono sub-agenti lanciati e non si registrano.

Non blocca mai la sessione: exit 0 sempre, errori su stderr, latenza misurata (stderr).
Interruttore: `analytics.subagent_hook.enabled` in factory.config.yaml; spento -> nessuna scrittura.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RECORD = HERE / "record-event.py"

STATI = {"SubagentStart": "sub_agent_dispatched", "SubagentStop": "finished"}


def abilitato(config: Path) -> bool:
    """`analytics.subagent_hook.enabled: true`. Assente, illeggibile o diverso da true -> spento."""
    try:
        testo = config.read_text(encoding="utf-8", errors="replace")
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
                return m.group(1).lower() == "true"
    return False


def costruisci_evento(payload: dict, project_id: str):
    """Evento dello schema di record-event.py dal payload; None (con motivo) se non registrabile."""
    nome = payload.get("hook_event_name")
    if nome not in STATI:
        return None, f"evento di hook non gestito: {nome!r}"
    agent_id = payload.get("agent_id")
    if not isinstance(agent_id, str) or not agent_id.strip():
        return None, "agent_id assente nel payload"
    tipo = payload.get("agent_type")
    if not isinstance(tipo, str) or not tipo.strip():
        return None, "agent_type vuoto: agente interno del harness, non un sub-agente lanciato"
    sessione = payload.get("session_id")
    evento = {
        "task_id": agent_id.strip(),
        "project_id": project_id,
        "actor_type": "agent",
        "actor_id": tipo.strip(),
        "task_type": "sub-agent",
        "state": STATI[nome],
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "tokens": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0},
        "model": "",
        "tool_calls": [],
    }
    if isinstance(sessione, str) and sessione.strip():
        evento["parent_id"] = sessione.strip()
    return evento, ""


def main(stdin=None) -> int:
    t0 = time.monotonic()
    try:
        grezzo = (stdin if stdin is not None else sys.stdin).read()
        try:
            payload = json.loads(grezzo)
        except ValueError as exc:
            print(f"hook_subagenti: payload non e' JSON ({exc}): nessuna scrittura", file=sys.stderr)
            return 0
        if not isinstance(payload, dict):
            print("hook_subagenti: payload non e' un oggetto JSON: nessuna scrittura", file=sys.stderr)
            return 0
        config = ROOT / "factory.config.yaml"
        if not abilitato(config):
            return 0  # spento: silenzio e nessuna scrittura
        evento, motivo = costruisci_evento(payload, ROOT.name)
        if evento is None:
            print(f"hook_subagenti: {motivo}: nessuna scrittura", file=sys.stderr)
            return 0
        # in-process: un secondo interprete costa piu' della scrittura (stesso lock, stessi exit code)
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        from record_inprocess import scrivi
        rc, out, err = scrivi(RECORD, json.dumps(evento), config, timeout=10)
        if rc != 0:
            print(f"hook_subagenti: record-event.py exit {rc}: "
                  f"{(err or out).strip()[:300]}", file=sys.stderr)
        ms = (time.monotonic() - t0) * 1000
        print(f"hook_subagenti: {evento['state']} {evento['task_id']} "
              f"parent={evento.get('parent_id', '')!r} latenza={ms:.0f}ms", file=sys.stderr)
    except Exception as exc:  # l'hook non blocca mai la sessione
        print(f"hook_subagenti: errore assorbito: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:  # noqa: BLE001
        print(f"hook_subagenti: errore assorbito: {exc!r}", file=sys.stderr)
    sys.exit(0)
