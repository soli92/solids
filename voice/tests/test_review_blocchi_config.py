"""N e M dei blocchi dell'estrattore vengono dalla configurazione; senza chiavi restano 5 min e 30 s."""
from types import SimpleNamespace

import pytest

from voice.config import ReviewConfig
from voice.review import ascolto_spike


class Ora:
    t = 0.0

    def __call__(self):
        return self.t


def monta(review, ora):
    return ascolto_spike.monta("x.jsonl", iter(()), lambda a: [], lambda b: [],
                               SimpleNamespace(parla=lambda f: None, in_corso=lambda: False),
                               lambda *a: None, SimpleNamespace(review=review), orologio=ora)


def test_senza_chiavi_restano_i_default():
    r = ReviewConfig.from_dict({})
    assert (r.blocco_minuti, r.pausa_blocco_s) == (5, 30)
    t = monta(r, Ora()).trigger
    assert (t.n_s, t.pausa_s) == (300, 30)


def test_la_config_senza_le_chiavi_non_cambia_il_comportamento():
    o = Ora()
    t = monta(ReviewConfig.from_dict({"enabled": True}), o).trigger
    o.t = 290
    t.segmento("S1")
    o.t = 299  # 5 minuti non ancora passati e pausa di 9 s: non parte
    assert not t.da_eseguire()
    o.t = 301
    assert t.da_eseguire()


def test_valore_diverso_dal_default_il_blocco_parte_al_momento_giusto():
    o = Ora()
    t = monta(ReviewConfig.from_dict({"blocco_minuti": 1, "pausa_blocco_s": 100}), o).trigger
    t.segmento("S1")
    o.t = 59
    assert not t.da_eseguire()
    o.t = 60  # N = 1 minuto, mentre la pausa (100 s) non e' ancora passata
    assert t.da_eseguire()
    t.giro_fatto()
    t.segmento("S2")
    o.t = 60 + 101  # pausa di 100 s superata prima di N
    assert t.da_eseguire()


@pytest.mark.parametrize("chiave", ["blocco_minuti", "pausa_blocco_s"])
@pytest.mark.parametrize("valore", [0, -1, "5", None, True])
def test_valori_non_validi_rifiutati(chiave, valore):
    with pytest.raises(ValueError):
        ReviewConfig.from_dict({chiave: valore})


def test_la_config_del_repo_ha_i_default():
    import yaml
    from pathlib import Path
    cfg = yaml.safe_load((Path(__file__).resolve().parents[2] / "factory.config.yaml").read_text())
    r = ReviewConfig.from_dict(cfg["voice_channel"]["review"])
    assert (r.blocco_minuti, r.pausa_blocco_s) == (5, 30)
