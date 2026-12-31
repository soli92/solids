import copy
import json

import pytest

from voice.review import extractor_prompt as p

OK = {"testo": "il titolo e' coperto", "citazione": "barra laterale", "segmenti": ["S1"], "ora": "00:01",
      "classe_proposta": "B", "motivazione": "m", "parlante": "non attribuito"}


def response(*c):
    return json.dumps({"candidati": list(c)})


def test_valid_response():
    assert p.parse_response(response(OK)) == [OK]
    assert p.parse_response(response()) == []


@pytest.mark.parametrize("mutate", [
    lambda c: c.pop("motivazione"),
    lambda c: c.update({"classe_proposta": "E"}),
    lambda c: c.update({"parlante": "Mario"}),
    lambda c: c.update({"segmenti": []}),
    lambda c: c.update(extra=1),
    lambda c: c.update({"citazione": "  "}),
])
def test_out_of_schema_is_rejected(mutate):
    c = copy.deepcopy(OK)
    mutate(c)
    with pytest.raises(p.OutOfSchema):
        p.parse_response(response(c))


def test_not_json_and_wrong_shape():
    for x in ("```json {}```", "[]", '{"candidati": 3}', '{"candidati": [], "x": 1}'):
        with pytest.raises(p.OutOfSchema):
            p.parse_response(x)


def test_schema_file_matches_the_parser():
    assert set(p.FIELDS) == set(OK)
    assert p.SCHEMA["properties"]["candidati"]["items"]["properties"]["parlante"]["const"] == "non attribuito"


def test_prompt_marks_the_discarded_text_and_only_the_block():
    segments = [{"id": "S3", "ora": "00:05", "testo": "il bordo e' chiaro", "testo_scartato": "frase finta scartata"}]
    out = p.build_prompt(segments)
    assert f"[S3] {p.DISCARDED_MARK} frase finta scartata" in out
    assert "[S3] 00:05 il bordo e' chiaro" in out
    assert "S1" not in out
