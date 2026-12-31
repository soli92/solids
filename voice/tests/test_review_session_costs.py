import json

import pytest

from voice.review import session_costs as cs
from voice.review import extractor_model as m
from voice.review.estrattore import elabora_blocco as process_block, stato_vuoto as empty_state

SEGS = [{"id": "S1", "ora": "00:01", "testo": "il bottone e' troppo piccolo"},
        {"id": "S2", "ora": "00:02", "testo": "il menu non si chiude"}]
OK = {"candidati": []}


def envelope(cost, tokens_in, tokens_out):
    return json.dumps({"result": json.dumps(OK), "total_cost_usd": cost,
                       "usage": {"input_tokens": tokens_in, "output_tokens": tokens_out}})


def simulated_session(tmp_path):
    """Two blocks over two segments, with the real model and a fake transport."""
    transcript = tmp_path / "riunione-2026-12-02T10-00.md"
    costs_file = cs.costs_path(transcript)
    responses = iter([envelope(0.01, 100, 20), envelope(0.02, 150, 30)])
    model = m.ExtractorModel(transport=lambda p: next(responses))
    state = process_block(empty_state(), SEGS[:1], model, costi_su=costs_file)
    process_block(state, SEGS, model, costi_su=costs_file)
    return costs_file


def test_one_record_per_block_appended(tmp_path):
    f = simulated_session(tmp_path)
    lines = f.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["token_in"] == 100 and json.loads(lines[1])["token_in"] == 150
    assert set(json.loads(lines[0])) == {"token_in", "token_out", "costo", "durata"}


def test_append_only_blocks_do_not_rewrite(tmp_path):
    f = tmp_path / "t.md.costi.jsonl"
    cs.append_record(f, {"token_in": 1})
    before = f.read_bytes()
    cs.append_record(f, {"token_in": 2})
    assert f.read_bytes().startswith(before)


def test_block_with_error_writes_nothing(tmp_path):
    f = tmp_path / "t.md.costi.jsonl"

    def down(p):
        raise ConnectionError("giu'")
    with pytest.raises(m.NotObservable):
        process_block(empty_state(), SEGS, m.ExtractorModel(transport=down), costi_su=f)
    assert not f.exists()


def test_without_a_file_nothing_is_written(tmp_path):
    model = m.ExtractorModel(transport=lambda p: envelope(0.01, 1, 1))
    process_block(empty_state(), SEGS, model)
    assert list(tmp_path.iterdir()) == []


def test_costs_file_inside_the_repo_is_refused():
    with pytest.raises(ValueError):
        cs.costs_path(cs._REPO_ROOT / "voice" / "trascrizione.md")


def test_portable_name(tmp_path):
    assert ":" not in cs.costs_path(tmp_path / "t.md").name


def test_cli_costs_reads_the_session_file(tmp_path, capsys):
    f = simulated_session(tmp_path)
    assert m.main(["--costs", str(f)]) == 0
    total = json.loads(capsys.readouterr().out)
    assert total["blocchi"] == 2 and total["token_in"] == 250 and total["token_out"] == 50
    assert total["costo"] == pytest.approx(0.03)


def test_cli_costs_still_accepts_the_json_list(tmp_path, capsys):
    f = tmp_path / "vecchio.json"
    f.write_text(json.dumps([{"token_in": 5, "token_out": 1, "costo": None, "durata": 1.0}]))
    assert m.main(["--costs", str(f)]) == 0
    assert json.loads(capsys.readouterr().out)["token_in"] == 5


def test_the_real_session_writes_the_costs_next_to_the_transcript(tmp_path):
    """Real flow: `Sessione._lavora` passes the costs file to the extractor (wiring)."""
    from voice.review.sessione import Sessione as Session

    out = str(tmp_path / "riunione.jsonl")
    model = m.ExtractorModel(transport=lambda p: envelope(0.01, 100, 20))

    class Mute:
        def parla(self, text):
            pass

    s = Session(out, iter(()), lambda a: [], lambda a: False, Mute(), modello=model, asincrono=False)
    s._lavora(SEGS[:1], "S1")
    assert s._esito["errore"] is None
    lines = cs.costs_path(out).read_text(encoding="utf-8").splitlines()
    assert [json.loads(r)["token_in"] for r in lines] == [100]
