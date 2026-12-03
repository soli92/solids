"""Validazione della scelta del modello: nessuna azione inventata. Il modello e' sempre finto."""
from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path

import pytest

from voice.review import scegli_azione
from voice.review.scegli_azione import Scelta, payload, scegli

ROOT = Path(__file__).resolve().parents[2]
FRASI_DEMO = json.loads((ROOT / "voice/tests/fixtures/demo_2026_11_24_comandi.json").read_text())["segmenti"]

ELENCO = {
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


def modello_che_risponde(risposta, chiamate=None):
    def m(p):
        if chiamate is not None:
            chiamate.append(p)
        return risposta
    return m


def test_id_dell_elenco_viene_scelto():
    assert scegli("naviga sul grafo della wiki", ELENCO, modello_che_risponde({"id": "az-5"})) == Scelta("az-5")
    assert scegli("apri le preferenze", ELENCO, modello_che_risponde({"ids": ["az-3"]})) == Scelta("az-3")


def test_id_fuori_elenco_nessuna_azione_e_lo_dice():
    s = scegli("attiva un flusso", ELENCO, modello_che_risponde({"id": "az-99"}))
    assert s.id is None and s.motivo == 'nessun controllo "az-99"'


def test_un_id_inventato_fra_due_validi_respinge_tutto():
    s = scegli("fai tutto", ELENCO, modello_che_risponde({"ids": ["az-5", "az-77"]}))
    assert s.id is None and 'nessun controllo "az-77"' == s.motivo


def test_due_candidati_nessuna_azione_e_nomina_i_due():
    s = scegli("apri il reparto", ELENCO, modello_che_risponde({"ids": ["az-9", "az-3"]}))
    assert s.id is None and s.motivo == "due candidati: Per reparto, Preferenze"


def test_stesso_id_ripetuto_e_un_solo_candidato():
    assert scegli("grafo", ELENCO, modello_che_risponde({"ids": ["az-5", "az-5"]})) == Scelta("az-5")


@pytest.mark.parametrize("risposta", [None, "az-5", 7, [], {}, {"id": 5}, {"ids": "az-5"}, {"ids": [5]}])
def test_risposta_malformata_nessuna_azione(risposta):
    s = scegli("naviga sul grafo", ELENCO, modello_che_risponde(risposta))
    assert s.id is None and s.motivo == "risposta del modello non valida"


def test_il_modello_dice_nessuna_azione():
    for r in ({"id": None}, {"ids": []}):
        s = scegli("il grafo mi sembra troppo denso", ELENCO, modello_che_risponde(r))
        assert s.id is None and s.motivo


@pytest.mark.parametrize("frase", ["perfetto", "Ok.", "ok perfetto", "bene, allora", "", "  "])
def test_parlato_senza_intento_non_interpella_nemmeno_il_modello(frase):
    chiamate = []
    # Un modello malevolo che risponderebbe con un id valido: non deve contare.
    s = scegli(frase, ELENCO, modello_che_risponde({"id": "az-5"}, chiamate))
    assert s.id is None and chiamate == []


def test_commento_sul_grafo_senza_richiesta_nessuna_azione():
    s = scegli("Il grafo della wiki mi sembra molto leggibile", ELENCO, modello_che_risponde({"id": None}))
    assert s.id is None


def test_frasi_reali_della_demo():
    """Per ogni richiesta registrata nella demo: il modello finto che sceglie bene passa, quello che
    inventa o e' ambiguo e' respinto; per ogni chiusura senza intento di navigazione, nessuna azione."""
    richieste = [s for s in FRASI_DEMO if s["tipo"] == "richiesta"]
    chiusure = [s for s in FRASI_DEMO if s["tipo"] == "chiusura"]
    assert len(richieste) == 15 and len(chiusure) == 6   # guardia: la fixture e' quella attesa
    for s in richieste:
        assert scegli(s["frase"], ELENCO, modello_che_risponde({"id": "az-5"})) == Scelta("az-5"), s["id"]
        assert scegli(s["frase"], ELENCO, modello_che_risponde({"id": "az-inventato"})).id is None, s["id"]
        assert scegli(s["frase"], ELENCO, modello_che_risponde({"ids": ["az-5", "az-6"]})).id is None, s["id"]
    for s in chiusure:   # il modello, interpellato, dice che non c'e' un controllo da usare
        assert scegli(s["frase"], ELENCO, modello_che_risponde({"id": None})).id is None, s["id"]


# --- AC3: cosa parte verso il modello --------------------------------------------------------------

def test_verso_il_modello_solo_frase_e_elenco_di_id_ruolo_nome():
    ricco = {
        **ELENCO,
        "azioni": [{**a, "contenuto": "dato vivo segreto", "href": "#x"} for a in ELENCO["azioni"]],
    }
    chiamate = []
    scegli("naviga sul grafo", ricco, modello_che_risponde({"id": "az-5"}, chiamate))
    [p] = chiamate
    assert set(p) == {"frase", "azioni"}
    assert p["frase"] == "naviga sul grafo"
    assert all(set(a) == {"id", "ruolo", "nome"} for a in p["azioni"])
    testo = json.dumps(p, ensure_ascii=False)
    assert "dato vivo segreto" not in testo and "panoramica" not in p and "vista" not in testo


def test_il_payload_e_solo_la_frase_corrente_non_una_trascrizione():
    chiamate = []
    scegli("naviga sul grafo", ELENCO, modello_che_risponde({"id": "az-5"}, chiamate))
    assert chiamate[0]["frase"] == "naviga sul grafo"
    assert payload("x", ELENCO)["frase"] == "x"


# --- AC2: mutazione --------------------------------------------------------------------------------

def _mutante_senza_controllo():
    """Il modulo con il controllo «l'id sta nell'elenco» tolto."""
    src = Path(scegli_azione.__file__).read_text()
    senza = re.sub(r"    for i in ids:\n        if i not in per_id:.*\n            return Scelta\(None, f'nessun controllo \"\{i\}\"'\)\n",
                   "", src)
    assert senza != src, "il controllo non e' stato trovato: la mutazione non e' stata applicata"
    mod = types.ModuleType("mutante_scegli_azione")
    sys.modules[mod.__name__] = mod   # le dataclass cercano il proprio modulo
    try:
        exec(compile(senza, mod.__name__, "exec"), mod.__dict__)
    finally:
        del sys.modules[mod.__name__]
    return mod.scegli


def test_mutazione_senza_il_controllo_un_id_inventato_passa_e_il_test_diventa_rosso():
    inventa = modello_che_risponde({"id": "az-99"})
    mutante = _mutante_senza_controllo()
    assert mutante("attiva un flusso", ELENCO, inventa).id == "az-99"   # senza controllo, l'inventato passa
    # Il codice vero respinge: la stessa asserzione dei test sopra sul mutante e' quella che diventa rossa.
    assert scegli("attiva un flusso", ELENCO, inventa).id is None
