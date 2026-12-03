"""tools/lib/factory_cache.py: percorso, round-trip, invalidazione, tetto, interruttore, fail-open."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import factory_cache as fc  # noqa: E402

K = {"v": 1, "x": "a"}


@pytest.fixture(autouse=True)
def _cache_accesa(monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    monkeypatch.setattr(fc, "_avvisato", False)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    return r


def test_percorso_nella_git_common_dir(repo):
    assert fc.percorso("n", root=repo) == (repo / ".git").resolve() / "factory-cache" / "n"


def test_percorso_di_un_worktree_e_quello_del_clone(repo, tmp_path):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@e")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "c"], cwd=repo, env=env, check=True)
    wt = tmp_path / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt)], cwd=repo, check=True)
    assert fc.percorso("n", root=wt) == fc.percorso("n", root=repo)


def test_percorso_fuori_da_git(tmp_path):
    assert fc.percorso("n", root=tmp_path) == tmp_path / ".factory-cache" / "n"


def test_round_trip(repo):
    assert fc.leggi("n", K, root=repo) is None
    assert fc.scrivi("n", K, {"a": [1, 2], "b": "é"}, root=repo) is True
    assert fc.leggi("n", K, root=repo) == {"a": [1, 2], "b": "é"}
    assert not [p for p in fc.percorso("n", root=repo).iterdir() if p.name.startswith(".tmp-")]


def test_chiave_in_ordine_diverso_e_la_stessa(repo):
    fc.scrivi("n", {"v": 1, "x": "a"}, 7, root=repo)
    assert fc.leggi("n", {"x": "a", "v": 1}, root=repo) == 7


def test_chiave_diversa_non_trova(repo):
    fc.scrivi("n", K, 1, root=repo)
    assert fc.leggi("n", {"v": 2, "x": "a"}, root=repo) is None


def test_chiave_dentro_il_file_e_ricontrollata(repo):
    fc.scrivi("n", K, 1, root=repo)
    f = fc._file_voce("n", K, repo)
    f.write_text('{"chiave": {"v": 9}, "valore": 1}', encoding="utf-8")
    assert fc.leggi("n", K, root=repo) is None


def test_voce_corrotta_e_none_e_si_sovrascrive(repo):
    fc.scrivi("n", K, 1, root=repo)
    fc._file_voce("n", K, repo).write_text("{non json", encoding="utf-8")
    assert fc.leggi("n", K, root=repo) is None
    assert fc.scrivi("n", K, 2, root=repo)
    assert fc.leggi("n", K, root=repo) == 2


def test_lettura_tocca_mtime(repo):
    fc.scrivi("n", K, 1, root=repo)
    f = fc._file_voce("n", K, repo)
    os.utime(f, (1000, 1000))
    fc.leggi("n", K, root=repo)
    assert f.stat().st_mtime > 10000


def test_tetto_elimina_le_piu_vecchie_sotto_80(repo, monkeypatch):
    monkeypatch.setattr(fc, "TETTO_BYTE", 1000)
    for i in range(6):
        fc.scrivi("n", {"v": 1, "i": i}, "x" * 200, root=repo)
        os.utime(fc._file_voce("n", {"v": 1, "i": i}, repo), (1000 + i, 1000 + i))
    # ogni voce pesa ~250 byte: il tetto scatta durante le scritture
    fc.scrivi("n", {"v": 1, "i": 6}, "x" * 200, root=repo)
    voci = fc._voci(fc.percorso("n", root=repo))
    assert sum(v[1] for v in voci) <= 1000
    assert fc.leggi("n", {"v": 1, "i": 6}, root=repo) == "x" * 200   # la piu' recente resta
    assert fc.leggi("n", {"v": 1, "i": 0}, root=repo) is None        # la piu' vecchia e' andata


def test_off_non_legge_ne_scrive(repo, monkeypatch):
    fc.scrivi("n", K, 1, root=repo)
    monkeypatch.setenv("FACTORY_CACHE", "off")
    assert fc.leggi("n", K, root=repo) is None
    assert fc.scrivi("n", {"v": 5}, 1, root=repo) is False
    monkeypatch.delenv("FACTORY_CACHE")
    assert fc.leggi("n", {"v": 5}, root=repo) is None


def test_scrittura_fallita_non_solleva_e_avvisa_una_volta(repo, capsys):
    base = fc.percorso("n", root=repo)
    base.parent.mkdir(parents=True)
    base.parent.chmod(0o500)
    try:
        if os.access(base.parent, os.W_OK):
            pytest.skip("permessi non applicabili (root o Windows)")
        assert fc.scrivi("n", K, 1, root=repo) is False
        assert fc.scrivi("n", {"v": 2}, 1, root=repo) is False
    finally:
        base.parent.chmod(0o700)
    assert capsys.readouterr().err.count("factory_cache:") == 1


def test_valore_non_serializzabile_non_solleva(repo):
    assert fc.scrivi("n", K, object(), root=repo) is False


def test_svuota_e_stato(repo):
    fc.scrivi("a", K, 1, root=repo)
    fc.scrivi("b", K, 1, root=repo)
    assert set(fc.stato(root=repo)) == {"a", "b"}
    assert fc.svuota("a", root=repo) == 1
    assert set(fc.stato(root=repo)) == {"b"}
    assert fc.svuota(root=repo) == 1
    assert fc.stato(root=repo) == {}


def test_cli(repo, monkeypatch, capsys):
    monkeypatch.setattr(fc, "ROOT", repo)
    fc.scrivi("a", K, 1)
    assert fc.main(["stato"]) == 0
    assert "a: 1 voci" in capsys.readouterr().out
    assert fc.main(["svuota", "a"]) == 0
    assert fc.main(["boh"]) == 2


def test_base_risolta_una_sola_volta_per_radice(repo, monkeypatch):
    monkeypatch.setattr(fc, "_BASI", {})
    chiamate = []
    reale = subprocess.run

    def conta(*a, **k):
        chiamate.append(a)
        return reale(*a, **k)

    monkeypatch.setattr(fc.subprocess, "run", conta)
    for i in range(5):
        fc.scrivi("n", {"v": 1, "i": i}, i, root=repo)
        assert fc.leggi("n", {"v": 1, "i": i}, root=repo) == i
    assert len(chiamate) == 1
