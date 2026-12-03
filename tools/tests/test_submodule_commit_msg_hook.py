"""TSK-1154 — hook commit-msg dei submodule: pattern ID da ai_policy.FACTORY_ID_RE.

Genera l'hook da install_submodule_hooks.COMMIT_MSG_HOOK in tmp e lo esegue su messaggi
reali. Verifica anche che il vecchio pattern (prefisso obbligatorio) fallisca i test.
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vcs"))

import ai_policy  # noqa: E402
import install_submodule_hooks as ish  # noqa: E402

OLD_PATTERN = "[A-Z]{2,4}-(TSK|US|EP)-[0-9]+"

CASES = [
    ("fix: thing (TSK-042)\n", 1),
    ("fix: thing US-12 done\n", 1),
    ("fix: thing (XX-TSK-042)\n", 1),
    ("fix: thing EP-7\n", 1),
    ("fix: thing\n", 0),
    ("fix: the task 29174 and re 249\n", 0),
    ("fix: thing\n\nCo-Authored-By: someone <a@b.c>\n", 1),
]


def _run(hook_text, tmp_path, msg):
    hook = tmp_path / "commit-msg"
    hook.write_text(hook_text, encoding="utf-8")
    hook.chmod(0o755)
    mf = tmp_path / "MSG"
    mf.write_text(msg, encoding="utf-8")
    return subprocess.run(["bash", str(hook), str(mf)], capture_output=True, text=True).returncode


@pytest.mark.parametrize("msg,expected", CASES)
def test_hook_generato(tmp_path, msg, expected):
    assert _run(ish.COMMIT_MSG_HOOK, tmp_path, msg) == expected


@pytest.mark.parametrize("msg,expected", CASES)
def test_hook_coerente_con_ai_policy(msg, expected):
    # l'oracolo e' ai_policy: gli ID che trova devono bloccare, altrimenti no
    if "Co-Authored" in msg:
        return
    assert (1 if ai_policy.find_factory_ids(msg) else 0) == expected


def test_pattern_derivato_da_ai_policy():
    assert ish._factory_id_ere() in ish.COMMIT_MSG_HOOK
    assert "@@" not in ish.COMMIT_MSG_HOOK and "@@" not in ish.PRE_COMMIT_HOOK
    assert OLD_PATTERN not in ish.COMMIT_MSG_HOOK


def test_vecchio_pattern_fallisce(tmp_path):
    """Controprova: con il pattern vecchio i messaggi senza prefisso passano (difetto)."""
    old_hook = ish.COMMIT_MSG_HOOK.replace(ish._factory_id_ere(), OLD_PATTERN)
    assert old_hook != ish.COMMIT_MSG_HOOK
    assert _run(old_hook, tmp_path, "fix: thing (TSK-042)\n") == 0  # difetto: dovrebbe essere 1
    assert _run(old_hook, tmp_path, "fix: thing US-12 done\n") == 0
