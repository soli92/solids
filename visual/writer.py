"""Single write point of the dashboard (ADR-EP121-001).

Every write the dashboard makes goes through here. There is one rule: **conflict detected, not
resolved**. The writer first reads the file (`read`, which takes its fingerprint) and writes with
that read (`write`, `delete`). When writing, the fingerprint is compared again: if the file changed
after the read, the write is refused with the reason and the file stays as it is. Never an
overwrite, never a merge.

No lock between sessions: the check sees an overlap in the window between the dashboard's read and
its write, on the single file. It does not see someone else's write that lands afterwards.
`verify` checks several reads together before the first write, but between two writes there is
still a window of milliseconds, declared in the ADR.

Perimeter (ADR-EP121-001): the dashboard writes only in the review transcripts directory
(`SOLI_REVIEW_DIR`) and in the `.md` minutes declared for the session. Never under `wiki/`,
`management/` or `analytics/` of the repo, and never the configuration.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = ("wiki", "management", "analytics")
#: Shown to people (it reaches the payload of a refused action): stays in Italian.
CONFLICT_PHRASE = "il file e' stato modificato da un altro scrittore dopo la lettura"


class WriteConflict(RuntimeError):
    """The file changed after the read: nothing was written."""


class OutsidePerimeter(ValueError):
    """Path outside the ADR-EP121-001 perimeter: nothing was written."""


@dataclass(frozen=True)
class FileRead:
    path: Path
    fingerprint: Optional[str]       # None = the file did not exist at read time


def _fingerprint(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


#: Perimeter of ADR-EP121-001, table "Dashboard write perimeter". Changing it means updating the ADR
#: and the US-288 regression test, not just this line.
#:   write:  state of the candidates in the transcripts directory; declared `.md` minutes.
#:   delete: the files of a session in the transcripts directory (`voice.review.cancella.SUFFISSI`).
CANDIDATE_STATE_SUFFIX = ".estrattore.json"
SESSION_SUFFIXES = (".jsonl", ".jsonl.estrattore.json", ".jsonl.stato.json", ".jsonl.stop", ".jsonl.log")


def in_perimeter(path: Path, review_dir: Path, operation: str = "write") -> bool:
    p = Path(os.path.abspath(path))
    for v in FORBIDDEN:
        if p == ROOT / v or (ROOT / v) in p.parents:
            return False
    if p.name in ("factory.config.yaml", "factory.starter.config.yaml"):
        return False
    review = Path(os.path.abspath(review_dir))
    in_review = p.parent == review
    if operation == "delete":
        return in_review and p.name.endswith(SESSION_SUFFIXES)
    if in_review:
        return p.name.endswith(CANDIDATE_STATE_SUFFIX)
    return p.suffix == ".md" and not (ROOT / "visual") in p.parents


def _require_in_perimeter(path: Path, operation: str = "write") -> None:
    from visual.collectors.review_listening import review_directory   # same directory as the collector
    if not in_perimeter(path, review_directory(), operation):
        raise OutsidePerimeter(f"{path}: outside the dashboard write perimeter (ADR-EP121-001, {operation})")


def read(path: Path) -> Tuple[Optional[bytes], FileRead]:
    """Content (None if the file is missing) and the read with its fingerprint."""
    path = Path(path)
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None, FileRead(path, None)
    return data, FileRead(path, hashlib.sha256(data).hexdigest())


def verify(reads: Iterable[FileRead]) -> None:
    """Raise WriteConflict if one of the files changed after it was read."""
    for r in reads:
        if _fingerprint(r.path) != r.fingerprint:
            raise WriteConflict(f"{r.path.name}: {CONFLICT_PHRASE}; non sovrascritto")


def write(file_read: FileRead, data: bytes) -> None:
    """Write `data` over the file that was read, only if it is still the one that was read. Atomic write."""
    _require_in_perimeter(file_read.path)
    verify([file_read])
    tmp = file_read.path.with_name(file_read.path.name + ".dashboard.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, file_read.path)


@contextmanager
def temp_area(files: Dict[str, bytes]) -> Iterator[Path]:
    """Temporary working directory holding the given files (name -> content), removed on exit.

    It is the copy on which the factory logic runs before the result goes back to its place via
    `write`. It is not factory state and lives outside the repo (system temporary directory)."""
    with tempfile.TemporaryDirectory(prefix="dashboard-") as d:
        for name, data in files.items():
            (Path(d) / name).write_bytes(data)
        yield Path(d)


def delete(file_read: FileRead) -> None:
    """Delete the file that was read, only if it is still the one that was read."""
    _require_in_perimeter(file_read.path, "delete")
    verify([file_read])
    if file_read.fingerprint is not None:
        file_read.path.unlink()
