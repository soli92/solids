"""Test del replay della demo del 24/11: l'oracolo deve riprodurre cio' che la registrazione ha eseguito."""
import json
from pathlib import Path

import pytest

from voice.review import logica
from voice.review.replay import classifica, main, replay

FIXTURE = Path(__file__).parent / "fixtures" / "demo_2026_11_24_comandi.json"


@pytest.fixture(scope="module")
def corpus():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_il_replay_riproduce_le_tre_navigazioni_eseguite(corpus):
    assert replay(corpus)["eseguite"] == ["S003", "S034", "S038"]


def test_il_replay_coincide_con_la_registrazione_segmento_per_segmento(corpus):
    assert replay(corpus)["divergenze_dal_registrato"] == []


def test_ogni_richiesta_ha_una_classe_e_il_totale_torna(corpus):
    e = replay(corpus)
    assert sum(e["classi"].values()) == e["richieste"] == 15
    assert set(e["classi"]) <= {"eseguita", "asr", "vocabolario", "posizione", "contesto-pagina"}
    assert e["classi"] == {"eseguita": 3, "vocabolario": 6, "posizione": 1, "contesto-pagina": 5}
    # il sottoinsieme senza le due richieste ambigue e' il conteggio 13 della demo
    assert e["richieste_certe"] == 13 and sum(e["classi_certe"].values()) == 13


def test_la_posizione_si_prova_isolando_il_comando(corpus):
    s043 = next(q for q in corpus["segmenti"] if q["id"] == "S043")
    c = classifica(s043)
    assert c["classe"] == "posizione"
    assert c["prove"]["frase"] is None and c["prove"]["clausola"] == {"vai": "stato-dati"}


def test_la_patch_di_solo_vocabolario_recupera_5_su_12(corpus):
    e = replay(corpus)
    assert (e["recuperabili_con_vocabolario"], e["fallite"]) == (5, 12)
    assert (e["recuperabili_con_vocabolario_certe"], e["fallite_certe"]) == (4, 10)
    # S041 e' anche un errore di trascrizione («demoscuro»): il vocabolario da solo non basta
    s041 = next(q for q in e["dettaglio"] if q["id"] == "S041")
    assert s041["classe"] == "vocabolario" and not s041["patch_vocabolario_recupera"]


def test_le_sei_chiusure_sono_ignorate_senza_keyword_di_cui_due_asr(corpus):
    e = replay(corpus)
    assert len(e["chiusure"]) == 6
    assert e["chiusure_ignorate_senza_keyword"] == 6
    assert e["chiusure_asr"] == 2


def test_mutazione_senza_naviga_il_conteggio_cambia(corpus, monkeypatch):
    # verde senza la mutazione, rosso con: togliendo «naviga» le 3 navigazioni spariscono
    assert len(replay(corpus)["eseguite"]) == 3
    monkeypatch.setattr(logica, "_VERBI_NAV", tuple(v for v in logica._VERBI_NAV if v != "naviga"))
    mutato = replay(corpus)
    assert mutato["eseguite"] == []
    assert mutato["divergenze_dal_registrato"] != []


def test_cli_json(capsys):
    assert main(["--corpus", str(FIXTURE), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["eseguite"] == ["S003", "S034", "S038"]


def test_la_fixture_non_contiene_testo_di_riunione(corpus):
    # ogni frase e' un comando: breve, e nessun segmento supera 80 caratteri
    assert all(len(s["frase"]) <= 80 for s in corpus["segmenti"])
    assert len(corpus["segmenti"]) == 25
