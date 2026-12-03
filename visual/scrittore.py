"""Unico punto di scrittura della plancia (ADR-EP121-001, TSK-1241).

Ogni scrittura della plancia passa da qui. La regola e' una sola: **conflitto rilevato, non
risolto**. Chi scrive legge prima il file (`leggi`, che ne prende l'impronta) e scrive con quella
lettura (`scrivi`, `elimina`). Al momento di scrivere l'impronta si riconfronta: se il file e'
cambiato dopo la lettura, la scrittura e' rifiutata con la ragione e il file resta com'e'. Mai
una sovrascrittura, mai una fusione.

Nessun lock fra sessioni (EP-064): il controllo vede una sovrapposizione nella finestra fra la
lettura e la scrittura della plancia, sul singolo file. Non vede una scrittura altrui che cade
dopo. `verifica` controlla piu' letture insieme prima della prima scrittura, ma fra due
scritture resta una finestra di millisecondi, dichiarata nell'ADR.

Perimetro (ADR-EP121-001): la plancia scrive solo nella cartella delle trascrizioni della review
(`SOLI_REVIEW_DIR`) e nel verbale `.md` dichiarato per la sessione. Mai sotto `wiki/`,
`management/` o `analytics/` del repo, e mai la configurazione.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, Optional, Tuple

RADICE = Path(__file__).resolve().parents[1]
VIETATI = ("wiki", "management", "analytics")
FRASE_CONFLITTO = "il file e' stato modificato da un altro scrittore dopo la lettura"


class ConflittoScrittura(RuntimeError):
    """Il file e' cambiato dopo la lettura: nulla e' stato scritto."""


class FuoriPerimetro(ValueError):
    """Percorso fuori dal perimetro di ADR-EP121-001: nulla e' stato scritto."""


@dataclass(frozen=True)
class Lettura:
    percorso: Path
    impronta: Optional[str]          # None = il file non esisteva alla lettura


def _impronta(percorso: Path) -> Optional[str]:
    try:
        return hashlib.sha256(percorso.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


#: Perimetro di ADR-EP121-001, tabella «Perimetro di scrittura della plancia». Cambiarlo vuol dire
#: aggiornare l'ADR e il test di regressione di US-288 (TSK-1242), non solo questa riga.
#:   scrivi:  stato dei candidati nella cartella delle trascrizioni; verbale `.md` dichiarato.
#:   elimina: i file di una sessione nella cartella delle trascrizioni (`voice.review.cancella.SUFFISSI`).
SUFFISSO_STATO_CANDIDATI = ".estrattore.json"
SUFFISSI_SESSIONE = (".jsonl", ".jsonl.estrattore.json", ".jsonl.stato.json", ".jsonl.stop", ".jsonl.log")


def nel_perimetro(percorso: Path, cartella_review: Path, operazione: str = "scrivi") -> bool:
    p = Path(os.path.abspath(percorso))
    for v in VIETATI:
        if p == RADICE / v or (RADICE / v) in p.parents:
            return False
    if p.name in ("factory.config.yaml", "factory.starter.config.yaml"):
        return False
    review = Path(os.path.abspath(cartella_review))
    nella_review = p.parent == review
    if operazione == "elimina":
        return nella_review and p.name.endswith(SUFFISSI_SESSIONE)
    if nella_review:
        return p.name.endswith(SUFFISSO_STATO_CANDIDATI)
    return p.suffix == ".md" and not (RADICE / "visual") in p.parents


def _nel_perimetro_o_errore(percorso: Path, operazione: str = "scrivi") -> None:
    from visual.collectors.ascolto_review import cartella_review   # stessa cartella del collettore
    if not nel_perimetro(percorso, cartella_review(), operazione):
        raise FuoriPerimetro(f"{percorso}: fuori dal perimetro di scrittura della plancia (ADR-EP121-001, {operazione})")


def leggi(percorso: Path) -> Tuple[Optional[bytes], Lettura]:
    """Contenuto (None se il file non c'e') e lettura con l'impronta."""
    percorso = Path(percorso)
    try:
        dati = percorso.read_bytes()
    except FileNotFoundError:
        return None, Lettura(percorso, None)
    return dati, Lettura(percorso, hashlib.sha256(dati).hexdigest())


def verifica(letture: Iterable[Lettura]) -> None:
    """Solleva ConflittoScrittura se uno dei file e' cambiato dopo la sua lettura."""
    for l in letture:
        if _impronta(l.percorso) != l.impronta:
            raise ConflittoScrittura(f"{l.percorso.name}: {FRASE_CONFLITTO}; non sovrascritto")


def scrivi(lettura: Lettura, dati: bytes) -> None:
    """Scrive `dati` sul file letto, solo se e' ancora quello letto. Scrittura atomica."""
    _nel_perimetro_o_errore(lettura.percorso)
    verifica([lettura])
    tmp = lettura.percorso.with_name(lettura.percorso.name + ".plancia.tmp")
    tmp.write_bytes(dati)
    os.replace(tmp, lettura.percorso)


@contextmanager
def area_temporanea(file: Dict[str, bytes]) -> Iterator[Path]:
    """Cartella temporanea di lavoro con i file dati (nome -> contenuto), rimossa all'uscita.

    E' la copia su cui gira la logica della factory prima che il risultato torni al suo posto da
    `scrivi`. Non e' stato della factory e sta fuori dal repo (cartella temporanea di sistema)."""
    with tempfile.TemporaryDirectory(prefix="plancia-") as d:
        for nome, dati in file.items():
            (Path(d) / nome).write_bytes(dati)
        yield Path(d)


def elimina(lettura: Lettura) -> None:
    """Elimina il file letto, solo se e' ancora quello letto."""
    _nel_perimetro_o_errore(lettura.percorso, "elimina")
    verifica([lettura])
    if lettura.impronta is not None:
        lettura.percorso.unlink()
