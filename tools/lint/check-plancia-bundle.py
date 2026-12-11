#!/usr/bin/env python3
"""Check: the committed plancia bundle (visual/static/dist/) matches the source in visual/web/.

Copies visual/web/ (without node_modules and build output) into a temporary directory, runs
`npm ci` from the lockfile and the build with the output directory overridden to a temporary
path, then compares the result byte by byte with visual/static/dist/. The committed bundle is
never written. Reports every file that is missing, extra or different.

The build is reproducible (stable file names, relative base, no timestamps): with --twice the
check builds two times and requires identical output before comparing, so a non-deterministic
build is reported as such instead of being papered over in the comparison.

Outcomes (exit code):
  0  match
  1  divergence (files listed)
  3  not observable: visual/web/, Node 22 or npm missing, or the build could not run.
     Never reported as green.

Usage:
    python3 tools/lint/check-plancia-bundle.py [--root <repo>] [--twice] [--json]
Runs in CI only (job with Node 22), never on the path of someone using the plancia.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

OK, DIVERGENT, NOT_OBSERVABLE = 0, 1, 3
NODE_MAJOR = 22


class NotObservable(Exception):
    pass


def _run(cmd: list[str], cwd: pathlib.Path) -> None:
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    except OSError as exc:
        raise NotObservable(f"cannot run {cmd[0]}: {exc}")
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
        raise NotObservable(f"`{' '.join(cmd)}` failed (exit {proc.returncode}):\n" + "\n".join(tail))


def check_tools() -> None:
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node:
        raise NotObservable("Node not found on PATH")
    if not npm:
        raise NotObservable("npm not found on PATH")
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    try:
        major = int(out.lstrip("v").split(".")[0])
    except ValueError:
        raise NotObservable(f"unreadable Node version: {out!r}")
    if major != NODE_MAJOR:
        raise NotObservable(f"Node {out} found, the bundle is built with Node {NODE_MAJOR}")


def snapshot(directory: pathlib.Path) -> dict[str, bytes]:
    return {
        p.relative_to(directory).as_posix(): p.read_bytes()
        for p in sorted(directory.rglob("*")) if p.is_file()
    }


def diff(expected: dict[str, bytes], actual: dict[str, bytes]) -> list[str]:
    """Lines naming every file that diverges: `expected` is the committed bundle."""
    lines = []
    for name in sorted(set(expected) | set(actual)):
        if name not in actual:
            lines.append(f"missing from the rebuild (committed but not produced): {name}")
        elif name not in expected:
            lines.append(f"not committed (produced by the rebuild): {name}")
        elif expected[name] != actual[name]:
            lines.append(f"differs from the rebuild: {name}")
    return lines


def rebuild(work: pathlib.Path, builds: int) -> list[dict[str, bytes]]:
    results = []
    for i in range(builds):
        out = work / f"out{i}"
        _run(["npm", "run", "build", "--", "--outDir", str(out), "--emptyOutDir"], work / "web")
        results.append(snapshot(out))
    return results


def run_check(root: pathlib.Path, twice: bool) -> tuple[int, list[str]]:
    web = root / "visual" / "web"
    dist = root / "visual" / "static" / "dist"
    if not (web / "package.json").is_file() or not (web / "package-lock.json").is_file():
        return NOT_OBSERVABLE, [f"{web} (package.json + package-lock.json) is missing"]
    if not dist.is_dir():
        return DIVERGENT, [f"{dist} is missing: no committed bundle"]
    try:
        check_tools()
        with tempfile.TemporaryDirectory(prefix="plancia-bundle-") as tmp:
            work = pathlib.Path(tmp)
            shutil.copytree(web, work / "web",
                            ignore=shutil.ignore_patterns("node_modules", "dist"))
            _run(["npm", "ci", "--no-audit", "--no-fund"], work / "web")
            builds = rebuild(work, 2 if twice else 1)
    except NotObservable as exc:
        return NOT_OBSERVABLE, [str(exc)]
    if twice:
        unstable = diff(builds[0], builds[1])
        if unstable:
            return DIVERGENT, ["the build is not reproducible (two rebuilds differ):"] + unstable
    lines = diff(snapshot(dist), builds[0])
    return (DIVERGENT, lines) if lines else (OK, [])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[2]))
    ap.add_argument("--twice", action="store_true", help="build twice and require identical output")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    code, lines = run_check(pathlib.Path(args.root), args.twice)
    status = {OK: "ok", DIVERGENT: "divergent", NOT_OBSERVABLE: "not-observable"}[code]
    if args.json:
        print(json.dumps({"status": status, "findings": lines}, indent=2))
    elif code == OK:
        print("plancia bundle: visual/static/dist/ matches visual/web/")
    else:
        label = "NOT OBSERVABLE (not green)" if code == NOT_OBSERVABLE else "DIVERGENT"
        print(f"plancia bundle: {label}")
        for line in lines:
            print(f"  - {line}")
        if code == DIVERGENT:
            print("  rebuild and commit: cd visual/web && npm ci && npm run build")
    return code


if __name__ == "__main__":
    try:  # Windows cp1252 console (TSK-1167)
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:  # script copied alone (tests, snapshots): no lint_comune next to it
        pass
    sys.exit(main())
