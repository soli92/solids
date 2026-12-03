"""Opt-in della review: avvio rifiutato a flag spento, invariato a flag acceso, canale a turni identico."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from voice.config import VoiceConfig
from voice.review import ascolto_spike, avvio
from voice.tests import scenario_canale_turni

RADICE = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).parent / "fixtures" / "canale_turni_baseline.json"


def _config(acceso: bool) -> VoiceConfig:
    return VoiceConfig.from_factory_config({"voice_channel": {"review": {"enabled": acceso}}})


def _yaml(tmp_path, acceso: bool) -> Path:
    p = tmp_path / "factory.config.yaml"
    p.write_text(f"voice_channel:\n  enabled: true\n  review:\n    enabled: {str(acceso).lower()}\n")
    return p


def test_spenta_rifiuta_nominando_la_chiave():
    with pytest.raises(avvio.ReviewSpentaError, match=r"voice_channel\.review\.enabled"):
        avvio.verifica_abilitata(_config(False))


def test_spenta_il_lanciatore_non_crea_nulla(tmp_path, monkeypatch):
    cfg = _config(False)
    cfg.review.transcript_dir = str(tmp_path / "trascr")
    monkeypatch.setattr(ascolto_spike, "load_config", lambda: cfg, raising=False)
    monkeypatch.setattr("voice.config.load_config", lambda *a, **k: cfg)
    with pytest.raises(SystemExit) as e:
        ascolto_spike.main(["--sessione", "x", "--consenso"])
    assert "voice_channel.review.enabled" in str(e.value)
    assert not (tmp_path / "trascr").exists()


def test_comando_avvio_exit_non_zero_a_spenta(tmp_path):
    # il cwd con factory.config.yaml spento: load_config risale dal cwd
    _yaml(tmp_path, False)
    r = subprocess.run([sys.executable, "-m", "voice.review.avvio"], cwd=tmp_path, capture_output=True,
                       text=True, env={"PYTHONPATH": str(RADICE), "PATH": "/usr/bin:/bin"})
    assert r.returncode == 2
    assert "voice_channel.review.enabled" in r.stderr


def test_acceso_l_avvio_procede(tmp_path):
    avvio.verifica_abilitata(_config(True))          # non solleva
    _yaml(tmp_path, True)
    r = subprocess.run([sys.executable, "-m", "voice.review.avvio"], cwd=tmp_path, capture_output=True,
                       text=True, env={"PYTHONPATH": str(RADICE), "PATH": "/usr/bin:/bin"})
    assert r.returncode == 0 and r.stderr == ""


def test_acceso_apri_procede_come_prima(tmp_path):
    cfg = _config(True)
    cfg.review.transcript_dir = str(tmp_path / "trascr")
    a = ascolto_spike.argomenti(["--sessione", "x", "--consenso"])

    class Tts:
        def parla(self, _t):
            pass

    percorso = ascolto_spike.apri(a, cfg, Tts())
    assert percorso.name == "x.jsonl" and (tmp_path / "trascr").is_dir()


def test_senza_consenso_a_flag_acceso_non_parte(tmp_path):
    cfg = _config(True)
    cfg.review.transcript_dir = str(tmp_path / "trascr")
    a = ascolto_spike.argomenti(["--sessione", "x"])
    with pytest.raises(Exception) as e:
        ascolto_spike.apri(a, cfg, tts=None)
    assert not isinstance(e.value, avvio.ReviewSpentaError)


@pytest.mark.parametrize("acceso", [False, True])
def test_canale_a_turni_identico_alla_baseline(acceso):
    """La registrazione e' stata presa eseguendo lo stesso scenario sul codice di 86ce5f44, prima della modifica."""
    atteso = json.loads(BASELINE.read_text(encoding="utf-8"))
    ora = scenario_canale_turni.registra(_config(acceso))
    assert ora == atteso
