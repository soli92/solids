#!/usr/bin/env python3
"""Private wiki lint: path outside the repo, no links either way, no submodule node (EP-131).

Three groups of findings, all skipped (exit 0, said out loud) while `private_wiki` is effectively off:

* path (agreements 19-20): ERROR if the resolved path (symlinks followed) is inside the factory repo;
  WARNING if it is a git repo sharing a remote with the factory; permanent WARNING with
  `egress_guard.mode: warn`.
* links (O5): ERROR for any reference, in a TRACKED file, to the private corpus: the resolved path
  (absolute, `~/` form), a markdown link into it, a `[[slug]]` whose slug exists only under the private
  path. The template `~/.factory-private/<factory_id>/` is not a private path and never triggers.
  Broken private -> shared links are WARNING and are read only with `--local-report`.
* submodule (O6): no gitlink (mode 160000) and no `.gitmodules` url pointing to the private repo
  (its remotes, plus its path). Necessary, not sufficient: the master itself is a gitlink in a parent
  repo, so an empty `ls-files` says nothing about the parent.

The output carries `file:line` and the finding kind, never the private slug or path text: it gets pasted
into tickets. (The only exception is `--local-report`, which names private files.)

What it does NOT guarantee: it does not look at file CONTENT beyond link syntax (that is the egress
barrier), and a private slug equal to a shared one is not distinguishable from the shared page.

Usage:
    python3 tools/lint/check-private-wiki.py [--root R] [--json] [--strict] [--local-report]
Exit code: 0 even with findings; with --strict 1 if there is at least one ERROR.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set
from urllib.parse import unquote, urlparse

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.private_wiki import config as pwc  # noqa: E402

MAX_BYTES = 2_000_000
SKIP_DIRS = {".git", ".search"}
MD_LINK_RE = re.compile(r"\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+[^)]*)?\)")
WIKILINK_RE = re.compile(r"\[\[([^\]\n]+?)\]\]")
SCP_RE = re.compile(r"^[\w.-]+@([\w.-]+):(.+)$")
SHARED_ROOTS = ("wiki", "management", "design_&_architecture", "raw")


def _finding(severity: str, kind: str, file: str, line: int, message: str) -> Dict[str, object]:
    return {"severity": severity, "kind": kind, "file": file, "line": line, "message": message}


def _git(root: Path, *args: str) -> Optional[str]:
    try:
        out = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True,
                             text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


# --------------------------------------------------------------------------- helpers

def norm_url(url: str, base: Path) -> str:
    """Comparable form of a git remote: `host/path` for network URLs, a real path for local ones."""
    u = url.strip()
    m = SCP_RE.match(u)
    if m:
        body = m.group(1) + "/" + m.group(2)
    elif "://" in u:
        p = urlparse(u)
        if p.scheme == "file":
            return os.path.realpath(unquote(p.path))
        body = (p.hostname or "") + "/" + p.path.lstrip("/")
    elif u.startswith(("/", "./", "../")) or re.match(r"^[A-Za-z]:[\\/]", u):
        return os.path.realpath(u if os.path.isabs(u) else os.path.join(str(base), u))
    else:
        body = u
    body = body.rstrip("/")
    if body.endswith(".git"):
        body = body[:-4]
    return body.lower().rstrip("/")


def remote_urls(repo: Path) -> List[str]:
    out = _git(repo, "remote", "-v") or ""
    return sorted({ln.split()[1] for ln in out.splitlines() if len(ln.split()) >= 2})


def is_toplevel(path: Path) -> bool:
    top = _git(path, "rev-parse", "--show-toplevel")
    return bool(top) and os.path.realpath(top.strip()) == os.path.realpath(str(path))


def inside(child: Path, parent: Path) -> bool:
    c, p = os.path.realpath(str(child)), os.path.realpath(str(parent))
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def private_identifiers(private: Path) -> Set[str]:
    """Normalised remotes of the private repo plus its own real path."""
    ids = {os.path.realpath(str(private))}
    if private.is_dir() and is_toplevel(private):
        ids.update(norm_url(u, private) for u in remote_urls(private))
    return ids


def tracked_files(root: Path) -> List[str]:
    out = _git(root, "ls-files", "-z")
    return [p for p in (out or "").split("\0") if p]


def read_text(path: Path) -> Optional[str]:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    return data.decode("utf-8", errors="replace")


def md_stems(base: Path) -> Set[str]:
    stems: Set[str] = set()
    if not base.is_dir():
        return stems
    for dirpath, dirnames, filenames in os.walk(str(base)):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        stems.update(f[:-3].casefold() for f in filenames if f.endswith(".md"))
    return stems


def wikilink_slug(raw: str) -> str:
    slug = re.split(r"[|#]", raw, 1)[0].strip().replace("\\", "/")
    slug = slug.rsplit("/", 1)[-1]
    return (slug[:-3] if slug.endswith(".md") else slug).casefold()


def md_target(raw: str) -> Optional[str]:
    t = raw.split("#", 1)[0].split("?", 1)[0]
    if t.startswith("file://"):
        t = unquote(urlparse(t).path)
    elif re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", t) and not re.match(r"^[A-Za-z]:[\\/]", t):
        return None  # http:, mailto: ...
    return unquote(t) or None


# --------------------------------------------------------------------------- path (TSK-1388)

def check_path(cfg: pwc.PrivateWikiConfig, root: Path, private: Path) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    if inside(private, root):
        out.append(_finding("ERROR", "path-inside-repo", "factory.config.yaml", 0,
                            "private_wiki.path risolve dentro il repo della factory: il corpus "
                            "privato va tenuto fuori dal repo"))
    if private.is_dir() and is_toplevel(private):
        mine = {norm_url(u, root) for u in remote_urls(root)}
        theirs = {norm_url(u, private) for u in remote_urls(private)}
        if mine & theirs:
            out.append(_finding("WARNING", "path-same-remote", "factory.config.yaml", 0,
                                "il repo del path privato ha lo stesso remote della factory: "
                                "un push potrebbe finire nel repo condiviso"))
    if cfg.egress_mode == "warn":
        out.append(_finding("WARNING", "egress-guard-warn", "factory.config.yaml", 0,
                            "egress_guard.mode: warn — la barriera avvisa e non blocca i commit "
                            "(avviso permanente)"))
    return out


# --------------------------------------------------------------------------- links (TSK-1395)

def _needles(private: Path) -> List[str]:
    real = os.path.realpath(str(private)).rstrip("/\\")
    forms = {str(private).rstrip("/\\"), real, Path(real).as_posix()}
    home = os.path.realpath(str(Path.home()))
    for f in list(forms):
        if f == home or f.startswith(home + os.sep):
            forms.add("~/" + Path(f[len(home):].lstrip("/\\")).as_posix())
    return sorted((f for f in forms if f), key=len, reverse=True)


def check_links(root: Path, private: Path) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    needles = _needles(private)
    boundary = r"(?![A-Za-z0-9._-])"
    needle_re = re.compile("|".join(re.escape(n) for n in needles) + boundary)
    private_only = md_stems(private) - md_stems(root / "wiki")
    for rel in tracked_files(root):
        path = root / rel
        if not path.is_file():
            continue
        text = read_text(path)
        if text is None:
            continue
        is_md = rel.endswith(".md")
        for no, line in enumerate(text.splitlines(), 1):
            if needle_re.search(line):
                out.append(_finding("ERROR", "private-path", rel, no,
                                    "path del corpus privato in un file tracciato"))
                continue
            if not is_md:
                continue
            hit = False
            for m in MD_LINK_RE.finditer(line):
                target = md_target(m.group(1))
                if target is None:
                    continue
                resolved = target if os.path.isabs(target) else os.path.join(str(path.parent), target)
                if inside(Path(os.path.normpath(resolved)), private):
                    hit = True
            if hit:
                out.append(_finding("ERROR", "link-to-private", rel, no,
                                    "link markdown verso il corpus privato"))
                continue
            if private_only and any(wikilink_slug(m.group(1)) in private_only
                                    for m in WIKILINK_RE.finditer(line)):
                out.append(_finding("ERROR", "wikilink-to-private", rel, no,
                                    "wikilink a una pagina che esiste solo nel corpus privato"))
    return out


def check_private_to_shared(root: Path, private: Path) -> List[Dict[str, object]]:
    """Broken private -> shared markdown links. Local report only: names private files."""
    out: List[Dict[str, object]] = []
    if not private.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(str(private)):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            path = Path(dirpath) / name
            text = read_text(path)
            if text is None:
                continue
            for no, line in enumerate(text.splitlines(), 1):
                for m in MD_LINK_RE.finditer(line):
                    target = md_target(m.group(1))
                    if not target:
                        continue
                    if os.path.isabs(target):
                        cand = Path(target)
                    elif target.replace("\\", "/").split("/", 1)[0] in SHARED_ROOTS:
                        cand = root / target
                    else:
                        cand = path.parent / target
                    if inside(cand, root) and not os.path.exists(os.path.normpath(str(cand))):
                        rel = os.path.relpath(str(path), str(private)).replace(os.sep, "/")
                        out.append(_finding("WARNING", "private-to-shared-broken",
                                            "<private>/" + rel, no,
                                            "link rotto dal privato al condiviso (report locale)"))
    return out


# --------------------------------------------------------------------------- submodule (TSK-1396)

def _gitmodules_urls(root: Path) -> List[Dict[str, object]]:
    """[{name, key, url, line}] from the working-tree .gitmodules."""
    gm = root / ".gitmodules"
    if not gm.is_file():
        return []
    out = _git(root, "config", "-f", ".gitmodules", "--get-regexp", r"^submodule\..*\.(url|path)$") or ""
    entries: Dict[str, Dict[str, str]] = {}
    for ln in out.splitlines():
        key, _, val = ln.partition(" ")
        m = re.match(r"^submodule\.(.*)\.(url|path)$", key)
        if m:
            entries.setdefault(m.group(1), {})[m.group(2)] = val.strip()
    lines = gm.read_text(encoding="utf-8", errors="replace").splitlines()
    res = []
    for name, kv in entries.items():
        line = next((i for i, t in enumerate(lines, 1)
                     if re.match(r"^\s*url\s*=\s*" + re.escape(kv.get("url", "\0")) + r"\s*$", t)), 0)
        res.append({"name": name, "url": kv.get("url", ""), "path": kv.get("path", ""), "line": line})
    return res


def check_submodule(root: Path, private: Path) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    ids = private_identifiers(private)
    entries = _gitmodules_urls(root)
    url_hits = {e["path"]: e for e in entries if e["url"] and norm_url(str(e["url"]), root) in ids}
    for e in url_hits.values():
        out.append(_finding("ERROR", "gitmodules-url-private", ".gitmodules", int(e["line"]),
                            "un url di .gitmodules punta al repo privato"))
    staged = _git(root, "ls-files", "-s", "-z") or ""
    for rec in [r for r in staged.split("\0") if r]:
        meta, _, gpath = rec.partition("\t")
        if not meta.startswith("160000"):
            continue
        by_url = gpath in url_hits
        by_path = inside(root / gpath, private)
        by_remote = False
        sub = root / gpath
        if sub.is_dir() and is_toplevel(sub):
            by_remote = any(norm_url(u, sub) in ids for u in remote_urls(sub))
        if by_url or by_path or by_remote:
            out.append(_finding("ERROR", "gitlink-private", gpath, 0,
                                "gitlink (modo 160000) verso il repo privato"))
    return out


# --------------------------------------------------------------------------- driver

def run(root: Path, local_report: bool = False) -> Dict[str, object]:
    root = Path(root)
    res: Dict[str, object] = {"enabled": False, "findings": [], "notes": []}
    findings: List[Dict[str, object]] = []
    try:
        cfg = pwc.load(root)
    except pwc.ProfileError as exc:
        findings.append(_finding("ERROR", "config", "factory.config.yaml", 0, f"blocco private_wiki: {exc}"))
        res["findings"] = findings
        return res
    if not cfg.enabled:
        res["notes"] = ["private_wiki spenta: nessun controllo eseguito"]
        return res
    res["enabled"] = True
    private = cfg.resolve_path()
    findings += check_path(cfg, root, private)
    findings += check_links(root, private)
    findings += check_submodule(root, private)
    if local_report:
        findings += check_private_to_shared(root, private)
    res["findings"] = findings
    return res


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--local-report", action="store_true",
                    help="also report broken private -> shared links (names private files)")
    args = ap.parse_args(argv)
    res = run(Path(args.root), args.local_report)
    findings: List[Dict[str, object]] = res["findings"]  # type: ignore[assignment]
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        for note in res["notes"]:  # type: ignore[union-attr]
            print(f"[private-wiki] {note}")
        for f in findings:
            where = f"{f['file']}:{f['line']}" if f["line"] else str(f["file"])
            print(f"[private-wiki] {f['severity']} {f['kind']} {where} — {f['message']}")
        if res["enabled"] and not findings:
            print("[private-wiki] OK")
    errors = sum(1 for f in findings if f["severity"] == "ERROR")
    return 1 if (args.strict and errors) else 0


if __name__ == "__main__":
    try:  # Windows cp1252 console
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:  # script copied alone: no lint_comune next to it
        pass
    sys.exit(main())
