import json
import socket

import pytest

from voice.review import extractor_model as m
from voice.review.estrattore import elabora_blocco as process_block, stato_vuoto as empty_state

SEGS = [{"id": "S1", "ora": "00:01", "testo": "il bottone e' troppo piccolo"}]
OK = {"candidati": [{"testo": "bottone piccolo", "citazione": "il bottone e' troppo piccolo",
                     "segmenti": ["S1"], "ora": "00:01", "classe_proposta": "A", "motivazione": "m",
                     "parlante": "non attribuito"}]}


def envelope(result=OK):
    return json.dumps({"result": json.dumps(result), "total_cost_usd": 0.01,
                       "usage": {"input_tokens": 100, "output_tokens": 20}})


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbid(*a, **k):
        raise AssertionError("network call")
    monkeypatch.setattr(socket.socket, "connect", forbid)


def test_record_per_block_and_sum():
    t = iter([0.0, 1.5, 2.0, 2.5])
    mod = m.ExtractorModel(transport=lambda p: envelope(), clock=lambda: next(t))
    assert mod(SEGS)[0]["classe_proposta"] == "A"
    assert mod(SEGS)
    assert mod.costs[0] == {"token_in": 100, "token_out": 20, "costo": 0.01, "durata": 1.5}
    s = m.sum_costs(mod.costs)
    assert s["blocchi"] == 2 and s["token_in"] == 200 and s["costo"] == 0.02


def test_missing_cost_is_not_estimated():
    mod = m.ExtractorModel(transport=lambda p: json.dumps({"result": json.dumps({"candidati": []})}))
    assert mod(SEGS) == []
    assert mod.costs[0]["costo"] is None and m.sum_costs(mod.costs)["costo"] is None


def test_provider_off_is_not_observable_and_state_is_intact():
    def down(p):
        raise ConnectionError("giu'")
    mod = m.ExtractorModel(transport=down)
    state = empty_state()
    with pytest.raises(m.NotObservable):
        process_block(state, SEGS, mod)
    assert state["cursore"] is None and state["candidati"] == []


def test_default_without_the_variable_does_not_start(monkeypatch):
    monkeypatch.delenv(m.ENV_VAR, raising=False)
    with pytest.raises(m.NotObservable):
        m.ExtractorModel()(SEGS)


def test_block_over_the_limit_does_not_start():
    calls = []
    mod = m.ExtractorModel(transport=lambda p: calls.append(p) or envelope(), max_chars=50)
    with pytest.raises(m.BlockTooLarge):
        mod(SEGS)
    assert calls == []


def test_response_out_of_schema_is_rejected():
    mod = m.ExtractorModel(transport=lambda p: envelope({"candidati": [{"testo": "x"}]}))
    with pytest.raises(Exception):
        mod(SEGS)


def test_cli_costs(tmp_path, capsys):
    f = tmp_path / "c.json"
    f.write_text(json.dumps([{"token_in": 1, "token_out": 2, "costo": 0.5, "durata": 1}] * 2))
    assert m.main(["--costs", str(f)]) == 0
    assert json.loads(capsys.readouterr().out)["costo"] == 1.0
