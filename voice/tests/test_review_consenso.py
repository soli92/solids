"""Consenso all'avvio: senza conferma (o senza informativa con esterni) non si parte e non si parla."""
import pytest

from voice.review import consenso
from voice.review.consenso import ConsensoMancanteError, avvia_con_consenso
from voice.review.parlato import Annunciatore


def _ann():
    sentite = []
    return Annunciatore(backend=sentite.append), sentite


def test_senza_conferma_rifiuta_e_tace():
    a, sentite = _ann()
    with pytest.raises(ConsensoMancanteError):
        avvia_con_consenso(a)
    assert sentite == []


def test_con_conferma_pronuncia_la_frase_unica():
    a, sentite = _ann()
    assert avvia_con_consenso(a, confermato=True) == consenso.FRASE_CONSENSO
    assert sentite == [consenso.FRASE_CONSENSO]
    for parola in ("trascritta", "Anthropic", "cloud", "audio", "cancella", "d'accordo"):
        assert parola in consenso.FRASE_CONSENSO


def test_frase_sostituibile_senza_toccare_il_codice():
    a, sentite = _ann()
    avvia_con_consenso(a, confermato=True, frase="Frase approvata.")
    assert sentite == ["Frase approvata."]


@pytest.mark.parametrize("rif", [None, "", "   "])
def test_esterni_senza_informativa_rifiuta(rif):
    a, sentite = _ann()
    with pytest.raises(ConsensoMancanteError):
        avvia_con_consenso(a, confermato=True, esterni=True, informativa=rif)
    assert sentite == []


def test_esterni_con_informativa_parte():
    a, sentite = _ann()
    avvia_con_consenso(a, confermato=True, esterni=True, informativa="INF-2026-01")
    assert len(sentite) == 1


def test_informativa_non_sostituisce_la_conferma():
    a, sentite = _ann()
    with pytest.raises(ConsensoMancanteError):
        avvia_con_consenso(a, esterni=True, informativa="INF-2026-01")
    assert sentite == []


def test_la_frase_in_configurazione_e_quella_approvata():
    """consent_phrase in factory.config.yaml e FRASE_CONSENSO non devono divergere (TSK-1215)."""
    from pathlib import Path
    import yaml
    from voice.config import ReviewConfig
    radice = Path(__file__).resolve().parents[2]
    dati = yaml.safe_load((radice / "factory.config.yaml").read_text(encoding="utf-8"))
    review = ReviewConfig.from_dict(dati["voice_channel"]["review"])
    assert review.consent_phrase == consenso.FRASE_CONSENSO
