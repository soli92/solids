"""Test del nucleo dell'estrattore: solo frasi sintetiche, modello finto."""
import pytest

from voice.review import estrattore as e

SEG = [
    {"id": "S1", "testo": "la barra laterale copre il titolo"},
    {"id": "S2", "testo": "il pulsante resta grigio dopo il salvataggio"},
    {"id": "S3", "testo": "il colore dei bordi e' troppo chiaro", "testo_scartato": "grazie per la visione"},
    {"id": "S4", "testo": "il menu non si chiude"},
]


def cand(cit, segs, **kw):
    return {"testo": "t", "citazione": cit, "segmenti": segs, "classe_proposta": "B", "motivazione": "m", **kw}


def modello_da(risposte):
    visti = []

    def m(nuovi):
        visti.append([s["id"] for s in nuovi])
        return risposte.pop(0)
    m.visti = visti
    return m


def test_cursore_legge_solo_i_segmenti_nuovi():
    st = e.stato_vuoto()
    m = modello_da([[cand("barra laterale", ["S1"])], []])
    e.elabora_blocco(st, SEG[:2], m)
    e.elabora_blocco(st, SEG, m)
    assert m.visti == [["S1", "S2"], ["S3", "S4"]]
    assert st["cursore"] == "S4"


def test_cursore_sconosciuto_e_un_errore():
    with pytest.raises(ValueError):
        e.segmenti_nuovi(SEG, "S9")


def test_modello_che_fallisce_non_sposta_il_cursore():
    st = e.stato_vuoto()

    def rotto(_):
        raise RuntimeError("rete")
    with pytest.raises(RuntimeError):
        e.elabora_blocco(st, SEG, rotto)
    assert st["cursore"] is None and st["candidati"] == []


def test_citazione_inventata_e_scartata_con_motivo_non_corretta():
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG, modello_da([[cand("la barra e' rossa", ["S1"]), cand("barra laterale", ["S1"])]]))
    assert [c["citazione"] for c in st["candidati"]] == ["barra laterale"]
    assert len(st["scartati"]) == 1
    assert st["scartati"][0]["citazione"] == "la barra e' rossa"
    assert "non ritrovata" in st["scartati"][0]["motivo"]


def test_segmento_inesistente_e_scartato():
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG[:2], modello_da([[cand("bordi", ["S3"])]]))
    assert st["candidati"] == [] and "inesistenti" in st["scartati"][0]["motivo"]


def test_citazione_nel_testo_scartato_e_valida_e_marcata():
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG, modello_da([[
        cand("troppo chiaro grazie per la visione", ["S3"]),
        cand("bordi e' troppo chiaro", ["S3"]),
    ]]))
    marca = {c["citazione"]: c["da_testo_scartato"] for c in st["candidati"]}
    assert marca["troppo chiaro grazie per la visione"] is True
    # secondo candidato sullo stesso segmento: duplicato, non un terzo caso
    assert len(st["candidati"]) == 1 and len(st["duplicati"]) == 1


def test_citazione_nel_solo_testo_tenuto_non_e_marcata():
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG, modello_da([[cand("troppo chiaro", ["S3"])]]))
    assert st["candidati"][0]["da_testo_scartato"] is False


def test_candidato_nasce_proposto_non_attribuito_con_classe_valida():
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG, modello_da([[cand("menu non si chiude", ["S4"], classe_proposta="Z")]]))
    c = st["candidati"][0]
    assert (c["stato"], c["parlante"], c["classe_proposta"]) == ("proposto", "non attribuito", None)


def _secondo_giro_stesso_segmento(dedup=True, confermato=False):
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG[:2], modello_da([[cand("barra laterale", ["S1"])]]))
    if confermato:
        e.conferma(st, "K1", "C6")
    st["cursore"] = None  # rilettura forzata: il modello rimette in gioco lo stesso segmento
    e.elabora_blocco(st, SEG[:2], modello_da([[cand("copre il titolo", ["S1"])]]), dedup=dedup)
    return st


def test_segmento_gia_usato_non_genera_duplicato():
    st = _secondo_giro_stesso_segmento()
    assert len(st["candidati"]) == 1 and st["duplicati"][0]["di"] == "K1"


def test_ripresa_di_un_rilievo_confermato():
    st = _secondo_giro_stesso_segmento(confermato=True)
    assert len(st["candidati"]) == 1
    assert st["riprese"][0]["ripresa_di"] == "C6"


def test_mutazione_senza_dedup_i_due_test_sopra_diventano_rossi():
    # Con il dedup spento il duplicato e la ripresa passano come candidati nuovi: le asserzioni
    # dei due test precedenti (1 candidato) non reggerebbero piu'.
    assert len(_secondo_giro_stesso_segmento(dedup=False)["candidati"]) == 2
    assert len(_secondo_giro_stesso_segmento(dedup=False, confermato=True)["candidati"]) == 2


def test_stato_su_file_fuori_dal_repo(tmp_path):
    p = e.percorso_stato(tmp_path / "trascrizione.jsonl")
    assert p.parent == tmp_path.resolve()
    st = e.stato_vuoto()
    e.elabora_blocco(st, SEG, modello_da([[cand("menu non si chiude", ["S4"])]]))
    e.salva(st, p)
    assert e.carica(p) == st


def test_stato_dentro_il_repo_e_rifiutato():
    with pytest.raises(ValueError):
        e.percorso_stato(e._RADICE_REPO / "voice" / "x.jsonl")
