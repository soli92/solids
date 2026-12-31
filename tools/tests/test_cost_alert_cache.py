"""
Persistent cache of transcript parsing in cost_alert (`_responses`).

The cache lives in a test folder (never in the real git dir); the transcripts are synthetic.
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


def _line(mid, out, ts="2026-11-30T10:00:00.000Z", side=False):
    return json.dumps({"type": "assistant", "timestamp": ts, "isSidechain": side,
                       "message": {"id": mid, "model": "m",
                                   "usage": {"input_tokens": 1, "output_tokens": out,
                                             "cache_read_input_tokens": 3,
                                             "cache_creation_input_tokens": 5,
                                             "cache_creation": {"ephemeral_1h_input_tokens": 2}}}})


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.delenv("FACTORY_CACHE", raising=False)
    monkeypatch.setattr(fc, "_warned", False)
    base = tmp_path / "cache"
    monkeypatch.setattr(fc, "_base", lambda root=None: base)
    monkeypatch.setattr(ca, "_PARSED", {})
    monkeypatch.setattr(ca, "_AGG", {})
    return base


def _new_process():
    """Clear the process memos after writing the cache, as on exit from a command."""
    ca.flush_cache()
    ca._PARSED.clear()
    ca._AGG.clear()


def _transcript(tmp_path, lines):
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_json_roundtrip_identical_to_parse_responses(tmp_path):
    p = _transcript(tmp_path, [_line("a", 10), _line("a", 20), _line("b", 7, side=True),
                               '{"type":"user","message":"niente usage"}'])
    original = ca._harvest.parse_responses(str(p), None)
    assert original  # the fixture really produces responses
    via_json = json.loads(json.dumps(ca._to_json(original)))
    assert ca._from_json(via_json) == original
    assert all(isinstance(r[2], tuple) for r in ca._from_json(via_json))


def test_second_read_comes_from_the_cache(tmp_path, folder, monkeypatch):
    p = _transcript(tmp_path, [_line("a", 10)])
    first = ca._responses(p, None)
    assert not list(folder.rglob("*.json"))  # the write only happens at flush
    _new_process()
    assert len(list(folder.rglob("*.json"))) == 1
    monkeypatch.setattr(ca._harvest, "parse_responses",
                        lambda *a, **k: pytest.fail("parsed again despite the cache"))
    assert ca._responses(p, None) == first


def test_invalidation_if_the_transcript_grows(tmp_path, folder):
    p = _transcript(tmp_path, [_line("a", 10)])
    before = ca._responses(p, None)
    assert len(before) == 1
    _new_process()
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(_line("b", 99) + "\n")
    after = ca._responses(p, None)
    assert len(after) == 2
    assert after == ca._harvest.parse_responses(str(p), None)


def test_cache_off_does_not_write_and_gives_the_same_result(tmp_path, folder, monkeypatch):
    p = _transcript(tmp_path, [_line("a", 10)])
    monkeypatch.setenv("FACTORY_CACHE", "off")
    r = ca._responses(p, None)
    ca.flush_cache()
    assert not list(folder.rglob("*.json"))
    assert r == ca._harvest.parse_responses(str(p), None)


def test_entry_of_unexpected_shape_is_reparsed(tmp_path, folder):
    p = _transcript(tmp_path, [_line("a", 10)])
    ca._responses(p, None)
    _new_process()
    entry = next(folder.rglob("*.json"))
    data = json.loads(entry.read_text())
    for rec in data["valore"]["files"].values():
        rec["r"] = [["solo-un-campo"]]
    entry.write_text(json.dumps(data))
    assert ca._responses(p, None) == ca._harvest.parse_responses(str(p), None)


def test_one_entry_per_folder_and_write_only_on_change(tmp_path, folder, monkeypatch):
    a = _transcript(tmp_path, [_line("a", 10)])
    b = tmp_path / "t.jsonl"
    b.write_text(_line("b", 5) + "\n", encoding="utf-8")
    ca._responses(a, None)
    ca._responses(b, None)
    _new_process()
    entries = list(folder.rglob("*.json"))
    assert len(entries) == 1
    writes = []
    monkeypatch.setattr(fc, "write", lambda *a, **k: writes.append(a))
    ca._responses(a, None)           # everything from the cache: nothing to rewrite
    ca._responses(b, None)
    ca.flush_cache()
    assert writes == []


def test_vanished_transcript_leaves_the_entry(tmp_path, folder):
    a = _transcript(tmp_path, [_line("a", 10)])
    b = tmp_path / "t.jsonl"
    b.write_text(_line("b", 5) + "\n", encoding="utf-8")
    ca._responses(a, None)
    ca._responses(b, None)
    _new_process()
    b.unlink()
    ca._responses(a, None)
    _new_process()
    data = json.loads(next(folder.rglob("*.json")).read_text())
    assert list(data["valore"]["files"]) == [str(a.resolve())]


def test_cc_version_from_the_cache(tmp_path, folder, monkeypatch):
    p = _transcript(tmp_path, ['{"type":"user","version":"9.9.9"}', _line("a", 1)])
    pricer = type("P", (), {"unverified_versions": set()})()
    ca._note_version(p, pricer)
    assert pricer.unverified_versions == {"9.9.9"}
    _new_process()
    monkeypatch.setattr(ca._harvest, "detect_cc_version",
                        lambda *a: pytest.fail("read again despite the cache"))
    pricer2 = type("P", (), {"unverified_versions": set()})()
    ca._note_version(p, pricer2)
    assert pricer2.unverified_versions == {"9.9.9"}
