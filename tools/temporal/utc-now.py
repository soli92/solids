#!/usr/bin/env python3
"""
utc-now.py — Canonical generator of UTC ISO-8601 timestamps.
Cross-platform replacement for utc-now.sh (macOS / Linux / Windows).

ADR-030 §A: format YYYY-MM-DDTHH:MM:SSZ (seconds) or
            YYYY-MM-DDTHH:MM:SS.sssZ (milliseconds).
Used by: build-temporal-context.py, all the EP-011 temporal patterns
         (US-045, US-046, US-047).
Ref: [[temporal-awareness-multiagent-patterns]] §Pattern 1,
     [[temporal-awareness-llm]] §Knowledge cutoff

USAGE:
  python3 tools/temporal/utc-now.py [--precision=seconds|milliseconds]
  python3 tools/temporal/utc-now.py [--precision seconds|milliseconds]
"""
import sys
import argparse
from datetime import datetime, timezone


def utc_now_seconds() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_now_milliseconds() -> str:
    now = datetime.now(timezone.utc)
    ms = now.microsecond // 1000
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{ms:03d}Z"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera timestamp UTC ISO-8601 (ADR-030 §A).",
        add_help=True,
    )
    parser.add_argument(
        "--precision",
        choices=["seconds", "milliseconds"],
        default="seconds",
        help="Precisione timestamp: seconds (default) o milliseconds.",
    )
    args = parser.parse_args()

    if args.precision == "milliseconds":
        print(utc_now_milliseconds())
    else:
        print(utc_now_seconds())

    return 0


if __name__ == "__main__":
    sys.exit(main())
