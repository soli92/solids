#!/usr/bin/env python3
"""backfill_approved_at.py — ricostruisce `approved_at:` delle pagine approved dalla history git (EP-127, TSK-1337).

Script una tantum (decisione D3 del 2026-12-02). Per ogni pagina `status: approved` senza `approved_at:`
cerca il commit piu' recente che ha aggiunto la riga `status: approved` alla pagina (git log --follow -G,
poi verifica nella patch che la riga sia aggiunta, non tolta) e scrive la sua data d'autore come
`approved_at:`, subito dopo `status:`. Nessun altro campo, mai il corpo.

Se git non trova il commit (pagina mai committata, history troncata, riga entrata in un'altra forma),
la pagina resta senza campo e il check 4bq continua a segnalarla come INFO: e' l'esito previsto, non
un errore.

Uso:
  python3 tools/wiki/backfill_approved_at.py              # dry-run: cosa scriverebbe
  python3 tools/wiki/backfill_approved_at.py --applica    # scrive (atomico), non committa
  opzioni: --root <factory>, --json
Exit: 0 sempre (anche con pagine senza data trovabile); 2 se git non e' disponibile. Solo stdlib + git.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FM = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", re.S)
RIGA_APPROVED = re.compile(r"^\+status:[ \t]*[\"']?approved[\"']?[ \t]*$", re.M)


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)


def approvate_senza_data(root: Path) -> list[Path]:
    out = []
    for p in sorted((root / "wiki").rglob("*.md")):
        m = FM.match(p.read_text(encoding="utf-8", errors="replace"))
        if not m:
            continue
        fm = m.group(1)
        if re.search(r"^status:[ \t]*[\"']?approved[\"']?[ \t]*$", fm, re.M) and not re.search(r"^approved_at:", fm, re.M):
            out.append(p)
    return out


def data_approvazione(root: Path, rel: str) -> tuple[str | None, str]:
    r = git(root, "log", "--follow", "--format=%H %aI", "-G", r"^status:[[:space:]]*.?approved", "--", rel)
    if r.returncode != 0:
        return None, "git log fallito: %s" % r.stderr.strip()[:120]
    for riga in r.stdout.splitlines():
        sha, data = riga.split(" ", 1)
        patch = git(root, "show", "--format=", "--follow", sha, "--", rel).stdout or \
            git(root, "show", "--format=", sha).stdout
        if RIGA_APPROVED.search(patch):
            return data.strip(), "commit %s" % sha[:8]
    return None, "nessun commit aggiunge `status: approved`"


def scrivi(path: Path, data: str) -> None:
    testo = path.read_text(encoding="utf-8")
    m = FM.match(testo)
    fm = m.group(1)
    nuovo_fm = re.sub(r"^(status:.*)$", r"\1\napproved_at: %s" % data, fm, count=1, flags=re.M)
    nuovo = testo[:m.start(1)] + nuovo_fm + testo[m.end(1):]
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(nuovo)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--applica", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if git(root, "rev-parse", "--git-dir").returncode != 0:
        print("git non disponibile o %s non e' un repository" % root, file=sys.stderr)
        return 2
    esiti = []
    for p in approvate_senza_data(root):
        rel = p.relative_to(root).as_posix()
        data, motivo = data_approvazione(root, rel)
        esiti.append({"path": rel, "approved_at": data, "motivo": motivo})
        if data and a.applica:
            scrivi(p, data)
    trovate = sum(1 for e in esiti if e["approved_at"])
    if a.json:
        print(json.dumps({"applicato": a.applica, "pagine": len(esiti), "con_data": trovate, "esiti": esiti},
                         ensure_ascii=False, indent=2))
    else:
        for e in esiti:
            print("%-70s %s  (%s)" % (e["path"], e["approved_at"] or "—", e["motivo"]))
        print("%d pagine approved senza approved_at: %d con data dalla history, %d senza. %s"
              % (len(esiti), trovate, len(esiti) - trovate, "Scritte." if a.applica else "Dry-run: nessuna scrittura."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
