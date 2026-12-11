#!/usr/bin/env python3
"""Check that the Python code of `visual/` uses English identifiers and file names.

Reads every `visual/**/*.py` (a green result on zero files is a failure: the number of files and of
identifiers read is always printed) and flags:

* an identifier that is an old (Italian) name listed in the "Old" column of `visual/NAMES.md`
  and is not a new name anywhere in that file;
* an identifier with a word of the closed list `ITALIAN_WORDS` (split on `_` and camel case);
* a file or directory name with one of those words.

What is NOT read, on purpose:

* string literals, f-strings and comments: UI strings stay Italian (they are content, not code);
* `visual/static/`: the built frontend bundle (`dist/`); it holds no Python
  that this check is about, and it is excluded here so the exclusion is declared, not silent;
* `node_modules/` and `__pycache__/`.

Identifiers that are Italian but not ours to rename (names defined by other modules the plancia
imports: `voice.review`, `tools/lint`, `tools/analytics`) are listed in `ALLOWED`, each with its
reason. An entry that no longer matches anything fails the check ("stale"), so the list cannot rot.

Usage: python3 tools/lint/check_visual_english.py [--root PATH]   (exit 0 clean, 1 findings)
"""
from __future__ import annotations

import argparse
import keyword
import re
import sys
import tokenize
from pathlib import Path

EXCLUDED_DIRS = ("visual/static/", "node_modules/", "__pycache__/")

# Closed list of Italian words common in the domain of the plancia (lowercase, whole words).
ITALIAN_WORDS = frozenset("""
abilitato accesso acceso aggiorna aggiornato ascolto attivo azione azioni cancella candidati candidato
cartella catalogo classe collettore collettori comando comandi composizione concorrenza conferma
conseguenza contorno coda conta conteggio costruisci cosa dati dato descrizione direttiva direttive
dettaglio elenca errore esegui esito estrattore fatti fatto fonte fonti flusso flussi
grafo gravita guasto guasti impronta invia lettura letture leggi mappa metodo motivo nodo nodi nome
nomi osservatore pannello pannelli parole percorso periodo piano plancia principale radice
raggruppamento ragione registra registro regola regole reparto reparti rilievi rilievo rifiutata
rifiutato risposta rispondi rotta rotte scrittore scrivi scrittura sessione sessioni soglia spento
spenta spente stantio stantia stato stati tempi tempo testo titolo trascrizione turno ultimo valore
valori verbale verifica vuoto
""".split())

# (path relative to the root, identifier) -> reason. Each entry must match at least once.
ALLOWED: dict[tuple[str, str], str] = {
    ("visual/graph.py", "costruisci"): "method of tools/graph (`library.costruisci`), not ours",
    ("visual/findings_actions.py", "cancella"): "module voice.review.cancella",
    ("visual/findings_actions.py", "direttive"): "module voice.review.direttive",
    ("visual/findings_actions.py", "estrattore"): "module voice.review.estrattore",
    ("visual/findings_actions.py", "percorso_stato"): "function voice.review.estrattore.percorso_stato",
    ("visual/findings_actions.py", "esegui"): "function voice.review.direttive.esegui",
    ("visual/findings_actions.py", "file_della_sessione"): "function voice.review.cancella.file_della_sessione",
    ("visual/api/findings.py", "direttive"): "module voice.review.direttive",
    ("visual/api/findings.py", "DirettivaRifiutata"): "exception voice.review.direttive.DirettivaRifiutata",
    ("visual/collectors/running_subagents.py", "radice_principale"): "method of the analytics reader module",
    ("visual/collectors/running_subagents.py", "abilitato"): "function of the analytics subagent hook module",
    ("visual/collectors/running_subagents.py", "leggi_meta"): "function of the analytics reader module",
    ("visual/collectors/running_subagents.py", "tempi"): "function of the analytics reader module",
    ("visual/collectors/running_subagents.py", "letture"): "function of the analytics reader module",
    ("visual/collectors/departments.py", "REPARTI"): "constant of tools/lint/check-agent-reparto.py",
    ("visual/collectors/departments.py", "frontmatter_da_testo"): "function of tools/lint/lint_comune.py",
}


def old_names(names_md: Path) -> set[str]:
    """Identifiers of the "Old" column of NAMES.md that no "New" column uses again."""
    old: set[str] = set()
    new: set[str] = set()
    ident = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    for line in names_md.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 2 or set(cells[0]) <= set("-"):
            continue
        for cell, bucket in zip(cells, (old, new)):
            # parentheticals that describe what stayed as it was, and `module`: labels of a row
            cell = re.sub(r"\([^()]*(?:unchanged|served|config key)[^()]*\)", " ", cell)
            cell = re.sub(r"`[^`]+`:", " ", cell)
            cell = re.sub(r"\bin `[^`]+`", " ", cell)             # "... in `source_file`": context, not a name
            cell = re.sub(r"`?\w+(?:/[\w.*]+)+`?", " ", cell)    # paths such as `tools/graph`
            for code in re.findall(r"`([^`]+)`", cell):
                code = re.sub(r"\S+\.py\b", " ", code)      # file names are checked as file names
                bucket.update(ident.findall(code))
    drop = new | set(keyword.kwlist) | {"None", "True", "False", "str", "int", "self", "Old", "New"}
    # only names that are not plain English words can be flagged by exact match without false positives
    return {n for n in old - drop if len(n) > 2}


def words(name: str) -> set[str]:
    parts = [p for chunk in name.split("_") for p in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", chunk)]
    return {p.lower() for p in parts}


def iter_files(root: Path) -> list[Path]:
    found = []
    for p in sorted((root / "visual").rglob("*.py")):
        rel = p.relative_to(root).as_posix()
        if any(rel.startswith(e) or f"/{e}" in f"/{rel}" for e in EXCLUDED_DIRS):
            continue
        found.append(p)
    return found


def check(root: Path) -> tuple[list[str], int, int]:
    names_md = root / "visual" / "NAMES.md"
    old = old_names(names_md)
    files = iter_files(root)
    findings: list[str] = []
    used: set[tuple[str, str]] = set()
    identifiers = 0
    for p in files:
        rel = p.relative_to(root).as_posix()
        for part in [*p.relative_to(root).parts[:-1], p.stem]:
            if part not in ("visual",) and words(part) & ITALIAN_WORDS:
                findings.append(f"{rel}: Italian file or directory name `{part}`")
        with p.open("rb") as handle:
            for tok in tokenize.tokenize(handle.readline):
                if tok.type != tokenize.NAME or keyword.iskeyword(tok.string):
                    continue
                identifiers += 1
                name = tok.string
                if name in old or words(name) & ITALIAN_WORDS:
                    if (rel, name) in ALLOWED:
                        used.add((rel, name))
                        continue
                    kind = "old name of NAMES.md" if name in old else "Italian word"
                    findings.append(f"{rel}:{tok.start[0]}: `{name}` ({kind})")
    for key in ALLOWED:
        if key not in used:
            findings.append(f"stale allowlist entry {key[0]} `{key[1]}`: it no longer matches anything")
    return findings, len(files), identifiers


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = ap.parse_args(argv)
    findings, n_files, n_ids = check(args.root)
    print(f"visual english check: {n_files} files, {n_ids} identifiers read "
          f"(excluded: {', '.join(EXCLUDED_DIRS)})")
    if n_files == 0 or n_ids == 0:
        print("ERROR: nothing read, the check cannot be green on empty input")
        return 1
    for f in findings:
        print("  " + f)
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    try:  # Windows cp1252 console (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:  # script copied alone (tests, snapshots): no lint_comune next to it
        pass
    sys.exit(main())
