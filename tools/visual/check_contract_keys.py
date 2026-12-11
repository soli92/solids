#!/usr/bin/env python3
"""Check that `visual/contract-keys.md` lists every key the plancia serves.

The plancia is started on a SYNTHETIC root (a temporary directory with a minimal config and one
event), every endpoint and the SSE stream are exercised, and every key path found in the JSON
bodies is compared with the rows of the mapping table. A key served but absent from the table is a
failure (exit 1); a table row that no response produced is only reported (some keys appear on rare
branches and are listed from the collectors' source: see `collector_detail_keys`).

Conventions of the table (the parser relies on them):

* one section per endpoint or SSE message, introduced by a heading ``### `METHOD /path` `` (or
  ``### `SSE nome` ``, or ``### shape `Name` `` for a shape shared by several sections);
* each row is ``| old path | new path | type/values | consumers | notes | done |``; the sixth cell is optional
  and non-empty (``fatto``) once the row has been applied: the response then serves the NEW path, otherwise the OLD;
  paths start with ``.``;
  ``[]`` marks list elements; ``{x}`` is a wildcard for ONE segment whose name is data (a key
  chosen by the content, e.g. a department id);
* a row whose type column starts with ``shape:Name`` expands the rows of that shape under the path.

Usage:
    python3 tools/visual/check_contract_keys.py            # synthetic root, exit 0 if no key is missing
    python3 tools/visual/check_contract_keys.py --dump     # print the observed key paths per endpoint
    python3 tools/visual/check_contract_keys.py --root .   # observe a real root instead (read-only)
    python3 tools/visual/check_contract_keys.py --consumers KEY   # grep the consumers of an old key
"""
from __future__ import annotations

import argparse
import ast
import http.client
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "visual" / "contract-keys.md"
sys.path.insert(0, str(ROOT))

# Keys whose NAME is data (chosen by the content of the response, not by the code). They are
# collapsed to a wildcard so the table lists the shape once.
WILDCARDS = [
    (re.compile(r"\.detail\.stati\.[^.\[]+"), ".detail.stati.{reparto}"),
    (re.compile(r"\.detail\.statuses\.[^.\[]+"), ".detail.statuses.{department}"),
    (re.compile(r"\.negli_aggregati\.[^.\[]+"), ".negli_aggregati.{id}"),
    (re.compile(r"\.in_aggregates\.[^.\[]+"), ".in_aggregates.{id}"),
    (re.compile(r"\.conteggi\.tipi\.[^.\[]*"), ".conteggi.tipi.{tipo}"),
    (re.compile(r"\.counts\.types\.[^.\[]*"), ".counts.types.{type}"),
    (re.compile(r"\.counts\.(incoming|outgoing)\.by_(origin|resolution)\.[^.\[]+"), r".counts.\1.by_\2.{\2}"),
    (re.compile(r"\.pages_by_status\.[^.\[]+"), ".pages_by_status.{status}"),
    (re.compile(r"\.by_origin\.[^.\[]+"), ".by_origin.{origin}"),
    (re.compile(r"\.detail\.descriptions\.[^.\[]+"), ".detail.descriptions.{code}"),
    (re.compile(r"\.detail\.by_code\.[^.\[]+\.[^.\[]+"), ".detail.by_code.{level}.{code}"),
    (re.compile(r"\.pagine_per_stato\.[^.\[]+"), ".pagine_per_stato.{stato}"),
    (re.compile(r"\.per_origine\.[^.\[]+"), ".per_origine.{origine}"),
    (re.compile(r"\.detail\.descrizioni\.[^.\[]+"), ".detail.descrizioni.{codice}"),
    (re.compile(r"\.detail\.per_codice\.[^.\[]+\.[^.\[]+"), ".detail.per_codice.{livello}.{codice}"),
    (re.compile(r"\.(per_stato|parole|by_status|words)\.[^.\[]+"), r".\1.{stato}"),
    (re.compile(r"\.(per_gravita|conteggi_gravita|severity_counts|verdetti|verdicts|finding|by_severity)\.(errore|avviso|info|non_osservabile)\b"), r".\1.{gravita}"),
    (re.compile(r"\.[^.\[]* [^.\[]*"), ".{etichetta}"),   # verbatim labels of the coordination engine
]


