"""Le ragioni e le note dei collettori dei costi nelle parole della plancia.

Gli strumenti di costo parlano con i loro nomi (registro, file di configurazione, percorsi, nomi di
strumenti): in pagina non devono arrivare. L'elenco e' ordinato: le frasi intere prima delle parole.
"""
from __future__ import annotations

import dataclasses
import re

SOSTITUZIONI = [
    (r"analytics\.cost_alert\.enabled è false in factory\.config\.yaml", "il controllo dei costi è spento nella configurazione"),
    (r"analytics\.cost_alert\.enabled è false", "il controllo dei costi è spento nella configurazione"),
    (r"\bshow-session-tokens\.py non presente", "il conteggio dei token non è disponibile"),
    (r"\bcost_alert\.py non presente", "il controllo dei costi non è disponibile"),
    (r"lo store sta ([\d.,]+)% sotto l'operatore", r"il registro dei costi sta il \1% sotto il conteggio dalle sessioni"),
    (r"token_ledger disattivo", "il conteggio dei token è spento"),
    (r"\b(?:il )?ledger\b", "il conteggio dei token"),
    (r"\btranscripts\b", "registrazioni delle sessioni"),
    (r"\btranscript\b", "registrazione della sessione"),
    (r"checkout principale e worktree", "copia principale e copie di lavoro"),
    (r"\bworktree\b", "copia di lavoro"),
    (r"\bcheckout\b", "copia di lavoro"),
    (r"analytics/alert-rules\.yaml", "le regole di costo"),
    (r"analytics/pricing\.yaml", "il listino dei prezzi"),
    (r"\bpricing\.yaml\b", "il listino dei prezzi"),
    (r"factory\.config\.yaml", "la configurazione"),
    (r"\bthreshold_usd\b", "soglia"),
    (r"\b(?:lo|dello|nello|dallo) store\b", lambda m: m.group(0).replace("store", "registro dei costi")),
    (r"\bstore\b", "registro dei costi"),
    (r"\bcost_alert\.py\b", "il controllo dei costi"),
    (r"\bshow-session-tokens\.py\b", "il conteggio dei token"),
    (r"\bcompute-agentic-cost\.py\b", "lo strumento dei costi"),
    (r"\bCursor\b", "altri strumenti di programmazione"),
    (r"\bparser\b", "lettore"),
    (r"\bpricing\b", "listino"),
]


def in_parole(testo):
    """Il testo dello strumento nelle parole della plancia; un valore che non e' testo resta com'e'."""
    if not isinstance(testo, str):
        return testo
    for modello, nuovo in SOSTITUZIONI:
        testo = re.sub(modello, nuovo, testo, flags=re.IGNORECASE)
    return testo


def riscrivi_ragioni(letture):
    """Le stesse letture con la ragione di ogni non osservabile in parole della plancia."""
    return [dataclasses.replace(r, reason=in_parole(r.reason)) if (not r.available and r.reason) else r
            for r in letture]
