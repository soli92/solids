"""Extractor costs per session: a file next to the transcript, never inside the repo.

Format: JSON Lines, one `{token_in, token_out, costo, durata}` line per block, append only
(name `<transcript>.costi.jsonl`, without ':' so the path is valid on Windows too). `--costs <file>`
of `extractor_model` reads this file and prints the sum. The field names and the file suffix are the
persisted data format: they stay as they are so the files already written keep being read.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def costs_path(transcript: str | os.PathLike) -> Path:
    """Costs file next to the transcript; refuses a path inside the repo."""
    p = Path(transcript).resolve()
    costs = p.with_name(p.name + ".costi.jsonl")
    if _REPO_ROOT in costs.parents:
        raise ValueError(f"the session costs cannot live inside the repo: {costs}")
    return costs


def append_record(path: Path, record: dict) -> None:
    """Add one line at the end: the file is never rewritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_records(path: str | os.PathLike) -> list[dict]:
    """Records of the file: JSON Lines, or a JSON list (previous format)."""
    text = Path(path).read_text(encoding="utf-8")
    if text.lstrip().startswith("["):
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]
