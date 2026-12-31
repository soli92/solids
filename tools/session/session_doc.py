#!/usr/bin/env python3
"""
session_doc.py — support module for session-sync (EP-069 US-313 TSK-719).

It offers reusable primitives:

  scan_secrets(text)          -> list[dict]
      Search secret patterns in the text. Return a list of matches with
      {pattern_name, start, end, replacement}.

  redact_secrets(text)        -> tuple[str, int]
      Apply in-place redaction. Return (redacted_text, n_match).

  load_manifest(path)         -> dict
      Load raw/.extraction-manifest.json. Return {} if absent or malformed.

  update_manifest(path, key, entry) -> None
      Non-destructive merge: read the JSON, add/overwrite the key,
      rewrite the whole file. It does not touch other people's entries.

  check_integrity(md_text)    -> tuple[bool, str]
      Check parseable frontmatter + 7 mandatory headers in the expected order.
      Return (ok: bool, detail: str).

  check_duplicate(manifest, fs_dir, session_label) -> str | None
      Check double dedup (manifest + filesystem).
      Return None if ok, or an error message to give back to the caller.

Pure stdlib: no external dependencies.
Cross-platform: no ':' in generated file names.
"""
from __future__ import annotations

import importlib.util
import json
import re
import textwrap
from pathlib import Path
from typing import Any


def _load_serialize():
    """Import serializza() from the manifest merge driver: single source of the format."""
    driver = Path(__file__).resolve().parent.parent / "wiki" / "manifest_union_driver.py"
    spec = importlib.util.spec_from_file_location("_manifest_union_driver", driver)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.serializza


serializza = _load_serialize()

# ---------------------------------------------------------------------------
# Secret scan
# ---------------------------------------------------------------------------

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("bearer_token",   re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)),
    ("jwt",            re.compile(r"eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+")),
    ("pat",            re.compile(r"[Pp][Aa][Tt][\s_-]*[:=]\s*[A-Za-z0-9]{20,}")),
    ("secret_generic", re.compile(r"[Ss][Ee][Cc][Rr][Ee][Tt][\s_-]*[:=]\s*[^\s]{10,}", re.IGNORECASE)),
    ("token_generic",  re.compile(r"[Tt][Oo][Kk][Ee][Nn][\s_-]*[:=]\s*[^\s]{10,}", re.IGNORECASE)),
]

_REDACTION = "[secret redatto]"


def scan_secrets(text: str) -> list[dict]:
    """
    Search all the secret patterns in the text.

    Return a list of dicts:
        {pattern_name: str, start: int, end: int, matched: str}
    sorted by position in the text (ascending start).
    """
    results: list[dict] = []
    for name, pattern in _SECRET_PATTERNS:
        for m in pattern.finditer(text):
            results.append(
                {
                    "pattern_name": name,
                    "start": m.start(),
                    "end": m.end(),
                    "matched": m.group(0),
                }
            )
    results.sort(key=lambda x: x["start"])
    return results


def redact_secrets(text: str) -> tuple[str, int]:
    """
    Replace the secrets found with `[secret redatto]`.

    The replacement starts from the end of the text so as not to shift
    the offsets of the previous matches.

    Return (redacted_text, n_match).
    """
    matches = scan_secrets(text)
    if not matches:
        return (text, 0)

    # Replace starting from the latest match
    for m in reversed(matches):
        text = text[: m["start"]] + _REDACTION + text[m["end"] :]
    return (text, len(matches))


# ---------------------------------------------------------------------------
# Manifest helpers
# ---------------------------------------------------------------------------

def load_manifest(path: str | Path) -> dict:
    """
    Load the JSON manifest. Return {} if absent or malformed.
    It does not raise exceptions.
    """
    p = Path(path)
    if not p.exists():
        return {}
    try:
        content = p.read_text(encoding="utf-8").strip()
        if not content:
            return {}
        return json.loads(content)
    except (json.JSONDecodeError, OSError):
        return {}


def update_manifest(path: str | Path, key: str, entry: dict) -> None:
    """
    Add or update the `key` key in the JSON manifest.
    Non-destructive merge: it does not touch other people's entries.
    Rewrites the whole file.

    Raise OSError if the write fails.
    """
    p = Path(path)
    manifest = load_manifest(p)
    manifest[key] = entry
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(serializza(manifest), encoding="utf-8")


# ---------------------------------------------------------------------------
# Integrity check
# ---------------------------------------------------------------------------

_REQUIRED_H2 = [
    "## Sommario",
    "## Decisioni prese",
    "## Artefatti toccati",
    "## Task avanzati",
    "## Gap aperti",
    "## Insight",
    "## Token cost",
]


