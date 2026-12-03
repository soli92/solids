"""«Ripresa di Cn» nel flusso reale: il blocco nuovo non contiene i segmenti vecchi, il cursore non si azzera."""
import json

from voice.review import estrattore as e
from voice.review import prompt_estrattore as p
from voice.review.modello_estrattore import ModelloEstrattore

BLOCCO1 = [{"id": "S1", "testo": "la barra laterale copre il titolo"},
           {"id": "S2", "testo": "il pulsante resta grigio"}]
BLOCCO2 = BLOCCO1 + [{"id": "S3", "testo": "ancora la sidebar nasconde l'intestazione"},
                     {"id": "S4", "testo": "il menu non si chiude"}]


def cand(cit, segs, testo="t", **kw):
    return {"testo": testo, "citazione": cit, "segmenti": segs, "classe_proposta": "B", "motivazione": "m", **kw}


def modello_finto(risposte, visti):
    """Modello deterministico che dichiara `confermati`, come il modello reale."""
    def m(nuovi, confermati=None):
        visti.append({"segmenti": [s["id"] for s in nuovi], "confermati": confermati})
        return risposte.pop(0)
    return m


def _flusso(dedup=True):
    visti = []
    st = e.stato_vuoto()
    m = modello_finto([[cand("barra laterale copre il titolo", ["S1"], testo="la barra copre il titolo")],
                       [cand("sidebar nasconde l'intestazione", ["S3"], ripresa_di="C6"),
                        cand("menu non si chiude", ["S4"])]], visti)
    e.elabora_blocco(st, BLOCCO1, m, dedup=dedup)
    e.conferma(st, "K1", "C6")
    e.elabora_blocco(st, BLOCCO2, m, dedup=dedup)   # nessun azzeramento del cursore
    return st, visti


def test_il_modello_riceve_id_e_parafrasi_mai_la_citazione():
    st, visti = _flusso()
    assert visti[0]["confermati"] is None
    assert visti[1]["segmenti"] == ["S3", "S4"]
    assert visti[1]["confermati"] == [{"cn": "C6", "testo": "la barra copre il titolo"}]
    assert "barra laterale copre" not in json.dumps(visti[1], ensure_ascii=False)


def test_la_ripresa_non_apre_un_candidato_e_resta_visibile():
    st, _ = _flusso()
    assert [c["id"] for c in st["candidati"]] == ["K1", "K3"]
    assert len(st["riprese"]) == 1
    r = st["riprese"][0]
    assert r["ripresa_di"] == "C6" and r["segmenti"] == ["S3"] and r["citazione"]


def test_ripresa_dichiarata_verso_un_id_inesistente_non_e_una_ripresa():
    st = e.stato_vuoto()
    m = modello_finto([[cand("barra laterale", ["S1"], ripresa_di="C99")]], [])
    e.elabora_blocco(st, BLOCCO1, m)
    assert len(st["candidati"]) == 1 and st["riprese"] == []


def test_modello_a_un_argomento_resta_compatibile():
    st = e.stato_vuoto()
    visti = []
    e.elabora_blocco(st, BLOCCO1, lambda nuovi: visti.append(1) or [cand("barra laterale", ["S1"])])
    e.conferma(st, "K1", "C1")
    e.elabora_blocco(st, BLOCCO2, lambda nuovi: visti.append(2) or [])
    assert visti == [1, 2]


def test_prompt_con_confermati_porta_parafrasi_e_non_citazione():
    prompt = p.costruisci_prompt(BLOCCO1, [{"cn": "C6", "testo": "la barra copre il titolo"}])
    assert "RILIEVI GIA' CONFERMATI" in prompt and "[C6] la barra copre il titolo" in prompt
    assert "RILIEVI GIA'" not in p.costruisci_prompt(BLOCCO1)


def test_parser_accetta_ripresa_di_opzionale_e_rifiuta_il_resto():
    ok = {"testo": "t", "citazione": "c", "segmenti": ["S1"], "ora": "10:00", "classe_proposta": "B",
          "motivazione": "m", "parlante": "non attribuito"}
    assert p.analizza_risposta(json.dumps({"candidati": [{**ok, "ripresa_di": "C6"}]}))[0]["ripresa_di"] == "C6"
    assert p.analizza_risposta(json.dumps({"candidati": [ok]}))
    for cattivo in ({**ok, "ripresa_di": ""}, {**ok, "altro": 1}):
        try:
            p.analizza_risposta(json.dumps({"candidati": [cattivo]}))
        except p.FuoriSchema:
            continue
        raise AssertionError("doveva essere rifiutato")


def test_modello_reale_inoltra_i_confermati_al_prompt():
    visti = []

    def trasporto(prompt):
        visti.append(prompt)
        return json.dumps({"result": json.dumps({"candidati": []})})
    ModelloEstrattore(trasporto=trasporto)(BLOCCO1, confermati=[{"cn": "C6", "testo": "parafrasi"}])
    assert "[C6] parafrasi" in visti[0]


def test_mutazione_senza_dedup_la_ripresa_diventa_candidato():
    st, _ = _flusso(dedup=False)
    assert [c["id"] for c in st["candidati"]] == ["K1", "K2", "K3"] and st["riprese"] == []
