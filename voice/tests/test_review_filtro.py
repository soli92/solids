"""Filtro delle allucinazioni sul demo della review (24/11): 45 segmenti, 5 allucinazioni.

La fixture ha le metriche di ogni parte di segmento e il testo solo delle 5 allucinazioni: per i
segmenti veri il testo non e' nel repo. La regressione sul testo dei veri gira sul JSONL locale
del demo, se presente (variabile REVIEW_DEMO_JSONL o percorso di default), altrimenti e' saltata.
"""
import json
import os
import re
from pathlib import Path

import pytest

from voice.review import filtro
from voice.review.filtro import marca, motivo_allucinazione

FIXTURE = Path(__file__).parent / "fixtures" / "metriche_demo.json"
SEGMENTI = json.loads(FIXTURE.read_text(encoding="utf-8"))["segmenti"]
DEMO_JSONL = Path(os.environ.get(
    "REVIEW_DEMO_JSONL", "~/.local/share/soli-voice/review/review-2026-11-24-1752.jsonl")).expanduser()


def _scartate(segmento: dict) -> list[dict]:
    parti = [{"testo": p.get("testo", ""), "no_speech_prob": p["no_speech_prob"]} for p in segmento["parti"]]
    return [p for p in marca(parti, segmento["durata_audio_s"]) if p.get("scartata")]


def _seg(id_: str) -> dict:
    return next(s for s in SEGMENTI if s["id"] == id_)


def test_fixture_e_quella_del_demo():
    assert len(SEGMENTI) == 45
    assert sum(s["etichetta"] == "allucinazione" for s in SEGMENTI) == 5
    testi = [p["testo"] for s in SEGMENTI for p in s["parti"] if "testo" in p]
    assert len(testi) == 5 and all("QTSS" in t or "Amara.org" in t for t in testi)


def test_ac1_cinque_allucinazioni_scartate_senza_la_lista():
    # La lista di logica.py non e' usata: la decisione e' di pattern + durata + no_speech.
    falsi_negativi = [s["id"] for s in SEGMENTI if s["etichetta"] == "allucinazione" and not _scartate(s)]
    falsi_positivi = [s["id"] for s in SEGMENTI if s["etichetta"] == "vero" and _scartate(s)]
    assert falsi_negativi == []
    assert falsi_positivi == []


def test_ac2_controesempi_restano_e_no_speech_da_solo_li_scarterebbe():
    s040, s044 = _seg("S040"), _seg("S044")
    p044_2 = s044["parti"][1]
    assert (s040["parti"][0]["no_speech_prob"], p044_2["no_speech_prob"]) == (0.839, 0.834)
    # una regola su no_speech_prob da sola li scarta: il test lo prova
    assert all(p["no_speech_prob"] > filtro.NO_SPEECH_MIN for p in s040["parti"])
    assert p044_2["no_speech_prob"] > filtro.NO_SPEECH_MIN
    assert _scartate(s040) == [] and _scartate(s044) == []
    # anche con un testo che avrebbe la forma dell'allucinazione, la durata (13 s, 25 s) le tiene
    assert motivo_allucinazione("Sottotitoli a cura di X", s040["durata_audio_s"], 0.839) is None
    assert motivo_allucinazione("Sottotitoli a cura di X", s044["durata_audio_s"], 0.834) is None


def test_ac3_variante_non_vista_scartata():
    assert motivo_allucinazione("Sottotitoli e revisione a cura di Mario Rossi", 3.0, 0.85)
    assert motivo_allucinazione("Grazie per la visione!", 2.5, 0.8)


def test_senza_no_speech_alto_o_con_segmento_lungo_non_scatta():
    assert motivo_allucinazione("Sottotitoli a cura di QTSS", 3.0, 0.3) is None
    assert motivo_allucinazione("Sottotitoli a cura di QTSS", 20.0, 0.9) is None
    assert motivo_allucinazione("ok chiudi la review", 2.0, 0.95) is None


def test_ac3_il_testo_scartato_resta():
    parti = [{"testo": "Sottotitoli a cura di QTSS", "no_speech_prob": 0.86}]
    out = marca(parti, 2.26)
    assert out[0]["scartata"] is True and out[0]["testo"] == "Sottotitoli a cura di QTSS"
    assert "scartata" not in parti[0]          # l'input non e' alterato
    assert len(out) == len(parti)


def test_ac3_mutazione_soglie_e_pattern(monkeypatch):
    def verde() -> bool:
        return (all(len(_scartate(s)) == len(s["parti"]) for s in SEGMENTI if s["etichetta"] == "allucinazione")
                and not any(_scartate(s) for s in SEGMENTI if s["etichetta"] == "vero")
                and bool(motivo_allucinazione("Sottotitoli e revisione a cura di X", 3.0, 0.85))
                and motivo_allucinazione("Sottotitoli a cura di QTSS", 20.0, 0.9) is None)
    assert verde()
    with monkeypatch.context() as m:           # soglia no_speech alzata oltre i casi reali
        m.setattr(filtro, "NO_SPEECH_MIN", 0.99)
        assert not verde()
    with monkeypatch.context() as m:           # soglia di durata invertita
        m.setattr(filtro, "DURATA_MAX_S", 1.0)
        assert not verde()
    with monkeypatch.context() as m:           # pattern ridotto: la variante non vista sfugge
        m.setattr(filtro, "PATTERN_ALLUCINAZIONE", re.compile(r"\bamara\b|sottotitoli a cura"))
        assert not verde()


@pytest.mark.skipif(not DEMO_JSONL.exists(), reason="JSONL del demo non presente su questa macchina")
def test_regressione_sul_jsonl_del_demo():
    scartate_vere = scartate_false = 0
    for riga in DEMO_JSONL.read_text(encoding="utf-8").splitlines():
        d = json.loads(riga)
        grezze = [{k: v for k, v in p.items() if k not in ("scartata", "motivo")} for p in d["parti"]]
        for p, q in zip(d["parti"], marca(grezze, d["durata_audio_s"])):
            era_allucinazione = p["motivo"] == "allucinazione nota"
            assert bool(q.get("scartata")) == era_allucinazione, (d["id"], p["testo"])
            scartate_vere += era_allucinazione and bool(q.get("scartata"))
            scartate_false += (not era_allucinazione) and bool(q.get("scartata"))
            assert q["testo"] == p["testo"]
    assert scartate_vere == 5 and scartate_false == 0
