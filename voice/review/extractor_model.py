"""Real model of the extractor: `claude -p` in the cloud, with the cost of every block.

The transport is injectable: a function `prompt -> stdout` (JSON of `claude -p --output-format json`).
The real one starts only with REVIEW_MODELLO_REALE=1 and if `claude` is installed; otherwise the provider
is off and `NotObservable` is raised: never an empty extraction passed off as "no finding".
Only one block of segments goes to the model, within `max_chars`: a larger block does not start.

For every block `{token_in, token_out, costo, durata}` is recorded; `--costs <file>` prints their sum.
If the response reports no tokens or cost, the field stays None: nothing is estimated.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Callable

from voice.review.session_costs import read_records
from voice.review.extractor_prompt import INSTRUCTIONS, parse_response, build_prompt

MAX_CHARS = 20000
ENV_VAR = "REVIEW_MODELLO_REALE"   # environment variable name: part of the setup of the people who use it


class NotObservable(RuntimeError):
    """Provider off or unreachable: no extraction took place."""


class BlockTooLarge(ValueError):
    pass


def minimal_options(model: str | None, system: str) -> list[str]:
    """`claude` options that reduce the loaded context to the task's (checked with `--help`): no session
    saving, no tools, MCP only those passed (none), no commands and skills, no customisation (`--safe-mode`:
    CLAUDE.md, hooks, plugins), system prompt ONLY the task's, explicit model if configured."""
    o = ["-p", "--output-format", "json", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
         "--disable-slash-commands", "--safe-mode", "--system-prompt", system]
    if model:
        o += ["--model", model]
    return o


def call_claude(exe: str, user: str, system: str, model: str | None = None, timeout: float = 300,
                directory: str | None = None) -> subprocess.CompletedProcess:
    """One call to `claude -p` with minimal context. The working directory is temporary and outside the repo,
    so CLAUDE.md and the project memory are not loaded. The user text goes through stdin."""
    with tempfile.TemporaryDirectory(prefix="review-claude-") as tmp:
        return subprocess.run([exe, *minimal_options(model, system)], input=user, capture_output=True,
                              text=True, timeout=timeout, cwd=directory or tmp)


def find_claude() -> str | None:
    """`claude` when `voice_channel.review.claude_bin` is empty: PATH, then the VS Code extension (the newest).
    This way the versioned configuration does not carry the path of one machine."""
    found = shutil.which("claude")
    if found:
        return found
    import glob
    pattern = os.path.expanduser("~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude")
    candidates = sorted(glob.glob(pattern), reverse=True)
    return candidates[0] if candidates else None


def claude_transport(prompt: str, executable: str | None = None, model: str | None = None) -> str:
    """`executable`: path of `claude` (voice_channel.review.claude_bin); empty = `find_claude()` (PATH, then the
    VS Code extension). `model`: voice_channel.review.modello; empty = the CLI default."""
    if os.environ.get(ENV_VAR) != "1":
        raise NotObservable(f"real model off: {ENV_VAR}=1 not set")
    exe = executable or find_claude()
    if not exe or not os.access(exe, os.X_OK):
        raise NotObservable(f"`claude` not found ({exe or 'not in the PATH'})")
    system, user = INSTRUCTIONS, prompt
    if prompt.startswith(INSTRUCTIONS):          # the task goes in the system prompt, the block through stdin
        user = prompt[len(INSTRUCTIONS):].lstrip()
    else:
        system = "Esegui il compito descritto nel messaggio dell'utente."   # text the model reads
    r = call_claude(exe, user, system, model)
    if r.returncode != 0:
        raise NotObservable(f"`claude -p` failed (not authenticated?): {r.stderr.strip()[:200]}")
    return r.stdout


def _record(envelope: dict, duration: float) -> dict:
    usage = envelope.get("usage") or {}
    return {"token_in": usage.get("input_tokens"), "token_out": usage.get("output_tokens"),
            "costo": envelope.get("total_cost_usd"), "durata": round(duration, 3)}


class ExtractorModel:
    def __init__(self, transport: Callable[[str], str] | None = None, max_chars: int = MAX_CHARS,
                 clock: Callable[[], float] | None = None, executable: str | None = None,
                 model: str | None = None):
        self.executable, self.model = executable, model
        self.transport = transport or (lambda prompt: claude_transport(prompt, executable, model))
        self.max_chars = max_chars
        self.clock = clock or time.monotonic
        self.costs: list[dict] = []

    def __call__(self, segments: list[dict], confirmed: list[dict] | None = None) -> list[dict]:
        prompt = build_prompt(segments, confirmed)
        if len(prompt) > self.max_chars:
            raise BlockTooLarge(f"block of {len(prompt)} characters over the limit {self.max_chars}")
        t0 = self.clock()
        try:
            output = self.transport(prompt)
        except NotObservable:
            raise
        except Exception as ex:
            raise NotObservable(f"provider unreachable: {ex}") from ex
        duration = self.clock() - t0
        try:
            envelope = json.loads(output)
        except ValueError as ex:
            raise NotObservable(f"provider output is not JSON: {ex}") from ex
        if not isinstance(envelope, dict) or not isinstance(envelope.get("result"), str):
            raise NotObservable("provider output without `result`")
        self.costs.append(_record(envelope, duration))
        return parse_response(envelope["result"])


def sum_costs(costs: list[dict]) -> dict:
    def total(k):
        v = [c[k] for c in costs if c.get(k) is not None]
        return sum(v) if v else None
    return {"blocchi": len(costs), "token_in": total("token_in"), "token_out": total("token_out"),
            "costo": total("costo"), "durata": total("durata")}


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--costs":
        costs = read_records(argv[1])
        print(json.dumps(sum_costs(costs), ensure_ascii=False))
        return 0
    print("usage: extractor_model --costs <session costs file (.costi.jsonl)>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
