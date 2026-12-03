import pytest

from voice.review.blocchi import TriggerBlocchi


class Ora:
    t = 0.0

    def __call__(self):
        return self.t


def nuovo(n=5, m=30):
    o = Ora()
    return o, TriggerBlocchi(n_minuti=n, pausa_s=m, orologio=o)


def test_scatta_a_n_minuti_e_non_due_volte_sullo_stesso_cursore():
    o, t = nuovo()
    t.segmento("S1")
    o.t = 20
    assert not t.da_eseguire()
    t.segmento("S2")
    o.t = 300
    assert t.da_eseguire()
    t.giro_fatto()
    o.t = 700
    assert not t.da_eseguire()


def test_scatta_a_pausa_lunga_e_non_prima():
    o, t = nuovo()
    t.segmento("S1")
    o.t = 30
    assert not t.da_eseguire()  # pausa == M, serve > M
    o.t = 31
    assert t.da_eseguire()


def test_parametri_configurabili():
    o, t = nuovo(n=1, m=1000)
    t.segmento("S1")
    o.t = 60
    assert t.da_eseguire()
    with pytest.raises(ValueError):
        TriggerBlocchi(n_minuti=0)


def test_nessun_giro_senza_segmenti_nuovi():
    o, t = nuovo()
    o.t = 10000
    assert not t.da_eseguire()
    t.segmento("S1")
    o.t = 10100
    assert t.da_eseguire()
    t.giro_fatto()
    o.t = 20000
    assert not t.da_eseguire()
    t.segmento("S2")
    o.t = 20100
    assert t.da_eseguire()
