#!/usr/bin/env python3
"""
factory_cache.py — persistent caches for the factory tools.

Location: `<git common dir>/factory-cache/<name>/`, shared by all the worktrees of the same
clone; outside git, `<root>/.factory-cache/<name>/`. A cache is never authoritative: it can be
deleted at any time and no tool may depend on it.

Format: JSON only, written atomically (temporary file in the same directory, then
`os.replace`). No pickle. The file name of an entry is the sha256 of the key serialized in
canonical form; the key is also stored inside the file and re-checked on read. The key is a
JSON-serializable dict and must contain the cache schema version of the caller. The stored
fields keep their Italian names ("chiave", "valore", "voci") because they are the on-disk and
status format.

Cap: 50 MB per cache. When exceeded, the entries with the oldest mtime are removed until the size
drops under 80 %. Every successful read refreshes the mtime of the entry.

Fail-open: corrupted entry or different key -> None (and overwrite on the next write); a write
error -> a single warning on stderr and the run goes on. A cache failure never changes the result
nor the exit code of the caller. With `FACTORY_CACHE=off` nothing is read or written.

USAGE:
  python3 tools/lib/factory_cache.py svuota [<name>]
  python3 tools/lib/factory_cache.py stato
DEPENDENCIES: stdlib only (Python >= 3.9) and, when available, git.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GIT_DIR_NAME = "factory-cache"
FALLBACK_DIR_NAME = ".factory-cache"
CAP_BYTES = 50 * 1024 * 1024
REDUCTION_RATIO = 0.8

_warned = False


def disabled():
    return os.environ.get("FACTORY_CACHE", "").strip().lower() == "off"


def _warn(msg):
    """One warning per process: a broken cache must not flood the output."""
    global _warned
    if not _warned:
        _warned = True
        print(f"factory_cache: {msg} (cache ignorata)", file=sys.stderr)


_BASES = {}
_BASES_LOCK = threading.Lock()


def _base(root=None):
    """Directory that holds the caches: on the git common dir, fallback `<root>/.factory-cache`.

    The result is memoized per absolute root: the git common dir does not change within the process
    and a `git rev-parse` for every entry read cost, with thousands of entries, more than the work saved."""
    root = Path(root) if root else ROOT
    key = str(root.resolve())
    with _BASES_LOCK:
        if key not in _BASES:
            _BASES[key] = _resolve_base(root)
        return _BASES[key]


def _resolve_base(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-common-dir"],
                             capture_output=True, text=True, timeout=5)
        raw = out.stdout.strip()
        if out.returncode == 0 and raw:
            common = Path(raw)
            if not common.is_absolute():
                common = root / common
            return common.resolve() / GIT_DIR_NAME
    except (OSError, subprocess.SubprocessError):
        pass
    return root / FALLBACK_DIR_NAME


def cache_dir(name, root=None):
    """Directory of the cache `name` (it is not created)."""
    return _base(root) / name


def _canonical_key(key):
    return json.dumps(key, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _entry_file(name, key, root=None):
    h = hashlib.sha256(_canonical_key(key).encode("utf-8")).hexdigest()
    return cache_dir(name, root) / (h + ".json")


def read(name, key, root=None):
    """Value stored for `key`, or None (missing, corrupted, different key, cache off)."""
    if disabled():
        return None
    try:
        f = _entry_file(name, key, root)
        with open(f, "r", encoding="utf-8") as fh:
            entry = json.load(fh)
        if not isinstance(entry, dict) or entry.get("chiave") != json.loads(_canonical_key(key)):
            return None
        value = entry["valore"]
        try:
            os.utime(f, None)
        except OSError:
            pass
        return value
    except (OSError, ValueError, KeyError, TypeError):
        return None


def write(name, key, value, root=None):
    """Store `value` for `key`. True if written; never raises."""
    if disabled():
        return False
    tmp = None
    try:
        f = _entry_file(name, key, root)
        f.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"chiave": json.loads(_canonical_key(key)), "valore": value},
                          ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=str(f.parent), prefix=".tmp-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.replace(tmp, f)
        tmp = None
        _apply_cap(f.parent, protected=f)
        return True
    except Exception as exc:  # fail-open: any cache failure is only a warning
        _warn(f"scrittura non riuscita in '{name}': {exc}")
        return False
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _entries(directory):
    out = []
    try:
        for e in os.scandir(directory):
            if e.is_file() and e.name.endswith(".json") and not e.name.startswith(".tmp-"):
                st = e.stat()
                out.append((st.st_mtime_ns, st.st_size, e.path))
    except OSError:
        pass
    return out


def _apply_cap(directory, protected=None, cap=None):
    """Above the cap, delete the oldest entries until the size drops under 80 %."""
    cap = CAP_BYTES if cap is None else cap
    entries = _entries(directory)
    total = sum(v[1] for v in entries)
    if total <= cap:
        return
    target = cap * REDUCTION_RATIO
    for _, size, path in sorted(entries):
        if total < target:
            break
        if protected is not None and Path(path) == Path(protected):
            continue
        try:
            os.unlink(path)
            total -= size
        except OSError:
            pass


def clear(name=None, root=None):
    """Delete the cache `name`, or all of them if None. Returns the number of entries deleted."""
    base = _base(root)
    targets = [base / name] if name else ([base] if base.exists() else [])
    n = 0
    for b in targets:
        n += len(_entries(b)) if name else sum(len(_entries(d)) for d in b.iterdir() if d.is_dir())
        shutil.rmtree(b, ignore_errors=True)
    return n


def status(root=None):
    """{name: {"voci": n, "byte": b}} for every existing cache."""
    base = _base(root)
    out = {}
    try:
        for d in sorted(base.iterdir()):
            if d.is_dir():
                entries = _entries(d)
                out[d.name] = {"voci": len(entries), "byte": sum(v[1] for v in entries)}
    except OSError:
        pass
    return out


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ["svuota"] and len(a) <= 2:
        n = clear(a[1] if len(a) == 2 else None)
        print(f"svuotate {n} voci")
        return 0
    if a == ["stato"]:
        print(f"cache: {_base()}")
        s = status()
        for name, v in s.items():
            print(f"  {name}: {v['voci']} voci, {v['byte']} byte")
        if not s:
            print("  (vuota)")
        return 0
    print("uso: factory_cache.py svuota [<nome>] | stato", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
