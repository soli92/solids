import copy
import json

import pytest

from voice.review import prompt_estrattore as p

OK = {"testo": "il titolo e' coperto", "citazione": "barra laterale", "segmenti": ["S1"], "ora": "00:01",
      "classe_proposta": "B", "motivazione": "m", "parlante": "non attribuito"}


def r(*c):
    return json.dumps({"candidati": list(c)})


def test_risposta_valida():
    assert p.analizza_risposta(r(OK)) == [OK]
    assert p.analizza_risposta(r()) == []


@pytest.mark.parametrize("muta", [
    lambda c: c.pop("motivazione"),
    lambda c: c.update(classe_proposta="E"),
    lambda c: c.update(parlante="Mario"),
    lambda c: c.update(segmenti=[]),
    lambda c: c.update(extra=1),
    lambda c: c.update(citazione="  "),
])
def test_fuori_schema_rifiutato(muta):
    c = copy.deepcopy(OK)
    muta(c)
    with pytest.raises(p.FuoriSchema):
        p.analizza_risposta(r(c))


def test_non_json_e_forma_sbagliata():
    for x in ("```json {}```", "[]", '{"candidati": 3}', '{"candidati": [], "x": 1}'):
        with pytest.raises(p.FuoriSchema):
            p.analizza_risposta(x)


def test_schema_file_coerente_col_parser():
    assert set(p.CAMPI) == set(OK)
    assert p.SCHEMA["properties"]["candidati"]["items"]["properties"]["parlante"]["const"] == "non attribuito"


def test_prompt_marca_il_testo_scartato_e_solo_il_blocco():
    segs = [{"id": "S3", "ora": "00:05", "testo": "il bordo e' chiaro", "testo_scartato": "frase finta scartata"}]
    out = p.costruisci_prompt(segs)
    assert f"[S3] {p.MARCA_SCARTATO} frase finta scartata" in out
    assert "[S3] 00:05 il bordo e' chiaro" in out
    assert "S1" not in out