def normalise(path: str) -> str:
    empty = path.endswith(" {}")          # marker of an empty object, not part of a key
    path = path[:-3] if empty else path
    for rx, rep in WILDCARDS:
        path = rx.sub(rep, path)
    return path + (" {}" if empty else "")


def walk_value(value, prefix: str, out: set) -> None:
    """The `value` of a reading: a dict is keyed by data (departments, statuses, tool names,
    files), so its keys collapse to `{reparto}` (every child carries a `reparto` field) or `{chiave}`."""
    if isinstance(value, dict) and value:
        departments = all(isinstance(v, dict) and ("department" in v or "reparto" in v) for v in value.values())
        wildcard = "{reparto}" if departments else "{chiave}"
        out.add(prefix)
        for v in value.values():
            walk(v, f"{prefix}.{wildcard}", out)
    else:
        walk(value, prefix, out)


#: raw path -> python type names / a few string samples, filled while walking (used to document the table)
TYPES: dict = {}
SAMPLES: dict = {}


def _note(prefix: str, obj) -> None:
    TYPES.setdefault(prefix, set()).add(type(obj).__name__)
    if isinstance(obj, str):
        samples = SAMPLES.setdefault(prefix, [])
        if obj[:30] not in samples and len(samples) < 8:
            samples.append(obj[:30])


def walk(obj, prefix: str, out: set) -> None:
    _note(prefix, obj)
    if isinstance(obj, dict):
        if not obj:
            out.add(prefix + " {}")
        reading = {"key", "value", "source"} <= set(obj)
        fact = {"valore", "id", "fonte"} <= set(obj) or {"value", "id", "source", "severity"} <= set(obj)
        for k, v in obj.items():
            if (reading and k == "value") or (fact and k in ("valore", "value")):
                walk_value(v, f"{prefix}.{k}", out)
            else:
                walk(v, f"{prefix}.{k}", out)
    elif isinstance(obj, list):
        out.add(prefix + "[]")
        for v in obj:
            walk(v, prefix + "[]", out)
    else:
        out.add(prefix)


# ---------------------------------------------------------------- the table

HEADING = re.compile(r"^###\s+(.+?)\s*$")
CELL_CODE = re.compile(r"^`?(.*?)`?$")


def parse_table(text: str) -> dict:
    """{section: [(old_path, new_path, type_col, done)]} for every section of the document.

    `done` is True when the optional sixth cell (`Fatto`) is non-empty: the response then carries the
    NEW path; otherwise it still carries the OLD one."""
    sections: dict = {}
    current = None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            current = m.group(1).strip("` ").replace("`", "")
            sections.setdefault(current, [])
            continue
        if current is None or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("`."):
            continue
        old = cells[0].strip("`")
        new = cells[1].strip("`")
        if old.startswith(".[]"):       # a shape whose root is a list: `.[]` stands for `[]`
            old = old[1:]
        if new.startswith(".[]"):
            new = new[1:]
        sections[current].append((old, new, cells[2], cells[-1].lower().startswith("fatto")))
    return sections


def sse_names(text: str) -> dict:
    """{"SSE <new name>": "SSE <old name>"}: the section headings keep the old names, the plancia serves the new."""
    out = {}
    for line in text.split("## Endpoint coperti")[0].splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if line.startswith("| `") and len(cells) >= 2 and re.fullmatch(r"[a-z_]+", cells[0]) and re.fullmatch(r"[a-z_]+", cells[1]):
            out[f"SSE {cells[1]}"] = f"SSE {cells[0]}"
    return out


def expected_paths(sections: dict, section: str, seen=()) -> set:
    paths: set = set()
    for old, new, typ, done in sections.get(section, []):
        served = new if done else old          # the key the plancia serves for this row
        paths.add(served)
        paths.add(served.replace(" {}", ""))
        m = re.match(r"`?shape:(\w+)", typ)
        if m and m.group(1) not in seen:
            sub = expected_paths(sections, f"shape {m.group(1)}", seen + (m.group(1),))
            base = "" if served == "." else served.replace(" {}", "")
            paths |= {base + p for p in sub}
    return paths


