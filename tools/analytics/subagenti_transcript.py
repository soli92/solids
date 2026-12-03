#!/usr/bin/env python3
"""subagenti_transcript.py — eventi dei sub-agenti ricavati dai transcript, non dagli hook (TSK-1259).

Perche': il client VS Code non invoca gli hook SubagentStart/SubagentStop (misura di TSK-1244: 55
eventi prima e dopo un sub-agente vero). I transcript invece ci sono sempre:

    ~/.claude/projects/<slug>/<sessione>.jsonl
    ~/.claude/projects/<slug>/<sessione>/subagents/agent-<id>.jsonl      <- il sub-agente
    ~/.claude/projects/<slug>/<sessione>/subagents/agent-<id>.meta.json  <- agentType, finished

Il cammino e' quello di `harvest-session-tokens.py` (`transcripts_dir`, `collect_jsonl_files`), lo
schema dell'evento quello di `hook_subagenti.costruisci_evento`, la scrittura passa da
`record-event.py` (PII, lock, idempotenza): qui non si ridefinisce niente di questo.

Per ogni sub-agente:
  - `sub_agent_dispatched` al primo `timestamp` del suo transcript;
  - `finished` all'ultimo `timestamp`, solo se il meta dice `finished: true`, con il percorso di
    lettura (TSK-1261): `extras.wiki_page` (pagine della wiki lette, in ordine, senza ripetizioni) ed
    `extras.letture` (ogni lettura: pagina e ora). Le pagine stanno sulla fine e non sul lancio perche'
    l'hash di idempotenza non permette di aggiornare un evento gia' scritto.
I tempi vengono dal transcript, non dall'orologio: rileggere gli stessi file da' gli stessi
`(task_id, state, ts)`, quindi lo stesso hash di idempotenza di record-event.py, e nessun duplicato.

RISERVATEZZA (US-469): del transcript si leggono SOLO `timestamp` e, dei blocchi `tool_use` di
Read/Grep/Glob, SOLO il nome dello strumento e il percorso (`file_path`/`path`); dal meta SOLO
`agentType`, `finished` e `model`. Mai il testo di prompt, risposte, pensiero o risultati degli
strumenti, mai `description`. Un percorso entra solo se e' una pagina che esiste nella wiki della
radice: un percorso qualunque non esce. Il test `test_subagenti_transcript.py` fallisce se un testo
vi finisce.

Interruttore: lo stesso dell'hook, `analytics.subagent_hook.enabled` (fonte diversa, stessi eventi).

Uso:
  python3 tools/analytics/subagenti_transcript.py [--sessione <file.jsonl>] [--ore 24] [--dry-run]
Senza --sessione legge le sessioni del progetto modificate nelle ultime --ore.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORD = HERE / "record-event.py"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from record_inprocess import scrivi  # noqa: E402


def _modulo(nome: str, file: str):
    spec = importlib.util.spec_from_file_location(nome, HERE / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


harvest = _modulo("harvest_session_tokens", "harvest-session-tokens.py")
hook = _modulo("hook_subagenti", "hook_subagenti.py")


def radice_principale() -> Path:
    """La radice del checkout principale anche da un worktree: le sessioni girano li'."""
    try:
        common = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--path-format=absolute",
                                 "--git-common-dir"], capture_output=True, text=True, timeout=30).stdout.strip()
        if common:
            return Path(common).parent
    except (OSError, subprocess.SubprocessError):
        pass
    return HERE.parent.parent


def _iso_z(ts: str) -> str:
    """Il `timestamp` del transcript (ISO, 'Z') nella forma dell'hook: millisecondi e 'Z'."""
    d = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _timestamp(riga: bytes) -> str | None:
    try:
        ts = json.loads(riga.decode("utf-8", errors="replace")).get("timestamp")
    except (ValueError, AttributeError):
        return None
    return ts if isinstance(ts, str) and ts else None


_BLOCCO = 64 * 1024


