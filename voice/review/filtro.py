"""Filtro delle allucinazioni di Whisper sul silenzio, oltre la lista di frasi note.

Una parte di segmento e' un'allucinazione solo se valgono TUTTE e tre le condizioni:
  1. il testo ha la forma delle chiusure/crediti che Whisper inventa sul silenzio
     (sottotitoli..., amara.org, «grazie per ...»);
  2. il segmento e' breve (durata_audio_s <= DURATA_MAX_S);
  3. no_speech_prob e' alta (> NO_SPEECH_MIN).

Nessuna delle tre basta da sola: una regola su no_speech_prob scarterebbe parlato vero
(pause lunghe dentro un segmento di 13 s con no_speech 0,84), e il solo pattern scarterebbe chi
dice davvero «grazie per l'attenzione» a voce alta. Il filtro MARCA, non cancella: il testo
resta nella parte, accanto al motivo, cosi' che resti nel JSONL.
"""
from __future__ import annotations

import re

from voice.review.logica import _normalizza

NO_SPEECH_MIN = 0.6      # sopra la soglia di logica.NO_SPEECH_MAX; i 5 casi del demo: 0,817-0,86
DURATA_MAX_S = 8.0       # i 5 casi del demo durano 2,26-4,05 s; i segmenti veri con no_speech alto 13-25 s

# Forme, non frasi: «Sottotitoli a cura di X», «Sottotitoli e revisione a cura di X»,
# «Sottotitoli creati dalla comunita' Amara.org», «Grazie per la visione».
PATTERN_ALLUCINAZIONE = re.compile(r"\bsottotitol\w+|\bamara\b|\bgrazie per\b")


def motivo_allucinazione(testo: str, durata_audio_s: float, no_speech_prob: float) -> str | None:
    """Il motivo dello scarto, oppure None se la parte si tiene."""
    m = PATTERN_ALLUCINAZIONE.search(_normalizza(testo))
    if not m:
        return None
    if durata_audio_s > DURATA_MAX_S or no_speech_prob <= NO_SPEECH_MIN:
        return None
    return (f"allucinazione ({m.group(0)!r}, segmento {durata_audio_s:.1f} s, "
            f"no_speech_prob {no_speech_prob:.2f})")


def marca(parti: list[dict], durata_audio_s: float) -> list[dict]:
    """Copia delle parti con `scartata`/`motivo` valorizzati dove il filtro scatta.

    Non rimuove nulla e non tocca `testo`: le parti gia' scartate da altre regole restano com'erano.
    """
    out = []
    for p in parti:
        q = dict(p)
        if not q.get("scartata"):
            motivo = motivo_allucinazione(q.get("testo", ""), durata_audio_s, q.get("no_speech_prob", 0.0))
            if motivo:
                q["scartata"], q["motivo"] = True, motivo
        out.append(q)
    return out