def matches(path: str, expected: set) -> bool:
    if path in expected:
        return True
    for e in expected:
        if "{" in e:
            rx = re.escape(e)
            rx = re.sub(r"\\\{[a-z_]+\\\}", lambda _m: "[^.\\[\\]]*", rx)
            if re.fullmatch(rx, path):
                return True
    return False


# ---------------------------------------------------------------- the observation

def synthetic_root() -> Path:
    r = Path(tempfile.mkdtemp(prefix="contract-keys-"))
    (r / "factory.config.yaml").write_text(
        "pattern_version: '2.48'\ngrafo_conoscenza:\n  enabled: true\n", encoding="utf-8")
    (r / "analytics/events").mkdir(parents=True)
    (r / "analytics/events/2026-11.jsonl").write_text(json.dumps(
        {"ts": "2026-11-20T10:00:01Z", "task_id": "T-1", "actor_id": "probe", "state": "done"}) + "\n",
        encoding="utf-8")
    return r


def request(port: int, method: str, path: str, body: dict | None = None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    data = json.dumps(body).encode() if body is not None else None
    conn.request(method, path, body=data, headers={"Content-Type": "application/json"} if data else {})
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8", errors="replace")
    conn.close()
    try:
        return resp.status, json.loads(raw)
    except ValueError:
        return resp.status, raw


GET_CASES = [
    "/api/state", "/api/identity", "/api/stato-dati", "/api/fatti",
    "/api/grafo/mappa?refresh=1", "/api/grafo/ricerca?q=a&offset=0&limit=5&refresh=0",
    "/api/grafo/citazioni?id=x&offset=0&limit=5", "/api/grafo/nodo?id=x&hop=1",
    "/api/grafo/nodo", "/api/grafo/cerca?q=a", "/api/rilievi", "/healthz",
]
POST_CASES = [
    ("/api/invia", {"text": "/help"}),
    ("/api/invia", {"text": "/promote x", "confirm": True}),
    ("/api/invia", {}),
    ("/api/rispondi", {"text": "si"}),
    ("/api/voce", {"enable": True}),
    ("/api/voce", {"enable": False}),
    ("/api/rilievi/azione", {"action": "scarta", "id": "x", "reason": "m"}),
    ("/api/rilievi/azione", {"action": "riclassifica", "id": "x", "class": "c"}),
    ("/api/rilievi/azione", {"action": "conferma", "id": "x"}),
    ("/api/rilievi/azione", []),
]


def observe_http(port: int) -> dict:
    """{section: set(paths)} for the JSON endpoints, on the running plancia."""
    seen: dict = {}
    for url in GET_CASES:
        _status, body = request(port, "GET", url)
        name = "GET " + url.split("?")[0]
        out = seen.setdefault(name, set())
        for pair in url.partition("?")[2].split("&"):
            if pair:
                out.add(f".in.{pair.split('=')[0]}")
        if isinstance(body, (dict, list)):
            walk(body, "", out)
    for url, payload in POST_CASES:
        name = "POST " + url
        out = seen.setdefault(name, set())
        _status, body = request(port, "POST", url, payload)
        if isinstance(body, (dict, list)):
            walk(body, "", out)
        # input keys: reported with the marker `<in>` so the table can list them as `.in.<key>`
        if isinstance(payload, dict):
            for k in payload:
                out.add(f".in.{k}")
    return seen


def observe_sse(port: int, server, seconds: float = 3.0) -> dict:
    from visual.api import events
    events.HEARTBEAT_S = 0.3
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    conn.request("GET", "/api/eventi")
    resp = conn.getresponse()
    seen: dict = {}
    stop = time.monotonic() + seconds
    kind = None
    closer = None

    def read_line():
        return resp.readline().decode("utf-8").rstrip("\n")

    while True:
        if closer is None and time.monotonic() > stop:
            closer = threading.Thread(target=lambda: (server.shutdown(), server.server_close()), daemon=True)
            closer.start()
        try:
            line = read_line()
        except OSError:
            break
        if not line and resp.isclosed():
            break
        if line.startswith("event: "):
            kind = line[7:]
        elif line.startswith("data: "):
            out = seen.setdefault("SSE " + kind, set())
            walk(json.loads(line[6:]), "", out)
            if kind == "close":
                break
    conn.close()
    return seen


def observe(root: Path | None, settle: float = 2.0) -> dict:
    from visual.config import load
    from visual.server import build
    from visual.server import PortBusy
    base = root or synthetic_root()
    port = None
    for p in range(18930, 18950):
        config = replace(load(ROOT), enabled=True, port=p)
        try:
            server, plancia = build(base, config)
        except (PortBusy, OSError):
            continue
        port = p
        break
    if port is None:
        raise RuntimeError("no free port in 18930-18949")
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    time.sleep(settle)   # let the first reads of the collectors finish
    seen = observe_http(port)
    sse = observe_sse(port, server)
    seen.update(sse)
    for table in (TYPES, SAMPLES):
        for raw in list(table):
            merged = table.setdefault(normalise(raw), set() if table is TYPES else [])
            if merged is not table[raw]:
                if table is TYPES:
                    merged |= table[raw]
                else:
                    merged.extend(x for x in table[raw] if x not in merged and len(merged) < 8)
    return {k: {normalise(p) for p in v} for k, v in seen.items()}


def collector_detail_keys() -> set:
    """`detail` keyword names passed to `Reading.ok(...)` in the collectors (rare branches the
    synthetic root cannot reach)."""
    skip = {"unit", "label", "empty", "data_at"}
    keys: set = set()
    for f in sorted((ROOT / "visual/collectors").rglob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "ok"
                    and getattr(n.func.value, "id", "") == "Reading"):
                keys |= {k.arg for k in n.keywords if k.arg and k.arg not in skip}
    return keys


def consumers(key: str) -> list:
    dirs = ["visual/static", "visual/collectors", "voice", "tools/a11y", "tests", "visual/api", "visual"]
    cmd = ["grep", "-rlw", "--include=*.js", "--include=*.cjs", "--include=*.mjs", "--include=*.py",
           "--include=*.html", "--exclude=contract-keys.md", "--", key] + [d for d in dirs if (ROOT / d).exists()]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return sorted(set(res.stdout.split()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--consumers")
    ap.add_argument("--settle", type=float, default=2.0, help="seconds to wait before observing")
    args = ap.parse_args()
    if args.consumers:
        print("\n".join(consumers(args.consumers)))
        return 0
    seen = observe(Path(args.root).resolve() if args.root else None, args.settle)
    if args.dump:
        for name in sorted(seen):
            print("==", name)
            for p in sorted(seen[name]):
                print(p)
        return 0
    sections = parse_table(TABLE.read_text(encoding="utf-8"))
    missing = []
    sse_heading = sse_names(TABLE.read_text(encoding="utf-8"))
    for name, paths in sorted(seen.items()):
        name_in_table = sse_heading.get(name, name)
        exp = expected_paths(sections, name_in_table if name_in_table in sections else name.rsplit("/", 1)[0] + "/*")
        for p in sorted(paths):
            if not matches(p, exp) and not matches(p.replace(" {}", ""), exp):
                missing.append((name, p))
    # secondary oracle: `detail` keywords of the collectors (rare branches); each one needs a row in
    # `shape Detail` (relative path `.key`) or anywhere as `.detail.key`
    detail_rows = {(new if done else old) for old, new, _t, done in sections.get("shape Detail", [])}
    table_text = TABLE.read_text(encoding="utf-8")
    for k in sorted(collector_detail_keys()):
        if f".{k}" not in detail_rows and f".{k}[]" not in detail_rows and f"`.detail.{k}`" not in table_text:
            missing.append(("collectors", f".detail.{k}"))
    for name, p in missing:
        print(f"MISSING  {name}  {p}")
    total = sum(len(v) for v in seen.values())
    print(f"{total} observed key paths in {len(seen)} sections; {len(missing)} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
