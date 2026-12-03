"""Radici sintetiche per gli stati delle misure A8 e degli oracoli sulla build (EP-118 TSK-1125/1127).

Sulla plancia servita lo stato non si sceglie da un selettore in pagina (sarebbe ponteggio,
US-451 AC10): e' quello delle fonti con cui si avvia il server. Questo script costruisce una
radice per stato. Kanban, wiki, agenti e configurazione sono **copiati dalla factory reale**, in un repository git
con un solo commit (il grafo legge la storia), e uguali in tutti gli stati; cambia solo l'event store. Cosi' una differenza fra due stati si deve
allo stato, non al corpus.

| stato | event store |
|---|---|
| riposo | eventi conclusi, l'ultimo di 3 giorni fa; nessun agente in corso |
| wave | 5 sub-agenti lanciati negli ultimi minuti e non terminati, piu' 4 conclusi; in corso 6 (+1 la sessione principale) |
| worst | 12 sub-agenti in corso, 3 bloccati, 2 interrotti, 2 righe malformate; in corso 13 (+1 la sessione principale) |
| guasta | il file esiste ma nessuna riga e' leggibile: l'event store e' «non osservabile», mai 0 |

Uso:
    python3 tools/a11y/misure-a8/radici.py <cartella> [--stati riposo,wave,worst,guasta]
    python3 -m visual --force --root <cartella>/<stato> --port <porta>

Cosa NON da': la sessione. Il registro di lavoro vive in `~/.claude/projects/<slug del path>` e
una radice sintetica non ne ha uno: il compartimento sessione e' «non osservabile» (D6) e si
collauda dal checkout principale (TSK-1129). Gli istanti degli eventi sono relativi al momento in
cui lo script gira: si rigenera la radice subito prima di misurare.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COPIATI = ["factory.config.yaml", "management/kanban", "wiki", ".claude/agents",
           "tools/lint/check-agent-reparto.py", "tools/coordinamento", "raw/tech_stack.md"]
STATI = ("riposo", "wave", "worst", "guasta")

WAVE = ["lead-architect", "fe-dev", "be-dev", "ui-designer", "qa-dev"]
WORST = WAVE + ["docs-dev", "ux-ui-reviewer", "a11y-specialist", "estimation-analyst",
                "tavola-rotonda-moderatore", "wiki-keeper", "tpm"]
BLOCCATI = ["db-dev", "code-reviewer", "release-manager"]
INTERROTTI = ["wiki-lint", "product-manager"]


def _ts(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _evento(task: str, agente: str, stato: str, quando: datetime, padre: str | None = None,
            tipo: str = "sub-agent") -> dict:
    e = {"task_id": task, "project_id": "radice-sintetica", "actor_type": "agent",
         "actor_id": agente, "task_type": tipo, "state": stato, "ts": _ts(quando),
         "schema_version": "1.0"}
    if padre:
        e["parent_id"] = padre
    return e


def eventi(stato: str, ora: datetime) -> list[str]:
    """Le righe del file di eventi per uno stato (stringhe: `guasta` e `worst` hanno righe rotte)."""
    if stato == "guasta":
        return ['{"task_id": "troncato", "ts": "2026-11', "\x00\x00 non e' json", "{]"]
    radice = "session:sintetica:main"
    righe: list[dict] = []
    if stato == "riposo":
        base = ora - timedelta(days=3)
        for i, a in enumerate(["tpm", "lead-architect", "fe-dev", "qa-dev"]):
            t = f"TSK-S{i:02d}:{a}"
            righe += [_evento(t, a, "sub_agent_dispatched", base + timedelta(minutes=i * 7), radice),
                      _evento(t, a, "finished", base + timedelta(minutes=i * 7 + 5), radice)]
        return [json.dumps(r, ensure_ascii=False) for r in righe]
    in_corso = WAVE if stato == "wave" else WORST
    righe.append(_evento(radice, "claude-code:main", "started", ora - timedelta(minutes=40), tipo="session"))
    for i, a in enumerate(["tpm", "lead-architect", "docs-dev", "wiki-keeper"]):
        t = f"TSK-C{i:02d}:{a}"
        righe += [_evento(t, a, "sub_agent_dispatched", ora - timedelta(minutes=38 - i * 3), radice),
                  _evento(t, a, "finished", ora - timedelta(minutes=30 - i * 3), radice)]
    for i, a in enumerate(in_corso):
        righe.append(_evento(f"TSK-R{i:02d}:{a}", a, "sub_agent_dispatched",
                             ora - timedelta(minutes=14 - i, seconds=i * 7), radice))
    if stato == "worst":
        for i, a in enumerate(BLOCCATI):
            t = f"TSK-B{i:02d}:{a}"
            righe += [_evento(t, a, "sub_agent_dispatched", ora - timedelta(minutes=25 - i), radice),
                      _evento(t, a, "blocked", ora - timedelta(minutes=20 - i), radice)]
        for i, a in enumerate(INTERROTTI):
            t = f"TSK-I{i:02d}:{a}"
            righe += [_evento(t, a, "sub_agent_dispatched", ora - timedelta(minutes=19 - i), radice),
                      _evento(t, a, "aborted", ora - timedelta(minutes=17 - i), radice)]
    testo = [json.dumps(r, ensure_ascii=False) for r in sorted(righe, key=lambda r: r["ts"])]
    if stato == "worst":
        testo.insert(len(testo) // 2, '{"task_id": "riga-troncata", "ts": "2026-')
        testo.append("non e' una riga json")
    return testo


def costruisci(cartella: Path, stato: str, ora: datetime | None = None) -> Path:
    ora = ora or datetime.now(timezone.utc)
    radice = cartella / stato
    if radice.exists():
        shutil.rmtree(radice)
    for rel in COPIATI:
        sorgente, dest = ROOT / rel, radice / rel
        if not sorgente.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if sorgente.is_dir():
            shutil.copytree(sorgente, dest, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(sorgente, dest)
    store = radice / "analytics/events" / f"{ora:%Y-%m}.jsonl"
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text("\n".join(eventi(stato, ora)) + "\n", encoding="utf-8")
    # Il grafo della wiki legge la storia git (HEAD, citazioni): una radice senza repository e'
    # «non osservabile» per costruzione, e misurerebbe il guasto invece della mappa.
    git = ["git", "-c", "user.name=radice", "-c", "user.email=radice@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "init", "-q", "-b", "main"], cwd=radice, check=True)
    subprocess.run([*git, "add", "-A"], cwd=radice, check=True)
    subprocess.run([*git, "commit", "-q", "--no-verify", "-m", f"radice sintetica: {stato}"], cwd=radice, check=True)
    return radice


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cartella", type=Path)
    p.add_argument("--stati", default=",".join(STATI))
    a = p.parse_args()
    for s in a.stati.split(","):
        if s not in STATI:
            p.error(f"stato sconosciuto: {s}")
        print(costruisci(a.cartella, s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
