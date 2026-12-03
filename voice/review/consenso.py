"""Consenso all'avvio della review vocale: nessuna sessione parte senza conferma esplicita.

Le trascrizioni escono verso un servizio esterno (Claude in cloud): chi e' presente lo deve
sapere e confermare prima che l'ascolto cominci. L'avviso si pronuncia con l'annunciatore
(`parlato.Annunciatore`, evento in allowlist `consenso`).

Con persone esterne all'azienda la conferma a voce non basta: serve anche un'informativa
scritta gia' approvata. Lo strumento la RICHIEDE (dichiarazione della presenza di esterni e
riferimento all'informativa) e non la sostituisce: senza riferimento l'avvio e' rifiutato.
"""
from __future__ import annotations

from typing import Optional

from voice.review.parlato import Annunciatore

# Approvata dal maintainer il 2026-11-26 (TSK-1215). E' un avviso, non una richiesta: si pronuncia
# solo dopo che chi conduce ha raccolto la conferma dei presenti (`--consenso`). La configurazione
# la porta in `voice_channel.review.consent_phrase`; vuota = questa. Un test le tiene uguali.
FRASE_CONSENSO = (
    "Avviso: da questo momento la riunione viene ascoltata e trascritta su questo computer. "
    "Per estrarre i rilievi, parti del testo trascritto vengono inviate a Claude, un servizio "
    "di Anthropic in cloud; l'audio non esce da qui. La trascrizione si cancella quando i "
    "rilievi sono confermati. Se qualcuno non è d'accordo, lo dica ora e fermiamo l'ascolto."
)


class ConsensoMancanteError(ValueError):
    """Avvio senza conferma esplicita dei presenti, o senza informativa quando ci sono esterni."""


def avvia_con_consenso(
    annunciatore: Annunciatore,
    *,
    confermato: bool = False,
    esterni: bool = False,
    informativa: Optional[str] = None,
    frase: Optional[str] = None,
) -> str:
    """Verifica il consenso e pronuncia l'avviso; ritorna la frase detta. Solleva se manca qualcosa.

    La verifica precede la parola: se il consenso manca non si pronuncia niente.
    """
    if not confermato:
        raise ConsensoMancanteError("avvio rifiutato: manca la conferma esplicita dei presenti")
    if esterni and not (informativa and informativa.strip()):
        raise ConsensoMancanteError(
            "avvio rifiutato: ci sono persone esterne all'azienda e manca il riferimento "
            "all'informativa scritta approvata"
        )
    testo = frase or FRASE_CONSENSO
    annunciatore.annuncia("consenso", testo)
    return testo
