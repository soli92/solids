"""
voice/runtime/claude_code_adapter.py — Claude Code CLI adapter (EP-041 ext).

Sends the transcribed voice utterance to `claude -p "<text>"` with the full
factory context (CLAUDE.md, wiki, skills, config). The JSON response is
filtered for the TTS and shown in full on the visual channel (stdout).

This adapter turns the voice channel from a "second standalone chatbot" into its
original purpose: a voice front-end for the multi-agent factory.

Prerequisites:
  - Claude Code installed (https://claude.ai/download)
  - ANTHROPIC_API_KEY in the PATH, or OAuth authentication in progress
  - factory.config.yaml in the CWD or in a parent directory

Config (voice_channel.runtime):
  provider: claude-code
  claude_code_bin: ""           # explicit path (auto-detect if empty)
  claude_code_timeout: 120      # max seconds to wait for the response
  claude_code_max_spoken: 500   # max characters synthesized via TTS
  claude_code_model: ""         # "" = use the Claude Code default
  claude_code_allowed_tools: "Read,Glob,Bash(git log*),Bash(git status),Bash(git diff*)"
                                # list of allowed tools (default: read-only)
                                # "*" for full access (requires explicit confirmation)

Note: with allowed_tools="*" Claude Code has full access to the tools (write,
bash execution, etc.). Enable it only after understanding the implications.
The default (read-only) supports status queries, wiki reading, git log.
"""
from __future__ import annotations

import asyncio
import glob
import json
import logging
import re
import shutil
import time
from pathlib import Path
from typing import TYPE_CHECKING, AsyncGenerator

from voice.runtime.factory_runtime import (
    Acknowledgment,
    Artifact,
    Done,
    Error,
    FactoryRuntime,
    Progress,
    Question,
    RuntimeEvent,
    SpokenSummary,
)

if TYPE_CHECKING:
    from voice.config import VoiceConfig

logger = logging.getLogger(__name__)

#: How often a running turn looks at its stop flag while the CLI prints nothing.
_CANCEL_POLL_S = 0.25

# Default tools: read-only access (safe for spoken status queries)
_DEFAULT_ALLOWED_TOOLS = "Read,Glob,Bash(git log*),Bash(git status),Bash(git diff*)"

