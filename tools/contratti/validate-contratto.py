#!/usr/bin/env python3
"""Validate a JSON contract between agents against the versioned schema.

Usage: validate-contratto.py <contract|schema-path> <file.json>
  <contract> is the name of a schema in schemas/contratti/ (proposed_pages,
  task_package) or the path of a .json schema file.

Exit: 0 valid; 1 not valid (malformed or non-conforming file);
      2 schema missing/unreadable or keyword outside the allowlist. Never 0 without a schema.

What it does NOT guarantee: a valid shape does not prove the truth of the content. A
claim with a well-formed citation may cite a nonexistent source or one that does not say
what is claimed; the validator checks only structure, types and patterns.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from tools.lib.schema_min import SchemaError, validate  # noqa: E402

SCHEMAS = ROOT / "schemas" / "contratti"


def resolve_schema(name: str) -> Path:
    direct = Path(name)
    if direct.suffix == ".json" or direct.exists():
        return direct
    return SCHEMAS / f"{name}.schema.json"


def main(argv: list) -> int:
    if len(argv) != 3:
        print(__doc__.split("Exit:")[0].strip(), file=sys.stderr)
        return 2
    schema_path = resolve_schema(argv[1])
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"schema illeggibile {schema_path}: {exc}", file=sys.stderr)
        return 2
    try:
        doc = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"non valido: file illeggibile o JSON malformato: {exc}")
        return 1
    try:
        errors = validate(doc, schema)
    except SchemaError as exc:
        print(f"schema non utilizzabile: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("non valido:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("valido")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
