"""Rilievi della review vocale: lettura dei candidati ed esecuzione delle direttive.

`GET /api/rilievi` risponde sempre 200 con `osservabile`. Se l'estrattore non e' girato (o il suo stato
non si legge) `osservabile` e' false, `candidati` e' null e `ragione` dice perche': una lista vuota
significherebbe «l'estrattore ha guardato e non ha trovato nulla», che e' un'altra notizia. Il campo
`azioni` dice se conferma, riclassifica e scarta si possono fare e, se no, perche' (per esempio
nessun verbale dichiarato per la sessione).

`POST /api/rilievi/azione` (EP-121 TSK-1239, ADR-EP121-001): `{azione, id, classe?, motivo?}`. La
plancia esegue la direttiva da se' (`visual/rilievi_azioni.py`), senza una sessione per clic e senza
turno. Codici: 200 eseguita; 409 rifiutata (il testo del rifiuto, nulla modificato), conflitto con
un altro scrittore, o non disponibile (sessione o verbale dichiarato spariti fra la lettura e il
clic: e' un conflitto di stato, non un guasto); 503 solo se il modulo della review non si importa
(guasto del servizio); 400 richiesta non valida.
"""
from __future__ import annotations

import json

from visual.collectors.rilievi import candidati_osservabili


def _rilievi(h) -> None:
    from visual.rilievi_azioni import stato_azioni
    h._json({**candidati_osservabili(), "azioni": stato_azioni()})


def _azione(h) -> None:
    from visual import rilievi_azioni, scrittore
    lunghezza = int(h.headers.get("Content-Length") or 0)
    if lunghezza > 16_000:
        return h._json({"stato": "rifiutato", "ragione": "richiesta troppo grande"}, 413)
    try:
        corpo = json.loads(h.rfile.read(lunghezza) or b"{}")
        assert isinstance(corpo, dict)
    except (json.JSONDecodeError, AssertionError):
        return h._json({"stato": "rifiutato", "ragione": "corpo non JSON"}, 400)
    try:
        from voice.review.direttive import DirettivaRifiutata
    except ImportError as e:                       # modulo vocale assente
        return h._json({"stato": "non-disponibile", "ragione": f"modulo della review non importabile: {e}"}, 503)
    try:
        esito = rilievi_azioni.esegui(str(corpo.get("azione") or ""), str(corpo.get("id") or ""),
                                      classe=corpo.get("classe") or None, motivo=corpo.get("motivo") or None)
    except rilievi_azioni.AzioneNonDisponibile as e:
        return h._json({"stato": "non-disponibile", "ragione": str(e)}, 409)
    except (rilievi_azioni.RilievoErrore, DirettivaRifiutata) as e:
        return h._json({"stato": "rifiutato", "ragione": str(e)}, 409)
    except scrittore.ConflittoScrittura as e:
        return h._json({"stato": "conflitto", "ragione": str(e)}, 409)
    return h._json({"stato": "eseguito", "esito": esito}, 200)


ROTTE_GET = {"/api/rilievi": _rilievi}
ROTTE_POST = {"/api/rilievi/azione": _azione}