def tempi(percorso: Path) -> tuple[str | None, str | None]:
    """Primo e ultimo `timestamp` del transcript. Nessun altro campo viene letto.

    Il primo si cerca dall'inizio, l'ultimo dal fondo (`seek` a blocchi): un transcript lungo non si
    percorre per intero.
    """
    primo = ultimo = None
    with open(percorso, "rb") as f:
        for riga in f:
            primo = _timestamp(riga)
            if primo:
                break
        if not primo:
            return None, None
        pos = f.seek(0, 2)
        resto = b""
        while pos > 0 and not ultimo:
            passo = min(_BLOCCO, pos)
            pos -= passo
            f.seek(pos)
            righe = (f.read(passo) + resto).split(b"\n")
            # la prima riga e' completa solo se il blocco arriva all'inizio del file
            resto = righe.pop(0) if pos > 0 else b""
            for riga in reversed(righe):
                ultimo = _timestamp(riga)
                if ultimo:
                    break
        return primo, ultimo


STRUMENTI_DI_LETTURA = {"Read": ("file_path",), "Grep": ("path",), "Glob": ("path",)}


def _relativa(percorso: str) -> str | None:
    """`wiki/<...>.md` se il percorso ha la forma di una pagina della wiki, senza guardare il disco."""
    if not isinstance(percorso, str) or not percorso.endswith(".md"):
        return None
    norm = percorso.replace("\\", "/")
    i = norm.rfind("/wiki/")
    rel = norm[i + 1:] if i >= 0 else (norm if norm.startswith("wiki/") else None)
    if not rel or ".." in rel.split("/"):
        return None
    return rel


def pagina_della_wiki(percorso: str, radice: Path) -> str | None:
    """`wiki/<...>.md` se il percorso indica una pagina che esiste nella wiki della radice, altrimenti None.

    Si prende la parte da `wiki/` in poi, cosi' vale anche una lettura fatta da un worktree; l'esistenza
    nella wiki della radice esclude le wiki di altri repo e i percorsi che non sono pagine.
    """
    rel = _relativa(percorso)
    return rel if rel and (radice / rel).is_file() else None


#: Memoria del processo: transcript -> (offset letto, primi byte, candidati `(pagina, ts)`). Il transcript
#: cresce in coda: si rilegge solo cio' che e' stato aggiunto; un file piu' corto o con un altro inizio
#: si rilegge da capo. L'esistenza della pagina si verifica a ogni chiamata, non e' in memoria.
_LETTURE: dict[str, tuple[int, bytes, list[tuple[str, str]]]] = {}
_LETTURE_LOCK = threading.Lock()


def _candidate(riga: bytes) -> list[tuple[str, str]]:
    try:
        e = json.loads(riga.decode("utf-8", errors="replace"))
    except ValueError:
        return []
    if not isinstance(e, dict):
        return []
    ts = e.get("timestamp")
    blocchi = (e.get("message") or {}).get("content") if isinstance(e.get("message"), dict) else None
    if not isinstance(ts, str) or not isinstance(blocchi, list):
        return []
    out = []
    for b in blocchi:
        if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("name") not in STRUMENTI_DI_LETTURA:
            continue
        ingresso = b.get("input") if isinstance(b.get("input"), dict) else {}
        for campo in STRUMENTI_DI_LETTURA[b["name"]]:
            rel = _relativa(ingresso.get(campo))
            if rel:
                out.append((rel, _iso_z(ts)))
    return out


def letture(percorso: Path, radice: Path) -> list[dict]:
    """Le pagine della wiki lette dal sub-agente, in ordine, con l'ora: `[{pagina, ts}]`.

    Dei blocchi `tool_use` si guardano solo `name` e i campi di percorso di STRUMENTI_DI_LETTURA.
    Incrementale per offset: solo le righe complete aggiunte dall'ultima lettura si interpretano.
    """
    chiave = str(percorso)
    with _LETTURE_LOCK:
        offset, testa, cand = _LETTURE.get(chiave, (0, b"", []))
    with open(percorso, "rb") as f:
        dim = f.seek(0, 2)
        f.seek(0)
        inizio = f.read(64)
        if dim < offset or not inizio.startswith(testa):
            offset, cand = 0, []
        coda: list[tuple[str, str]] = []
        if dim > offset:
            f.seek(offset)
            nuove = list(cand)
            while True:
                riga = f.readline()
                if not riga:
                    break
                if not riga.endswith(b"\n"):
                    coda = _candidate(riga)   # ultima riga senza a capo: si conta, ma non si memorizza
                    break
                offset += len(riga)
                nuove += _candidate(riga)
            cand = nuove
        with _LETTURE_LOCK:
            _LETTURE[chiave] = (offset, inizio, cand)
    cand = cand + coda
    return [{"pagina": rel, "ts": ts} for rel, ts in cand if (radice / rel).is_file()]


