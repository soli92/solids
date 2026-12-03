"""
Cache persistente del parsing dei transcript in cost_alert (`_responses`).

La cache vive in una cartella di prova (mai nella git dir reale); i transcript sono sintetici.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "analytics" / "cost_alert.py"
_spec = importlib.util.spec_from_file_location("cost_alert_cache", _SCRIPT)
ca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ca)
fc = ca.factory_cache


def _riga(mid, out, ts="2026-11-30T10:00:00.000Z", side=False):
    return json.dumps({"type": "assistant", "timestamp": ts, "isSidechain": side,
                       "message": {"id": mid, "model": "m",
                                   "usage": {"input_tokens": 1, "output_tokens": out,
                                             "cache_read_input_tokens": 3,
                                             "cache_creation_input_tokens": 5,
                                             "cache_creation": {"ephemeral_1h_input_tokens": 2}}}})


@pytest.fixture
def cartella(tmp_path, monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    monkeypatch.setattr(fc, "_avvisato", False)
    base = tmp_path / "cache"
    monkeypatch.setattr(fc, "_base", lambda root=None: base)
    monkeypatch.setattr(ca, "_PARSED", {})
    monkeypatch.setattr(ca, "_AGG", {})
    return base


def _nuovo_processo():
    """Svuota le memo di processo dopo aver scritto la cache, come all'uscita di un comando."""
    ca.flush_cache()
    ca._PARSED.clear()
    ca._AGG.clear()


def _transcript(tmp_path, righe):
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(righe) + "\n", encoding="utf-8")
    return p


def test_roundtrip_json_identico_a_parse_responses(tmp_path):
    p = _transcript(tmp_path, [_riga("a", 10), _riga("a", 20), _riga("b", 7, side=True),
                               '{"type":"user","message":"niente usage"}'])
    originale = ca._harvest.parse_responses(str(p), None)
    assert originale  # la fixture produce davvero risposte
    via_json = json.loads(json.dumps(ca._to_json(originale)))
    assert ca._from_json(via_json) == originale
    assert all(isinstance(r[2], tuple) for r in ca._from_json(via_json))


def test_seconda_lettura_viene_dalla_cache(tmp_path, cartella, monkeypatch):
    p = _transcript(tmp_path, [_riga("a", 10)])
    primo = ca._responses(p, None)
    assert not list(cartella.rglob("*.json"))  # la scrittura avviene solo al flush
    _nuovo_processo()
    assert len(list(cartella.rglob("*.json"))) == 1
    monkeypatch.setattr(ca._harvest, "parse_responses",
                        lambda *a, **k: pytest.fail("riparsato nonostante la cache"))
    assert ca._responses(p, None) == primo


def test_invalidazione_se_il_transcript_cresce(tmp_path, cartella):
    p = _transcript(tmp_path, [_riga("a", 10)])
    prima = ca._responses(p, None)
    assert len(prima) == 1
    _nuovo_processo()
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(_riga("b", 99) + "\n")
    dopo = ca._responses(p, None)
    assert len(dopo) == 2
    assert dopo == ca._harvest.parse_responses(str(p), None)


def test_cache_spenta_non_scrive_e_da_lo_stesso_risultato(tmp_path, cartella, monkeypatch):
    p = _transcript(tmp_path, [_riga("a", 10)])
    monkeypatch.setenv("FACTORY_CACHE", "off")
    r = ca._responses(p, None)
    ca.flush_cache()
    assert not list(cartella.rglob("*.json"))
    assert r == ca._harvest.parse_responses(str(p), None)


def test_voce_di_forma_inattesa_si_riparsa(tmp_path, cartella):
    p = _transcript(tmp_path, [_riga("a", 10)])
    ca._responses(p, None)
    _nuovo_processo()
    voce = next(cartella.rglob("*.json"))
    dati = json.loads(voce.read_text())
    for rec in dati["valore"]["files"].values():
        rec["r"] = [["solo-un-campo"]]
    voce.write_text(json.dumps(dati))
    assert ca._responses(p, None) == ca._harvest.parse_responses(str(p), None)


def test_una_sola_voce_per_cartella_e_scrittura_solo_se_cambia(tmp_path, cartella, monkeypatch):
    a = _transcript(tmp_path, [_riga("a", 10)])
    b = tmp_path / "t.jsonl"
    b.write_text(_riga("b", 5) + "\n", encoding="utf-8")
    ca._responses(a, None)
    ca._responses(b, None)
    _nuovo_processo()
    voci = list(cartella.rglob("*.json"))
    assert len(voci) == 1
    scritture = []
    monkeypatch.setattr(fc, "scrivi", lambda *a, **k: scritture.append(a))
    ca._responses(a, None)           # tutto dalla cache: niente da riscrivere
    ca._responses(b, None)
    ca.flush_cache()
    assert scritture == []


def test_transcript_sparito_esce_dalla_voce(tmp_path, cartella):
    a = _transcript(tmp_path, [_riga("a", 10)])
    b = tmp_path / "t.jsonl"
    b.write_text(_riga("b", 5) + "\n", encoding="utf-8")
    ca._responses(a, None)
    ca._responses(b, None)
    _nuovo_processo()
    b.unlink()
    ca._responses(a, None)
    _nuovo_processo()
    dati = json.loads(next(cartella.rglob("*.json")).read_text())
    assert list(dati["valore"]["files"]) == [str(a.resolve())]


def test_versione_cc_dalla_cache(tmp_path, cartella, monkeypatch):
    p = _transcript(tmp_path, ['{"type":"user","version":"9.9.9"}', _riga("a", 1)])
    pricer = type("P", (), {"unverified_versions": set()})()
    ca._note_version(p, pricer)
    assert pricer.unverified_versions == {"9.9.9"}
    _nuovo_processo()
    monkeypatch.setattr(ca._harvest, "detect_cc_version",
                        lambda *a: pytest.fail("riletto nonostante la cache"))
    pricer2 = type("P", (), {"unverified_versions": set()})()
    ca._note_version(p, pricer2)
    assert pricer2.unverified_versions == {"9.9.9"}
