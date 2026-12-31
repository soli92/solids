#!/usr/bin/env python3
"""resolve_repo.py — effective paths of a Cypress test repo and of its source.

    python3 tools/cypress/resolve_repo.py <name>
    python3 tools/cypress/resolve_repo.py --list

Reads the `cypress_pipeline:` registry of factory.config.yaml (line-by-line parsing,
without PyYAML, like tools/vcs/smlib/factory_config.py) and returns in JSON, for the
test repo and for the source repo of the tested application:

- the effective path: the factory submodule, or the personal clone declared
  by the operator in `tools/vcs/.env.local-repos` (gitignored) or in the environment, with the
  same `LOCAL_REPO_<NAME>` keys as `sm_update --from-local`;
- the source used (`submodule` | `override`), so whoever reads always knows where work happens;
- the remote of the effective path compared with that of the submodule in .gitmodules.

Read-only: no writes, no git command that modifies state.

Outcomes (`status` field, exit code):
  ok        0  paths resolved; possible warnings in `warnings` (e.g. different remote)
  disabled  0  `cypress_pipeline.enabled` is false: no resolution
  error     1  submodule not initialized, nonexistent override, unreadable registry
  usage     2  invalid arguments or repo not in the registry
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "tools" / "vcs"))

from smlib.factory_config import load_env_file  # noqa: E402  (tools/vcs/smlib, del master)

ENV_FILE = Path("tools") / "vcs" / ".env.local-repos"
GIT_TIMEOUT = 15  # seconds: all of them are local reads, beyond that the repo has a problem


class GitError(RuntimeError):
    """git not executable or timed out: the result would be incomplete."""


def git_out(args: List[str], cwd: Path) -> str:
    """stdout of git (stripped); "" if git exits with an error (e.g. missing remote).

    Timeout or missing git raise GitError: in that case the resolution is
    incomplete and must not exit as a success.
    """
    try:
        proc = subprocess.run(["git", *args], cwd=str(cwd), text=True,
                              capture_output=True, timeout=GIT_TIMEOUT, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"git {' '.join(args)} in {cwd}: timeout dopo {GIT_TIMEOUT}s") from exc
    except OSError as exc:
        raise GitError(f"git {' '.join(args)} in {cwd}: {exc}") from exc
    if proc.returncode != 0:
        return ""
    return proc.stdout.strip()
REPO_FIELDS = (
    "name", "test_path", "layout", "source", "source_path", "source_branch",
    "conventions_ref", "conventions_status", "reporter",
)
DEFAULT_REPORTER = "generic"


# ---------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------

def _value(raw: str) -> str:
    """Scalar value: without inline comment and without quotes."""
    value = raw.strip()
    if value[:1] in ("'", '"'):
        quote = value[0]
        end = value.find(quote, 1)
        return value[1:end] if end > 0 else value[1:]
    return value.split("#", 1)[0].strip()


def load_registry(root: Path) -> Optional[dict]:
    """`cypress_pipeline:` block as {enabled, reporter, repos[]}; None if the block is missing."""
    try:
        text = (root / "factory.config.yaml").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"(?m)^cypress_pipeline:[ \t]*\n((?:[ \t]+[^\n]*\n?|[ \t]*\n)*)", text)
    if not m:
        return None

    enabled = False
    reporter = DEFAULT_REPORTER
    repos: List[Dict[str, str]] = []
    current: Optional[Dict[str, str]] = None
    for line in m.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        en = re.match(r"^  enabled:\s*(.*)$", line)
        if en:
            enabled = _value(en.group(1)).lower() == "true"
            continue
        rep = re.match(r"^  reporter:\s*(.*)$", line)
        if rep:
            reporter = _value(rep.group(1)) or DEFAULT_REPORTER
            continue
        item = re.match(r"^    -\s+(\w+):\s*(.*)$", line)
        if item:
            current = {}
            repos.append(current)
            current[item.group(1)] = _value(item.group(2))
            continue
        field = re.match(r"^      (\w+):\s*(.*)$", line)
        if field and current is not None:
            current[field.group(1)] = _value(field.group(2))
    return {"enabled": enabled, "reporter": reporter, "repos": [r for r in repos if r.get("name")]}


# ---------------------------------------------------------------------------
# Risoluzione
# ---------------------------------------------------------------------------

def env_key(name: str) -> str:
    return "LOCAL_REPO_" + re.sub(r"[^A-Za-z0-9]", "_", name).upper()


def _normalize_remote(url: str) -> str:
    """Comparable remote: without credentials, without trailing .git, lowercase."""
    url = url.strip().rstrip("/")
    url = re.sub(r"^(https?://)[^/@]+@", r"\1", url)
    if url.endswith(".git"):
        url = url[:-4]
    return url.lower()


@functools.lru_cache(maxsize=None)
def _gitmodules_urls(root: Path) -> Dict[str, str]:
    """{path: url} from .gitmodules, read once per process."""
    out = git_out(["config", "-f", ".gitmodules", "--get-regexp", r"^submodule\..*\.(path|url)$"],
                  cwd=root)
    paths: Dict[str, str] = {}
    urls: Dict[str, str] = {}
    for entry in out.splitlines():
        key, _, value = entry.partition(" ")
        section, _, kind = key.rpartition(".")
        (paths if kind == "path" else urls)[section] = value.strip()
    return {p: urls.get(s, "") for s, p in paths.items()}


def _expected_remote(root: Path, rel_path: str) -> str:
    """URL of the submodule in .gitmodules for the given path ("" if absent)."""
    return _gitmodules_urls(root).get(rel_path, "")


def _is_repo_root(path: Path) -> bool:
    """True if `path` is the root of a git repo of its own (not the folder of an empty submodule)."""
    if not (path / ".git").exists():
        return False
    top = git_out(["rev-parse", "--show-toplevel"], cwd=path)
    return bool(top) and Path(top).resolve() == path.resolve()


def resolve_one(root: Path, name: str, rel_path: str, overrides: Dict[str, str]) -> dict:
    """Effective path of a repo (test or source) and the source used."""
    key = env_key(name)
    override = overrides.get(key) or os.environ.get(key, "")
    out = {
        "name": name,
        "registered_path": rel_path,
        "override_key": key,
        "source": "override" if override else "submodule",
        "path": None,
        "branch": None,
        "commit": None,
        "remote": None,
        "expected_remote": _expected_remote(root, rel_path) or None,
        "remote_match": None,
        "errors": [],
        "warnings": [],
    }

    if override:
        path = Path(override).expanduser()
        if not path.is_dir():
            out["errors"].append(f"override {key} punta a un path inesistente: {override}")
            return out
        if not _is_repo_root(path):
            out["errors"].append(f"override {key} non e' la radice di un repo git: {override}")
            return out
    else:
        path = root / rel_path
        if not _is_repo_root(path):
            target = rel_path[len("code_repos/"):] if rel_path.startswith("code_repos/") else rel_path
            out["errors"].append(
                f"submodule {rel_path} non inizializzato: "
                f"python3 tools/vcs/sm_doctor.py --target {target} "
                f"(oppure dichiarare un clone personale in {ENV_FILE.as_posix()} con {key})")
            return out

    out["path"] = path.resolve().as_posix()
    # a submodule normally sits in detached HEAD on the pointer commit: branch None, commit set
    branch = git_out(["rev-parse", "--abbrev-ref", "HEAD"], cwd=path)
    out["branch"] = branch if branch and branch != "HEAD" else None
    out["commit"] = git_out(["rev-parse", "--short", "HEAD"], cwd=path) or None
    remote = git_out(["remote", "get-url", "origin"], cwd=path)
    out["remote"] = remote or None
    if remote and out["expected_remote"]:
        out["remote_match"] = _normalize_remote(remote) == _normalize_remote(out["expected_remote"])
        if not out["remote_match"]:
            out["warnings"].append(
                f"remote di {out['path']} ({_normalize_remote(remote)}) diverso dal submodule "
                f"registrato ({_normalize_remote(out['expected_remote'])})")
    return out


def resolve(root: Path, name: str) -> tuple[dict, int]:
    registry = load_registry(root)
    # opt-in capability: missing block = off (like enabled: false), not an error
    if registry is None or not registry["enabled"]:
        return {"status": "disabled", "repo": name,
                "message": "cypress_pipeline.enabled e' false: nessuna risoluzione"}, 0
    entry = next((r for r in registry["repos"] if r.get("name") == name), None)
    if entry is None:
        names = ", ".join(r["name"] for r in registry["repos"])
        return {"status": "usage", "errors": [f"repo '{name}' non nel registro; disponibili: {names}"],
                "warnings": []}, 2
    missing = [f for f in ("test_path", "source", "source_path") if not entry.get(f)]
    if missing:
        return {"status": "error", "repo": name,
                "errors": [f"voce del registro incompleta, mancano: {', '.join(missing)}"]}, 1

    overrides = load_env_file(root / ENV_FILE)
    test = resolve_one(root, entry["name"], entry["test_path"], overrides)
    source = resolve_one(root, entry["source"], entry["source_path"], overrides)
    errors = test["errors"] + source["errors"]
    warnings = test["warnings"] + source["warnings"]
    expected_branch = entry.get("source_branch", "")
    if (expected_branch and expected_branch != "da_confermare"
            and source["branch"] and source["branch"] != expected_branch):
        warnings.append(f"sorgente su {source['branch']}, registro indica {expected_branch}: "
                        "i selettori si verificano su un branch diverso da quello registrato")
    result = {
        "status": "error" if errors else "ok",
        "repo": name,
        "layout": entry.get("layout"),
        "conventions_status": entry.get("conventions_status"),
        "conventions_ref": entry.get("conventions_ref") or None,
        "source_branch": entry.get("source_branch"),
        "reporter": entry.get("reporter") or registry.get("reporter") or DEFAULT_REPORTER,
        "test": test,
        "source": source,
        "errors": errors,
        "warnings": warnings,
    }
    return result, 1 if errors else 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Effective paths of a Cypress test repo.")
    parser.add_argument("name", nargs="?", help="name of the repo in the cypress_pipeline.repos registry")
    parser.add_argument("--list", action="store_true", help="list the registered repos")
    parser.add_argument("--root", default=str(_ROOT), help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = Path(args.root)

    if args.list:
        registry = load_registry(root) or {"enabled": False, "repos": []}
        print(json.dumps({"status": "ok", "enabled": registry["enabled"],
                          "repos": [{f: r.get(f) for f in REPO_FIELDS} for r in registry["repos"]]},
                         ensure_ascii=False, indent=2))
        return 0
    if not args.name:
        parser.print_usage(sys.stderr)
        return 2

    try:
        result, code = resolve(root.resolve(), args.name)
    except GitError as exc:
        result, code = {"status": "error", "repo": args.name, "errors": [str(exc)]}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
