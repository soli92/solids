"""Logica pura della review in ascolto continuo (EP-117, spike del 2026-11-20).

Nessuna dipendenza oltre la libreria standard: si testa senza microfono, senza
faster-whisper e senza modello. Il lanciatore (`ascolto_spike.py`) la usa sui segmenti veri.

Contenuto:
- `comando`: riconosce la parola chiave nel TESTO trascritto (spike) e il comando che segue;
- `valuta_parte`: filtro per parte di segmento, non sul massimo del segmento;
- `ripetizione_sospetta`: ripetizione allucinata in coda, da dichiarare e non cancellare;
- `verifica_citazioni`: una citazione vale solo se e' sottostringa esatta dei segmenti citati.
"""
from __future__ import annotations

import re
import unicodedata

PAROLA_CHIAVE = "prometeus"
DISTANZA_MAX = 3            # voice_channel.wake_word.filter_threshold
NO_SPEECH_MAX = 0.6         # voice_channel.stt.no_speech_prob_threshold
LOGPROB_MIN = -1.0          # regola di Whisper: silenzio solo se no_speech alto E logprob basso
COMPRESSION_MAX = 2.4       # voice_channel.stt.compression_ratio_threshold (NON calibrata)

# Allucinazioni ricorrenti di Whisper sul silenzio, in italiano. Osservata 2 volte su 2 nella
# simulazione, sempre in coda a un segmento lungo. E' una LISTA: un'allucinazione nuova non la
# ferma, e la regola no_speech/logprob da sola l'avrebbe lasciata passare (avg_logprob -0,35).
ALLUCINAZIONI_NOTE = ("amara.org", "sottotitoli creati", "sottotitoli a cura", "grazie per la visione")


def _normalizza(testo: str) -> str:
    s = unicodedata.normalize("NFKD", testo.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z ]", " ", s)


def _levenshtein(x: str, y: str) -> int:
    d = list(range(len(y) + 1))
    for i, cx in enumerate(x, 1):
        p, d[0] = d[0], i
        for j, cy in enumerate(y, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (cx != cy))
    return d[-1]


_CHIUSURA = re.compile(r"fine|chiud\w*|stop|termin\w*")
_OGGETTI_SESSIONE = {"review", "sessione", "revisione", "modalita"}
_ARTICOLI = {"la", "il", "lo", "l", "i", "gli", "le", "della", "del", "di", "dalla", "questa", "pure"}
_CONFINE = "qqconfineqq"     # segnaposto di fine frase (. ! ? ;) che sopravvive a `_normalizza`


def _chiude_la_sessione(testo: str, i: int, finestra: list[str]) -> bool:
    """Un verbo di chiusura nelle 4 parole dopo la parola chiave chiude la sessione solo se riguarda la
    sessione: c'e' review/sessione/revisione/modalita', oppure dopo il verbo, nella stessa frase, non c'e'
    altro che articoli («Prometeus, stop»). «chiudi lo schermo intero» non chiude: e' una richiesta alla
    pagina (TSK-1232 AC5, decisione dell'utente 2026-11-26). Caso limite dichiarato: senza punteggiatura,
    «Prometeus chiudi grazie a tutti» non chiude."""
    j = next((k for k, w in enumerate(finestra) if _CHIUSURA.fullmatch(w)), None)
    if j is None:
        return False
    if _OGGETTI_SESSIONE & set(finestra) or "review" in "".join(finestra):
        return True
    # le parole dopo il verbo fino al primo confine di frase, contate sul testo con i segnaposto
    con_confini = _normalizza(re.sub(r"[.!?;]+", f" {_CONFINE} ", testo)).split()
    reali = [k for k, w in enumerate(con_confini) if w != _CONFINE]
    dopo = []
    for w in con_confini[reali[i + 1 + j] + 1:]:
        if w == _CONFINE:
            break
        dopo.append(w)
    if any(w in _OGGETTI_SESSIONE or "review" in w for w in dopo):
        return True                       # «Ok, guarda, chiudi la review»: l'oggetto oltre la finestra
    return all(w in _ARTICOLI for w in dopo)


def dopo_parola_chiave(testo: str) -> str | None:
    """Il testo che segue la prima parola chiave (la stessa che legge `comando`), senza la parola chiave e
    senza la punteggiatura che la separa; None se la parola chiave non c'e'. E' quello che va all'agente
    di navigazione: il parlato che precede la parola chiave nello stesso segmento non esce (US-458 AC9)."""
    for m in re.finditer(r"[^\W\d_]+", testo):
        for w in _normalizza(m.group(0)).split():
            if _levenshtein(w, PAROLA_CHIAVE) <= DISTANZA_MAX:
                return testo[m.end():].lstrip(" ,.:;!?-—").strip()
    return None


