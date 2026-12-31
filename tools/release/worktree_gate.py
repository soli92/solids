#!/usr/bin/env python3
"""
worktree_gate.py — Local gates on an immutable SHA through git worktree.

Creates a detached worktree on a specific SHA, runs the gate commands in
order, and guarantees cleanup even on error or interruption.

Invariants:
  R.WG1  worktree always --detach (no branch moved)
  R.WG2  git hooks disabled: -c core.hooksPath=/dev/null
  R.WG3  cleanup guaranteed even on error (atexit + signal handler)
  R.WG4  exit code of every command read without a pipe
  R.WG5  worktree in a temporary directory, never in the repo

Usage:
  python3 tools/release/worktree_gate.py \\
    --repo <repo_path> \\
    --sha <commit_sha> \\
    --cmd "npm run lint" \\
    --cmd "npm test" \\
    [--node-modules-symlink <path>] \\
    [--workdir <subdir_in_wt>]

Exit 0  = all the commands PASS
Exit 1  = at least one command FAIL (with the output of the failed command)
"""
from __future__ import annotations

import argparse
import atexit
import os
import shutil
import signal
import subprocess
import sys
import tempfile


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Gate locali su SHA immutabile tramite git worktree."
    )
    p.add_argument("--repo", required=True, help="Absolute path of the git repo")
    p.add_argument("--sha", required=True, help="SHA of the commit on which to run the gates")
    p.add_argument(
        "--cmd",
        dest="commands",
        action="append",
        default=[],
        metavar="CMD",
        help="Comando gate (ripetibile, eseguito in ordine)",
    )
    p.add_argument(
        "--node-modules-symlink",
        default="",
        help="Absolute path to link as node_modules in the worktree",
    )
    p.add_argument(
        "--workdir",
        default="",
        help="Worktree subdirectory to use as cwd (default: worktree root)",
    )
    return p.parse_args()


def run(cmd: list[str], cwd: str | None = None) -> subprocess.CompletedProcess:
    """Run a command and return the result with stdout+stderr combined."""
    return subprocess.run(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace"
    )


def create_worktree(repo: str, sha: str, wt_path: str) -> None:
    """Create a detached worktree with hooks disabled (R.WG1, R.WG2)."""
    # Best-effort fetch (non-blocking if the remote is unreachable)
    run(["git", "-C", repo, "fetch", "--quiet", "origin"])

    result = run([
        "git", "-C", repo,
        "-c", "core.hooksPath=/dev/null",
        "worktree", "add", "--detach", wt_path, sha,
    ])
    if result.returncode != 0:
        print(f"[worktree-gate ERROR] git worktree add fallito:\n{result.stdout}", file=sys.stderr)
        sys.exit(1)


def remove_worktree(repo: str, wt_path: str) -> None:
    """Remove the worktree (R.WG3). Called by atexit and the signal handler."""
    if os.path.isdir(wt_path):
        run(["git", "-C", repo, "worktree", "remove", "--force", wt_path])


def setup_symlinks(wt_path: str, node_modules_symlink: str) -> None:
    """Create the node_modules symlink if requested."""
    if not node_modules_symlink:
        return
    target = os.path.join(wt_path, "node_modules")
    if os.path.exists(target) or os.path.islink(target):
        return
    os.symlink(node_modules_symlink, target)
    print(f"[worktree-gate] symlink node_modules -> {node_modules_symlink}")


def run_gates(wt_path: str, commands: list[str], workdir: str) -> int:
    """
    Run the gate commands in order.
    Exit code read without a pipe (R.WG4).
    Return 0 if all the commands PASS, 1 at the first FAIL.
    """
    cwd = os.path.join(wt_path, workdir) if workdir else wt_path

    for cmd_str in commands:
        print(f"[worktree-gate] Esecuzione: {cmd_str}")
        # Runs via shell=True to support complex commands (flags; pipes inside the gate
        # commands themselves are fine; it is the reading of the exit code *of this wrapper*
        # that must happen without a pipe — R.WG4).
        result = subprocess.run(
            cmd_str,
            shell=True,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace"
        )
        # Always show output (not only on error) for transparency
        if result.stdout:
            print(result.stdout, end="")
        if result.returncode != 0:
            print(
                f"[worktree-gate FAIL] '{cmd_str}' ha restituito exit {result.returncode}.",
                file=sys.stderr,
            )
            return 1
        print(f"[worktree-gate PASS] '{cmd_str}'")

    return 0


def main() -> int:
    args = parse_args()

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        print(f"[worktree-gate ERROR] repo non trovato: {repo}", file=sys.stderr)
        return 1

    if not args.commands:
        print("[worktree-gate] Nessun comando gate dichiarato. PASS (lista vuota lecita).")
        return 0

    # Create a temporary directory for the worktree (R.WG5)
    wt_parent = tempfile.mkdtemp(prefix="wt-gate-")
    wt_path = os.path.join(wt_parent, "wt")

    # Cleanup garantito (R.WG3)
    def cleanup() -> None:
        remove_worktree(repo, wt_path)
        if os.path.isdir(wt_parent):
            shutil.rmtree(wt_parent, ignore_errors=True)

    atexit.register(cleanup)
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda s, f: sys.exit(1))

    create_worktree(repo, args.sha, wt_path)
    setup_symlinks(wt_path, args.node_modules_symlink)

    rc = run_gates(wt_path, args.commands, args.workdir)

    # cleanup is run by atexit
    return rc


if __name__ == "__main__":
    sys.exit(main())
