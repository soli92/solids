"""Tests of tools/private_wiki/egress_guard.py: whole staged diff, outcomes, message, hook step."""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from private_wiki import signatures as sg  # noqa: E402

GUARD = REPO_ROOT / "tools" / "private_wiki" / "egress_guard.py"
_spec = importlib.util.spec_from_file_location("ifh_egress", str(REPO_ROOT / "tools" / "vcs" / "install_factory_hooks.py"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "vcs"))
ifh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ifh)

TERM = "Progetto Fenice"
SLUG = "appunti-collega-x"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _private(tmp: Path, empty: bool = False) -> Path:
    priv = tmp / "private"
    priv.mkdir()
    if not empty:
        (priv / f"{SLUG}.md").write_text("---\ntitle: Note sul collega X\n---\n", encoding="utf-8")
        (priv / "signatures.txt").write_text(TERM + "\n", encoding="utf-8")
    return priv


def _repo(tmp: Path, priv: Path, enabled: bool = True, profile: str = "consultabile",
          mode: str = "block") -> Path:
    repo = tmp / "repo"
    repo.mkdir()
    for c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        _git(repo, *c)
    (repo / "factory.config.yaml").write_text(
        "private_wiki:\n"
        f"  enabled: {'true' if enabled else 'false'}\n"
        f"  profile: {profile}\n"
        f"  path: \"{priv.as_posix()}\"\n"
        "  egress_guard:\n"
        f"    mode: {mode}\n",
        encoding="utf-8",
    )
    (repo / "base.md").write_text("riga uno\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "base")
    return repo


def _stage(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    _git(repo, "add", rel)


def _guard(repo: Path, hook: bool = True) -> subprocess.CompletedProcess:
    args = [sys.executable, str(GUARD), "--root", str(repo)] + (["--hook"] if hook else [])
    return subprocess.run(args, capture_output=True, text=True)


def _index(priv: Path, term: str) -> int:
    return sg.collect(priv).terms.index(sg.normalize(term)) + 1


# --- off ------------------------------------------------------------------------------------

def test_off_is_a_silent_no_op_even_with_a_term_and_no_folder(tmp_path):
    repo = _repo(tmp_path, tmp_path / "assente", enabled=False)
    _stage(repo, "a.md", TERM + "\n")
    r = _guard(repo)
    assert r.returncode == 0 and r.stdout == "" and r.stderr == ""


def test_profile_chiuso_forces_off(tmp_path):
    repo = _repo(tmp_path, tmp_path / "assente", enabled=True, profile="chiuso")
    _stage(repo, "a.md", TERM + "\n")
    r = _guard(repo)
    assert r.returncode == 0 and r.stderr == ""


# --- AC1: whole staged diff -----------------------------------------------------------------

@pytest.mark.parametrize("rel", ["src/app.py", "wiki/x.md", "management/kanban/TSK-1.md", "README"])
def test_term_anywhere_in_the_diff_is_refused(tmp_path, rel):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _stage(repo, rel, "uno\ndue\nnota su " + TERM.lower() + " qui\n")
    r = _guard(repo)
    assert r.returncode == 1
    assert f"{rel}:3  firma #{_index(priv, TERM)}" in r.stderr


def test_line_number_counts_in_the_new_file_of_a_modification(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _stage(repo, "base.md", "riga uno\nriga due\n" + TERM + "\n")
    r = _guard(repo)
    assert r.returncode == 1 and "base.md:3  firma #" in r.stderr


def test_new_path_carrying_a_slug_is_refused_and_not_printed(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _stage(repo, f"docs/{SLUG}.md", "contenuto neutro\n")
    r = _guard(repo)
    assert r.returncode == 1
    assert "file in stage n.1 (nome del file)  firma #" in r.stderr
    assert SLUG not in r.stderr + r.stdout


def test_rename_to_a_signature_is_refused(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _git(repo, "mv", "base.md", f"{SLUG}.md")
    r = _guard(repo)
    assert r.returncode == 1 and SLUG not in r.stderr


def test_removing_a_term_is_allowed(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    (repo / "old.md").write_text(TERM + "\n", encoding="utf-8")
    _git(repo, "add", "old.md")
    _git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "gia' dentro")
    _git(repo, "rm", "-q", "old.md")
    r = _guard(repo)
    assert r.returncode == 0, r.stderr


def test_clean_diff_passes(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _stage(repo, "a.md", "niente di privato\n")
    r = _guard(repo)
    assert r.returncode == 0 and "PASS" in r.stderr


# --- AC2: message ---------------------------------------------------------------------------

def test_refusal_carries_only_file_line_and_index(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    line = "il budget del " + TERM + " resta riservato"
    _stage(repo, "notes.md", line + "\n")
    r = _guard(repo)
    out = r.stdout + r.stderr
    assert r.returncode == 1 and f"notes.md:1  firma #{_index(priv, TERM)}" in out
    assert TERM.lower() not in out.lower() and "budget" not in out and "riservato" not in out


# --- AC3: NON_VERIFICABILE and VUOTO --------------------------------------------------------

def test_missing_folder_is_refused_with_the_off_switch(tmp_path):
    repo = _repo(tmp_path, tmp_path / "assente")
    _stage(repo, "a.md", "x\n")
    r = _guard(repo)
    assert r.returncode == 1
    assert "NON_VERIFICABILE" in r.stderr and "private_wiki.enabled: false" in r.stderr
    assert _guard(repo, hook=False).returncode == 3


def test_empty_folder_warns_and_allows(tmp_path):
    repo = _repo(tmp_path, _private(tmp_path, empty=True))
    _stage(repo, "a.md", "x\n")
    r = _guard(repo)
    assert r.returncode == 0 and "WARN" in r.stderr


def test_malformed_block_is_refused(tmp_path):
    repo = _repo(tmp_path, _private(tmp_path))
    (repo / "factory.config.yaml").write_text("private_wiki:\n  profile: aperto\n", encoding="utf-8")
    r = _guard(repo)
    assert r.returncode == 1 and "errore di config" in r.stderr
    (repo / "factory.config.yaml").write_text("private_wiki: [\n", encoding="utf-8")
    assert _guard(repo).returncode == 1


def _guard_without_yaml(repo: Path) -> subprocess.CompletedProcess:
    code = ("import runpy, sys; sys.modules['yaml'] = None; "
            f"sys.argv = ['egress_guard.py', '--hook', '--root', {str(repo)!r}]; "
            f"runpy.run_path({str(GUARD)!r}, run_name='__main__')")
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)


def test_without_pyyaml_a_block_is_refused_and_no_block_is_off(tmp_path):
    repo = _repo(tmp_path, _private(tmp_path))
    r = _guard_without_yaml(repo)
    assert r.returncode == 1 and "PyYAML" in r.stderr
    (repo / "factory.config.yaml").write_text("altro: 1\n", encoding="utf-8")
    r = _guard_without_yaml(repo)
    assert r.returncode == 0 and r.stderr == ""


# --- AC4: warn mode -------------------------------------------------------------------------

def test_warn_mode_warns_and_allows(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv, profile="custom", mode="warn")
    _stage(repo, "a.md", TERM + "\n")
    r = _guard(repo)
    assert r.returncode == 0 and "AVVISO" in r.stderr and "commit NON bloccato" in r.stderr
    assert "a.md:1  firma #" in r.stderr and TERM.lower() not in r.stderr.lower()


def test_consultabile_ignores_warn(tmp_path):
    repo = _repo(tmp_path, _private(tmp_path), profile="consultabile", mode="warn")
    _stage(repo, "a.md", TERM + "\n")
    assert _guard(repo).returncode == 1


# --- AC5: nothing written, nothing in CI ----------------------------------------------------

def _tree(root: Path):
    out = {}
    for dirpath, dirnames, files in os.walk(str(root)):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for f in files:
            p = Path(dirpath) / f
            out[str(p)] = p.read_bytes()
    return out


def test_the_barrier_writes_nothing(tmp_path):
    priv = _private(tmp_path)
    repo = _repo(tmp_path, priv)
    _stage(repo, "a.md", TERM + "\n")
    before = _tree(tmp_path)
    assert _guard(repo).returncode == 1
    assert _guard(repo, hook=False).returncode == 1
    assert _tree(tmp_path) == before


def test_ci_does_not_run_the_barrier():
    wf = REPO_ROOT / ".github" / "workflows"
    texts = [p.read_text(encoding="utf-8") for p in wf.glob("*.y*ml")] if wf.is_dir() else []
    assert not any("egress_guard" in t for t in texts)


# --- hook chain -----------------------------------------------------------------------------

def test_hook_step_is_in_the_generated_pre_commit():
    hook = ifh.PRE_COMMIT_HOOK
    assert '"$PY" "$ROOT/tools/private_wiki/egress_guard.py" --hook --root "$ROOT" || exit 1' in hook
    assert hook.index("secrets_guard.py") < hook.index("egress_guard.py") < hook.rindex("exit 0")


def _hooked_repo(tmp_path: Path, priv: Path, **kw) -> Path:
    repo = _repo(tmp_path, priv, **kw)
    dst = repo / "tools" / "private_wiki"
    dst.mkdir(parents=True)
    for f in ("__init__.py", "config.py", "signatures.py", "egress_guard.py"):
        shutil.copy(str(REPO_ROOT / "tools" / "private_wiki" / f), str(dst / f))
    _git(repo, "add", "tools")
    _git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "barriera")
    ifh._install("pre-commit", ifh.PRE_COMMIT_HOOK, repo / ".git" / "hooks", False, False)
    return repo


def test_generated_hook_refuses_a_real_commit_and_allows_a_clean_one(tmp_path):
    priv = _private(tmp_path)
    repo = _hooked_repo(tmp_path, priv)
    _stage(repo, "management/TSK-9.md", "vedi " + TERM + "\n")
    r = _git(repo, "commit", "-qm", "perdita")
    assert r.returncode != 0 and "management/TSK-9.md:1  firma #" in r.stderr
    _git(repo, "reset", "-q", "--hard")
    _stage(repo, "b.md", "pulito\n")
    assert _git(repo, "commit", "-qm", "pulito").returncode == 0
