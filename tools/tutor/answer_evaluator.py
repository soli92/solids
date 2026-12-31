"""
answer_evaluator.py — Verifies the student's answer with the correct epistemic level.

Third step of the retrieval-practice loop (US-163 Business Rule 3).
Dispatche the verification on the epistemic level of the question (L1/L2/L3).

Only stdlib + sandbox_exec_tool.execute_snippet + os. No external dependencies.

INVARIANT V-1: the Evaluator does NOT generate questions (no generate_* logic).
INVARIANT V-2: for L1, verification uses real code execution via execute_snippet
               (not simple pattern matching).
INVARIANT V-3: for L3, correct=None and method="L3_manual_check_required" — never invoke
               an LLM as the sole assessor.


"""

from __future__ import annotations

import os
import re
from pathlib import Path

from tools.tutor.sandbox_exec_tool import execute_snippet

__all__ = ["evaluate_answer"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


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
    return current


def _extract_code_snippet(text: str) -> str | None:
    """
    Extract the first code snippet from text.

    Priority:
    1. Block delimited by triple backticks (``` ... ```), with or without a language tag.
    2. Consecutive lines that start with 4+ spaces or a tab (indentation).

    Returns:
        The extracted code as a string, or None if not found.
    """
    # 1. Cerca blocchi ```...```
    pattern_fenced = re.compile(r"```(?:\w+)?\n?(.*?)```", re.DOTALL)
    match = pattern_fenced.search(text)
    if match:
        return match.group(1)

    # 2. Look for indented lines with 4+ spaces or tabs

    indented_lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("    ") or line.startswith("\t"):
            indented_lines.append(line)
        elif indented_lines:
            # Broken block — uses the first block found

            break

    if indented_lines:
        # Dedent: Removes the least common prefix

        prefix = "    " if indented_lines[0].startswith("    ") else "\t"
        return "\n".join(
            line[len(prefix):] if line.startswith(prefix) else line
            for line in indented_lines
        )

    return None


# ---------------------------------------------------------------------------
# Evaluators by level

# ---------------------------------------------------------------------------


def _eval_l1_code_exec(question: dict, student_answer: str) -> dict:
    """
    Extract the code snippet from student_answer and run it via execute_snippet.

    correct = (exit_code == 0)
    method  = "code_exec"

    INVARIANT V-2: it uses real code execution, not pattern matching.
    """
    level = question.get("epistemic_level", 1)
    snippet = _extract_code_snippet(student_answer)

    if snippet is None:
        return {
            "correct": False,
            "feedback": "L1: nessun snippet di codice trovato nella risposta. "
                        "Includi il codice tra ``` backtick o con indentazione di 4 spazi.",
            "epistemic_level": level,
            "method": "code_exec",
        }

    result = execute_snippet(snippet)

    if result.get("timed_out"):
        return {
            "correct": False,
            "feedback": (
                "L1: esecuzione scaduta (timeout). "
                f"Stderr: {result.get('stderr', '')}"
            ),
            "epistemic_level": level,
            "method": "code_exec",
        }

    exit_code: int = result.get("exit_code", -1)
    correct: bool = exit_code == 0

    if correct:
        feedback = (
            f"L1: codice eseguito correttamente (exit_code=0). "
            f"Stdout: {result.get('stdout', '').strip()}"
        )
    else:
        feedback = (
            f"L1: codice terminato con exit_code={exit_code}. "
            f"Stderr: {result.get('stderr', '').strip()}"
        )

    return {
        "correct": correct,
        "feedback": feedback,
        "epistemic_level": level,
        "method": "code_exec",
    }


def _eval_l2_citation(question: dict, student_answer: str) -> dict:
    """
    Verify that student_answer contains at least one wiki/ or tools/ path that exists in the repo.

    Search the pattern `wiki/\\S+` or `tools/\\S+` in the answer.
    correct = True if at least one source is verified as existing (os.path.exists).
    method  = "citation_check"
    """
    level = question.get("epistemic_level", 2)
    repo_root = _get_repo_root()

    pattern = re.compile(r"(?:wiki|tools)/\S+")
    candidates: list[str] = pattern.findall(student_answer)

    # Removes trailing punctuation that could be part of the sentence, not the path

    cleaned: list[str] = []
    for c in candidates:
        c = c.rstrip(".,;:)\"'")
        cleaned.append(c)

    found_existing: list[str] = []
    for raw_path in cleaned:
        full_path = repo_root / raw_path
        if os.path.exists(str(full_path)):
            found_existing.append(raw_path)

    if not candidates:
        return {
            "correct": False,
            "feedback": (
                "L2: nessuna citazione di fonte trovata nella risposta. "
                "Cita almeno un path del tipo wiki/<percorso> o tools/<percorso>."
            ),
            "epistemic_level": level,
            "method": "citation_check",
        }

    correct: bool = len(found_existing) > 0

    if correct:
        feedback = (
            f"L2: fonte verificata — {found_existing[0]} esiste nel repo."
        )
    else:
        feedback = (
            f"L2: path citati ({cleaned}) non trovati nel repo. "
            "Verifica che il percorso sia corretto e relativo alla root del progetto."
        )

    return {
        "correct": correct,
        "feedback": feedback,
        "epistemic_level": level,
        "method": "citation_check",
    }


def _eval_l3_claim(question: dict, student_answer: str) -> dict:
    """
    There is no strong automatic evaluator for L3 claims.

    correct = None, method = "L3_manual_check_required"
    feedback = "Affermazione L3: richiede revisione contestuale o umana."

    INVARIANT V-3: do not invoke a second LLM as the only evaluator.
    """
    level = question.get("epistemic_level", 3)
    return {
        "correct": None,
        "feedback": "Affermazione L3: richiede revisione contestuale o umana.",
        "epistemic_level": level,
        "method": "L3_manual_check_required",
    }


# ---------------------------------------------------------------------------
# Public function

# ---------------------------------------------------------------------------


def evaluate_answer(question: dict, student_answer: str) -> dict:
    """
    Verify student_answer according to the epistemic level of the question.

    Args:
        question:       dict produced by question_generator.generate_recall_question().
                        It must contain the key "epistemic_level" (int 1|2|3).
                        If absent, fall back to L3.
        student_answer: textual answer of the student.

    Returns:
        {
            "correct":         bool | None,  # None for L3 (not auto-evaluable)
            "feedback":        str,
            "epistemic_level": int,          # 1 | 2 | 3 (copied from question)
            "method":          str,          # "code_exec" | "citation_check" |
                                             # "L3_manual_check_required"
        }

    INVARIANT V-1: the Evaluator does NOT generate questions (no question logic).
    INVARIANT V-2: for L1, the verification uses real code execution (not pattern matching).
    INVARIANT V-3: for L3, correct=None and method="L3_manual_check_required" — never LLM-only.
    """
    level: int = question.get("epistemic_level", 3)  # fallback L3 if absent

    if level == 1:
        return _eval_l1_code_exec(question, student_answer)
    elif level == 2:
        return _eval_l2_citation(question, student_answer)
    else:
        # L3 or any unrecognized value
        return _eval_l3_claim(question, student_answer)
