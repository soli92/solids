"""Tests of tools/cypress/resolve_repo.py .

Every test builds a fake factory in a temporary folder: factory.config.yaml with the
cypress_pipeline block, .gitmodules and minimal git repos (one empty commit, remote origin). No
dependency on the real submodules of the machine; the LOCAL_REPO_* variables of the environment are
removed before every run.

Run with pytest or directly: python3 tools/tests/test_cypress_resolve_repo.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "cypress" / "resolve_repo.py"
_spec = importlib.util.spec_from_file_location("resolve_repo", SCRIPT)
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)

TEST_URL = "https://git.example.invalid/org/cypress-test"
SOURCE_URL = "https://git.example.invalid/org/app"
OTHER_URL = "https://git.example.invalid/altro/altro-repo"
TIMEOUT = 30


def _git(args, cwd):
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
         "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}", *args],
        cwd=str(cwd), check=True, capture_output=True, text=True, timeout=TIMEOUT, encoding="utf-8", errors="replace")


_MODELS: dict = {}
_MODELS_DIR = tempfile.TemporaryDirectory(prefix="resolve-repo-modelli-")


def _repo(path: Path, url: str, branch: str = "main", detached: bool = False) -> Path:
    """Minimal git repo (one empty commit, remote origin). Each combination of url, branch and
    state is built with git only once; tests get a copy of it."""
    key = (url, branch, detached)
    model = _MODELS.get(key)
    if model is None:
        model = Path(_MODELS_DIR.name) / f"m{len(_MODELS)}"
        model.mkdir(parents=True)
        _git(["init", "-q", "-b", branch], model)
        _git(["commit", "-q", "--allow-empty", "-m", "init"], model)
        _git(["remote", "add", "origin", url], model)
        if detached:
            _git(["checkout", "-q", "--detach"], model)
        _MODELS[key] = model
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(model, path)
    return path


def _config(enabled: bool = True, source_branch: str = "develop", extra_entry: str = "") -> str:
    return f"""project:
  name: finta

cypress_pipeline:
  enabled: {"true" if enabled else "false"}   # commento inline
  repos:
    - name: sample-cypress-test
      test_path: code_repos/sample/cypress-test
      layout: root
      source: app-sample
      source_path: code_repos/app-sample
      source_branch: {source_branch}
      conventions_ref: ""                 # commento inline
      conventions_status: presenti
{extra_entry}
lint:
  enabled: true
"""


def _gitmodules() -> str:
    return f"""[submodule "code_repos/sample/cypress-test"]
