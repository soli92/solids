#!/usr/bin/env python3
"""Egress barrier of the private wiki: refuse a commit whose staged diff carries a private signature.

Pre-commit step (`install_factory_hooks.py`, after the secrets guard):
    python3 tools/private_wiki/egress_guard.py --hook --root "$ROOT"

What is scanned: the WHOLE `git diff --cached` (every file, not only `wiki/` and `management/`):
the added lines of added, copied, modified and renamed files, and the new path of each of them. Deleted
lines and deletions are not scanned (nothing leaves). Binary files: only the path. Signatures and the
matching rules come only from `signatures.py`; the config block only from `config.py`.

Outcomes and exit codes (without `--hook`):
    off               0  `private_wiki` disabled (configured or forced by the profile): silent no-op,
                         the private path is never read
    PASS              0  signatures present, none in the staged diff
    VUOTO             0  the private folder exists but yields zero signatures: WARN, commit allowed
    FAIL              1  at least one signature in the staged diff
    config error      2  malformed `private_wiki` block or unreadable factory.config.yaml
    NON_VERIFICABILE  3  enabled, but the private folder is missing or unreadable, or git does not
                         answer: nothing was verified
With `--hook` the exit is 1 when the commit is refused, 0 otherwise:
    FAIL, NON_VERIFICABILE  refused with `egress_guard.mode: block` (fail-closed); with `mode: warn`
                            (profile `custom` only) a warning and the commit goes through
    config error            always refused: with a malformed block nobody knows whether the private
                            wiki is on, and fail-closed is the rule. PyYAML missing counts as a config
                            error when factory.config.yaml has a `private_wiki:` block; without the
                            block the barrier is off and PyYAML is not needed
    internal error          refused, printing only the exception type (a message could quote a term)

The refusal message carries ONLY `file:line` and the signature index, never the term nor the diff
line: the output of a refusal ends up pasted into tasks and logs. A file path that contains a
signature (even without word boundaries) is not printed either: it becomes `file in stage n.K`, K being
its position in `git diff --cached --name-only`. The operator maps an index back to its term locally,
with `python3 tools/private_wiki/signatures.py --show N`.

Nothing is written to disk: no report, cache or log. CI does not run it (it has no signatures, and the
master keeps the private wiki off).

What it does NOT guarantee (ADR-EP131-001): it finds strings, not meaning (paraphrase, an abbreviated
name or a reworded figure pass); `git commit --no-verify` and `core.hooksPath` bypass it without a
trace; the commit message is not scanned (pre-commit does not see it); a term wrapped across two lines
is not found.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

sys.dont_write_bytecode = True   # the hook leaves nothing behind, not even __pycache__

_TOOLS = Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

from private_wiki import config as pwconfig  # noqa: E402
from private_wiki import signatures as sigmod  # noqa: E402

OFF = "OFF"
PASS = "PASS"
FAIL = "FAIL"
VUOTO = sigmod.VUOTO
NON_VERIFICABILE = sigmod.NON_VERIFICABILE
CONFIG_ERROR = "CONFIG_ERROR"
EXIT_CODES = {OFF: 0, PASS: 0, VUOTO: 0, FAIL: 1, CONFIG_ERROR: 2, NON_VERIFICABILE: 3}

TAG = "[private_wiki]"
MAX_LISTED = 50
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_BLOCK_RE = re.compile(r"(?m)^private_wiki\s*:")
_OFF_HINT = "Per disattivare la barriera: `private_wiki.enabled: false` in factory.config.yaml."
_SHOW_HINT = ("Termine della firma N, solo sul tuo terminale: "
              "python3 tools/private_wiki/signatures.py --show N (output privato).")


@dataclass(frozen=True)
class Hit:
    label: str        # a repo path, or `file in stage n.K` when the path itself carries a signature
    line: int         # 0 = the signature is in the path
    index: int        # 1-based signature index


@dataclass
class Result:
    outcome: str
    hits: List[Hit] = field(default_factory=list)
    reason: str = ""          # never contains a term
    mode: str = "block"
    files: int = 0
    signatures: int = 0


class GitError(RuntimeError):
    pass


def _git(root: Path, *args: str) -> bytes:
    try:
        out = subprocess.run(["git", "-c", "core.quotepath=false", "-C", str(root), *args],
                             capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        raise GitError(type(exc).__name__) from None
    if out.returncode != 0:
        raise GitError(f"git {args[0]} exit {out.returncode}")
    return out.stdout


def _unquote(path: str) -> str:
    """Undo git's C-style quoting of a path (`"a\\tb"`, octal escapes for non-printable bytes)."""
    if not (len(path) >= 2 and path[0] == path[-1] == '"'):
        return path
    body, out, i = path[1:-1], bytearray(), 0
    simple = {"n": b"\n", "t": b"\t", '"': b'"', "\\": b"\\", "a": b"\a", "b": b"\b",
              "f": b"\f", "r": b"\r", "v": b"\v"}
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            if nxt in simple:
                out += simple[nxt]
                i += 2
                continue
            if body[i + 1:i + 4].isdigit():
                out.append(int(body[i + 1:i + 4], 8) & 0xFF)
                i += 4
                continue
        out += c.encode("utf-8")
        i += 1
    return out.decode("utf-8", "replace")


