#!/usr/bin/env python3
"""Exact signatures of the operator's private wiki: the single source of the terms (EP-131).

Every tool that looks for private content in shared material (the pre-commit egress barrier first)
gets the terms only from `collect()` / `load()` and matches them only with `Matcher`. Nobody else
recomputes them, on the model of `tools/vcs/ai_policy.py`.

Sources, all under the private path (`private_wiki.path`, resolved by `config.py` only):

1. slug (file stem) of every `*.md` page;
2. title of every page: frontmatter `title:`, otherwise the first `# H1`;
3. `sensibile:` terms in the page frontmatter (a string or a list of strings);
4. lines of `<path>/signatures.txt` (one term per line; blank lines and `#` comments skipped).

Skipped while walking: every hidden folder (name starting with `.`, so `.git/` and `.search/`), and
`raw-private/` (raw material, not wiki pages). Hidden files are skipped too.

Matching rules (exact signatures only; shingles are a second-increment topic):

- case-insensitive (`str.casefold`): a leak often changes capitalisation, not spelling;
- whitespace-insensitive: runs of whitespace count as one space, in the term and in the text;
- word boundaries: an occurrence counts only if the characters right before and after it are not
  letters or digits (an underscore, a hyphen, a slash or a dot is a boundary). A term edge that is
  not alphanumeric needs no boundary on that side;
- one line at a time: a term wrapped across two lines is not found (declared limit).

False positives switch the barrier off in practice (an operator who gets legitimate commits blocked
moves to `mode: warn`), so derived signatures are filtered and explicit ones are trusted:

- slugs: kept only with at least two tokens (split on `-`, `_`, space) that contain a letter, and at
  least 6 characters. `log`, `index`, `budget` or a date-named page do not become signatures;
- titles: kept only with at least two words and at least 6 characters;
- explicit terms (`sensibile:`, `signatures.txt`): kept from 3 characters up, the operator chose
  them. Shorter ones are dropped and counted.

A single-word name that must be protected goes in `sensibile:` or in `signatures.txt`.

Outcomes, three and distinct:

    NON_VERIFICABILE  the path is missing or not a folder, or something under it cannot be read
                      (undecodable file, malformed frontmatter): fail-closed, a page whose
                      `sensibile:` cannot be read could hide a term
    VUOTO             the path exists and yields zero signatures
    PRESENTI          at least one signature

Order is deterministic: terms are deduplicated by their normalised (casefolded) form and sorted by it;
signature `#N` is the N-th of that list (1-based). The index alone says nothing about the term; the
operator maps it back locally with `--show N`.

Memory only: the terms are never written to a file, a cache or a log, and `Signatures.__repr__` shows
counts, not terms (a traceback or a test report must not print them). The only output that contains
a term is `--show N`, on the operator's terminal.

What it does NOT guarantee: it finds strings, not meaning. An abbreviated name, a reworded figure or a
paraphrase pass (ADR-EP131-001, «Che cosa questo ADR non garantisce»).

CLI (local, for the operator):
    python3 tools/private_wiki/signatures.py [--root R]          outcome and counts, never a term
    python3 tools/private_wiki/signatures.py --check [--root R]  also: which indices already occur
                                                                 in tracked files (false positives)
    python3 tools/private_wiki/signatures.py --show N [--root R] prints term N: private output, do
                                                                 not paste it anywhere shared
Exit: 0 PRESENTI/VUOTO/off, 3 NON_VERIFICABILE, 2 config error or bad index.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

_TOOLS = Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

from private_wiki import config as pwconfig  # noqa: E402

PRESENTI = "PRESENTI"
VUOTO = "VUOTO"
NON_VERIFICABILE = "NON_VERIFICABILE"

SIGNATURES_FILE = "signatures.txt"
SKIPPED_DIRS = ("raw-private",)          # plus every hidden folder
MIN_EXPLICIT_LEN = 3
MIN_DERIVED_LEN = 6
MIN_DERIVED_TOKENS = 2

_WS_RE = re.compile(r"\s+")
_SLUG_SPLIT_RE = re.compile(r"[-_\s]+")
_H1_RE = re.compile(r"^#\s+(.+?)\s*#*\s*$")


def normalize(text: str) -> str:
    """Casefold and collapse whitespace: the form both terms and scanned text are compared in."""
    return _WS_RE.sub(" ", text.casefold()).strip()


@dataclass(frozen=True)
class Signatures:
    outcome: str                 # PRESENTI | VUOTO | NON_VERIFICABILE
    terms: Tuple[str, ...]       # normalised, deduplicated, sorted; index N = terms[N-1]
    reason: str = ""             # never contains a term
    pages: int = 0
    dropped_short: int = 0
    unreadable: int = 0

    def __repr__(self) -> str:   # counts only: a traceback must not print the terms
        return (f"Signatures(outcome={self.outcome!r}, count={len(self.terms)}, pages={self.pages}, "
                f"dropped_short={self.dropped_short}, unreadable={self.unreadable})")

    __str__ = __repr__


def _letter_tokens(text: str) -> int:
    return sum(1 for t in _SLUG_SPLIT_RE.split(text) if any(c.isalpha() for c in t))


def _keep_slug(slug: str) -> bool:
    return len(slug) >= MIN_DERIVED_LEN and _letter_tokens(slug) >= MIN_DERIVED_TOKENS


def _keep_title(title: str) -> bool:
    return len(title) >= MIN_DERIVED_LEN and len(title.split(" ")) >= MIN_DERIVED_TOKENS


def _split_frontmatter(text: str) -> Tuple[Optional[str], str]:
    """(frontmatter or None, body). Raises ValueError on an unterminated block."""
    if not text.startswith("---"):
        return None, text
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
    raise ValueError("unterminated frontmatter")


def _as_terms(value) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    raise ValueError("sensibile: must be a string or a list of strings")


def _read_page(path: Path) -> Tuple[Optional[str], List[str]]:
    """(title, sensibile terms). Raises ValueError/UnicodeDecodeError/OSError when unreadable."""
    import yaml  # PyYAML, already required by config.py

    text = path.read_text(encoding="utf-8")
    fm_text, body = _split_frontmatter(text)
    fm = {}
    if fm_text is not None:
        try:
            fm = yaml.safe_load(fm_text) or {}
        except yaml.YAMLError as exc:
            raise ValueError("malformed frontmatter") from exc
        if not isinstance(fm, dict):
            raise ValueError("frontmatter is not a mapping")
    title = fm.get("title")
    if title is not None and not isinstance(title, str):
        title = str(title)
    if not title:
        title = None
        for line in body.splitlines():
            m = _H1_RE.match(line.strip())
            if m:
                title = m.group(1)
                break
    return title, _as_terms(fm.get("sensibile"))


def _walk_pages(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(str(root)):
        here = Path(dirpath)
        dirnames[:] = sorted(d for d in dirnames
                             if not d.startswith(".") and not (here == root and d in SKIPPED_DIRS))
        for name in sorted(filenames):
            if name.endswith(".md") and not name.startswith("."):
                yield here / name


def collect(private_root: Path) -> Signatures:
    """Signatures of the private corpus at `private_root` (already resolved)."""
    root = Path(private_root)
    if not root.exists():
        return Signatures(NON_VERIFICABILE, (), "la cartella privata configurata non esiste")
    if not root.is_dir():
        return Signatures(NON_VERIFICABILE, (), "il path privato configurato non e' una cartella")

    explicit: List[str] = []
    slugs: List[str] = []
    titles: List[str] = []
    unreadable = pages = 0
    try:
        for page in _walk_pages(root):
            pages += 1
            slugs.append(page.stem)
            try:
                title, sensitive = _read_page(page)
            except (OSError, ValueError):   # UnicodeDecodeError is a ValueError
                unreadable += 1
                continue
            if title:
                titles.append(title)
            explicit.extend(sensitive)
        sig_file = root / SIGNATURES_FILE
        if sig_file.exists():
            try:
                for line in sig_file.read_text(encoding="utf-8").splitlines():
                    if line.strip() and not line.lstrip().startswith("#"):
                        explicit.append(line)
            except (OSError, ValueError):
                unreadable += 1
    except OSError:
        return Signatures(NON_VERIFICABILE, (), "la cartella privata non e' leggibile", pages)

    terms = set()
    dropped = 0
    for raw in slugs:
        t = normalize(raw)
        if _keep_slug(t):
            terms.add(t)
    for raw in titles:
        t = normalize(raw)
        if _keep_title(t):
            terms.add(t)
    for raw in explicit:
        t = normalize(raw)
        if len(t) >= MIN_EXPLICIT_LEN:
            terms.add(t)
        elif t:
            dropped += 1
    ordered = tuple(sorted(terms))

    if unreadable:
        return Signatures(NON_VERIFICABILE, ordered,
                          f"{unreadable} file privati illeggibili (codifica o frontmatter)",
                          pages, dropped, unreadable)
    if not ordered:
        return Signatures(VUOTO, (), "la cartella privata non ha firme", pages, dropped)
    return Signatures(PRESENTI, ordered, "", pages, dropped)


def load(cfg: "pwconfig.PrivateWikiConfig") -> Signatures:
    """Signatures for a resolved config. Raises PrivateWikiDisabled when the private wiki is off."""
    return collect(cfg.resolve_path())


def _is_word_char(ch: str) -> bool:
    return ch.isalnum()


class Matcher:
    """Exact, case- and whitespace-insensitive search of the signatures, with word boundaries."""

    def __init__(self, terms: Sequence[str]):
        self._terms = [(i + 1, t) for i, t in enumerate(terms) if t]

    def find(self, text: str) -> List[int]:
        """1-based indices of the signatures occurring in `text`, ascending. Never the terms."""
        hay = normalize(text)
        found = []
        for idx, term in self._terms:
            if term in hay and self._bounded(hay, term):
                found.append(idx)
        return found

    @staticmethod
    def _bounded(hay: str, term: str) -> bool:
        need_left = _is_word_char(term[0])
        need_right = _is_word_char(term[-1])
        start = hay.find(term)
        while start != -1:
            end = start + len(term)
            left_ok = not need_left or start == 0 or not _is_word_char(hay[start - 1])
            right_ok = not need_right or end == len(hay) or not _is_word_char(hay[end])
            if left_ok and right_ok:
                return True
            start = hay.find(term, start + 1)
        return False


def _tracked_hits(repo_root: Path, matcher: Matcher) -> dict:
    """index -> number of tracked files where the signature already occurs (false-positive preview)."""
    out = subprocess.run(["git", "-C", str(repo_root), "ls-files", "-z"],
                         capture_output=True, timeout=60)
    hits: dict = {}
    if out.returncode != 0:
        return hits
    for rel in out.stdout.decode("utf-8", "replace").split("\0"):
        if not rel:
            continue
        p = repo_root / rel
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size > 1_000_000:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue
        seen = set(matcher.find(rel))
        for line in data.decode("utf-8", "replace").splitlines():
            seen.update(matcher.find(line))
        for i in seen:
            hits[i] = hits.get(i, 0) + 1
    return hits


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(pwconfig.REPO_ROOT))
    ap.add_argument("--check", action="store_true",
                    help="also count, per index, tracked files that already contain the signature")
    ap.add_argument("--show", type=int, metavar="N",
                    help="print signature N (private output: never paste it anywhere shared)")
    args = ap.parse_args(argv)
    root = Path(args.root)
    try:
        cfg = pwconfig.load(root)
    except (pwconfig.ProfileError, ValueError) as exc:
        print(f"[private_wiki] errore di config: {exc}", file=sys.stderr)
        return 2
    if not cfg.enabled:
        print("[private_wiki] spento: nessuna firma letta")
        return 0
    sig = load(cfg)
    if args.show is not None:
        if not 1 <= args.show <= len(sig.terms):
            print(f"[private_wiki] indice fuori intervallo (firme: {len(sig.terms)})", file=sys.stderr)
            return 2
        print("[private_wiki] output privato: non incollarlo in TSK, log o domande", file=sys.stderr)
        print(sig.terms[args.show - 1])
        return 0
    print(f"[private_wiki] {sig.outcome} · firme {len(sig.terms)} · pagine {sig.pages}"
          f" · scartate perche' corte {sig.dropped_short} · illeggibili {sig.unreadable}")
    if sig.reason:
        print(f"[private_wiki] {sig.reason}")
    if args.check and sig.terms:
        hits = _tracked_hits(root, Matcher(sig.terms))
        if not hits:
            print("[private_wiki] nessuna firma compare nei file tracciati")
        for i in sorted(hits):
            print(f"[private_wiki] firma #{i}: gia' presente in {hits[i]} file tracciati"
                  " (bloccherebbe ogni modifica di quelle righe)")
    return 3 if sig.outcome == NON_VERIFICABILE else 0


if __name__ == "__main__":
    sys.exit(main())
