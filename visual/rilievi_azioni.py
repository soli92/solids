"""Direttive dei Rilievi eseguite dalla plancia (EP-121 TSK-1239, ADR-EP121-001).

Conferma, riclassifica e scarta sono operazioni deterministiche: `voice.review.direttive.esegui`.
La plancia le esegue nel proprio processo, senza `claude -p` e senza il turno unico di
`visual/submit.py`. La logica resta tutta in `direttive` (classe, parafrasi, primo Cn libero,
cancellazione della trascrizione): qui non se ne riscrive nessuna parte.

Come, passo per passo:
1. sessione = l'ultima sessione di ascolto (stesso criterio di `/api/rilievi`);
2. verbale = quello **dichiarato** per la sessione in `<transcript_dir>/<sessione>.verbale.json`
   (`{"verbale": "<percorso assoluto del .md>"}`). Lo scrive la sessione (`/review-vocale avvia`),
   mai la plancia. Senza dichiarazione l'azione e' disattivata con la ragione;
3. il verbale e lo stato dei candidati si leggono dal punto unico (`visual/scrittore.py`, che ne
   prende l'impronta) e si copiano in una cartella temporanea; `direttive.esegui` gira sulle copie.
   La trascrizione non si copia mai: nella cartella temporanea c'e' solo il suo nome;
4. se `direttive` rifiuta, nulla e' cambiato e il rifiuto arriva alla persona col suo testo;
5. altrimenti le copie aggiornate tornano al loro posto dal punto unico, dopo aver verificato
   che nessuno dei due file sia cambiato dalla lettura. Se i rilievi sono tutti decisi e
   `direttive` ha cancellato la sessione nella copia, la plancia elimina i file veri della
   sessione, sempre dal punto unico.

Le azioni della plancia si eseguono una alla volta in questo processo (un mutex locale). Non e' un
lock fra sessioni (EP-064): un altro scrittore resta possibile e il punto unico lo rileva.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Optional, Tuple

from visual import scrittore
from visual.catalogo import RilievoErrore, direttiva_rilievo
from visual.collectors.ascolto_review import SUFFISSO, ultimo_stato

SUFFISSO_VERBALE = ".verbale.json"
_MUTEX = threading.Lock()


class AzioneNonDisponibile(RuntimeError):
    """Manca una precondizione (sessione, verbale dichiarato): nulla e' stato tentato."""


def trascrizione_corrente() -> Optional[Path]:
    """`<transcript_dir>/<sessione>.jsonl` dell'ultima sessione di ascolto, o None."""
    stato = ultimo_stato()
    if stato is None:
        return None
    return stato.with_name(stato.name[: -len(SUFFISSO)])


def file_dichiarazione(trascrizione: Path) -> Path:
    nome = trascrizione.name[: -len(".jsonl")] if trascrizione.name.endswith(".jsonl") else trascrizione.name
    return trascrizione.with_name(nome + SUFFISSO_VERBALE)


def verbale_dichiarato(trascrizione: Optional[Path]) -> Tuple[Optional[Path], Optional[str]]:
    """(percorso del verbale, None) oppure (None, ragione per cui le azioni sono disattivate)."""
    if trascrizione is None:
        return None, "nessuna sessione di ascolto"
    dich = file_dichiarazione(trascrizione)
    if not dich.is_file():
        return None, f"nessun verbale dichiarato per la sessione: manca {dich.name} accanto alla trascrizione"
    try:
        valore = json.loads(dich.read_text(encoding="utf-8"))["verbale"]
        verbale = Path(valore)
    except (OSError, ValueError, KeyError, TypeError):
        return None, f"{dich.name} non è leggibile (atteso {{\"verbale\": \"<percorso del .md>\"}})"
    if not verbale.is_absolute() or verbale.suffix != ".md":
        return None, f"{dich.name}: il verbale deve essere un percorso assoluto a un file .md"
    if not verbale.is_file():
        return None, f"il verbale dichiarato non esiste: {verbale.name}"
    return verbale, None


def stato_azioni() -> dict:
    """Per `/api/rilievi`: le azioni si possono fare? Solo il nome del verbale, mai il percorso."""
    verbale, ragione = verbale_dichiarato(trascrizione_corrente())
    if verbale is None:
        return {"disponibili": False, "ragione": ragione, "verbale": None}
    return {"disponibili": True, "ragione": None, "verbale": verbale.name}


def esegui(azione: str, id_candidato: str, *, classe: Optional[str] = None, motivo: Optional[str] = None) -> dict:
    """Esegue la direttiva. Ritorna l'esito di `direttive`.

    Solleva AzioneNonDisponibile, RilievoErrore o DirettivaRifiutata (rifiuti con la ragione, nulla
    modificato) oppure scrittore.ConflittoScrittura (un altro scrittore ha cambiato un file)."""
    from voice.review import cancella, direttive, estrattore   # import pigro: il modulo vocale e' facoltativo

    testo = direttiva_rilievo(azione, id_candidato, classe=classe, motivo=motivo)
    with _MUTEX:
        trascrizione = trascrizione_corrente()
        verbale, ragione = verbale_dichiarato(trascrizione)
        if verbale is None:
            raise AzioneNonDisponibile(ragione)
        stato_p = estrattore.percorso_stato(trascrizione)
        dati_v, lett_v = scrittore.leggi(verbale)
        dati_s, lett_s = scrittore.leggi(stato_p)
        if dati_s is None:
            raise AzioneNonDisponibile("nessuno stato dei candidati per questa sessione")
        nome_s = trascrizione.name + ".estrattore.json"
        with scrittore.area_temporanea({nome_s: dati_s, "verbale.md": dati_v}) as d:
            copia_t = d / trascrizione.name                           # solo il nome: nessuna trascrizione copiata
            copia_s, copia_v = d / nome_s, d / "verbale.md"
            esito = direttive.esegui(testo, copia_t, copia_v)
            nuovo_v = copia_v.read_bytes()
            nuovo_s = copia_s.read_bytes() if copia_s.exists() else None
        scrittore.verifica([lett_v, lett_s])                            # tutte le impronte, prima di scrivere
        if nuovo_v != dati_v:
            scrittore.scrivi(lett_v, nuovo_v)
        if esito.get("cancellata"):
            # Rilievi tutti decisi: `direttive` ha cancellato la sessione nella copia. Si eliminano i
            # file veri, ciascuno dal punto unico; lo stato e' quello letto, verificato sopra.
            for f in cancella.file_della_sessione(trascrizione):
                scrittore.elimina(lett_s if f.resolve() == stato_p.resolve() else scrittore.leggi(f)[1])
        elif nuovo_s is not None and nuovo_s != dati_s:
            scrittore.scrivi(lett_s, nuovo_s)
        return esito


__all__ = ["AzioneNonDisponibile", "RilievoErrore", "esegui", "stato_azioni", "verbale_dichiarato",
           "trascrizione_corrente", "file_dichiarazione"]