\tpath = code_repos/sample/cypress-test
\turl = {TEST_URL}
[submodule "code_repos/app-sample"]
\tpath = code_repos/app-sample
\turl = {SOURCE_URL}
"""


@contextlib.contextmanager
def factory(enabled=True, init_test=True, init_source=True, source_branch="develop",
            source_on="develop", source_detached=False, extra_entry=""):
    """Factory finta; restituisce (root, cartella esterna per i clone personali)."""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        root = base / "factory"
        root.mkdir()
        (root / "factory.config.yaml").write_text(
            _config(enabled, source_branch, extra_entry), encoding="utf-8")
        (root / ".gitmodules").write_text(_gitmodules(), encoding="utf-8")
        test_dir = root / "code_repos" / "sample" / "cypress-test"
        source_dir = root / "code_repos" / "app-sample"
        if init_test:
            _repo(test_dir, TEST_URL)
        else:
            test_dir.mkdir(parents=True)        # folder of the uninitialized submodule
        if init_source:
            _repo(source_dir, SOURCE_URL, branch=source_on, detached=source_detached)
        else:
            source_dir.mkdir(parents=True)
        outside_dir = base / "clone"
        outside_dir.mkdir()
        yield root, outside_dir


def _env(extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("LOCAL_REPO_")}
    env.update(extra or {})
    return env


def run_cli_process(root, *args, env=None):
    """The CLI as a real process: for the cases that check the entry point and the exit."""
    proc = subprocess.run([sys.executable, str(SCRIPT), *args, "--root", str(root)],
                          capture_output=True, text=True, timeout=TIMEOUT, env=_env(env), encoding="utf-8", errors="replace")
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else None), proc


class _Outcome:
    def __init__(self, returncode, stdout, stderr):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def run_cli(root, *args, env=None):
    """Same CLI, same arguments, environment cleaned of the LOCAL_REPO_*: in the same
    interpreter, without starting Python at every call. Exit code, stdout and stderr
    are what the process would produce."""
    ambiente = _env(env)
    saved = dict(os.environ)
    out, err = io.StringIO(), io.StringIO()
    os.environ.clear()
    os.environ.update(ambiente)
    rr._gitmodules_urls.cache_clear()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = rr.main([*args, "--root", str(root)])
            except SystemExit as e:                 # argparse exits this way on wrong arguments
                code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    finally:
        os.environ.clear()
        os.environ.update(saved)
        rr._gitmodules_urls.cache_clear()
    proc = _Outcome(code, out.getvalue(), err.getvalue())
    return code, (json.loads(proc.stdout) if proc.stdout.strip() else None), proc


def _write_override(root, **values):
    (root / "tools" / "vcs").mkdir(parents=True, exist_ok=True)
    (root / "tools" / "vcs" / ".env.local-repos").write_text(
        "# clone personali\n" + "".join(f'{k}="{v}"\n' for k, v in values.items()),
        encoding="utf-8")


def _snapshot(root: Path):
    return sorted((p.relative_to(root).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in root.rglob("*") if p.is_file())


# ---------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------

def test_flag_off_answers_disabled_without_resolution():
    with factory(enabled=False, init_test=False, init_source=False) as (root, _):
        code, out, _ = run_cli_process(root, "sample-cypress-test")
        assert code == 0
        assert out["status"] == "disabled"
        assert "test" not in out and "source" not in out


def test_list_reads_registry_and_inline_comments():
    with factory(enabled=False) as (root, _):
        code, out, _ = run_cli(root, "--list")
        assert code == 0 and out["enabled"] is False
        entry = out["repos"][0]
        assert entry["name"] == "sample-cypress-test"
        assert entry["conventions_ref"] == "" and entry["source_branch"] == "develop"


def test_missing_block_is_the_same_as_off():
    with factory() as (root, _):
        (root / "factory.config.yaml").write_text("project:\n  name: finta\n", encoding="utf-8")
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["status"] == "disabled"
        code, out, _ = run_cli(root, "--list")
        assert code == 0 and out["enabled"] is False and out["repos"] == []


def test_unknown_name_exit_2():
    with factory() as (root, _):
        code, out, _ = run_cli(root, "non-esiste")
        assert code == 2 and out["status"] == "usage"
        assert "sample-cypress-test" in out["errors"][0]


def test_missing_arguments_exit_2():
    with factory() as (root, _):
        code, out, proc = run_cli_process(root)
        assert code == 2 and out is None and "usage" in proc.stderr


def test_incomplete_entry_is_an_error():
    entry = "    - name: monca\n      test_path: code_repos/monca\n"
    with factory(extra_entry=entry) as (root, _):
        code, out, _ = run_cli(root, "monca")
        assert code == 1 and out["status"] == "error"
        assert "source" in out["errors"][0]


# ---------------------------------------------------------------------------
# Submodule
# ---------------------------------------------------------------------------

def test_initialized_submodules_ok():
    with factory() as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["status"] == "ok", out
        assert out["test"]["source"] == "submodule" and out["source"]["source"] == "submodule"
        assert out["test"]["path"].endswith("code_repos/sample/cypress-test")
        assert out["test"]["remote_match"] is True and out["source"]["remote_match"] is True
        assert out["warnings"] == []


def test_uninitialized_submodule_points_to_sm_doctor():
    with factory(init_test=False) as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 1 and out["status"] == "error"
        assert out["test"]["path"] is None
        assert "sm_doctor.py --target sample/cypress-test" in out["errors"][0]
        assert "LOCAL_REPO_SAMPLE_CYPRESS_TEST" in out["errors"][0]


def test_uninitialized_source_is_an_error():
    with factory(init_source=False) as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 1 and "code_repos/app-sample" in out["errors"][0]


def test_detached_head_no_branch_warning():
    with factory(source_detached=True) as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["warnings"] == []
        assert out["source"]["branch"] is None and out["source"]["commit"]


def test_branch_with_name_different_from_registry_warns():
    with factory(source_on="feature/altro") as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["status"] == "ok"
        assert any("feature/altro" in w for w in out["warnings"])


def test_branch_to_confirm_does_not_warn():
    with factory(source_branch="da_confermare", source_on="feature/altro") as (root, _):
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["warnings"] == []


# ---------------------------------------------------------------------------
# Override per operatore
# ---------------------------------------------------------------------------

def test_override_from_valid_file():
    with factory(init_test=False) as (root, outside_dir):
        clone = _repo(outside_dir / "cypress-test", TEST_URL + ".git")
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=clone.as_posix())
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["status"] == "ok", out
        assert out["test"]["source"] == "override"
        assert out["test"]["path"] == clone.resolve().as_posix()
        assert out["test"]["remote_match"] is True        # .git finale ignorato nel confronto


def test_override_with_credentials_in_remote_matches():
    with factory(init_test=False) as (root, outside_dir):
        clone = _repo(outside_dir / "cypress-test", TEST_URL.replace("https://", "https://utente@"))
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=clone.as_posix())
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["test"]["remote_match"] is True


def test_override_from_environment_variable():
    with factory() as (root, outside_dir):
        clone = _repo(outside_dir / "app", SOURCE_URL, branch="develop")
        code, out, _ = run_cli(root, "sample-cypress-test",
                               env={"LOCAL_REPO_APP_SAMPLE": clone.as_posix()})
        assert code == 0 and out["source"]["source"] == "override"
        assert out["test"]["source"] == "submodule"


def test_missing_override_is_an_error():
    with factory() as (root, outside_dir):
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=(outside_dir / "manca").as_posix())
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 1 and out["status"] == "error"
        assert "path inesistente" in out["errors"][0]


def test_override_not_a_repo_root_is_an_error():
    with factory() as (root, outside_dir):
        clone = _repo(outside_dir / "cypress-test", TEST_URL)
        (clone / "sotto").mkdir()
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=(clone / "sotto").as_posix())
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 1 and "radice di un repo git" in out["errors"][0]


def test_override_with_different_remote_warns():
    with factory() as (root, outside_dir):
        clone = _repo(outside_dir / "altro", OTHER_URL)
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=clone.as_posix())
        code, out, _ = run_cli(root, "sample-cypress-test")
        assert code == 0 and out["status"] == "ok"
        assert out["test"]["remote_match"] is False
        assert any("diverso dal submodule" in w for w in out["warnings"])


# ---------------------------------------------------------------------------
# Robustezza
# ---------------------------------------------------------------------------

def test_git_timeout_exits_with_error():
    with factory() as (root, _):
        originale = rr.subprocess.run

        def lento(*args, **kwargs):
            raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout"))

        rr.subprocess.run = lento
        rr._gitmodules_urls.cache_clear()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rr.main(["sample-cypress-test", "--root", str(root)])
        finally:
            rr.subprocess.run = originale
            rr._gitmodules_urls.cache_clear()
        out = json.loads(buf.getvalue())
        assert code == 1 and out["status"] == "error"
        assert "timeout" in out["errors"][0]


def test_read_only_and_stable_output():
    with factory() as (root, outside_dir):
        clone = _repo(outside_dir / "cypress-test", TEST_URL)
        _write_override(root, LOCAL_REPO_SAMPLE_CYPRESS_TEST=clone.as_posix())
        prima = _snapshot(root)
        _, uno, _ = run_cli(root, "sample-cypress-test")
        _, due, _ = run_cli(root, "sample-cypress-test")
        assert _snapshot(root) == prima        # nessun file scritto o modificato
        assert uno == due


def test_env_key():
    assert rr.env_key("mio-cypress-test") == "LOCAL_REPO_MIO_CYPRESS_TEST"
    assert rr.env_key("app-demo") == "LOCAL_REPO_APP_DEMO"


def test_reporter_default_globale_e_per_repo():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        (root / "factory.config.yaml").write_text(_config(), encoding="utf-8")
        assert rr.load_registry(root)["reporter"] == "generic"
        text = _config().replace("  enabled: true", "  enabled: true\n  reporter: custom-x", 1)
        text = text.replace("      conventions_status: presenti",
                              "      conventions_status: presenti\n      reporter: altro", 1)
        (root / "factory.config.yaml").write_text(text, encoding="utf-8")
        reg = rr.load_registry(root)
        assert reg["reporter"] == "custom-x" and reg["repos"][0]["reporter"] == "altro"


if __name__ == "__main__":
    test_fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in test_fns:
        try:
            fn()
            print(f"ok    {name}")
        except Exception as exc:  # the runner reports every failure and goes on
            failed += 1
            print(f"FAIL  {name}: {exc!r}")
    print(f"\n{len(test_fns) - failed}/{len(test_fns)} passati")
    sys.exit(1 if failed else 0)
