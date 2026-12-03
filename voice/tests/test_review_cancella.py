import os
import subprocess
import sys

import pytest

from voice.review import cancella as c
from voice.review import estrattore


def _sessione(d, nome, stati=None):
    t = d / f"{nome}.jsonl"
    t.write_text('{"id":"S1"}\n')
    t.chmod(0o600)
    (d / f"{nome}.jsonl.stato.json").write_text("{}")
    (d / f"{nome}.jsonl.stop").write_text("")
    (d / f"{nome}.jsonl.log").write_text("x")
    if stati is not None:
        st = estrattore.stato_vuoto()
        st["candidati"] = [{"id": f"K{i}", "stato": s} for i, s in enumerate(stati)]
        estrattore.salva(st, estrattore.percorso_stato(t))
    return t


def test_cancella_rimuove_tutto_e_ls_vuoto(tmp_path):
    _sessione(tmp_path, "a", ["confermato"])
    _sessione(tmp_path, "b", ["proposto"])
    c.cancella("a", tmp_path)
    assert [p.name for p in tmp_path.iterdir() if p.name.startswith("a.")] == []
    assert (tmp_path / "b.jsonl").exists()


def test_cancella_da_cli_ls(tmp_path):
    _sessione(tmp_path, "a", ["confermato"])
    r = subprocess.run([sys.executable, "-m", "voice.review.cancella", "a", "--dir", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0 and os.listdir(tmp_path) == []


def test_rifiuta_fuori_cartella(tmp_path):
    d = tmp_path / "rev"
    d.mkdir()
    fuori = _sessione(tmp_path, "x")
    for s in (str(fuori), "../x", str(d / ".." / "x.jsonl")):
        with pytest.raises(c.PercorsoFuoriCartellaError):
            c.cancella(s, d)
    assert fuori.exists()


def test_rifiuta_link_simbolico(tmp_path):
    d = tmp_path / "rev"
    d.mkdir()
    reale = _sessione(tmp_path, "x")
    (d / "l.jsonl").symlink_to(reale)
    with pytest.raises(c.PercorsoFuoriCartellaError):
        c.cancella("l", d)
    assert reale.exists()


def test_confermata_cancellata(tmp_path):
    t = _sessione(tmp_path, "a", ["confermato", "confermato"])
    assert c.cancella_se_confermata(t) is True
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("stati", [["confermato", "proposto"], ["proposto"], []])
def test_non_confermata_resta(tmp_path, stati):
    t = _sessione(tmp_path, "a", stati)
    assert c.cancella_se_confermata(t) is False
    assert t.exists() and c.non_confermate(tmp_path) == ["a.jsonl"]


def test_senza_stato_resta(tmp_path):
    t = _sessione(tmp_path, "a")
    assert c.cancella_se_confermata(t) is False and t.exists()


def test_non_confermate_elenca_solo_le_aperte(tmp_path):
    _sessione(tmp_path, "ok", ["confermato"])
    _sessione(tmp_path, "aperta", ["proposto"])
    assert c.non_confermate(tmp_path) == ["aperta.jsonl"]
    assert c.non_confermate(tmp_path / "manca") == []


def test_la_vecchiaia_non_cancella(tmp_path):
    t = _sessione(tmp_path, "a", ["proposto"])
    os.utime(t, (1, 1))   # vecchissima ma non confermata
    assert c.cancella_se_confermata(t) is False and t.exists()


def test_escludi_dai_backup_usa_tmutil(tmp_path, monkeypatch):
    chiamate = []
    monkeypatch.setattr(c.sys, "platform", "darwin")
    ok = c.escludi_dai_backup(tmp_path, run=lambda a, **k: chiamate.append(a) or subprocess.CompletedProcess(a, 0))
    assert ok and chiamate == [["tmutil", "addexclusion", str(tmp_path)]]
    ko = c.escludi_dai_backup(tmp_path, run=lambda a, **k: subprocess.CompletedProcess(a, 1))
    assert ko is False


def test_in_icloud(tmp_path):
    assert not c.in_icloud(tmp_path)
    assert c.in_icloud(tmp_path / "Library" / "Mobile Documents" / "x")
