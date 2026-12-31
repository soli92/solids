#!/usr/bin/env python3
"""On-demand observer of the remote kanban state (EP-064 US-266 TSK-635).

It answers two questions, not one:

  1. What the others did that you do not see  — `status:` transitions in the TSK
     present on the remote and absent from your checkout.
  2. What you did that the others do not see  — your kanban changes not yet
     pushed. This is the half that prevents the collision: it makes the author's
     own silence visible.

What it does NOT do, by contract (US-266 AC7): it does not prevent double taking, does not
resolve the contention, does not guarantee any latency. It shows the state *as of the last push*, and
declares how old it is. An observer that does not declare its own staleness
reintroduces the "falsely fresh" board.

It is not a daemon (AC1): the continuous watcher form was discarded for the activation
gap — nobody keeps it on. It must be invoked, or grafted onto an action the user
performs anyway (TSK-636).

Absolutely read-only (AC4): it runs `git fetch` and reads. Never `push`, never `pull`, never
a write in `management/kanban/`.

Usage:
    python3 tools/kanban-observer/kanban-observe.py [--json] [--no-fetch] [<root>]
Exit: 0 always, except for a usage error. The absence of network is not a failure.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import re
import subprocess
import sys

KANBAN = "management/kanban"
STATUS_RE = re.compile(r"^[+-]status:\s*(\S+)", re.M)
TSK_PATH_RE = re.compile(r"(TSK-\d+)\.md$")


def git(root: pathlib.Path, *args: str, timeout: int = 30):
    """Run git and return (ok, stdout). Never raises: the absence of network is an outcome."""
    try:
        r = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace"
        )
        return r.returncode == 0, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return False, ""


def upstream(root: pathlib.Path) -> str | None:
    ok, out = git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    return out if ok and out else None


def transitions(root: pathlib.Path, rev_range: str) -> list[dict]:
    """`status:` transitions on the TSK in the range, most recent first."""
    ok, out = git(
        root, "log", rev_range, "--no-merges",
        "--format=%x00%H%x1f%an%x1f%aI%x1f%s", "--unified=0", "-p", "--", KANBAN,
    )
    if not ok or not out:
        return []
    found = []
    for block in out.split("\x00"):
        if not block.strip():
            continue
        header, _, body = block.partition("\n")
        parts = header.split("\x1f")
        if len(parts) < 4:
            continue
        sha, author, when, subject = parts[0][:8], parts[1], parts[2], parts[3]
        for chunk in body.split("diff --git ")[1:]:
            first = chunk.split("\n", 1)[0]
            m = TSK_PATH_RE.search(first.split(" b/")[-1].strip())
            if not m:
                continue
            states = STATUS_RE.findall(chunk)
            # -old then +new: it matters only if the status really changes
            old = [s for s, line in zip(states, STATUS_RE.finditer(chunk)) if line.group(0).startswith("-")]
            new = [s for s, line in zip(states, STATUS_RE.finditer(chunk)) if line.group(0).startswith("+")]
            if not new:
                continue
            found.append({
                "tsk": m.group(1), "da": (old or ["(nuovo)"])[0], "a": new[0],
                "autore": author, "quando": when, "commit": sha, "subject": subject,
            })
    return found


def local_unpushed(root: pathlib.Path) -> dict:
    """What the others cannot see of you: uncommitted + committed but not pushed."""
    ok, out = git(root, "status", "--porcelain", "--", KANBAN)
    # porcelain v1 is `XY<space>PATH`, but a rename is `R  old -> new` and a
    # staged+dirty state may have two letters: slicing at a fixed index is wrong.
    dirty = ([l[2:].strip() for l in out.splitlines() if l.strip()] if ok else [])
    ahead = []
    if upstream(root):
        ok2, out2 = git(root, "log", "@{u}..HEAD", "--format=%h %s", "--", KANBAN)
        if ok2 and out2:
            ahead = out2.splitlines()
    return {"non_committato": dirty, "committato_non_pushato": ahead}


def age(iso: str | None) -> str:
    if not iso:
        return "sconosciuta"
    try:
        ts = _dt.datetime.fromisoformat(iso)
    except ValueError:
        return "sconosciuta"
    delta = _dt.datetime.now(_dt.timezone.utc) - ts.astimezone(_dt.timezone.utc)
    mins = int(delta.total_seconds() // 60)
    if mins < 1:
        return "meno di un minuto"
    if mins < 60:
        return f"{mins} min"
    if mins < 60 * 24:
        return f"{mins // 60} h {mins % 60} min"
    return f"{mins // (60 * 24)} giorni"


def observe(root: pathlib.Path, do_fetch: bool = True) -> dict:
    res: dict = {
        "fetch": None, "upstream": None, "staleness": None,
        "dagli_altri": [], "tuo_silenzio": {}, "note": [],
    }
    if not (root / ".git").exists():
        res["note"].append("non e' un repo git: nessuna osservazione possibile")
        return res

    up = upstream(root)
    res["upstream"] = up
    if up is None:
        res["note"].append(
            "il branch corrente non ha un upstream: non esiste un «remoto» da osservare"
        )
        res["tuo_silenzio"] = local_unpushed(root)
        return res

    if do_fetch:
        ok, _ = git(root, "fetch", "--quiet", timeout=60)
        res["fetch"] = "ok" if ok else "non riuscito"
        if not ok:
            res["note"].append(
                "fetch non riuscito (rete assente o remote irraggiungibile): "
                "lo stato mostrato e' quello dell'ultimo fetch riuscito, non quello attuale"
            )
    else:
        res["fetch"] = "saltato (--no-fetch)"
        res["note"].append("fetch saltato: lo stato puo' essere piu' vecchio di quanto sembri")

    res["dagli_altri"] = transitions(root, f"HEAD..{up}")
    res["tuo_silenzio"] = local_unpushed(root)

    ok, out = git(root, "log", "-1", "--format=%aI", up)
    res["staleness"] = {"ultimo_commit_remoto": out if ok and out else None}
    res["staleness"]["eta"] = age(out if ok and out else None)
    return res


def render(res: dict) -> str:
    L = []
    W = 78
    L.append("=" * W)
    L.append("OSSERVATORE KANBAN — stato all'ultimo push, non in tempo reale")
    L.append("=" * W)

    st = res.get("staleness") or {}
    up = res.get("upstream")
    if up:
        L.append(f"remoto osservato : {up}   (fetch: {res.get('fetch')})")
        L.append(f"eta' del dato    : {st.get('eta', 'sconosciuta')} "
                 f"dall'ultimo commit remoto sul kanban")
    L.append("")

    others = res.get("dagli_altri") or []
    L.append(f"-- DAGLI ALTRI, che tu non vedi ancora ({len(others)}) " + "-" * 24)
    if not others:
        L.append("   nessuna transizione di status sul remoto che non hai gia'.")
    for e in others[:20]:
        L.append(f"   {e['tsk']}: {e['da']} -> {e['a']}   [{e['autore']}, "
                 f"{age(e['quando'])} fa, {e['commit']}]")
    if len(others) > 20:
        L.append(f"   ... e altre {len(others) - 20}")
    L.append("")

    mio = res.get("tuo_silenzio") or {}
    nc, cnp = mio.get("non_committato") or [], mio.get("committato_non_pushato") or []
    L.append(f"-- IL TUO SILENZIO, che gli altri non vedono ({len(nc) + len(cnp)}) " + "-" * 14)
    if not nc and not cnp:
        L.append("   niente: quello che hai fatto sul kanban e' visibile a tutti.")
    for f in nc[:12]:
        L.append(f"   non committato      : {f}")
    for c in cnp[:12]:
        L.append(f"   committato non push.: {c}")
    if nc or cnp:
        L.append("   ^ finche' non pushi, per gli altri questi task sono come li hanno")
        L.append("     lasciati: e' la finestra in cui puo' nascere una doppia presa.")
    L.append("")

    for n in res.get("note") or []:
        L.append(f"   nota: {n}")
    if res.get("note"):
        L.append("")

    L.append("-- COSA QUESTO STRUMENTO NON FA " + "-" * 45)
    L.append("   Non impedisce la doppia presa, non risolve la contesa e non garantisce")
    L.append("   alcuna latenza. Mostra lo stato all'ultimo push e ne dichiara l'eta'.")
    L.append("   Per non collidere: `assignee:` in pianificazione (EP-064 US-253).")
    L.append("=" * W)
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="Osservatore on-demand dello stato kanban remoto")
    ap.add_argument("root", nargs="?", default=".", help="repo root (default: .)")
    ap.add_argument("--json", action="store_true", help="output machine-readable")
    ap.add_argument("--no-fetch", action="store_true", help="do not contact the remote")
    args = ap.parse_args()

    res = observe(pathlib.Path(args.root).resolve(), do_fetch=not args.no_fetch)
    print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
