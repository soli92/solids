"""The reasons and notes of the cost collectors in the dashboard's words.

The cost tools speak with their own names (registry, config files, paths, tool names): those must
not reach the page. The list is ordered: whole phrases before single words.
"""
from __future__ import annotations

import dataclasses
import re

# (pattern over the tool's text, replacement shown to people). The replacements are Italian UI text.
SUBSTITUTIONS = [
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


def to_words(text):
    """The tool's text in the dashboard's words; a value that is not text stays as it is."""
    if not isinstance(text, str):
        return text
    for pattern, replacement in SUBSTITUTIONS:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def rewrite_reasons(readings):
    """The same readings with the reason of every unavailable one in the dashboard's words."""
    return [dataclasses.replace(r, reason=to_words(r.reason)) if (not r.available and r.reason) else r
            for r in readings]
