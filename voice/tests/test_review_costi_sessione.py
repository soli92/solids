import json

import pytest

from voice.review import costi_sessione as cs
from voice.review import modello_estrattore as m
from voice.review.estrattore import elabora_blocco, stato_vuoto

SEGS = [{"id": "S1", "ora": "00:01", "testo": "il bottone e' troppo piccolo"},
        {"id": "S2", "ora": "00:02", "testo": "il menu non si chiude"}]
OK = {"candidati": []}


def busta(costo, tin, tout):
    return json.dumps({"result": json.dumps(OK), "total_cost_usd": costo,
                       "usage": {"input_tokens": tin, "output_tokens": tout}})


def sessione_simulata(tmp_path):
    """Due blocchi su due segmenti, con il modello vero e un trasporto finto."""
    trascrizione = tmp_path / "riunione-2026-12-02T10-00.md"
    file_costi = cs.percorso_costi(trascrizione)
    risposte = iter([busta(0.01, 100, 20), busta(0.02, 150, 30)])
    mod = m.ModelloEstrattore(trasporto=lambda p: next(risposte))
    st = elabora_blocco(stato_vuoto(), SEGS[:1], mod, costi_su=file_costi)
    elabora_blocco(st, SEGS, mod, costi_su=file_costi)
    return file_costi


def test_un_record_per_blocco_in_coda(tmp_path):
    f = sessione_simulata(tmp_path)
    righe = f.read_text(encoding="utf-8").splitlines()
    assert len(righe) == 2
    assert json.loads(righe[0])["token_in"] == 100 and json.loads(righe[1])["token_in"] == 150
    assert set(json.loads(righe[0])) == {"token_in", "token_out", "costo", "durata"}


def test_append_only_i_blocchi_non_riscrivono(tmp_path):
    f = tmp_path / "t.md.costi.jsonl"
    cs.accoda(f, {"token_in": 1})
    prima = f.read_bytes()
    cs.accoda(f, {"token_in": 2})
    assert f.read_bytes().startswith(prima)


def test_blocco_con_errore_non_scrive(tmp_path):
    f = tmp_path / "t.md.costi.jsonl"

    def spento(p):
        raise ConnectionError("giu'")
    with pytest.raises(m.NonOsservabile):
        elabora_blocco(stato_vuoto(), SEGS, m.ModelloEstrattore(trasporto=spento), costi_su=f)
    assert not f.exists()


def test_senza_file_non_scrive_nulla(tmp_path):
    mod = m.ModelloEstrattore(trasporto=lambda p: busta(0.01, 1, 1))
    elabora_blocco(stato_vuoto(), SEGS, mod)
    assert list(tmp_path.iterdir()) == []


def test_file_dei_costi_dentro_il_repo_rifiutato():
    with pytest.raises(ValueError):
        cs.percorso_costi(cs._RADICE_REPO / "voice" / "trascrizione.md")


def test_nome_portabile(tmp_path):
    assert ":" not in cs.percorso_costi(tmp_path / "t.md").name


def test_cli_costi_legge_il_file_della_sessione(tmp_path, capsys):
    f = sessione_simulata(tmp_path)
    assert m.main(["--costi", str(f)]) == 0
    somma = json.loads(capsys.readouterr().out)
    assert somma["blocchi"] == 2 and somma["token_in"] == 250 and somma["token_out"] == 50
    assert somma["costo"] == pytest.approx(0.03)


def test_cli_costi_accetta_ancora_l_elenco_json(tmp_path, capsys):
    f = tmp_path / "vecchio.json"
    f.write_text(json.dumps([{"token_in": 5, "token_out": 1, "costo": None, "durata": 1.0}]))
    assert m.main(["--costi", str(f)]) == 0
    assert json.loads(capsys.readouterr().out)["token_in"] == 5


def test_la_sessione_reale_scrive_i_costi_accanto_alla_trascrizione(tmp_path):
    """Flusso reale: `Sessione._lavora` passa il file dei costi all'estrattore (AC1, cablaggio)."""
    from voice.review.sessione import Sessione

    out = str(tmp_path / "riunione.jsonl")
    mod = m.ModelloEstrattore(trasporto=lambda p: busta(0.01, 100, 20))
    class Muto:
        def parla(self, testo):
            pass

    s = Sessione(out, iter(()), lambda a: [], lambda a: False, Muto(), modello=mod, asincrono=False)
    s._lavora(SEGS[:1], "S1")
    assert s._esito["errore"] is None
    righe = cs.percorso_costi(out).read_text(encoding="utf-8").splitlines()
    assert [json.loads(r)["token_in"] for r in righe] == [100]
