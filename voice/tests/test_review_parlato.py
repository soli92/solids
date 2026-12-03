"""Annunciatore: solo l'allowlist raggiunge il sintetizzatore. Il backend e' un finto, nessun suono."""
from voice.review import parlato
from voice.review.parlato import AMMESSI, Annunciatore

AMMESSI_ATTESI = {"consenso", "inizio", "fine", "pausa", "riprendi", "stop", "esito_navigazione"}
ALTRI = ["risposta", "trascrizione", "errore", "debug", "comando", "testo", "log", "stato",
         "azione", "esito", "diff", "codice", "segreto", "pagina", "titolo", "nota", "avviso",
         "cita", "eco", "altro"]


def test_allowlist_esatta():
    assert set(AMMESSI) == AMMESSI_ATTESI


def test_venti_eventi_solo_ammessi_sintetizzati():
    sentite = []
    a = Annunciatore(backend=sentite.append)
    assert len(ALTRI) == 20
    for t in ALTRI + sorted(AMMESSI_ATTESI):
        a.annuncia(t, f"frase {t}")
    assert sorted(sentite) == sorted(f"frase {t}" for t in AMMESSI_ATTESI)
    assert a.scartati == 20
    assert a.pronunciati == 7


def test_backend_sostituibile_senza_suono(monkeypatch):
    monkeypatch.setattr(parlato.sys, "platform", "darwin")
    assert parlato.backend_predefinito() is parlato.backend_say
    monkeypatch.setattr(parlato.sys, "platform", "linux")
    assert parlato.backend_predefinito() is parlato.backend_piper
    sentite = []
    assert Annunciatore(backend=sentite.append).annuncia("fine", "ok") and sentite == ["ok"]


# TSK-1237 AC3: degli esiti della navigazione si pronunciano solo «nessuna azione» e «agente non disponibile»,
# con una frase fissa; le navigazioni riuscite (eseguita, ripiego) e gli errori restano muti.
def test_solo_due_esiti_hanno_una_frase_fissa():
    from voice.review.parlato import ESITI_NAVIGAZIONE, FRASI_ESITO, frase_esito
    assert {e for e in ESITI_NAVIGAZIONE if frase_esito(e)} == {"nessuna_azione", "agente_non_disponibile"}
    assert frase_esito("nessuna_azione") == "Non c'è un comando per questo sulla pagina."
    assert frase_esito("agente_non_disponibile") == "L'agente non è disponibile."
    for muto in ("eseguita", "ripiego", "errore", "sconosciuto", "", None, 3, {"esito": "nessuna_azione"}):
        assert frase_esito(muto) is None, muto
    assert set(FRASI_ESITO) <= ESITI_NAVIGAZIONE
