"""Il motivo dello scarto resta nel file di stato dei candidati (percorso della direttiva della sessione).

Dopo «scarta» con un motivo il candidato e' `scartato` e porta `motivo_scarto` (senza spazi ai bordi);
gli altri candidati restano intatti. Finche' resta un candidato da decidere la sessione non si
cancella, quindi il file di stato e' ancora leggibile: a rilievi tutti decisi, con almeno un confermato,
la sessione sparisce e con lei gli scartati.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from voice.review import direttive, estrattore

ROOT = Path(__file__).resolve().parents[2]
MODELLO = ROOT / "deliverables/_template-smaf/modello-verbale-revisione.md"


def _sessione(tmp_path, n=2):
    d = tmp_path / "rev"
    d.mkdir()
    t = d / "x.jsonl"
    t.write_text('{"id":"S001"}\n', encoding="utf-8")
    st = estrattore.stato_vuoto()
    st["candidati"] = [{"id": f"K{i}", "testo": f"Parafrasi del rilievo {i}.", "citazione": f"frase verbatim {i}",
                        "segmenti": ["S001"], "ora": "10:00", "classe_proposta": "A", "stato": "proposto"}
                       for i in range(1, n + 1)]
    estrattore.salva(st, estrattore.percorso_stato(t))
    v = tmp_path / "verbale.md"
    shutil.copy(MODELLO, v)
    return t, v


def _candidati(t):
    return {c["id"]: c for c in estrattore.carica(estrattore.percorso_stato(t))["candidati"]}


def test_scarto_con_motivo_scrive_stato_e_motivo_nel_file(tmp_path):
    t, v = _sessione(tmp_path)
    e = direttive.esegui("/review-vocale scarta K1 motivo: fuori tema della riunione", t, v)
    assert e["motivo"] == "fuori tema della riunione" and e["cancellata"] is False
    c = _candidati(t)                                    # riletto dal disco, non dall'oggetto in memoria
    assert c["K1"]["stato"] == "scartato"
    assert c["K1"]["motivo_scarto"] == "fuori tema della riunione"
    assert c["K2"]["stato"] == "proposto" and "motivo_scarto" not in c["K2"]


def test_motivo_diverso_per_ogni_scarto_e_nessuna_riga_nel_verbale(tmp_path):
    t, v = _sessione(tmp_path, 3)
    prima = v.read_text(encoding="utf-8")
    direttive.esegui("/review-vocale scarta K1 motivo: ripetuto", t, v)
    direttive.esegui("/review-vocale scarta K2 motivo: non e' un rilievo", t, v)
    c = _candidati(t)
    assert (c["K1"]["motivo_scarto"], c["K2"]["motivo_scarto"]) == ("ripetuto", "non e' un rilievo")
    assert c["K3"]["stato"] == "proposto"
    assert v.read_text(encoding="utf-8") == prima        # lo scartato non entra mai nel verbale
