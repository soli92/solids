"""Validation of the model's choice: no invented action. The model is always fake."""
from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path

import pytest

from voice.review import choose_action
from voice.review.choose_action import Choice, choose, payload

ROOT = Path(__file__).resolve().parents[2]
DEMO_PHRASES = json.loads((ROOT / "voice/tests/fixtures/demo_2026_11_24_comandi.json").read_text())["segmenti"]

LISTING = {
    "compartimento": "panoramica",
    "vista": {"larghezza": 1280, "altezza": 800},
    "azioni": [
        {"id": "az-4", "ruolo": "link", "nome": "Panoramica"},
        {"id": "az-5", "ruolo": "link", "nome": "Grafo della wiki"},
        {"id": "az-6", "ruolo": "link", "nome": "Flusso degli agenti"},
        {"id": "az-3", "ruolo": "button", "nome": "Preferenze"},
        {"id": "az-9", "ruolo": "button", "nome": "Per reparto"},
    ],
}


def model_that_answers(response, calls=None):
    def m(p):
        if calls is not None:
            calls.append(p)
        return response
    return m


def test_an_id_of_the_list_is_chosen():
    assert choose("naviga sul grafo della wiki", LISTING, model_that_answers({"id": "az-5"})) == Choice("az-5")
    assert choose("apri le preferenze", LISTING, model_that_answers({"ids": ["az-3"]})) == Choice("az-3")


def test_id_outside_the_list_no_action_and_it_says_so():
    s = choose("attiva un flusso", LISTING, model_that_answers({"id": "az-99"}))
    assert s.id is None and s.reason == 'nessun controllo "az-99"'


def test_an_invented_id_among_two_valid_ones_rejects_everything():
    s = choose("fai tutto", LISTING, model_that_answers({"ids": ["az-5", "az-77"]}))
    assert s.id is None and 'nessun controllo "az-77"' == s.reason


def test_two_candidates_no_action_and_names_both():
    s = choose("apri il reparto", LISTING, model_that_answers({"ids": ["az-9", "az-3"]}))
    assert s.id is None and s.reason == "due candidati: Per reparto, Preferenze"


def test_same_id_repeated_is_one_candidate():
    assert choose("grafo", LISTING, model_that_answers({"ids": ["az-5", "az-5"]})) == Choice("az-5")


@pytest.mark.parametrize("response", [None, "az-5", 7, [], {}, {"id": 5}, {"ids": "az-5"}, {"ids": [5]}])
def test_malformed_response_no_action(response):
    s = choose("naviga sul grafo", LISTING, model_that_answers(response))
    assert s.id is None and s.reason == "risposta del modello non valida"


def test_the_model_says_no_action():
    for r in ({"id": None}, {"ids": []}):
        s = choose("il grafo mi sembra troppo denso", LISTING, model_that_answers(r))
        assert s.id is None and s.reason


@pytest.mark.parametrize("phrase", ["perfetto", "Ok.", "ok perfetto", "bene, allora", "", "  "])
def test_speech_without_intent_does_not_even_ask_the_model(phrase):
    calls = []
    # A malicious model that would answer with a valid id: it must not count.
    s = choose(phrase, LISTING, model_that_answers({"id": "az-5"}, calls))
    assert s.id is None and calls == []


def test_comment_on_the_graph_without_a_request_no_action():
    s = choose("Il grafo della wiki mi sembra molto leggibile", LISTING, model_that_answers({"id": None}))
    assert s.id is None


def test_real_phrases_of_the_demo():
    """For every request recorded in the demo: the fake model that chooses well passes, the one that
    invents or is ambiguous is rejected; for every closing without a navigation intent, no action."""
    requests = [s for s in DEMO_PHRASES if s["tipo"] == "richiesta"]
    closings = [s for s in DEMO_PHRASES if s["tipo"] == "chiusura"]
    assert len(requests) == 15 and len(closings) == 6   # guard: the fixture is the expected one
    for s in requests:
        assert choose(s["frase"], LISTING, model_that_answers({"id": "az-5"})) == Choice("az-5"), s["id"]
        assert choose(s["frase"], LISTING, model_that_answers({"id": "az-inventato"})).id is None, s["id"]
        assert choose(s["frase"], LISTING, model_that_answers({"ids": ["az-5", "az-6"]})).id is None, s["id"]
    for s in closings:   # the model, when asked, says there is no control to use
        assert choose(s["frase"], LISTING, model_that_answers({"id": None})).id is None, s["id"]


# --- AC3: what goes to the model --------------------------------------------------------------

def test_to_the_model_only_the_phrase_and_the_list_of_id_role_name():
    rich = {
        **LISTING,
        "azioni": [{**a, "contenuto": "dato vivo segreto", "href": "#x"} for a in LISTING["azioni"]],
    }
    calls = []
    choose("naviga sul grafo", rich, model_that_answers({"id": "az-5"}, calls))
    [p] = calls
    assert set(p) == {"frase", "azioni"}
    assert p["frase"] == "naviga sul grafo"
    assert all(set(a) == {"id", "ruolo", "nome"} for a in p["azioni"])
    text = json.dumps(p, ensure_ascii=False)
    assert "dato vivo segreto" not in text and "panoramica" not in p and "vista" not in text


def test_the_payload_is_only_the_current_phrase_not_a_transcript():
    calls = []
    choose("naviga sul grafo", LISTING, model_that_answers({"id": "az-5"}, calls))
    assert calls[0]["frase"] == "naviga sul grafo"
    assert payload("x", LISTING)["frase"] == "x"


# --- AC2: mutation --------------------------------------------------------------------------------

def _mutant_without_the_check():
    """The module with the «the id is in the list» check removed."""
    src = Path(choose_action.__file__).read_text()
    without = re.sub(r"    for i in ids:\n        if i not in by_id:.*\n            return Choice\(None, f'nessun controllo \"\{i\}\"'\)\n",
                     "", src)
    assert without != src, "the check was not found: the mutation was not applied"
    mod = types.ModuleType("mutant_choose_action")
    sys.modules[mod.__name__] = mod   # dataclasses look up their own module
    try:
        exec(compile(without, mod.__name__, "exec"), mod.__dict__)
    finally:
        del sys.modules[mod.__name__]
    return mod.choose


def test_mutation_without_the_check_an_invented_id_passes_and_the_test_turns_red():
    invents = model_that_answers({"id": "az-99"})
    mutant = _mutant_without_the_check()
    assert mutant("attiva un flusso", LISTING, invents).id == "az-99"   # without the check, the invented one passes
    # The real code rejects: the same assertion of the tests above on the mutant is the one that turns red.
    assert choose("attiva un flusso", LISTING, invents).id is None
