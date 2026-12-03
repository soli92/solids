import os
import stat
import subprocess

import pytest

from voice.config import DEFAULT_REVIEW_TRANSCRIPT_DIR, VoiceConfig
from voice.review import avvio


def _repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=r, check=True)
    return r


def test_config_default_spenta():
    c = VoiceConfig.from_factory_config({"voice_channel": {"enabled": True}})
    assert c.review.enabled is False
    assert c.review.transcript_dir == DEFAULT_REVIEW_TRANSCRIPT_DIR


def test_config_review_letta():
    c = VoiceConfig.from_factory_config(
        {"voice_channel": {"review": {"enabled": True, "transcript_dir": "/x/y"}}})
    assert c.review.enabled and c.review.transcript_dir == "/x/y"
    with pytest.raises(TypeError):
        VoiceConfig.from_factory_config({"voice_channel": {"review": {"enabled": "si"}}})


def test_percorso_tracciato_rifiutato(tmp_path):
    r = _repo(tmp_path)
    d = r / "trascr"
    d.mkdir()
    (d / "a.jsonl").write_text("x")
    subprocess.run(["git", "add", "trascr/a.jsonl"], cwd=r, check=True)
    with pytest.raises(avvio.PercorsoTracciatoError, match="tracciata"):
        avvio.verifica_percorso(str(d))


def test_percorso_nel_repo_non_ignorato_rifiutato(tmp_path):
    r = _repo(tmp_path)
    with pytest.raises(avvio.PercorsoTracciatoError):
        avvio.verifica_percorso(str(r / "nuova"))


def test_percorso_fuori_dal_repo_accettato(tmp_path):
    p = avvio.verifica_percorso(str(tmp_path / "fuori" / "review"))
    assert p == (tmp_path / "fuori" / "review").resolve()


def test_default_espanso_e_creato_0700(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    p = avvio.prepara_cartella(DEFAULT_REVIEW_TRANSCRIPT_DIR)
    assert p == (tmp_path / ".local/share/soli-voice/review").resolve()
    assert stat.S_IMODE(os.stat(p).st_mode) == 0o700


def test_cartella_esistente_larga_riportata_a_0700(tmp_path):
    d = tmp_path / "r"
    d.mkdir(mode=0o755)
    os.chmod(d, 0o755)
    avvio.prepara_cartella(str(d))
    assert stat.S_IMODE(os.stat(d).st_mode) == 0o700
