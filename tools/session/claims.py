#!/usr/bin/env python3
"""
claims.py — reading of the sessions registry (on the git common dir, found with `registry_path()` of
active_sessions.py; outside git it lives in `memory/active-sessions.yaml`) (cooperative locking, EP-053).

PURE module: no write to disk. It is used both by the CLI that writes
(`tools/session/active_sessions.py`) and by the readers that must not be able to write
(`visual/collectors/sessions.py`). Stdlib only: PyYAML is not guaranteed.

Single schema (US-316 / TSK-723) — the EP-053 schema stays valid as it is:

    sessions:
      - uuid: <8 characters>    # mandatory — python3 tools/session/session_id.py --short
        agent: <name>           # mandatory — for kind: session it is «session-start»
        domain: <domain>        # mandatory — for kind: session it is «session»
        started_at: <ISO8601>   # mandatory
        ttl_min: 30             # mandatory
        kind: agent             # optional — agent (default) | session
        operator: <user.name>   # optional — git config user.name
        last_seen: <ISO8601>    # optional — if present the expiry starts from here
        context: "<text>"       # optional — intent of the session

Expiry: (last_seen if present, otherwise started_at) + ttl_min.

Formats read for backward compatibility:
  - session entry of the derived factory: {id, operator, opened_at, last_seen,
    ttl_minutes, claims: [{domain, operation}]} — `id`->uuid, `opened_at`->started_at,
    `ttl_minutes`->ttl_min, kind inferred `session`;
  - `claimed_at` as an alias of started_at (old wave claims).

Writing: new entries take the format already used by the file (`dialect`): in a registry
in the derived form it is written in that form, with an explicit `kind: agent` for agent claims.

Claims are ADVISORY: `conflicts()` produces warnings, never a block. No lock,
no lease, no arbiter (consistent with EP-064).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Iterable, List, Optional, Tuple

DEFAULT_TTL = {"agent": 30, "session": 120}
CANONICAL_KEYS = ("uuid", "agent", "domain", "started_at", "ttl_min",
                  "kind", "operator", "last_seen", "context")
_ALIASES = {"id": "uuid", "opened_at": "started_at", "claimed_at": "started_at",
            "ttl_minutes": "ttl_min"}
_KV = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$")


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def _scalar(raw: str):
    value = raw.strip()
    if value and value[0] in "\"'":
        quote = value[0]
        end = value.find(quote, 1)
        return value[1:end] if end > 0 else value[1:]
    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
    if value in ("", "~", "null"):
        return None
    if value == "[]":
        return []
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def parse(text: str) -> Tuple[List[str], List[dict]]:
    """Return (header lines before `sessions:`, raw entries).

    Entries are dicts with the keys as written in the file; nested `claims`
    become a list of dicts.
    """
    header: List[str] = []
    entries: List[dict] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines) and not lines[i].startswith("sessions:"):
        header.append(lines[i])
        i += 1
    if i >= len(lines):
        return header, entries
    i += 1

    item_indent: Optional[int] = None
    current: Optional[dict] = None
    nested_key: Optional[str] = None
    nested_indent: Optional[int] = None
    nested_item: Optional[dict] = None

    for line in lines[i:]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        is_item = stripped.startswith("- ") or stripped == "-"
        if indent == 0 and not is_item:
            break  # top-level key following `sessions:` (a `- ` at column 0 is an entry)
        body = stripped[2:].strip() if is_item else stripped

        if is_item and (item_indent is None or indent == item_indent):
            item_indent = indent
            current = {}
            entries.append(current)
            nested_key = nested_indent = nested_item = None
            m = _KV.match(body)
            if m:
                current[m.group(1)] = _scalar(m.group(2))
            continue
        if current is None:
            continue

        if nested_key is not None:
            # nested list (`claims:`): item at indent >= that of the entry keys,
            # chiavi dell'item a indent maggiore del suo trattino
            if is_item and indent > (item_indent or 0):
                nested_indent = indent
                nested_item = {}
                current[nested_key].append(nested_item)
                m = _KV.match(body)
                if m:
                    nested_item[m.group(1)] = _scalar(m.group(2))
                continue
            if nested_indent is not None and indent > nested_indent and nested_item is not None:
                m = _KV.match(body)
                if m:
                    nested_item[m.group(1)] = _scalar(m.group(2))
                continue

        m = _KV.match(body)
        if not m:
            continue
        key, raw = m.group(1), m.group(2)
        if raw.strip() == "" and key == "claims":
            current[key] = []
            nested_key, nested_indent, nested_item = key, None, None
        else:
            current[key] = _scalar(raw)
            nested_key = nested_indent = nested_item = None
    return header, entries


# ---------------------------------------------------------------------------
# Normalizzazione e scadenza
# ---------------------------------------------------------------------------

def parse_ts(raw) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        when = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def fmt_ts(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize(raw: dict) -> dict:
    """Entry in the single schema. Unknown keys stay; aliases do not."""
    entry: dict = {}
    for key, value in raw.items():
        canon = _ALIASES.get(key, key)
        if canon not in entry or entry[canon] in (None, ""):
            entry[canon] = value
    if not entry.get("kind"):
        legacy_session = "claims" in raw or "opened_at" in raw or (
            "operator" in raw and "agent" not in raw)
        entry["kind"] = "session" if legacy_session else "agent"
    if entry["kind"] == "session":
        entry.setdefault("agent", "session-start")
        entry.setdefault("domain", "session")
    ttl = entry.get("ttl_min")
    if not isinstance(ttl, int):
        try:
            ttl = int(str(ttl))
        except (TypeError, ValueError):
            ttl = DEFAULT_TTL.get(entry["kind"], 30)
    entry["ttl_min"] = ttl
    if entry.get("uuid") is not None:
        entry["uuid"] = str(entry["uuid"]).lower()
    return entry


def expires_at(entry: dict) -> Optional[datetime]:
    base = parse_ts(entry.get("last_seen")) or parse_ts(entry.get("started_at"))
    if base is None:
        return None
    return base + timedelta(minutes=int(entry.get("ttl_min") or 0))


def is_expired(entry: dict, now: Optional[datetime] = None) -> bool:
    """Expired = expiry in the past. Without a readable date: expired (historical datum,
    not a live session — keeping it alive forever is worse than removing it)."""
    end = expires_at(entry)
    return True if end is None else end < (now or datetime.now(timezone.utc))


def split_live(entries: Iterable[dict], now: Optional[datetime] = None
               ) -> Tuple[List[dict], List[dict]]:
    live, expired = [], []
    for e in entries:
        (expired if is_expired(e, now) else live).append(e)
    return live, expired


def load_text(text: str) -> Tuple[List[str], List[dict]]:
    header, raw = parse(text)
    return header, [normalize(e) for e in raw]


def same_uuid(a, b) -> bool:
    if not a or not b:
        return False
    a, b = str(a).lower(), str(b).lower()
    return a == b or a[:8] == b[:8]


def domains_of(entry: dict) -> List[str]:
    out = [entry["domain"]] if entry.get("domain") else []
    for c in entry.get("claims") or []:
        if isinstance(c, dict) and c.get("domain"):
            out.append(str(c["domain"]))
    return out


def has_domain(entry: dict, domain: str) -> bool:
    """The entry is the claim of `domain`: in the `domain` field, or as the only claim in `claims:` (form
    of the derived factory). An entry with several claims is not the claim of just one: it is not released for one."""
    return entry.get("domain") == domain or domains_of(entry) == [domain]


def conflicts(entries: Iterable[dict], my_uuid: Optional[str], my_operator: Optional[str],
              domains: Iterable[str] = (), now: Optional[datetime] = None) -> List[dict]:
    """Warnings, not blocks. Live entries of OTHER sessions that:
      - declare one of the requested `domains`, or
      - are open sessions (kind: session) of a different operator.
    """
    wanted = {d for d in domains if d}
    out = []
    for e in entries:
        if is_expired(e, now) or same_uuid(e.get("uuid"), my_uuid):
            continue
        shared = sorted(wanted.intersection(domains_of(e)))
        other_op = (e.get("kind") == "session" and e.get("operator")
                    and my_operator and e.get("operator") != my_operator)
        if shared or other_op:
            out.append({"uuid": e.get("uuid"), "operator": e.get("operator"),
                        "agent": e.get("agent"), "kind": e.get("kind"),
                        "domains": shared or domains_of(e),
                        "reason": "stesso dominio" if shared else "altra sessione aperta"})
    return out


# ---------------------------------------------------------------------------
# Rendering (text): the real write is done by the caller
# ---------------------------------------------------------------------------

def _yaml_value(value) -> str:
    if isinstance(value, int):
        return str(value)
    text = "" if value is None else str(value)
    if text == "" or re.search(r"[:#\[\]{}&*!|>'\"%@`]", text) or text != text.strip():
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return text


def render(header: List[str], entries: Iterable[dict]) -> str:
    """File text in the single schema. Legacy aliases become canonical keys."""
    entries = list(entries)
    lines = list(header)
    if not entries:
        lines.append("sessions: []")
        return "\n".join(lines) + "\n"
    lines.append("sessions:")
    for e in entries:
        keys = [k for k in CANONICAL_KEYS if e.get(k) not in (None, "")]
        if e.get("kind") == "agent" and "kind" in keys:
            keys.remove("kind")  # default: lo schema EP-053 resta identico
        keys += [k for k in e if k not in CANONICAL_KEYS and k != "claims"
                 and e.get(k) not in (None, "")]
        for n, key in enumerate(keys):
            prefix = "  - " if n == 0 else "    "
            lines.append(f"{prefix}{key}: {_yaml_value(e[key])}")
        if e.get("claims"):
            lines.append("    claims:")
            for c in e["claims"]:
                for n, (k, v) in enumerate(c.items()):
                    prefix = "      - " if n == 0 else "        "
                    lines.append(f"{prefix}{k}: {_yaml_value(v)}")
    return "\n".join(lines) + "\n"


def render_derived_form(entries: Iterable[dict]) -> List[str]:
    """Entry lines in the session form of the derived factory ({id, operator, opened_at, last_seen,
    ttl_minutes, context, claims: [{domain, operation}]}): in a registry written this way the new
    entries must not introduce a second format. `kind: agent` stays explicit, because the
    form alone reads as a session."""
    lines: List[str] = []
    for e in entries:
        fields = [("id", e.get("uuid")), ("operator", e.get("operator")),
                 ("opened_at", e.get("started_at")), ("last_seen", e.get("last_seen") or e.get("started_at")),
                 ("ttl_minutes", e.get("ttl_min")), ("context", e.get("context"))]
        if e.get("kind") == "agent":
            fields.append(("kind", "agent"))
        fields = [(k, v) for k, v in fields if v not in (None, "")]
        for n, (k, v) in enumerate(fields):
            lines.append(f"{'  - ' if n == 0 else '    '}{k}: "
                         + (str(v) if isinstance(v, int) else '"' + str(v).replace('"', '\\"') + '"'))
        if e.get("domain") and e.get("domain") != "session":
            lines += ["    claims:", f"      - domain: {_yaml_value(e['domain'])}",
                      f"        operation: {_yaml_value(e.get('agent') or '?')}"]
    return lines


def dialect(lines: List[str]) -> str:
    """`derivata` if the entries of the file use `id:` and no `uuid:`; otherwise `canonico`."""
    start, spans = _entry_spans(lines)
    firsts = [lines[a].strip()[2:].split(":")[0] for a, _ in spans]
    return "derivata" if firsts and "id" in firsts and "uuid" not in firsts else "canonico"


# ---------------------------------------------------------------------------
# Surgical write (EP-072): only the touched entries change, the rest stays byte for byte
# ---------------------------------------------------------------------------

def _entry_spans(lines: List[str]) -> Tuple[int, List[Tuple[int, int]]]:
    """(index of the `sessions:` line, [(start, end) of every entry]).

    An entry goes from its dash to the line before the next dash, a comment at
    column 0, a blank line or the end of the block. Comments at column 0 and blank lines
    between entries (the removal history of a derived factory) belong to no entry.
    """
    start = next((i for i, l in enumerate(lines) if l.startswith("sessions:")), -1)
    spans: List[Tuple[int, int]] = []
    if start < 0:
        return start, spans
    item_indent = None
    cur = None
    for i in range(start + 1, len(lines)):
        line = lines[i]
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if stripped and indent == 0 and not stripped.startswith(("#", "- ")):
            break                                   # chiave top-level successiva
        boundary = (not stripped) or (indent == 0 and stripped.startswith("#"))
        is_item = stripped.startswith("- ") and (item_indent is None or indent == item_indent)
        if is_item:
            item_indent = indent
            if cur is not None:
                spans.append((cur, i))
            cur = i
        elif boundary and cur is not None:
            spans.append((cur, i))
            cur = None
    if cur is not None:
        end = len(lines)
        while end > cur + 1 and not lines[end - 1].strip():
            end -= 1
        spans.append((cur, end))
    return start, spans


def edit_text(text: str, drop=None, touch=None, add: Iterable[dict] = ()) -> str:
    """Apply to the registry text only the necessary changes.

    drop(normalized_entry) -> True: the entry is removed (only its lines).
    touch: (predicate, ISO8601) -> `last_seen` of the entry updated or added, nothing else.
    add: new entries, right after `sessions:`, in the format already used by the file (`dialect`).
    Comments, blank lines, other people's entries and their format stay as they are.
    """
    lines = text.splitlines()
    start, spans = _entry_spans(lines)
    if start < 0:
        header = lines
        return render(header, list(add))
    if lines[start].strip() == "sessions: []":
        lines[start] = "sessions:"
    out = list(lines)
    remaining = len(spans)
    for a, b in reversed(spans):
        raw_text = "\n".join(["sessions:"] + lines[a:b])
        parsed = parse(raw_text)[1]
        entry = normalize(parsed[0]) if parsed else {}
        if drop and drop(entry):
            del out[a:b]
            remaining -= 1
            continue
        if touch and touch[0](entry):
            block = out[a:b]
            idx = next((k for k, l in enumerate(block) if l.strip().startswith("last_seen:")), None)
            ind = " " * (len(block[0]) - len(block[0].lstrip()) + 2)
            new = f'{ind}last_seen: "{touch[1]}"'
            if idx is None:
                block.insert(1, new)
            else:
                block[idx] = new
            out[a:b] = block
    if not add:
        fresh = []
    elif dialect(lines) == "derivata":
        fresh = render_derived_form(add)
    else:
        fresh = render([], list(add)).splitlines()[1:]
    # the renderers indent the dash by 2 spaces: with entries at column 0 (valid YAML even
    # so) the new ones are aligned, a list with two different indents does not parse
    if spans and not lines[spans[0][0]].startswith(" "):
        fresh = [l[2:] if l.startswith("  ") else l for l in fresh]
    out[start + 1:start + 1] = fresh
    if not fresh and remaining == 0:
        out[start] = "sessions: []"   # `sessions:` without entries is null, not an empty list
    return "\n".join(out) + "\n"