def comando(testo: str) -> tuple[str | None, str | None]:
    """(comando, parola letta) se il testo contiene la parola chiave, altrimenti (None, None).

    Comandi: «inizio» (inizia la review / avvia), «fine» (fine, chiudi, stop, termina),
    «pausa» (pausa, sospendi) e «riprendi» (riprendi, riparti): sospendono e riprendono la trascrizione,
    «rilievo» (rilievo, nota), «sconosciuto» (parola chiave senza comando riconosciuto).
    Whisper scrive la parola chiave in molti modi (osservati: Prometheus, Prometeo, Prometeos):
    la distanza di edit li accoglie. Falso positivo noto: «il prometeo incatenato».
    """
    parole = _normalizza(testo).split()
    for i, w in enumerate(parole):
        if _levenshtein(w, PAROLA_CHIAVE) <= DISTANZA_MAX:
            resto = " ".join(parole[i + 1:i + 5])
            if re.search(r"\binizi\w*\b.*\breview\b|\bavvia\w*\b", resto):
                return "inizio", w
            if _chiude_la_sessione(testo, i, parole[i + 1:i + 5]):
                return "fine", w
            if re.search(r"\bpausa\b|\bsospendi\w*\b", resto):
                return "pausa", w
            if re.search(r"\briprendi\w*\b|\briprend\w*\b|\briparti\w*\b", resto):
                return "riprendi", w
            if re.search(r"\brilievo\b|\bnota\b", resto):
                return "rilievo", w
            if navigazione(" ".join(parole[i + 1:i + 8])):
                return "naviga", w
            # Interruttore: parola chiave + «review» senza un verbo riconosciuto. Il verbo e' la parola
            # che la trascrizione sbaglia («inizia» -> «io smontai», «spingi il»; «chiudi» -> «QD»):
            # chi la usa decide in base allo stato (sessione chiusa -> apre, aperta -> chiude).
            # La versione precedente lo trattava sempre come chiusura e chiudeva sessioni mai aperte.
            if "review" in "".join(parole[i + 1:i + 5]):
                return "review", w
            return "sconosciuto", w
    return None, None


# Navigazione vocale del prototipo (spike 2026-11-20). Il comando arriva DOPO la parola chiave;
# il primo schema che combacia vince. L'esecuzione e' del navigatore Playwright, non di qui.
_COMPARTIMENTI = [
    (r"\bgraf\w*\b", "grafo-wiki"), (r"\bflusso\b|\bagenti\b", "flusso-agenti"),
    (r"\bstato dei dati\b|\bdati\b", "stato-dati"), (r"\breparti?\b", "reparti"),
    # settore di apertura: «panoramica» (dizionario della plancia, TSK-1256); «plancia», «home» e «inizio»
    # restano sinonimi vocali
    (r"\bpanoramica\b|\bplancia\b|\bhome\b|\binizio\b", "panoramica"),
]
_SCHERMI = [
    (r"\btelefono\b|\bmobile\b|\bcellulare\b", (375, 812)), (r"\btablet\b", (768, 1024)),
    (r"\bschermo largo\b|\bgrande\b|\bmonitor\b", (1920, 1080)), (r"\bdesktop\b|\bportatile\b", (1280, 800)),
]
_STATI = [(r"\bpeggiore\b|\bcaso peggiore\b", "worst"), (r"\bguast\w*\b", "guasta"),
          (r"\briposo\b", "riposo"), (r"\bonda\b|\bwave\b", "wave")]


def navigazione(resto: str) -> dict | None:
    """Intento di navigazione dal testo che segue la parola chiave, oppure None.

    Forme: {"vai": <hash>}, {"tema": chiaro|scuro}, {"stato": ...}, {"schermo": [w, h]},
    {"scorri": giu|su}, {"cassetto": True}, {"indietro": True}, {"canale": ok|caduto|riconnessione}.
    """
    r = _normalizza(resto)
    if re.search(r"\btema\b|\bmodalita\b", r) and re.search(r"\bscur\w*\b|\bdark\b", r):
        return {"tema": "scuro"}
    if re.search(r"\btema\b|\bmodalita\b", r) and re.search(r"\bchiar\w*\b|\blight\b", r):
        return {"tema": "chiaro"}
    if re.search(r"\bscorri\w*\b|\bscendi\b|\bsali\b|\bgiu\b", r):
        return {"scorri": "su" if re.search(r"\bsu\b|\bsali\b|\bin alto\b", r) else "giu"}
    if re.search(r"\bindietro\b|\btorna\b", r):
        return {"indietro": True}
    if re.search(r"\bmenu\b|\bcassetto\b|\bnavigazione\b", r):
        return {"cassetto": True}
    if re.search(r"\bcanale\b|\bconnession\w*\b", r):
        if re.search(r"\bcadut\w*\b|\binterrott\w*\b", r): return {"canale": "caduto"}
        if re.search(r"\briconness\w*\b", r): return {"canale": "riconnessione"}
        return {"canale": "ok"}
    if re.search(r"\bstato\b(?! dei dati)|\bcaso\b", r):
        for pat, s in _STATI:
            if re.search(pat, r): return {"stato": s}
    for pat, wh in _SCHERMI:
        if re.search(pat, r): return {"schermo": list(wh)}
    if re.search(r"\bvai\b|\bapri\b|\bmostra\w*\b|\bandiamo\b|\bpassa\w*\b|\bnavi[gc]\w*\b|\bportami\b|\bsezione\b", r):
        for pat, h in _COMPARTIMENTI:
            if re.search(pat, r): return {"vai": h}
    return None


