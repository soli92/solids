"""Test del check 4bq (tools/lint/check_approvazione_corrente.py, EP-127 TSK-1336)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT / "tools" / "lint"))
_spec = importlib.util.spec_from_file_location(
    "check_approvazione_corrente", _REPO_ROOT / "tools" / "lint" / "check_approvazione_corrente.py")
chk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chk)


def pagina(root, rel, status, updated, approved_at=None, corpo="# Titolo\n\nTesto.\n"):
    righe = ["---", "type: concept", "status: %s" % status, "updated: %s" % updated]
    if approved_at is not None:
        righe.append("approved_at: %s" % approved_at)
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(righe + ["---", "", corpo]), encoding="utf-8")


def codici(root):
    findings, stats = chk.verifica(str(root))
    return {f["path"]: (f["sev"], f["codice"]) for f in findings}, stats


@pytest.fixture
def wiki(tmp_path):
    pagina(tmp_path, "wiki/concepts/corrente.md", "approved", "2026-12-01", "2026-12-01T10:00:00+01:00")
    pagina(tmp_path, "wiki/concepts/cambiata.md", "approved", "2026-12-02", "2026-12-01T10:00:00+01:00")
    pagina(tmp_path, "wiki/concepts/con-aggiornamenti.md", "approved", "2026-12-01", "2026-12-01",
           corpo="Testo.\n\n## Aggiornamenti (v2026-11-30)\n\n- vecchio\n\n## Aggiornamenti (v2026-12-03)\n\n- nuovo\n")
    pagina(tmp_path, "wiki/concepts/senza-data.md", "approved", "2026-12-01")
    pagina(tmp_path, "wiki/concepts/illeggibile.md", "approved", "2026-12-01", "ieri")
    pagina(tmp_path, "wiki/concepts/bozza.md", "draft", "2026-12-05")
    pagina(tmp_path, "wiki/concepts/stesso-giorno.md", "approved", "2026-12-01", "2026-12-01T09:00:00Z",
           corpo="Testo.\n\n## Aggiornamenti (v2026-12-01)\n\n- stesso giorno\n")
    return tmp_path


def test_esiti(wiki):
    c, stats = codici(wiki)
    assert c == {
        "wiki/concepts/cambiata.md": ("WARNING", "APPROVAZIONE_NON_CORRENTE"),
        "wiki/concepts/con-aggiornamenti.md": ("WARNING", "APPROVAZIONE_NON_CORRENTE"),
        "wiki/concepts/senza-data.md": ("INFO", "APPROVAZIONE_SENZA_DATA"),
        "wiki/concepts/illeggibile.md": ("WARNING", "APPROVED_AT_ILLEGGIBILE"),
    }
    assert stats == {"approvate": 6, "non_correnti": 2, "senza_data": 1}


def test_motivo_cita_solo_gli_aggiornamenti_successivi(wiki):
    findings, _ = chk.verifica(str(wiki))
    msg = [f["messaggio"] for f in findings if f["path"] == "wiki/concepts/con-aggiornamenti.md"][0]
    assert "2026-12-03" in msg and "2026-11-30" not in msg


def test_mutazione_del_confronto(wiki, monkeypatch):
    """Se il confronto delle date non funzionasse, la pagina cambiata non verrebbe segnalata."""
    monkeypatch.setattr(chk, "giorno", lambda v: "9999-12-31" if v else None)
    c, _ = codici(wiki)
    assert "wiki/concepts/cambiata.md" not in c


def test_cli_json_ed_exit(wiki, capsys):
    assert chk.main(["--root", str(wiki), "--json", "--strict"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["check"] == "4bq" and out["conteggi"] == {"ERROR": 0, "WARNING": 3, "INFO": 1}