def staged_paths(root: Path) -> List[str]:
    """New paths of added, copied, modified and renamed files in the index, in git's order."""
    raw = _git(root, "diff", "--cached", "--name-only", "-z", "-M", "--diff-filter=ACMR")
    return [p for p in raw.decode("utf-8", "replace").split("\0") if p]


def added_lines(root: Path) -> Iterator[Tuple[str, int, str]]:
    """(path, new line number, text) for every added line of the staged diff."""
    raw = _git(root, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--no-textconv",
               "-M", "--diff-filter=ACMR", "--src-prefix=a/", "--dst-prefix=b/")
    path: Optional[str] = None
    in_header = False
    lineno = 0
    for line in raw.decode("utf-8", "replace").split("\n"):
        if line.startswith("diff --git "):
            in_header, path = True, None
            continue
        if in_header:
            if line.startswith("+++ "):
                target = _unquote(line[4:].rstrip("\t"))
                path = target[2:] if target.startswith("b/") else None
            m = _HUNK_RE.match(line)
            if m:
                in_header, lineno = False, int(m.group(1))
            continue
        m = _HUNK_RE.match(line)
        if m:
            lineno = int(m.group(1))
            continue
        if line.startswith("+"):
            if path is not None:
                yield path, lineno, line[1:]
            lineno += 1
        elif line.startswith(" "):
            lineno += 1


def scan(root: Path, terms) -> Tuple[List[Hit], int]:
    """Signature hits in the staged diff, and the number of staged files looked at."""
    matcher = sigmod.Matcher(terms)
    paths = staged_paths(root)
    position = {p: i + 1 for i, p in enumerate(paths)}
    # a path is printed only if no signature occurs in it at all, boundaries or not
    redacted = {p for p in paths if any(t in sigmod.normalize(p) for t in terms)}

    def label(p: str) -> str:
        return f"file in stage n.{position.get(p, 0)}" if p in redacted else p

    hits: List[Hit] = []
    for p in paths:
        for idx in matcher.find(p):
            hits.append(Hit(label(p), 0, idx))
    for p, lineno, text in added_lines(root):
        for idx in matcher.find(text):
            hits.append(Hit(label(p), lineno, idx))
    return hits, len(paths)


def _config_or_error(root: Path):
    """(config, None) or (None, reason). The block is read only by config.py."""
    try:
        return pwconfig.load(root), None
    except ImportError:
        cfg_file = root / "factory.config.yaml"
        try:
            text = cfg_file.read_text(encoding="utf-8") if cfg_file.is_file() else ""
        except (OSError, ValueError):
            return None, "factory.config.yaml illeggibile"
        if not _BLOCK_RE.search(text):
            return pwconfig.from_block(None, root), None
        return None, "PyYAML mancante: il blocco `private_wiki` non si puo' leggere"
    except pwconfig.ProfileError as exc:
        return None, str(exc)
    except Exception as exc:  # YAML syntax error and the like
        return None, f"factory.config.yaml non leggibile ({type(exc).__name__})"


