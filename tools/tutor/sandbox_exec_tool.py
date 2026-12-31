"""
sandbox_exec_tool.py — isolated subprocess for Python snippet execution.

Tool that enables the tutor's L1 assertions: runs the code and reports
the actual output (exit_code, stdout, stderr, elapsed_ms, timed_out).

Python 3.10+ stdlib only. No external dependencies.

Mini-CLI:
    echo "print('hello')" | python3 tools/tutor/sandbox_exec_tool.py


"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Non-overridable absolute limit for timeout_s

_MAX_TIMEOUT_S: float = 30.0
_MAX_STDOUT_CHARS: int = 4096
_MAX_STDERR_CHARS: int = 1024


def _get_repo_root() -> Path:
    """
    Climb from the CWD looking for .git/ or factory.config.yaml.

    Returns:
        Path to the repo root, or the CWD if not found.
    """
    current = Path.cwd().resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".git").exists() or (candidate / "factory.config.yaml").exists():
            return candidate
    # Fallback to CWD if not found

    return current


def _truncate(text: str, max_chars: int, marker: str = "[...troncato]") -> str:
    """Tronca text a max_chars aggiungendo marker se necessario."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + marker


def execute_snippet(
    code: str,
    timeout_s: float = 10.0,
    working_dir: str | None = None,
) -> dict:
    """
    Run a Python snippet in an isolated subprocess.

    Args:
        code: Python code to run (string)
        timeout_s: timeout in seconds (default 10s; maximum 30s, silent clamp)
        working_dir: working directory (default: repo root)

    Returns:
        {
            "exit_code": int,
            "stdout": str,
            "stderr": str,
            "elapsed_ms": float,
            "timed_out": bool,
        }
    """
    # Silent clamp of timeout to maximum allowed

    effective_timeout = min(float(timeout_s), _MAX_TIMEOUT_S)

    # Work directory

    cwd = Path(working_dir).resolve() if working_dir else _get_repo_root()

    tmp_path: Path | None = None
    exit_code: int = -1
    stdout_text: str = ""
    stderr_text: str = ""
    elapsed_ms: float = 0.0
    timed_out: bool = False

    try:
        # 1. Write the code to temporary file

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
            encoding="utf-8",
        ) as tmp_file:
            tmp_file.write(code)
            tmp_path = Path(tmp_file.name)

        # 2. Execute the subprocess with timeout

        t_start = time.monotonic()
        try:
            result = subprocess.run(
                ["python3", str(tmp_path)],
                capture_output=True,
                timeout=effective_timeout,
                cwd=str(cwd),
            )
            elapsed_ms = (time.monotonic() - t_start) * 1000.0

            # 3. Capture output

            exit_code = result.returncode
            raw_stdout = result.stdout.decode("utf-8", errors="replace")
            raw_stderr = result.stderr.decode("utf-8", errors="replace")

            # 4. Tronca a limiti di sicurezza
            stdout_text = _truncate(raw_stdout, _MAX_STDOUT_CHARS)
            stderr_text = _truncate(raw_stderr, _MAX_STDERR_CHARS)

        except subprocess.TimeoutExpired:
            elapsed_ms = (time.monotonic() - t_start) * 1000.0
            timed_out = True
            exit_code = -1
            stdout_text = ""
            stderr_text = "TIMEOUT"

    finally:
        # 5. Temporary file cleanup — no leaks

        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    return {
        "exit_code": exit_code,
        "stdout": stdout_text,
        "stderr": stderr_text,
        "elapsed_ms": round(elapsed_ms, 3),
        "timed_out": timed_out,
    }


if __name__ == "__main__":
    # Mini-CLI: Read code from stdin and print the JSON result.
    # Utilizzo:
    #   echo "print('hello')" | python3 tools/tutor/sandbox_exec_tool.py
    code_input = sys.stdin.read()
    if not code_input.strip():
        print(
            json.dumps(
                {
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": "Nessun codice fornito su stdin.",
                    "elapsed_ms": 0.0,
                    "timed_out": False,
                }
            )
        )
        sys.exit(1)

    output = execute_snippet(code_input)
    print(json.dumps(output, ensure_ascii=False, indent=2))
