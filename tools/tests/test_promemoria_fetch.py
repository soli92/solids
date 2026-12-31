"""
Tests for the git reads of tools/promemoria/promemoria.py: fetch limits for reading and for
publishing, the PROMEMORIA_FETCH_TIMEOUT_S override, the message that tells a slow remote from an
unreachable one, and the single-process read of the private ref (files_in_ref).
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "tools" / "promemoria" / "promemoria.py"

_spec = importlib.util.spec_from_file_location("promemoria_fetch", _SCRIPT)
pm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pm)


def _slow_git(limits):
    def fake(root, *args, timeout=None, **kw):
        limits.append(timeout)
        raise subprocess.TimeoutExpired(cmd="git fetch", timeout=timeout)
    return fake


def _failing_git(root, *args, timeout=None, **kw):
    return subprocess.CompletedProcess(
        args, 128, b"", b"fatal: unable to access 'https://git.example.test/': Failed to connect\n")


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True, timeout=30)
    return proc.stdout.decode("utf-8").strip()


def test_timeout_override(monkeypatch):
    monkeypatch.delenv("PROMEMORIA_FETCH_TIMEOUT_S", raising=False)
    assert pm.fetch_timeout(20) == 20
    monkeypatch.setenv("PROMEMORIA_FETCH_TIMEOUT_S", "180")
    assert pm.fetch_timeout(20) == 180
    for invalid in ("", "abc", "0", "-5"):
        monkeypatch.setenv("PROMEMORIA_FETCH_TIMEOUT_S", invalid)
        assert pm.fetch_timeout(20) == 20


def test_reading_uses_low_limit_and_says_slow(monkeypatch, tmp_path):
    monkeypatch.delenv("PROMEMORIA_FETCH_TIMEOUT_S", raising=False)
    limits = []
    monkeypatch.setattr(pm, "git", _slow_git(limits))
    assert pm.fetch(tmp_path) is False
    assert limits == [pm.FETCH_TIMEOUT_S]
    assert pm.remote_note().startswith(
        f"remoto lento: il fetch da {pm.REMOTE} non è finito in {pm.FETCH_TIMEOUT_S} s")


def test_override_applies_to_reading(monkeypatch, tmp_path):
    monkeypatch.setenv("PROMEMORIA_FETCH_TIMEOUT_S", "7")
    limits = []
    monkeypatch.setattr(pm, "git", _slow_git(limits))
    assert pm.fetch(tmp_path) is False
    assert limits == [7]


def test_slow_publish_uses_high_limit(monkeypatch, tmp_path):
    monkeypatch.delenv("PROMEMORIA_FETCH_TIMEOUT_S", raising=False)
    limits = []
    monkeypatch.setattr(pm, "git", _slow_git(limits))
    with pytest.raises(pm.Errore) as e:
        pm.fetch_for_publish(tmp_path)
    assert limits == [pm.FETCH_TIMEOUT_PUBLISH_S]
    assert pm.FETCH_TIMEOUT_PUBLISH_S > pm.FETCH_TIMEOUT_S
    assert "remoto lento" in str(e.value)
    assert "PROMEMORIA_FETCH_TIMEOUT_S" in str(e.value)
    assert "niente è stato pubblicato" in str(e.value)


def test_publish_with_unreachable_remote(monkeypatch, tmp_path):
    monkeypatch.setattr(pm, "git", _failing_git)
    with pytest.raises(pm.Errore) as e:
        pm.fetch_for_publish(tmp_path)
    msg = str(e.value)
    assert msg.startswith("remoto non raggiunto (fatal: unable to access")
    assert "controlla rete" in msg and "lento" not in msg
    assert "niente è stato pubblicato" in msg


def test_successful_fetch(monkeypatch, tmp_path):
    monkeypatch.setattr(pm, "git", lambda root, *a, **kw: subprocess.CompletedProcess(a, 0, b"", b""))
    assert pm.fetch(tmp_path) is True
    pm.fetch_for_publish(tmp_path)  # no exception


def test_files_in_ref_reads_everything_at_once(tmp_path):
    """Single-process read of the ref: same content as `git show`, only .md and .yaml."""
    repo = tmp_path / "r"
    subprocess.run(["git", "init", "-q", str(repo)], check=True, timeout=30)
    folder = repo / "memory/promemoria/mario-rossi"
    (folder / ".letti").mkdir(parents=True)
    (folder / "uno.md").write_text("---\ntitolo: \"perché sì\"\n---\n\nRiga 1.\nRiga 2.\n",
                                   encoding="utf-8")
    (folder / ".letti/uno.yaml").write_text("letto_da: mario-rossi\n", encoding="utf-8")
    (folder / "note.txt").write_text("to be ignored\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base")
    _git(repo, "update-ref", pm.REF, "HEAD")

    read = pm.files_in_ref(repo, "memory/promemoria/mario-rossi")

    assert sorted(read) == ["memory/promemoria/mario-rossi/.letti/uno.yaml",
                            "memory/promemoria/mario-rossi/uno.md"]
    for name, text in read.items():
        assert text == _git(repo, "show", f"{pm.REF}:{name}")
    assert "perché sì" in read["memory/promemoria/mario-rossi/uno.md"]
    assert pm.files_in_ref(repo, "memory/promemoria/nobody") == {}