def evaluate(root: Path) -> Result:
    cfg, err = _config_or_error(root)
    if err is not None:
        return Result(CONFIG_ERROR, reason=err)
    if not cfg.enabled:
        return Result(OFF)
    mode = cfg.egress_mode
    try:
        sig = sigmod.load(cfg)
    except pwconfig.ProfileError as exc:   # e.g. a factory_id not usable in a path
        return Result(CONFIG_ERROR, reason=str(exc), mode=mode)
    if sig.outcome == sigmod.NON_VERIFICABILE:
        return Result(NON_VERIFICABILE, reason=sig.reason, mode=mode)
    if sig.outcome == sigmod.VUOTO:
        return Result(VUOTO, reason=sig.reason, mode=mode)
    try:
        hits, files = scan(root, sig.terms)
    except GitError as exc:
        return Result(NON_VERIFICABILE, reason=f"diff in staging non leggibile ({exc})", mode=mode,
                      signatures=len(sig.terms))
    return Result(FAIL if hits else PASS, hits=hits, mode=mode, files=files,
                  signatures=len(sig.terms))


def _listing(hits: List[Hit]) -> List[str]:
    out = []
    for h in hits[:MAX_LISTED]:
        where = f"{h.label} (nome del file)" if h.line == 0 else f"{h.label}:{h.line}"
        out.append(f"  {where}  firma #{h.index}")
    if len(hits) > MAX_LISTED:
        out.append(f"  ... altre {len(hits) - MAX_LISTED} occorrenze")
    return out


def report(res: Result, hook: bool) -> Tuple[List[str], bool]:
    """(lines for stderr, refused). Lines carry file:line and indices only."""
    warn = res.mode == "warn"
    if res.outcome == OFF:
        return [], False
    if res.outcome == CONFIG_ERROR:
        return [f"{TAG} errore di config: {res.reason}.",
                f"{TAG} Commit rifiutato (fail-closed): con il blocco malformato non si sa se la wiki "
                "privata e' accesa. Verifica: python3 tools/private_wiki/config.py"], hook
    if res.outcome == VUOTO:
        return [f"{TAG} WARN: {res.reason}; nessuna verifica di contenuto, commit ammesso."], False
    if res.outcome == PASS:
        return [f"{TAG} PASS: nessuna delle {res.signatures} firme nei {res.files} file in stage."], False
    if res.outcome == NON_VERIFICABILE:
        head = f"{TAG} NON_VERIFICABILE: {res.reason}; nessuna verifica e' avvenuta."
        if warn:
            return [head, f"{TAG} egress_guard.mode: warn — commit NON bloccato."], False
        return [head, f"{TAG} Commit rifiutato (fail-closed). {_OFF_HINT}",
                f"{TAG} Stato locale: python3 tools/private_wiki/signatures.py"], hook
    # FAIL
    n = len(res.hits)
    if warn:
        lines = [f"{TAG} AVVISO: {n} firme della wiki privata nel diff in staging "
                 "(egress_guard.mode: warn — commit NON bloccato):"]
        return lines + _listing(res.hits) + [f"{TAG} {_SHOW_HINT}"], False
    lines = [f"{TAG} Commit rifiutato: {n} firme della wiki privata nel diff in staging "
             "(il termine e la riga non si mostrano):"]
    return lines + _listing(res.hits) + [
        f"{TAG} {_SHOW_HINT}",
        f"{TAG} Togli le firme dai file in stage e riprova. La barriera previene solo nel percorso "
        "cooperativo: --no-verify la aggira senza traccia.",
    ], hook


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="repo root")
    ap.add_argument("--hook", action="store_true",
                    help="pre-commit mode: exit 1 when the commit is refused, 0 otherwise")
    ap.add_argument("--staged", action="store_true", help="scan the index (the only mode; implied)")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        res = evaluate(root)
        lines, refused = report(res, args.hook)
    except Exception as exc:  # never a traceback: a message could quote a term
        print(f"{TAG} errore interno della barriera ({type(exc).__name__}); commit rifiutato "
              f"(fail-closed). {_OFF_HINT}", file=sys.stderr)
        return 1
    for line in lines:
        print(line, file=sys.stderr)
    if args.hook:
        return 1 if refused else 0
    return EXIT_CODES[res.outcome]


if __name__ == "__main__":
    sys.exit(main())
