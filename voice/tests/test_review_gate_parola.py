"""Gate della parola chiave: rilevatore finto, trascrittore con spia, audio sintetico."""
import numpy as np

from voice.review import gate_parola
from voice.review.gate_parola import GateParola

AUDIO = (np.sin(np.linspace(0, 400, 16000 * 2)) * 0.1).astype(np.float32)


class Rilevatore:
    def __init__(self, scatta):
        self.scatta, self.chiamate = scatta, 0

    def process_chunk(self, chunk, sample_rate=16000):
        self.chiamate += 1
        return self.scatta


class Spia:
    def __init__(self):
        self.chiamate = 0

    def __call__(self, audio):
        self.chiamate += 1
        return ["parte"]


def test_fuori_sessione_senza_parola_chiave_non_si_trascrive_mai():
    spia, ril = Spia(), Rilevatore(False)
    gate = GateParola(spia, ril, lambda: False)
    for _ in range(5):
        assert list(gate(AUDIO)) == []
    assert ril.chiamate > 0          # precondizione: il rilevatore ha davvero ascoltato
    assert spia.chiamate == 0


def test_fuori_sessione_con_parola_chiave_si_trascrive():
    spia = Spia()
    gate = GateParola(spia, Rilevatore(True), lambda: False)
    assert list(gate(AUDIO)) == ["parte"]
    assert spia.chiamate == 1


def test_dentro_sessione_tutto_si_trascrive():
    spia, ril = Spia(), Rilevatore(False)
    gate = GateParola(spia, ril, lambda: True)
    for _ in range(3):
        assert list(gate(AUDIO)) == ["parte"]
    assert spia.chiamate == 3
    assert ril.chiamate == 0


def test_mutazione_gate_sempre_aperto_rende_rosso_il_test_ac1(monkeypatch):
    # Il gate difettoso trascrive sempre: lo stesso scenario di AC1 deve fallire.
    monkeypatch.setattr(GateParola, "__call__", lambda self, audio: self.trascrittore(audio))
    spia = Spia()
    gate = GateParola(spia, Rilevatore(False), lambda: False)
    list(gate(AUDIO))
    assert spia.chiamate == 1        # con il difetto la spia scatta: il test AC1 (== 0) sarebbe rosso
    assert gate_parola.GateParola is GateParola
