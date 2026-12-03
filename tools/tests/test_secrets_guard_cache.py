"""Cache dei blob puliti dell'oracolo dei segreti: gitleaks vero, repo git sintetico."""
import os
import shutil
import subprocess
import sys

import pytest

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(QUI, "..", "security")))
import secrets_guard as sg  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("gitleaks") is None, reason="gitleaks non installato")

# Token dall'aspetto di un PAT GitHub, composto a runtime: nessun segreto nel sorgente del test.
TOKEN = "gh" + "p_" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ9bC1dE3fG5"


def _git(r, *a):
    subprocess.run(["git", "-C", str(r)] + list(a), check=True, stdout=subprocess.PIPE,
                   stderr=subprocess.PIPE)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    _git(tmp_path, "init", "-q")
    (tmp_path / "pulito.txt").write_text("niente da vedere\n")
    (tmp_path / "altro.txt").write_text("nemmeno qui\n")
    _git(tmp_path, "add", ".")
    return tmp_path


def _esegui(root, files):
    return sg.scan(files, str(root))


def _conta_scansionati(monkeypatch):
    visti = []
    orig = sg._esegui_gitleaks

    def spia(exe, src, tmp, config, n, saltati):
        for dp, _, fn in os.walk(src):
            visti.extend(os.path.relpath(os.path.join(dp, f), src) for f in fn)
        return orig(exe, src, tmp, config, n, saltati)
    monkeypatch.setattr(sg, "_esegui_gitleaks", spia)
    return visti


def test_segreto_trovato_a_freddo_e_a_caldo(repo):
    (repo / "chiave.txt").write_text("token = " + TOKEN + "\n")
    files = ["pulito.txt", "altro.txt", "chiave.txt"]
    freddo = _esegui(repo, files)
    caldo = _esegui(repo, files)
    assert freddo.stato == caldo.stato == sg.FAIL
    assert [f["File"] for f in freddo.findings] == [f["File"] for f in caldo.findings] == ["chiave.txt"]
    assert freddo.messaggio == caldo.messaggio


def test_i_puliti_si_saltano_e_gli_originali_restano(repo, monkeypatch):
    files = ["pulito.txt", "altro.txt"]
    assert _esegui(repo, files).stato == sg.PASS
    visti = _conta_scansionati(monkeypatch)
    e = _esegui(repo, files)
    assert e.stato == sg.PASS and e.n_file == 2
    assert visti == []   # tutto in cache: gitleaks non e' nemmeno invocato
    assert (repo / "pulito.txt").read_text() == "niente da vedere\n"
    assert (repo / "altro.txt").exists()


def test_file_pulito_poi_modificato_con_segreto(repo):
    files = ["pulito.txt", "altro.txt"]
    assert _esegui(repo, files).stato == sg.PASS
    (repo / "pulito.txt").write_text("token = " + TOKEN + "\n")   # stesso path, contenuto nuovo
    e = _esegui(repo, files)
    assert e.stato == sg.FAIL
    assert [f["File"] for f in e.findings] == ["pulito.txt"]


def test_blob_con_finding_non_entra_in_cache(repo):
    (repo / "chiave.txt").write_text("token = " + TOKEN + "\n")
    files = ["pulito.txt", "chiave.txt"]
    _esegui(repo, files)
    from_cache = sg.factory_cache.leggi
    chiave = sg._chiave_cache(shutil.which("gitleaks"), sg._config_committata(str(repo), False))
    voci = from_cache(sg.CACHE_NAME, chiave, root=str(repo))
    assert any(v.startswith("pulito.txt\0") for v in voci)
    assert not any(v.startswith("chiave.txt\0") for v in voci)


def test_cambio_di_config_invalida(repo, monkeypatch):
    files = ["pulito.txt", "altro.txt"]
    _esegui(repo, files)
    (repo / ".gitleaks.toml").write_text('[extend]\nuseDefault = true\n# cambiata\n')
    visti = _conta_scansionati(monkeypatch)
    assert _esegui(repo, files).stato == sg.PASS
    assert sorted(visti) == ["altro.txt", "pulito.txt"]   # chiave diversa: si riscansiona tutto


def test_cambio_versione_di_gitleaks_invalida(repo, monkeypatch):
    files = ["pulito.txt", "altro.txt"]
    _esegui(repo, files)
    orig = sg._chiave_cache

    def altra(exe, cfg):
        k = orig(exe, cfg)
        k["gitleaks"] = "0.0.0-altra"
        return k
    monkeypatch.setattr(sg, "_chiave_cache", altra)
    visti = _conta_scansionati(monkeypatch)
    _esegui(repo, files)
    assert sorted(visti) == ["altro.txt", "pulito.txt"]


def test_cache_spenta_riscansiona_sempre(repo, monkeypatch):
    files = ["pulito.txt", "altro.txt"]
    _esegui(repo, files)
    monkeypatch.setenv("FACTORY_CACHE", "off")
    visti = _conta_scansionati(monkeypatch)
    assert _esegui(repo, files).stato == sg.PASS
    assert sorted(visti) == ["altro.txt", "pulito.txt"]


def test_staged_condivide_la_cache_per_sha(repo, monkeypatch):
    _esegui(repo, ["pulito.txt", "altro.txt"])
    visti = _conta_scansionati(monkeypatch)
    e = sg.scan_staged(str(repo))
    assert e.stato == sg.PASS and visti == []
    (repo / "chiave.txt").write_text("token = " + TOKEN + "\n")
    _git(repo, "add", "chiave.txt")
    e = sg.scan_staged(str(repo))
    assert e.stato == sg.FAIL
