"""apps/factory-guide/scripts/vercel-ignore.sh: quando la build della guida si salta (TSK-1314).

Convenzione di Vercel: exit 0 = salta, exit 1 = costruisci. Repo git sintetico in tmp_path, nessuna rete.
Il caso del difetto: un push di piu' commit in cui la guida cambia nel penultimo e l'ultimo non la tocca
(release v2.49.0, 2026-12-01). Con la base HEAD^ la build saltava; con la base dell'ultimo deploy si costruisce.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "apps/factory-guide/scripts/vercel-ignore.sh"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def _commit(repo: Path, rel: str, testo: str) -> str:
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", rel)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture(scope="module")
def repo(tmp_path_factory) -> dict:
    r = tmp_path_factory.mktemp("guida")
    _git(r, "init", "-q")
    guida = r / "apps/factory-guide"
    (guida / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, guida / "scripts/vercel-ignore.sh")
    (guida / "content/units").mkdir(parents=True)
    shas = {"base": _commit(r, "apps/factory-guide/content/units/a.json", '{"source": "x"}\n')}
    shas["guida"] = _commit(r, "CHANGELOG.md", "2.49.0\n")              # input della guida
    shas["fuori"] = _commit(r, "validation/GATE-REPORT.md", "esito\n")  # non e' un input
    return {"radice": r, **shas}


def _esegui(repo: dict, **env: str) -> subprocess.CompletedProcess:
    e = {k: v for k, v in os.environ.items() if not k.startswith("VERCEL_")}
    e.update(env)
    return subprocess.run(["bash", "scripts/vercel-ignore.sh"], cwd=repo["radice"] / "apps/factory-guide",
                          env=e, capture_output=True, text=True)


def test_anteprima_saltata(repo):
    assert _esegui(repo, VERCEL_ENV="preview").returncode == 0


def test_guida_cambiata_nel_penultimo_commit_si_costruisce(repo):
    cp = _esegui(repo, VERCEL_ENV="production", VERCEL_GIT_PREVIOUS_SHA=repo["base"])
    assert cp.returncode == 1, cp.stdout
    # prova negativa: con la base HEAD^ (il comportamento di prima) la build saltava
    assert subprocess.run(["git", "-C", str(repo["radice"]), "diff", "--quiet", "HEAD^", "HEAD", "--",
                           ":/CHANGELOG.md", ":/apps/factory-guide"]).returncode == 0


def test_nessun_input_cambiato_dall_ultimo_deploy_salta(repo):
    cp = _esegui(repo, VERCEL_ENV="production", VERCEL_GIT_PREVIOUS_SHA=repo["guida"])
    assert cp.returncode == 0, cp.stdout


def test_senza_base_si_costruisce(repo):
    assert _esegui(repo, VERCEL_ENV="production").returncode == 1


def test_base_assente_dal_clone_si_costruisce(repo):
    cp = _esegui(repo, VERCEL_ENV="production", VERCEL_GIT_PREVIOUS_SHA="0" * 40)
    assert cp.returncode == 1 and "non presente nel clone" in cp.stdout
