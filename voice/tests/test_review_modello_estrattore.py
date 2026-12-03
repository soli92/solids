import json
import socket

import pytest

from voice.review import modello_estrattore as m
from voice.review.estrattore import elabora_blocco, stato_vuoto

SEGS = [{"id": "S1", "ora": "00:01", "testo": "il bottone e' troppo piccolo"}]
OK = {"candidati": [{"testo": "bottone piccolo", "citazione": "il bottone e' troppo piccolo",
                     "segmenti": ["S1"], "ora": "00:01", "classe_proposta": "A", "motivazione": "m",
                     "parlante": "non attribuito"}]}


def busta(risultato=OK):
    return json.dumps({"result": json.dumps(risultato), "total_cost_usd": 0.01,
                       "usage": {"input_tokens": 100, "output_tokens": 20}})


@pytest.fixture(autouse=True)
def senza_rete(monkeypatch):
    def vieta(*a, **k):
        raise AssertionError("chiamata di rete")
    monkeypatch.setattr(socket.socket, "connect", vieta)


def test_record_per_blocco_e_somma():
    t = iter([0.0, 1.5, 2.0, 2.5])
    mod = m.ModelloEstrattore(trasporto=lambda p: busta(), orologio=lambda: next(t))
    assert mod(SEGS)[0]["classe_proposta"] == "A"
    assert mod(SEGS)
    assert mod.costi[0] == {"token_in": 100, "token_out": 20, "costo": 0.01, "durata": 1.5}
    s = m.somma_costi(mod.costi)
    assert s["blocchi"] == 2 and s["token_in"] == 200 and s["costo"] == 0.02


def test_costo_assente_non_stimato():
    mod = m.ModelloEstrattore(trasporto=lambda p: json.dumps({"result": json.dumps({"candidati": []})}))
    assert mod(SEGS) == []
    assert mod.costi[0]["costo"] is None and m.somma_costi(mod.costi)["costo"] is None


def test_provider_spento_non_osservabile_e_stato_intatto():
    def spento(p):
        raise ConnectionError("giu'")
    mod = m.ModelloEstrattore(trasporto=spento)
    st = stato_vuoto()
    with pytest.raises(m.NonOsservabile):
        elabora_blocco(st, SEGS, mod)
    assert st["cursore"] is None and st["candidati"] == []


def test_default_senza_variabile_non_parte(monkeypatch):
    monkeypatch.delenv(m.VARIABILE, raising=False)
    with pytest.raises(m.NonOsservabile):
        m.ModelloEstrattore()(SEGS)


def test_blocco_oltre_il_limite_non_parte():
    chiamate = []
    mod = m.ModelloEstrattore(trasporto=lambda p: chiamate.append(p) or busta(), max_caratteri=50)
    with pytest.raises(m.BloccoTroppoGrande):
        mod(SEGS)
    assert chiamate == []


def test_risposta_fuori_schema_rifiutata():
    mod = m.ModelloEstrattore(trasporto=lambda p: busta({"candidati": [{"testo": "x"}]}))
    with pytest.raises(Exception):
        mod(SEGS)


def test_cli_costi(tmp_path, capsys):
    f = tmp_path / "c.json"
    f.write_text(json.dumps([{"token_in": 1, "token_out": 2, "costo": 0.5, "durata": 1}] * 2))
    assert m.main(["--costi", str(f)]) == 0
    assert json.loads(capsys.readouterr().out)["costo"] == 1.0
