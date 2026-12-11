"""Reads the `visual_channel:` gate from factory.config.yaml.

PyYAML when available, regex fallback otherwise — same convention as
`tools/analytics/sprint-progress.py`. The gate is opt-in: missing or `false`
means off, and off means the command exits with code 0.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


def project_root(start: Path | None = None) -> Path:
    """Walks up until factory.config.yaml is found. Fallback: cwd."""
    here = (start or Path(__file__)).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "factory.config.yaml").is_file():
            return candidate
    return Path.cwd()


@dataclass(frozen=True)
class VisualConfig:
    enabled: bool
    host: str
    port: int
    stale_after_seconds: int
    runtime_timeout_seconds: int
    pattern_version: str
    #: Name shown at the top of the page. Default «Plancia» (see `_DEFAULTS`).
    title: str = "Plancia"
    #: PM coordination report (EP-070). Operator config, relative to the root: empty =
    #: `analytics/coordinamento/config-<git user.name>.json`. Source (config key `fonte`):
    #: `worktree` (also sees `status:` values not yet committed) or `commit` (HEAD only).
    coordination_config: str = ""
    coordination_source: str = "worktree"

    @property
    def address(self) -> str:
        return f"http://{self.host}:{self.port}"


#: `titolo` (the config key, kept Italian: it is part of factory.config.yaml) is read into the
#: `title` field: the name the page carries at the top and in the tab title. The default stays «Plancia», so a factory that does not declare it keeps its behaviour;
#: whoever declares it puts the project name there, which is what a person recognises on opening
#: the page. «Plancia» describes the tool, not the work being looked at.
_DEFAULTS = {"enabled": False, "host": "127.0.0.1", "port": 8756, "stale_after_seconds": 120,
             "runtime_timeout_seconds": 300, "titolo": "Plancia"}


def _parse_with_yaml(text: str) -> dict | None:
    try:
        import yaml  # type: ignore
    except ImportError:
        return None
    try:
        return yaml.safe_load(text) or {}
    except Exception:
        return None


def _parse_block_with_regex(text: str, block: str) -> dict:
    """Extracts the `key: value` pairs of a top-level block, without YAML."""
    out: dict = {}
    match = re.search(rf"^{re.escape(block)}:\s*$", text, re.M)
    if not match:
        return out
    for line in text[match.end():].splitlines():
        if line.strip() and not line.startswith((" ", "\t")):
            break  # end of block: new top-level key
        pair = re.match(r"\s+([a-z_]+):\s*([^#\n]+)", line)
        if pair:
            out[pair.group(1)] = pair.group(2).strip()
    return out


def _coerce(raw: dict) -> dict:
    out = dict(_DEFAULTS)
    for key, default in _DEFAULTS.items():
        if key not in raw or raw[key] is None:
            continue
        value = raw[key]
        if isinstance(default, bool):
            out[key] = value if isinstance(value, bool) else str(value).strip().lower() == "true"
        elif isinstance(default, int):
            try:
                out[key] = int(str(value).strip().strip("'\""))
            except ValueError:
                pass
        else:
            out[key] = str(value).strip().strip("'\"")
    return out


def load(root: Path | None = None) -> VisualConfig:
    root = root or project_root()
    path = root / "factory.config.yaml"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""

    parsed = _parse_with_yaml(text)
    if parsed is not None:
        raw = parsed.get("visual_channel") or {}
        pattern = str(parsed.get("pattern_version", "") or "")
    else:
        raw = _parse_block_with_regex(text, "visual_channel")
        found = re.search(r"^pattern_version:\s*\"?([\d.]+)", text, re.M)
        pattern = found.group(1) if found else ""

    values = _coerce(raw if isinstance(raw, dict) else {})
    values["title"] = values.pop("titolo")   # config key `titolo` -> field `title`
    # Nested sub-block: only PyYAML reads it. Without it the defaults apply — the regex
    # fallback flattens blocks and cannot tell `config:` from other keys.
    coord = raw.get("coordinamento") if isinstance(raw, dict) and parsed is not None else None
    coord = coord if isinstance(coord, dict) else {}
    return VisualConfig(pattern_version=pattern,  # type: ignore[arg-type]
                        coordination_config=str(coord.get("config") or ""),
                        coordination_source=str(coord.get("fonte") or "worktree"),
                        **values)
