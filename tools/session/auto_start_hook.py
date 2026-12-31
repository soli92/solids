#!/usr/bin/env python3
"""
auto_start_hook.py — hook for the automatic opening of a session (US-316).

Handled events:
  UserPromptSubmit  main vector: fires at the first message of every chat, also
                    in the VS Code extension, and the context arrives next to the message.
  SessionStart      still accepted. In the VS Code extension it fires only once
                    at extension startup, with a session_id that matches
                    no chat, and its context reaches no chat: for this reason
                    it is no longer registered in `.claude/settings.json`.

Contract:
  stdin   JSON payload of the Claude Code hook ({session_id, hook_event_name, source,
          prompt, transcript_path, cwd, ...}).
  stdout  empty, or a single JSON `hookSpecificOutput.additionalContext` that asks
          the assistant to run `/session-start --auto` (or `--quick`).
  exit    always 0: a failing hook must never prevent the opening of the chat.

Exits 0 WITHOUT ANY OUTPUT (not even on stderr) if in factory.config.yaml
`session_start.enabled` or `session_start.auto_launch.enabled` are not `true`.
With the flags off the factory is identical to before.

Idempotence guard: `memory/auto-launch-seen.yaml` (gitignored, per machine)
records the session_ids already served; an entry is valid for `idempotency_ttl_minutes`
(default 1440). Same session_id (or same 8-character prefix) within the TTL
→ no injection. `source` resume/clear/compact → no injection (it is not a new
chat). With UserPromptSubmit: a message that is already `/session-start` → id recorded,
no injection; a transcript that already contains an assistant reply (chat resumed
beyond the TTL) → id recorded, no injection. The session_id comes from the payload; otherwise from
`tools/session/session_id.py` (US-308). If not even that recognizes it (generated
uuid4) it cannot be deduplicated: no injection, note on stderr.

The hook does NOT write claims in `memory/active-sessions.yaml`: Phase 5 of the
protocol does, if and when it runs.

Snippet for `.claude/settings.json` (to be added by hand, this script does not do it):

  "UserPromptSubmit": [{"hooks": [{"type": "command",
    "command": "python3 \\"$CLAUDE_PROJECT_DIR/tools/session/auto_start_hook.py\\" 2>/dev/null || true",
    "timeout": 10}]}]
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEEN_REL = "memory/auto-launch-seen.yaml"
DEFAULT_TTL_MIN = 1440
SKIP_SOURCES = {"resume", "clear", "compact"}
SESSION_START_PROMPT = re.compile(r"^\s*/session-start(\s|$)")


def _note(msg: str) -> None:
    try:
        sys.stderr.write(f"[auto_start_hook] {msg}\n")
    except OSError:
        pass


def config_block(text: str, path: tuple[str, ...]) -> dict:
    """Direct scalar children of the nested block `path` (indentation parser)."""
    stack: list[tuple[int, str]] = []
    out: dict = {}
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("- "):
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", stripped)
        if not m:
            continue
        indent = len(raw) - len(raw.lstrip())
        while stack and stack[-1][0] >= indent:
            stack.pop()
        key, val = m.group(1), re.split(r"\s+#", m.group(2), maxsplit=1)[0].strip()
        if tuple(k for _, k in stack) == path and key not in out:
            out[key] = val.strip("\"'")
        if val == "":
            stack.append((indent, key))
    return out


def _true(value) -> bool:
    return str(value).strip().lower() in ("true", "yes", "on", "1")


def load_seen(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    entries, cur = [], None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("- "):
            cur = {}
            entries.append(cur)
            s = s[2:].strip()
        m = re.match(r"^(id|first_seen):\s*(.+)$", s)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip().strip("\"'")
    return entries


def write_seen(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Session_id gia' serviti dall'auto-apertura (tools/session/auto_start_hook.py).",
             "# Stato per macchina, gitignorato. GC a session_start.auto_launch.idempotency_ttl_minutes.",
             "seen:"]
    for e in entries:
        lines += [f"  - id: {e['id']}", f"    first_seen: {e['first_seen']}"]
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _parse_ts(raw: str):
    try:
        when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def _transcript_has_reply(path_raw) -> bool:
    """True if the transcript already contains an assistant reply (not a new chat)."""
    if not path_raw:
        return False
    try:
        with open(Path(str(path_raw)).expanduser(), encoding="utf-8", errors="replace") as fh:
            return any('"type":"assistant"' in line for line in fh)
    except OSError:
        return False


def _resolve_id(payload: dict, root: Path) -> tuple[str, str]:
    sid = str(payload.get("session_id") or "").strip()
    if sid:
        return sid.lower(), "payload"
    sys.path.insert(0, str(root / "tools" / "session"))
    try:
        from session_id import resolve_session_id
        sid, source = resolve_session_id()
        return sid.lower(), source
    except Exception:  # noqa: BLE001 — a hook must never blow up
        return "", "none"


def run(payload: dict, root: Path, now: datetime | None = None) -> str | None:
    """Return the JSON to print, or None (no output)."""
    cfg = root / "factory.config.yaml"
    if not cfg.is_file():
        return None
    text = cfg.read_text(encoding="utf-8", errors="replace")
    block = config_block(text, ("session_start",))
    auto = config_block(text, ("session_start", "auto_launch"))
    if not (_true(block.get("enabled")) and _true(auto.get("enabled"))):
        return None  # silenzio totale a flag spenti

    event = str(payload.get("hook_event_name") or "SessionStart")
    source = str(payload.get("source") or "startup")
    if event == "SessionStart" and source in SKIP_SOURCES:
        return None
    sid, id_source = _resolve_id(payload, root)
    if not sid or id_source == "generated":
        _note("session_id non riconoscibile: idempotenza impossibile, nessuna iniezione")
        return None

    try:
        ttl = int(auto.get("idempotency_ttl_minutes") or DEFAULT_TTL_MIN)
    except ValueError:
        ttl = DEFAULT_TTL_MIN
    now = now or datetime.now(timezone.utc)
    seen_path = root / SEEN_REL
    entries = [e for e in load_seen(seen_path)
               if e.get("id") and (_parse_ts(e.get("first_seen", "")) or now - timedelta(days=3650))
               >= now - timedelta(minutes=ttl)]
    if any(e["id"] == sid or e["id"][:8] == sid[:8] for e in entries):
        write_seen(seen_path, entries)  # applica comunque la GC
        return None

    entries.append({"id": sid, "first_seen": now.strftime("%Y-%m-%dT%H:%M:%SZ")})
    write_seen(seen_path, entries)
    if event == "UserPromptSubmit":
        if SESSION_START_PROMPT.match(str(payload.get("prompt") or "")):
            return None  # the user is already launching it by hand
        if _transcript_has_reply(payload.get("transcript_path")):
            return None  # resumed chat: it is not a new chat
    mode = auto.get("mode_default") or "auto"
    mode = mode if mode in ("auto", "quick") else "auto"
    hook_event = event if event in ("SessionStart", "UserPromptSubmit") else "SessionStart"
    context = (f"Auto-apertura di sessione attiva (session_start.auto_launch): questa e' una "
               f"chat nuova. PRIMA di qualsiasi altra azione, e prima di rispondere al "
               f"messaggio dell'utente, esegui `/session-start --{mode}`: invoca il tool "
               f"Skill con skill \"session-start\" e args \"--{mode}\"; poi rispondi al "
               f"messaggio. "
               f"session_id={sid[:8]} event={hook_event}. "
               f"L'hook ha gia' registrato questo session_id: la Fase 0-ter non va ripetuta "
               f"(hook_seen: true).")
    return json.dumps({"hookSpecificOutput": {"hookEventName": hook_event,
                                              "additionalContext": context}})


def main() -> int:
    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        payload = {}
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    try:
        out = run(payload if isinstance(payload, dict) else {}, root)
    except Exception as exc:  # noqa: BLE001
        _note(f"errore ignorato: {exc}")
        out = None
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