def check_integrity(md_text: str) -> tuple[bool, str]:
    """
    Check the integrity of the document produced by session-sync.

    Checks:
      A. Parseable YAML frontmatter (delimited by '---').
      B. The 7 mandatory ## headers present in the expected order.

    Return (True, "") if all is ok, or (False, "<error detail>").
    """
    # A. Frontmatter
    if md_text.startswith("---"):
        try:
            parts = md_text.split("---", 2)
            if len(parts) >= 3:
                fm_text = parts[1]
                # Check parseability with a mini YAML parser (key: value only)
                _parse_simple_yaml(fm_text)
            else:
                return (False, "Frontmatter non chiuso: mancano i delimitatori '---'.")
        except ValueError as e:
            return (False, f"Frontmatter non parseable: {e}")
    else:
        return (False, "Frontmatter assente (il documento deve iniziare con '---').")

    # B. Header obbligatori nell'ordine
    body_lines = md_text.split("\n")
    h2_found = [ln.rstrip() for ln in body_lines if ln.startswith("## ")]

    # Check order: every required header must appear in the right order
    h2_iter = iter(h2_found)
    for required in _REQUIRED_H2:
        found = False
        for h in h2_iter:
            if h == required:
                found = True
                break
        if not found:
            return (False, f"Header '## ...' mancante o fuori ordine: '{required}'.")

    return (True, "")


def _parse_simple_yaml(text: str) -> dict:
    """
    Minimal YAML parser: accepts only `key: value` and simple lists.
    Used only to verify that the frontmatter is parseable without raising
    exceptions from external libraries.
    Raise ValueError if it finds a non-parseable structure (e.g. tab in YAML).
    """
    result: dict[str, Any] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "\t" in line:
            raise ValueError(f"Tab character non ammesso in YAML: {line!r}")
        if ":" in stripped:
            key, _, _ = stripped.partition(":")
            result[key.strip()] = True  # semplificato: verifica solo struttura
    return result


# ---------------------------------------------------------------------------
# Dedup check
# ---------------------------------------------------------------------------

def check_duplicate(manifest: dict, sessions_dir: str | Path, session_label: str) -> str | None:
    """
    Check double dedup (Agreement #8):
      Layer A — manifest lookup
      Layer B — filesystem check

    Return None if ok (no duplicate), or an error string.
    """
    manifest_key = f"raw/sessions/{session_label}"

    # Layer A — manifest lookup
    if manifest_key in manifest:
        return (
            f"session-sync: entry duplicata nel manifest per {session_label} — "
            "skip scrittura. Causa: questa sessione e' gia' stata chiusa in precedenza."
        )

    # Layer B — filesystem check
    fs_path = Path(sessions_dir) / f"{session_label}.md"
    if fs_path.exists():
        return (
            f"session-sync: file {fs_path} gia' presente su disco ma assente dal manifest. "
            "Stato inconsistente — rifiuto scrittura per evitare sovrascrittura. "
            "Azione richiesta: verificare manualmente il file e il manifest."
        )

    return None  # tutto ok


# ---------------------------------------------------------------------------
# CLI (diagnostica + update-manifest, unica scrittura ammessa)
# ---------------------------------------------------------------------------

def _main() -> None:
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        prog="session_doc.py",
        description="Diagnostica session-doc: secret scan + integrity check.",
    )
    sub = parser.add_subparsers(dest="cmd")

    scan_p = sub.add_parser("scan", help="Scan a file for secrets")
    scan_p.add_argument("file", help="Path of the file to scan")

    check_p = sub.add_parser("check", help="Check the integrity of a session file")
    check_p.add_argument("file", help="Path of the .md file to check")

    manifest_p = sub.add_parser("manifest", help="Show the manifest")
    manifest_p.add_argument("path", help="Path of the JSON manifest")

    upd_p = sub.add_parser(
        "update-manifest",
        help="Add/update an entry in the manifest in the canonical format",
    )
    upd_p.add_argument("path", help="Path of the JSON manifest")
    upd_p.add_argument("key", help="Key of the entry")
    grp = upd_p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--entry-json", help="Entry as a JSON string (object)")
    grp.add_argument("--entry-file", help="File containing the entry in JSON")

    args = parser.parse_args()

    if args.cmd == "scan":
        text = Path(args.file).read_text(encoding="utf-8")
        matches = scan_secrets(text)
        if matches:
            for m in matches:
                print(f"[{m['pattern_name']}] pos {m['start']}-{m['end']}: {m['matched'][:40]!r}…")
        else:
            print("Nessun secret rilevato.")
    elif args.cmd == "check":
        text = Path(args.file).read_text(encoding="utf-8")
        ok, detail = check_integrity(text)
        if ok:
            print("OK — integrità verificata.")
        else:
            print(f"FAIL — {detail}")
            sys.exit(1)
    elif args.cmd == "manifest":
        m = load_manifest(args.path)
        print(serializza(m), end="")
    elif args.cmd == "update-manifest":
        try:
            raw = args.entry_json if args.entry_json is not None else Path(args.entry_file).read_text(encoding="utf-8")
            entry = json.loads(raw)
        except (json.JSONDecodeError, OSError) as e:
            print(f"FAIL — entry non valida: {e}", file=sys.stderr)
            sys.exit(1)
        if not isinstance(entry, dict):
            print("FAIL — l'entry deve essere un oggetto JSON.", file=sys.stderr)
            sys.exit(1)
        update_manifest(args.path, args.key, entry)
        print(f"OK — manifest aggiornato: {args.key}")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    _main()