def leggi_meta(percorso: Path) -> dict:
    """Dal meta solo agentType, finished, model: `description` e' testo di chi lancia, resta fuori."""
    try:
        m = json.loads(percorso.with_suffix("").with_suffix(".meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {"agentType": m.get("agentType"), "finished": m.get("finished") is True,
            "model": m.get("model") if isinstance(m.get("model"), str) else ""}


def eventi_della_sessione(transcript: Path, project_id: str, radice: Path | None = None) -> list[dict]:
    """Eventi di sub-agente di una sessione, nello schema dell'hook, con i tempi del transcript."""
    radice = radice or radice_principale()
    sessione = Path(transcript).stem
    out = []
    for percorso, scope in harvest.collect_jsonl_files(transcript):
        if scope != "subagent":
            continue
        agent_id = percorso.stem[len("agent-"):]
        meta = leggi_meta(percorso)
        inizio, fine = tempi(percorso)
        if not inizio:
            continue
        coppie = [("SubagentStart", inizio)] + ([("SubagentStop", fine)] if meta.get("finished") else [])
        for nome, ts in coppie:
            evento, _ = hook.costruisci_evento({"hook_event_name": nome, "agent_id": agent_id,
                                                "agent_type": meta.get("agentType") or "", "session_id": sessione},
                                               project_id)
            if evento is None:   # agentType vuoto: agente interno del harness, come per l'hook
                break
            evento["ts"] = _iso_z(ts)
            evento["model"] = meta.get("model") or ""
            if nome == "SubagentStop":
                lette = letture(percorso, radice)
                if lette:
                    pagine = list(dict.fromkeys(x["pagina"] for x in lette))
                    evento["extras"] = {"wiki_page": pagine, "letture": lette}
            out.append(evento)
    return out


def sessioni(cartella: Path, ore: float) -> list[Path]:
    limite = time.time() - ore * 3600
    return sorted(p for p in cartella.glob("*.jsonl") if p.stat().st_mtime >= limite)


def registra(eventi: list[dict], config: Path) -> dict:
    conti = {"scritti": 0, "gia_presenti": 0, "errori": 0}
    for e in eventi:
        rc, out, err = scrivi(RECORD, json.dumps(e), config, timeout=30)
        if rc != 0:
            conti["errori"] += 1
            print(f"subagenti_transcript: record-event exit {rc}: {(err or out).strip()[:200]}",
                  file=sys.stderr)
        elif "idempotent" in out or "già presente" in err:
            conti["gia_presenti"] += 1
        else:
            conti["scritti"] += 1
    return conti


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessione", help="transcript principale della sessione (<sessione>.jsonl)")
    ap.add_argument("--ore", type=float, default=24.0, help="sessioni modificate nelle ultime N ore")
    ap.add_argument("--dry-run", action="store_true", help="stampa gli eventi, non scrive")
    a = ap.parse_args(argv)
    radice = radice_principale()
    config = radice / "factory.config.yaml"
    if not hook.abilitato(config):
        print("subagenti_transcript: analytics.subagent_hook.enabled non e' true: nessuna lettura")
        return 0
    elenco = [Path(a.sessione)] if a.sessione else sessioni(harvest.transcripts_dir(radice), a.ore)
    eventi = [e for s in elenco for e in eventi_della_sessione(s, radice.name, radice)]
    if a.dry_run:
        for e in eventi:
            print(json.dumps(e, ensure_ascii=False))
        return 0
    conti = registra(eventi, config)
    print(json.dumps({"sessioni": len(elenco), "eventi": len(eventi), **conti}))
    return 0 if conti["errori"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
