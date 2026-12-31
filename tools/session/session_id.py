#!/usr/bin/env python3
"""
session_id.py — canonical resolver of the session_id for the factory.

Resolution order (US-308, EP-069):
  1. CLAUDE_CODE_SESSION_ID — environment variable set by Claude Code
     in CLI and VS Code; full UUID of the current chat.
  2. UUID from the scratchpad — the session scratchpad path contains
     the UUID as the last segment before "scratchpad"; it is extracted from the
     CLAUDE_CODE_SCRATCHPAD variable if present, otherwise from the current path.
  3. generated uuid4 — fallback: the chat is not recognizable from the
     institutional channels; a random UUID is generated and the fact is declared
     on stderr (or in the "source" field with --json).

The module does NOT persist anything: it is a pure resolver. Persistence (seen file,
claim in active-sessions.yaml) is the responsibility of the caller.

API:
  resolve_session_id() -> tuple[str, str]
      Returns (uuid_str, source) where source is one of:
        "env"        — from CLAUDE_CODE_SESSION_ID
        "scratchpad" — extracted from the scratchpad path
        "generated"  — uuid4, fallback

CLI:
  python3 tools/session/session_id.py [--short] [--json]
    --short  prints only the first 8 characters (used as claim_id)
    --json   prints {"id": ..., "source": ..., "short": ...}
    if source == "generated" it emits a warning on stderr even without --json

Cross-platform: pure stdlib, no ":" in the generated file names.
"""
from __future__ import annotations

import json
import os
import re
import sys
import uuid as _uuid_mod
from typing import Tuple

# Regex to extract a UUID v4 from any path.
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE,
)


def _uuid_from_scratchpad() -> str | None:
    """
    Try to extract the session UUID from the scratchpad path.

    Claude Code sets CLAUDE_CODE_SCRATCHPAD (or equivalent); if absent
    it also tries the generic TMPDIR / known scratchpad variable.
    The expected pattern is: .../scratchpad/<uuid>/scratchpad or .../session-<uuid>/...
    """
    candidates = [
        os.environ.get("CLAUDE_CODE_SCRATCHPAD", ""),
        os.environ.get("CLAUDE_SCRATCHPAD", ""),
    ]
    for path in candidates:
        if not path:
            continue
        # Look for a UUID followed by /scratchpad or as the second-to-last segment before scratchpad
        # Es.: /private/tmp/claude-501/.../960d764c-ffc0-4876-97bc-974e6ffebf3f/scratchpad
        m = _UUID_RE.search(path)
        if m:
            return m.group(0).lower()
    return None


def resolve_session_id() -> Tuple[str, str]:
    """
    Resolve the session_id of the current session.

    Return:
        (session_id: str, source: str)
        source in {"env", "scratchpad", "generated"}

    If source == "generated" the caller should warn the user
    (cooperating with the stderr log is optional: it is the CLI's responsibility).
    """
    # Priorita' 1: variabile d'ambiente istituzionale
    env_id = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    if env_id:
        return (env_id, "env")

    # Priorita' 2: UUID estratto dallo scratchpad
    scratch_id = _uuid_from_scratchpad()
    if scratch_id:
        return (scratch_id, "scratchpad")

    # Priorita' 3: generato — fallback dichiarato
    generated = str(_uuid_mod.uuid4())
    return (generated, "generated")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        prog="session_id.py",
        description="Risolve il session_id canonico della sessione corrente.",
    )
    parser.add_argument(
        "--short",
        action="store_true",
        help="Print only the first 8 characters (claim_id for active-sessions.yaml).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output JSON {id, source, short}.",
    )
    args = parser.parse_args()

    session_id, source = resolve_session_id()
    short_id = session_id[:8]

    if source == "generated":
        # Warning on stderr: the chat is not recognizable from the institutional channels
        sys.stderr.write(
            f"[session_id] source=generated: CLAUDE_CODE_SESSION_ID non impostato "
            f"e scratchpad non rilevato. UUID casuale: {session_id[:8]}...\n"
        )

    if args.as_json:
        out = {"id": session_id, "source": source, "short": short_id}
        print(json.dumps(out))
    elif args.short:
        print(short_id)
    else:
        print(session_id)


if __name__ == "__main__":
    _main()