# ---------------------------------------------------------------------------
# Regexes for the TTS filter
# ---------------------------------------------------------------------------
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]|\x1b[@-Z\\-_]")
_CODE_BLOCK_RE = re.compile(r"```[\s\S]*?```")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_HEADER_RE = re.compile(r"^#{1,6}\s+", re.MULTILINE)
_BOLD_ITALIC_RE = re.compile(r"\*{1,3}(.+?)\*{1,3}", re.DOTALL)
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def _extract_spoken(text: str, max_chars: int = 500) -> str:
    """Strip markup and technical artefacts, return truncated speakable text."""
    text = _ANSI_RE.sub("", text)
    text = _CODE_BLOCK_RE.sub("", text)
    text = _INLINE_CODE_RE.sub(r"\1", text)
    text = _HEADER_RE.sub("", text)
    text = _BOLD_ITALIC_RE.sub(r"\1", text)
    text = _LINK_RE.sub(r"\1", text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    text = " ".join(lines)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


# ---------------------------------------------------------------------------
# Claude Code binary auto-detection
# ---------------------------------------------------------------------------

#: Beyond this length the last line is not a question: it is a paragraph that ends with
#: a question mark. Measured, not eyeballed; see `_final_question`.
_QUESTION_MAX_CHARS = 160


def _final_question(text: str) -> str | None:
    """Is the last line a question addressed to the reader? **A heuristic, declared as such.**

    In `--print` mode there is no structural signal: the headless session announces
    26 tools and `AskUserQuestion` **is not among them** (checked 2026-09-25 by reading
    the `system/init` event). So recognition has to be on the text, and it is better
    to say so here than to let whoever reads the code in six months find out.

    **Measured on 399 real final messages** taken from the transcripts of past sessions:

    | rule | fires on | precision |
    |---|---|---|
    | last line ends with `?` | 9/399 (2.3%) | includes long suggestions, not questions |
    | + at most 160 characters | 5/399 (1.3%) | **5 out of 5 real questions** |
    | + second-person words | 5/399 (1.3%) | identical to the previous one |

    The second-person filter was **dropped on the evidence of the measurement**: it added no
    precision and brought a keyword list that ages and that works for a single language.

    False negatives: 6 out of 399 have a `?` in the last line without ending with it, and of
    those **only one** was a real question. The cost of a false negative is today's behaviour,
    no gate, so it is not a regression.

    The cost of a false positive is one gate too many on the screen, **not a blocked
    dashboard**: the turn is marked finished anyway, so a new command starts all the same.
    """
    without_code = re.sub(r"```.*?```", "", text or "", flags=re.S)
    without_tables = re.sub(r"^\s*[|>].*$", "", without_code, flags=re.M)
    lines = [r.strip() for r in without_tables.splitlines() if r.strip()]
    if not lines:
        return None
    last_line = lines[-1]
    if not last_line.endswith("?") or len(last_line) > _QUESTION_MAX_CHARS:
        return None
    return last_line


#: From `tool_use` to a short, useful phrase. The name of the field that carries the
#: information changes by tool, and showing only the tool («Read») throws away the part that matters.
_SPEAKABLE_FIELDS = ("file_path", "path", "pattern", "description", "command", "url", "query")


def _describe_tool_use(name: str, arguments: dict) -> str:
    """«Read visual/server.py», «Bash esegue i test», «Task docs-dev».

    Kept short on purpose: this text may end up in the TTS, and an absolute path
    read aloud is noise. The dashboard still shows the full detail by reading
    the transcript, which remains the rich source (asymmetric channel, PATTERN §30.1).
    """
    value = ""
    for field_name in _SPEAKABLE_FIELDS:
        raw = arguments.get(field_name)
        if isinstance(raw, str) and raw.strip():
            value = raw.strip()
            break
    if not value:
        return name
    value = value.splitlines()[0]
    if len(value) > 60:
        value = value[:57] + "..."
    return f"{name} {value}"


def _events_from_line(line: str) -> tuple[list[str], str | None, bool]:
    """From an NDJSON line of `--output-format stream-json`: (progress steps, outcome, is_error).

    `outcome is None` until the `result` event arrives: it is the only one that closes the turn.
    A non-JSON line is not a failure (the CLI prints warnings on stdout) and is ignored
    instead of bringing the turn down.
    """
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return [], None, False
    if not isinstance(data, dict):
        return [], None, False

    event_type = data.get("type")
    if event_type == "assistant":
        blocks = ((data.get("message") or {}).get("content")) or []
        progress_steps = [
            _describe_tool_use(b.get("name", "strumento"), b.get("input") or {})
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "tool_use"
        ]
        return progress_steps, None, False
    if event_type == "result":
        return [], str(data.get("result") or ""), bool(data.get("is_error", False))
    return [], None, False


def _session_of(line: str) -> str | None:
    """The CLI session id carried by the ``system/init`` line of ``stream-json``, else ``None``.

    It is the id ``--resume`` takes to continue the conversation (EP-134, TSK-1406). Only ``init`` is
    read: it is the first line of every run, so a turn that dies later still leaves its thread.
    """
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get("type") != "system" or data.get("subtype") != "init":
        return None
    sid = data.get("session_id")
    return sid if isinstance(sid, str) and sid else None


def _find_claude_binary(config_bin: str = "") -> str:
    """Find the claude executable in the order: config → PATH → macOS app → VSCode ext."""
    if config_bin:
        p = Path(config_bin).expanduser()
        if p.exists():
            return str(p)
        raise FileNotFoundError(f"configured claude_code_bin not found: {config_bin}")

    # 1. PATH
    found = shutil.which("claude")
    if found:
        return found

    # 2. macOS Claude Code app (versioned, newest first)
    app_base = Path.home() / "Library/Application Support/Claude/claude-code"
    if app_base.exists():
        versions = sorted(
            (p for p in app_base.iterdir() if p.is_dir()),
            key=lambda p: p.name,
            reverse=True,
        )
        for v in versions:
            binary = v / "claude.app/Contents/MacOS/claude"
            if binary.exists():
                logger.info("ClaudeCodeAdapter: binary found in %s", binary)
                return str(binary)

    # 3. VSCode extension (anthropic.claude-code-*)
    pattern = str(
        Path.home() / ".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"
    )
    matches = sorted(glob.glob(pattern), reverse=True)
    if matches:
        logger.info("ClaudeCodeAdapter: binary found in VSCode ext: %s", matches[0])
        return matches[0]

    raise FileNotFoundError(
        "claude CLI not found. Install Claude Code (https://claude.ai/download) "
        "or set voice_channel.runtime.claude_code_bin in factory.config.yaml."
    )


# ---------------------------------------------------------------------------
# ClaudeCodeAdapter
# ---------------------------------------------------------------------------

class ClaudeCodeAdapter(FactoryRuntime):
    """
    Adapter that delegates every voice utterance to the `claude -p` CLI.

    The factory runs with access to the tools given in claude_code_allowed_tools
    (default: read-only). Claude Code reads CLAUDE.md and applies the whole
    factory context (skills, agents, wiki, config).

    Each turn is a fresh CLI session unless ``submit`` gets a ``thread``: then the CLI runs with
    ``--resume <thread>`` and continues that conversation. The session id of every turn is read from
    ``system/init`` and given back by ``thread_of(session_id)``.
    """

    supports_threads = True

    def __init__(
        self,
        config: "VoiceConfig",
        repo_dir: str | None = None,
    ) -> None:
        self._config = config
        self._repo_dir = repo_dir or str(Path.cwd())
        rt = config.runtime
        self._timeout: int = getattr(rt, "claude_code_timeout", 120)
        self._max_spoken: int = getattr(rt, "claude_code_max_spoken", 500)
        self._allowed_tools: str = getattr(rt, "claude_code_allowed_tools", _DEFAULT_ALLOWED_TOOLS)
        self._model: str = getattr(rt, "claude_code_model", "")
        self._cancelled: dict[str, bool] = {}
        # turn id -> CLI session id read from `system/init`: the thread a later turn resumes
        self._threads: dict[str, str] = {}

        # Auto-detect the binary only once, in the constructor
        try:
            self._bin = _find_claude_binary(getattr(rt, "claude_code_bin", ""))
        except FileNotFoundError as exc:
            self._bin = ""
            self._startup_error = str(exc)
        else:
            self._startup_error = ""

    # ------------------------------------------------------------------
    # submit
    # ------------------------------------------------------------------

    async def submit(
        self, text: str, session_id: str, thread: str | None = None
    ) -> AsyncGenerator[RuntimeEvent, None]:
        """Run `claude -p` in **streaming** mode and iterate over events, progress included.

        It used `--output-format json`, which is not a stream: between the acknowledgment and
        the end nothing arrived for minutes, and `Progress` (one of the seven types of the
        contract) **was emitted by nobody**. Whoever consumed the contract could not tell
        "working" from "stuck": the dashboard showed "the factory is working..." and nothing
        else, and to know more it had to read the child session transcript, that is, go
        around the contract instead of using it.

        `--output-format stream-json --verbose` emits NDJSON: `system/init`, then an
        `assistant` for each step (carrying the `tool_use` blocks), then a closing `result`.
        The progress steps come from there.
        """
        self._cancelled[session_id] = False

        if self._startup_error:
            yield Error(self._startup_error)
            return

        yield Acknowledgment("sto consultando la factory...")

        if self._cancelled.get(session_id):
            return

        # Build the claude -p command
        cmd = [
            self._bin,
            "--print",
            text,
            # `--verbose` is not an extra: the CLI rejects `stream-json` without it
            # when `--print` is used.
            "--output-format", "stream-json",
            "--verbose",
            "--allowedTools", self._allowed_tools,
        ]
        if thread:
            cmd += ["--resume", thread]
        if self._model:
            cmd += ["--model", self._model]

        logger.debug(
            "ClaudeCodeAdapter: starting cmd=%r cwd=%s allowed_tools=%r",
            cmd[0], self._repo_dir, self._allowed_tools,
        )

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self._repo_dir,
            )

        except FileNotFoundError:
            yield Error(
                "claude CLI not found. "
                "Install Claude Code or set claude_code_bin in factory.config.yaml."
            )
            return
        except Exception as exc:
            yield Error(f"Errore avvio ClaudeCode: {exc}")
            return

        if self._cancelled.get(session_id):
            return

        # stderr is drained in parallel: a process that fills the stderr buffer while
        # we read stdout blocks, and the symptom would be a timeout, that is the wrong
        # diagnosis for the wrong cause.
        stderr_task = asyncio.ensure_future(proc.stderr.read())

        deadline = time.monotonic() + self._timeout
        result_text: str | None = None
        is_error_flag = False
        off_protocol: list[str] = []
        timed_out = False
        pending: asyncio.Future | None = None

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            # A short wait, read again: a stop (`cancel`) is seen within `_CANCEL_POLL_S`, not at the
            # next line the CLI prints, which may come minutes later. `readline` keeps what it has read.
            if pending is None:
                pending = asyncio.ensure_future(proc.stdout.readline())
            done, _ = await asyncio.wait({pending}, timeout=min(remaining, _CANCEL_POLL_S))
            if self._cancelled.get(session_id):
                break
            if not done:
                continue
            line_bytes, pending = pending.result(), None
            if not line_bytes:                       # EOF: the process closed stdout
                break

            line = line_bytes.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            cli_session = _session_of(line)
            if cli_session:
                self._threads[session_id] = cli_session
            progress_steps, outcome, line_is_error = _events_from_line(line)
            for step in progress_steps:
                yield Progress(step)
            if outcome is not None:
                result_text, is_error_flag = outcome, line_is_error
                break
            if not line.startswith("{"):
                # A CLI that does not know `stream-json` prints plain text: it is kept
                # aside instead of being lost, and serves as the answer if no `result` arrives.
                off_protocol.append(line)

        if pending is not None and not self._cancelled.get(session_id):
            pending.cancel()
        if timed_out:
            try:
                proc.kill()
                await proc.wait()
            except Exception:
                pass
            stderr_task.cancel()
            yield Error(f"Timeout: la factory non ha risposto in {self._timeout}s.")
            return

        if self._cancelled.get(session_id):
            # A stopped turn stops the CLI too: otherwise the session goes on working unseen.
            if pending is not None:
                pending.cancel()
            try:
                proc.kill()
                await proc.wait()
            except Exception:
                pass
            stderr_task.cancel()
            return

        try:
            stderr_raw = (await stderr_task).decode("utf-8", errors="replace").strip()
        except Exception:
            stderr_raw = ""

        if result_text is None:
            result_text = "\n".join(off_protocol).strip()

        if not result_text:
            yield Error(f"Nessuna risposta dalla factory. {stderr_raw[:200]}")
            return

        if is_error_flag or not result_text:
            err_msg = result_text or stderr_raw[:200] or "Risposta vuota dalla factory."
            yield Error(err_msg[:300])
            return

        # The question is removed from the summary before extracting it: otherwise the voice
        # would say it twice, once inside the summary and once as a gate (TSK-688).
        question = _final_question(result_text)
        summary_text = result_text
        if question:
            summary_text = result_text.rsplit(question, 1)[0]

        spoken = _extract_spoken(summary_text, max_chars=self._max_spoken)
        if not spoken:
            spoken = "elaborazione completata"

        yield SpokenSummary(spoken)
        yield Artifact(kind="text", content=result_text)

        if question:
            # `Question` instead of `Done`: the turn is NOT over, it is waiting for a person.
            # Telling them apart is the whole point: "finished" and "waiting for you" looked
            # the same, and the client noticed it by looking at the screen (2026-09-24).
            yield Question(question)
        else:
            yield Done()

        logger.debug(
            "ClaudeCodeAdapter: session=%s completed (%d chars, spoken=%d chars)",
            session_id, len(result_text), len(spoken),
        )

    # ------------------------------------------------------------------
    # cancel / aclose
    # ------------------------------------------------------------------

    def thread_of(self, session_id: str) -> str | None:
        return self._threads.get(session_id)

    async def cancel(self, session_id: str) -> None:
        self._cancelled[session_id] = True

    async def aclose(self) -> None:
        self._cancelled.clear()
        self._threads.clear()