# Comandi di navigazione SENZA parola chiave, solo dentro una sessione di review (spike, S003/S007:
# «ok naviga a inizio pagina della plancia», «Navica sulla sezione Grafo della Wiki»). Per non
# muovere la pagina a ogni frase che nomina «il grafo», vale solo una FRASE che comincia (dopo
# riempitivi come «ok», «allora») con un verbo di navigazione, anche storpiato dalla trascrizione.
_VERBI_NAV = ("naviga", "vai", "apri", "mostrami", "mostra", "portami", "passa", "andiamo",
              "scorri", "torna", "fammi")
_RIEMPITIVI = {"ok", "okay", "allora", "si", "no", "adesso", "ora", "dai", "bene", "perfetto",
               "esatto", "e", "poi", "quindi", "per", "favore"}


def navigazione_libera(testo: str) -> dict | None:
    for frase in re.split(r"[.!?;]+", testo):
        parole = _normalizza(frase).split()
        while parole and parole[0] in _RIEMPITIVI:
            parole = parole[1:]
        if not parole:
            continue
        p = parole[0]
        if any(p == v or (len(v) >= 5 and len(p) >= 4 and _levenshtein(p, v) <= 1) for v in _VERBI_NAV):
            nav = navigazione(" ".join(["vai" if p.startswith("navi") else p] + parole[1:]))
            if nav:
                return nav
    return None


def valuta_parte(testo: str, no_speech_prob: float, avg_logprob: float,
                 compression_ratio: float) -> str | None:
    """Motivo dello scarto di UNA parte di segmento, oppure None se la parte si tiene.

    Correzione della simulazione: il massimo di no_speech_prob sul segmento aveva scartato
    16 s di parlato vero (S006: 0,979, avg_logprob -0,597) per una pausa interna.
    """
    t = testo.strip()
    if not t:
        return "vuota"
    if any(h in t.lower() for h in ALLUCINAZIONI_NOTE):
        return "allucinazione nota"
    if no_speech_prob > NO_SPEECH_MAX and avg_logprob < LOGPROB_MIN:
        return f"no_speech_prob {no_speech_prob:.2f} e avg_logprob {avg_logprob:.2f}"
    if compression_ratio > COMPRESSION_MAX:
        return f"compression_ratio {compression_ratio:.2f} (soglia non calibrata)"
    return None


def ripetizione_sospetta(testo: str, n: int = 4) -> str | None:
    """La prima sequenza di n parole che ricompare nello stesso testo, oppure None."""
    w = testo.lower().split()
    visti: set[tuple[str, ...]] = set()
    for i in range(len(w) - n + 1):
        k = tuple(w[i:i + n])
        if k in visti:
            return " ".join(k)
        visti.add(k)
    return None


def _spazi(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def verifica_citazioni(segmenti: dict[str, dict], candidati: list[dict]) -> tuple[list[str], list[dict]]:
    """(validi, scartati). Nessuna correzione: chi non passa e' scartato con il motivo.

    La fonte e' il testo dei segmenti citati, concatenati in ordine; contano anche il testo
    scartato dal filtro (`testo_scartato`), perche' un rilievo puo' stare li' (C6 del verbale).
    """
    validi, scartati = [], []
    for c in candidati:
        mancanti = [s for s in c["segmenti"] if s not in segmenti]
        if mancanti:
            scartati.append({**c, "motivo": f"segmenti inesistenti: {mancanti}"})
            continue
        # Due fonti, provate in ordine: il solo testo tenuto (un'allucinazione scartata in coda a
        # un segmento non deve spezzare una citazione continua), poi anche il testo scartato.
        tenuto = _spazi(" ".join(segmenti[s].get("testo", "") for s in c["segmenti"]))
        con_scarti = _spazi(" ".join(
            " ".join(x for x in (segmenti[s].get("testo", ""), segmenti[s].get("testo_scartato", "")) if x)
            for s in c["segmenti"]))
        cit = _spazi(c["citazione"])
        if cit in tenuto or cit in con_scarti:
            validi.append(c["id"])
        else:
            scartati.append({**c, "motivo": "citazione non ritrovata nei segmenti citati"})
    return validi, scartati
