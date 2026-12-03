"""US-458 AC3: falsi positivi sulle frasi delle prove di navigazione del 20/11, e «nessun controllo» deterministico.

Corpus: `fixtures/prove_2026_11_20_frasi.json`, ricostruito dalle citazioni del verbale della revisione (non
esistono trascrizioni conservate). E' parziale: i comandi detti nelle prove non sono citati nel verbale.
Il modello e' sempre finto: qui si prova il codice, non che il modello reale lo rispetti. La misura col modello
reale sullo stesso corpus e' una cella da compilare nel file della misura (vedi `voice/review/misure/`).
"""
from __future__ import annotations

import json
import re
import sys
import types
from pathlib import Path

import pytest

from voice.review import scegli_azione
from voice.review.logica import navigazione_libera
from voice.review.scegli_azione import NESSUN_CONTROLLO, NESSUNA_RICHIESTA, Scelta, scegli

ROOT = Path(__file__).resolve().parents[2]
CORPUS = json.loads((ROOT / "voice/tests/fixtures/prove_2026_11_20_frasi.json").read_text())["segmenti"]

ELENCO = {
    "compartimento": "plancia", "vista": {"larghezza": 1280, "altezza": 800},
    "azioni": [
        {"id": "az-1", "ruolo": "link", "nome": "Panoramica"},
        {"id": "az-2", "ruolo": "link", "nome": "Grafo della wiki"},
        {"id": "az-3", "ruolo": "link", "nome": "Reparti"},
        {"id": "az-4", "ruolo": "button", "nome": "Impostazioni"},
    ],
}


def _falsi_positivi(scelta, modello) -> list[str]:
    """Id delle frasi del corpus su cui `scelta` esegue un'azione: nessuna di queste frasi la chiede."""
    return [s["id"] for s in CORPUS if scelta(s["frase"], ELENCO, modello).id is not None]


def test_il_corpus_e_quello_dichiarato_e_ogni_frase_ha_la_fonte():
    assert len(CORPUS) == 9
    for s in CORPUS:
        assert re.fullmatch(r"deliverables/plancia-redesign/08-sessione-revisione\.md:\d+", s["fonte"]), s["id"]
        assert s["frase"].strip()


def test_nessun_falso_positivo_sul_corpus_col_modello_che_non_trova_azioni():
    assert _falsi_positivi(scegli, lambda p: {"id": None}) == []


def test_nessun_falso_positivo_neppure_col_modello_che_dice_manca():
    assert _falsi_positivi(scegli, lambda p: {"id": None, "manca": True}) == []


def test_senza_parola_chiave_la_grammatica_libera_non_naviga_sul_corpus():
    assert [s["id"] for s in CORPUS if navigazione_libera(s["frase"])] == []


def test_il_modello_eccessivo_e_visto_come_falso_positivo_su_tutto_il_corpus():
    # verifica negativa della misura: un modello che sceglie sempre un'azione dell'elenco e' contato
    assert _falsi_positivi(scegli, lambda p: {"id": "az-2"}) == [s["id"] for s in CORPUS]


# --- AC3: «nessun controllo "X"» prodotto dal codice ----------------------------------------------

@pytest.mark.parametrize("frase, oggetto", [
    ("apri il report mensile dei costi", "report mensile dei costi"),
    ("attiva la modalità notturna", "modalità notturna"),
    ("ok, naviga sulla cronologia", "cronologia"),
])
def test_richiesta_senza_controllo_lo_dice_il_codice_anche_se_il_modello_non_dice_manca(frase, oggetto):
    s = scegli(frase, ELENCO, lambda p: {"id": None})   # il modello risponde solo «nessuna azione»
    assert s.id is None
    assert s.motivo == f'nessun controllo "{_norm(oggetto)}"'
    assert s.motivo != NESSUNA_RICHIESTA


def _norm(t: str) -> str:
    return re.sub(r"[^a-z ]", " ", t.lower().replace("à", "a"))


@pytest.mark.parametrize("frase", [
    "naviga sul grafo",                  # nomina un controllo dell'elenco: il motivo non e' «nessun controllo»
    "apri i reparti",                    # desinenza diversa da «Reparti»
    "il grafo e' un po' confuso",        # non e' una richiesta
    "naviga",                            # verbo senza oggetto
])
def test_se_un_controllo_e_nominato_o_non_c_e_richiesta_il_motivo_resta_nessuna_richiesta(frase):
    assert scegli(frase, ELENCO, lambda p: {"id": None}) == Scelta(None, NESSUNA_RICHIESTA)


def test_il_motivo_deterministico_non_fa_mai_eseguire_nulla():
    # l'id lo sceglie solo il modello, validato sull'elenco: con id valido la guardia non entra
    assert scegli("apri il report mensile", ELENCO, lambda p: {"id": "az-1"}) == Scelta("az-1")


def test_manca_dal_modello_resta_il_motivo_di_sempre():
    assert scegli("apri il report mensile", ELENCO, lambda p: {"id": None, "manca": True}) == Scelta(
        None, NESSUN_CONTROLLO)


# --- mutazione: senza la guardia il motivo torna «nessuna richiesta» ------------------------------

def _mutante_senza_guardia():
    src = Path(scegli_azione.__file__).read_text()
    senza = src.replace("oggetto = _richiesta_senza_controllo(frase, elenco)", "oggetto = None")
    assert senza != src, "la guardia non e' stata trovata: la mutazione non e' stata applicata"
    mod = types.ModuleType("mutante_scegli_azione_nc")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(senza, mod.__name__, "exec"), mod.__dict__)
    finally:
        del sys.modules[mod.__name__]
    return mod.scegli


def test_mutazione_senza_la_guardia_il_test_diventa_rosso():
    frase = "apri il report mensile dei costi"
    mutante = _mutante_senza_guardia()
    assert mutante(frase, ELENCO, lambda p: {"id": None}).motivo == NESSUNA_RICHIESTA   # rosso: senza guardia
    assert scegli(frase, ELENCO, lambda p: {"id": None}).motivo.startswith("nessun controllo ")   # verde
