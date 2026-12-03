import json
import os

import pytest

from voice.review import sigillo as s


def prepara(tmp_path, ordine_giusto=True):
    c = tmp_path / "cand.json"
    c.write_text(json.dumps({"candidati": [{"segmenti": ["S1"]}, {"segmenti": ["S9"]}],
                             "scartati": [{"x": 1}]}), encoding="utf-8")
    u = tmp_path / "umano.json"
    u.write_text(json.dumps([{"id": "C1", "segmenti": ["S1"]}, {"id": "C2", "segmenti": ["S2"]}]),
                 encoding="utf-8")
    s.sigilla(c)
    sig = s.percorso_sigillo(c)
    base = 1_000_000_000
    os.utime(sig, (base, base))
    d = base + (100 if ordine_giusto else -100)
    os.utime(u, (d, d))
    return c, u


def test_verifica_ok_e_rosso_se_un_byte_cambia(tmp_path):
    c, _ = prepara(tmp_path)
    s.verifica(c)
    b = bytearray(c.read_bytes())
    b[-3] ^= 1
    c.write_bytes(bytes(b))
    with pytest.raises(s.SigilloErrore):
        s.verifica(c)


def test_confronta_conta(tmp_path):
    c, u = prepara(tmp_path)
    assert s.confronta(c, u) == {"ritrovati": 1, "totale_umano": 2, "candidati_corrispondenti": 1,
                                 "totale_candidati": 2, "citazioni_scartate": 1}


def test_confronta_rifiuta_sigillo_posteriore(tmp_path):
    c, u = prepara(tmp_path, ordine_giusto=False)
    with pytest.raises(s.SigilloErrore):
        s.confronta(c, u)


def test_confronta_rifiuta_candidati_alterati(tmp_path):
    c, u = prepara(tmp_path)
    c.write_text(json.dumps({"candidati": []}), encoding="utf-8")
    with pytest.raises(s.SigilloErrore):
        s.confronta(c, u)
