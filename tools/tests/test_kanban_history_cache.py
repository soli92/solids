"""kanban_history.transitions(): la cache incrementale non cambia mai l'output."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analytics"))
import kanban_history as kh  # noqa: E402
import factory_cache as fc  # noqa: E402

KB = "management/kanban"


def _git(repo, *args, date="2026-10-01"):
    env = dict(os.environ, GIT_AUTHOR_NAME="Dev", GIT_AUTHOR_EMAIL="d@e.it", GIT_COMMITTER_NAME="Dev",
               GIT_COMMITTER_EMAIL="d@e.it", GIT_AUTHOR_DATE=f"{date}T12:00:00",
               GIT_COMMITTER_DATE=f"{date}T12:00:00")
    return subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True,
                          text=True).stdout


def _set(repo, rel, status):
    p = repo / KB / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"---\nid: x\nstatus: {status}\n---\n# t\n", encoding="utf-8")


def _commit(repo, msg, date):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg, date=date)


def _voci(repo):
    return fc.stato(root=repo).get(kh.CACHE_NAME, {}).get("voci", 0)


def _sha_in_cache(repo):
    d = fc.percorso(kh.CACHE_NAME, root=repo)
    import json
    return [json.loads(f.read_text())["valore"]["sha"] for f in d.iterdir()]


@pytest.fixture(autouse=True)
def _accesa(monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    monkeypatch.setattr(fc, "_avvisato", False)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _set(r, "EP-1/TSK-1.md", "todo")
    _set(r, "EP-1/TSK-2.md", "todo")
    _commit(r, "a", "2026-10-01")
    _set(r, "EP-1/TSK-1.md", "in-progress")
    _commit(r, "b", "2026-10-02")
    return r


def _da_zero(repo, **kw):
    os.environ["FACTORY_CACHE"] = "off"
    try:
        return kh.transitions([KB], root=repo, **kw)
    finally:
        del os.environ["FACTORY_CACHE"]


def test_freddo_caldo_off_svuota_identici(repo):
    ref = _da_zero(repo)
    assert ref
    assert kh.transitions([KB], root=repo) == ref          # a freddo (scrive)
    assert _voci(repo) == 1
    assert kh.transitions([KB], root=repo) == ref          # a caldo
    fc.svuota(root=repo)
    assert kh.transitions([KB], root=repo) == ref          # dopo svuota
    assert list(kh.transitions([KB], root=repo)) == list(ref)   # stesso ordine
    assert _da_zero(repo) == ref


def test_off_non_scrive(repo, monkeypatch):
    monkeypatch.setenv("FACTORY_CACHE", "off")
    kh.transitions([KB], root=repo)
    assert _voci(repo) == 0


def test_nuovi_commit_sono_incrementali(repo):
    kh.transitions([KB], root=repo)
    vecchio = _sha_in_cache(repo)
    _set(repo, "EP-1/TSK-1.md", "done")
    _set(repo, "EP-1/TSK-3.md", "todo")
    _commit(repo, "c", "2026-10-03")
    assert kh.transitions([KB], root=repo) == _da_zero(repo)
    assert _sha_in_cache(repo) != vecchio
    assert kh.transitions([KB], root=repo) == _da_zero(repo)


def test_rinomina_dopo_la_cache(repo):
    kh.transitions([KB], root=repo)
    _git(repo, "mv", f"{KB}/EP-1/TSK-1.md", f"{KB}/EP-1/TSK-1-slug.md")
    _commit(repo, "mv", "2026-10-03")
    _set(repo, "EP-1/TSK-1-slug.md", "done")
    _commit(repo, "d", "2026-10-04")
    r = kh.transitions([KB], root=repo)
    assert r == _da_zero(repo)
    assert [h[0] for h in r[f"{KB}/EP-1/TSK-1-slug.md"]] == ["todo", "in_progress", "done"]


def test_rebase_ricalcola_da_zero(repo):
    base = _git(repo, "rev-parse", "HEAD~1").strip()
    _set(repo, "EP-1/TSK-2.md", "in-progress")
    _commit(repo, "c", "2026-10-03")
    kh.transitions([KB], root=repo)
    cache_sha = _sha_in_cache(repo)[0]
    # riscrive la storia: lo sha salvato non e' piu' antenato di HEAD
    _git(repo, "reset", "-q", "--hard", base)
    _set(repo, "EP-1/TSK-2.md", "blocked")
    _commit(repo, "c2", "2026-10-05")
    assert subprocess.run(["git", "merge-base", "--is-ancestor", cache_sha, "HEAD"], cwd=repo).returncode != 0
    r = kh.transitions([KB], root=repo)
    assert r == _da_zero(repo)
    assert [h[0] for h in r[f"{KB}/EP-1/TSK-2.md"]] == ["todo", "blocked"]


def test_since_e_paths_diversi_hanno_voci_diverse(repo):
    a = kh.transitions([KB], root=repo)
    b = kh.transitions([KB], root=repo, since="2026-10-02")
    c = kh.transitions([f"{KB}/EP-1"], root=repo)
    assert _voci(repo) == 3
    assert a != b
    assert b == _da_zero(repo, since="2026-10-02")
    assert kh.transitions([f"{KB}/EP-1"], root=repo) == c


def test_voce_corrotta_non_cambia_il_risultato(repo):
    ref = _da_zero(repo)
    kh.transitions([KB], root=repo)
    for f in fc.percorso(kh.CACHE_NAME, root=repo).iterdir():
        f.write_text("{rotto", encoding="utf-8")
    assert kh.transitions([KB], root=repo) == ref
    assert kh.transitions([KB], root=repo) == ref


def test_repo_senza_commit_resta_vuoto(tmp_path):
    r = tmp_path / "v"
    r.mkdir()
    _git(r, "init", "-q")
    assert kh.transitions([KB], root=r) == {}
