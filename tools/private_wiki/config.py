#!/usr/bin/env python3
"""Resolve the `private_wiki` block of factory.config.yaml into effective keys (EP-131, TSK-1387).

Single entry point for every private-wiki tool: the lint check, the signature module, the egress
barrier and `/query --private` read the block only through `load()`. Nobody else re-implements the
profile rules.

Profiles are presets of the agreed keys only (ADR-EP131-001, agreement 8 and 18); they add no
enforcement code:

| profile        | effective enabled | --private | --save-private | egress_guard.mode | expose.*      |
|----------------|-------------------|-----------|----------------|-------------------|---------------|
| `chiuso`       | false (forced)    | no        | n/a            | block (forced)    | false (forced)|
| `consultabile` | as configured     | yes       | no             | block (forced)    | false (forced)|
| `custom`       | as configured     | yes       | yes            | as configured     | as configured |

`expose.*` has no effect in the first increment (MCP, plancia, tech site and graph hooks come in the
second one): a `true` value only produces a warning.

With `enabled` false (configured or forced) nothing reads the path: `resolve_path()` raises
`PrivateWikiDisabled`, and `load()` never touches the home directory, git or the private folder.

Path expansion: `~` becomes `Path.home()` and `<factory_id>` the factory id; the template is split on
both `/` and `\\` and rebuilt with `Path`, so no separator is hard-wired (Windows). A relative path is
resolved against the repo root, so that the lint check (TSK-1388) reports it as "inside the repo".

`factory_id`: the configured value, or the folder name of the main checkout (from
`git rev-parse --git-common-dir`), which is the same in every worktree; without git, the repo folder name.

What it does NOT guarantee: it validates shape, not safety. Whether the path is outside the repo is
TSK-1388's lint check, not this module.

CLI: `python3 tools/private_wiki/config.py [--root R] [--json]` prints the effective keys.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

BLOCK = "private_wiki"
PROFILES = ("chiuso", "consultabile", "custom")
MODES = ("block", "warn")
EXPOSE_KEYS = ("mcp", "plancia", "tech_site", "graph")
DEFAULT_PATH = "~/.factory-private/<factory_id>/"
FACTORY_ID_TOKEN = "<factory_id>"
_SEP_RE = re.compile(r"[\\/]+")
_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")

REPO_ROOT = Path(__file__).resolve().parents[2]


class ProfileError(ValueError):
    """The block is malformed: unknown profile, invalid mode, wrong type."""


class PrivateWikiDisabled(RuntimeError):
    """The path was requested while the private wiki is off."""


@dataclass(frozen=True)
class PrivateWikiConfig:
    enabled: bool                      # effective value, after the profile
    configured_enabled: bool
    profile: str
    path_template: str
    factory_id: Optional[str]          # configured value; None = derived on resolve_path()
    egress_mode: str                   # effective
    expose: Dict[str, bool]            # effective
    allow_private_query: bool
    allow_save_private: bool
    repo_root: Path
    warnings: List[str] = field(default_factory=list)

    def resolve_factory_id(self) -> str:
        if not self.enabled:
            raise PrivateWikiDisabled("private_wiki is off: the factory id is not resolved")
        return self.factory_id or _derive_factory_id(self.repo_root)

    def resolve_path(self) -> Path:
        """Absolute path of the private corpus. Raises PrivateWikiDisabled when off."""
        if not self.enabled:
            raise PrivateWikiDisabled(
                "private_wiki is off (enabled: false or profile chiuso): the path is not read"
            )
        return expand_path(self.path_template, self.resolve_factory_id(), self.repo_root)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "configured_enabled": self.configured_enabled,
            "profile": self.profile,
            "path": self.path_template,
            "factory_id": self.factory_id,
            "egress_guard": {"mode": self.egress_mode},
            "expose": dict(self.expose),
            "allow_private_query": self.allow_private_query,
            "allow_save_private": self.allow_save_private,
            "warnings": list(self.warnings),
        }


def expand_path(template: str, factory_id: str, repo_root: Path) -> Path:
    """Expand `~` and `<factory_id>` without hard-wiring a separator."""
    if not _ID_RE.match(factory_id) or factory_id in (".", ".."):
        raise ProfileError(f"factory_id not usable in a path: {factory_id!r}")
    text = template.replace(FACTORY_ID_TOKEN, factory_id)
    drive_abs = re.match(r"^[A-Za-z]:[\\/]", text)
    parts = [p for p in _SEP_RE.split(text) if p]
    if not parts:
        raise ProfileError("private_wiki.path is empty")
    if parts[0] == "~":
        return Path.home().joinpath(*parts[1:])
    if drive_abs:
        return Path(parts[0] + "\\").joinpath(*parts[1:])
    if text[:1] in ("/", "\\"):
        return Path(Path.cwd().anchor or "/").joinpath(*parts)
    return Path(repo_root).joinpath(*parts)


def _derive_factory_id(repo_root: Path) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return Path(repo_root).resolve().name
    if out.returncode != 0 or not out.stdout.strip():
        return Path(repo_root).resolve().name
    common = Path(out.stdout.strip())
    if not common.is_absolute():
        common = Path(repo_root) / common
    common = common.resolve()
    name = (common.parent if common.name == ".git" else common).name
    return name[:-4] if name.endswith(".git") else name


def _read_block(repo_root: Path) -> Optional[Dict[str, Any]]:
    import yaml  # PyYAML is a CI dependency (ci.yml)

    cfg_path = Path(repo_root) / "factory.config.yaml"
    if not cfg_path.is_file():
        return None
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return data.get(BLOCK)


def from_block(block: Optional[Dict[str, Any]], repo_root: Optional[Path] = None) -> PrivateWikiConfig:
    """Resolve an already-parsed block (None = absent = off with defaults)."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    block = {} if block is None else block
    if not isinstance(block, dict):
        raise ProfileError(f"{BLOCK} must be a mapping, found {type(block).__name__}")
    warnings: List[str] = []

    enabled = block.get("enabled", False)
    if not isinstance(enabled, bool):
        raise ProfileError(f"{BLOCK}.enabled must be a boolean, found {enabled!r}")
    profile = block.get("profile", "chiuso")
    if profile not in PROFILES:
        raise ProfileError(
            f"{BLOCK}.profile unknown: {profile!r} (allowed: {', '.join(PROFILES)})"
        )
    path_template = block.get("path") or DEFAULT_PATH
    if not isinstance(path_template, str):
        raise ProfileError(f"{BLOCK}.path must be a string")
    factory_id = block.get("factory_id")
    if factory_id is not None and not isinstance(factory_id, str):
        raise ProfileError(f"{BLOCK}.factory_id must be a string or null")

    guard = block.get("egress_guard") or {}
    if not isinstance(guard, dict):
        raise ProfileError(f"{BLOCK}.egress_guard must be a mapping")
    mode = guard.get("mode", "block")
    if mode not in MODES:
        raise ProfileError(f"{BLOCK}.egress_guard.mode unknown: {mode!r} (allowed: block, warn)")

    expose_raw = block.get("expose") or {}
    if not isinstance(expose_raw, dict):
        raise ProfileError(f"{BLOCK}.expose must be a mapping")
    unknown = sorted(set(expose_raw) - set(EXPOSE_KEYS))
    if unknown:
        raise ProfileError(f"{BLOCK}.expose unknown keys: {', '.join(unknown)}")
    expose = {k: expose_raw.get(k, False) for k in EXPOSE_KEYS}
    for k, v in expose.items():
        if not isinstance(v, bool):
            raise ProfileError(f"{BLOCK}.expose.{k} must be a boolean")

    if profile == "custom":
        eff_enabled, eff_mode, eff_expose = enabled, mode, expose
        allow_query, allow_save = True, True
        if mode == "warn":
            warnings.append("egress_guard.mode: warn — the barrier warns and does not block commits")
        if any(expose.values()):
            warnings.append("expose.* true has no effect in the first increment (second increment)")
    else:
        eff_enabled = enabled and profile == "consultabile"
        eff_mode = "block"
        eff_expose = {k: False for k in EXPOSE_KEYS}
        allow_query = profile == "consultabile"
        allow_save = False
        if profile == "chiuso" and enabled:
            warnings.append("profile chiuso forces enabled: false")
        if mode == "warn":
            warnings.append(f"profile {profile} forces egress_guard.mode: block (warn ignored)")
        if any(expose.values()):
            warnings.append(f"profile {profile} forces expose.*: false")

    return PrivateWikiConfig(
        enabled=eff_enabled,
        configured_enabled=enabled,
        profile=profile,
        path_template=path_template,
        factory_id=factory_id,
        egress_mode=eff_mode,
        expose=eff_expose,
        allow_private_query=allow_query and eff_enabled,
        allow_save_private=allow_save and eff_enabled,
        repo_root=root,
        warnings=warnings,
    )


def load(repo_root: Optional[Path] = None) -> PrivateWikiConfig:
    """Read and resolve `private_wiki` from `<repo_root>/factory.config.yaml`."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    return from_block(_read_block(root), root)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(REPO_ROOT))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        cfg = load(Path(args.root))
    except ProfileError as exc:
        print(f"[private_wiki] config error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(cfg.as_dict(), indent=2, ensure_ascii=False))
        return 0
    state = "on" if cfg.enabled else "off"
    print(f"[private_wiki] {state} · profile {cfg.profile} · egress_guard {cfg.egress_mode}")
    for w in cfg.warnings:
        print(f"[private_wiki] warning: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
