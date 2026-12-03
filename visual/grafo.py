"""Dipendenze di un nodo (stadio 2 del grafo della conoscenza). Solo stdlib, solo lettura.

Il grafo NON ha un secondo parser: lo costruisce `tools/graph/build_graph.py`, caricato come
libreria, e la plancia lo tiene **in memoria**. Nessun file viene scritto, da nessuna parte.

La domanda a cui risponde e' l'analisi d'impatto a vicinato inverso («chi dipende da questo
ADR o concept?»): una tabella per nodo, non una vista globale.

Provenienza ed eta' come per ogni dato della plancia: il grafo e' una `Reading`. Se la costruzione
fallisce (libreria assente, non e' un repo git, ...) la risposta e' «non osservabile» con il
motivo, mai una tabella vuota che si legge come «nessuna dipendenza».

Cache: la validita' la decide l'**impronta** dei file letti (mtime e dimensione sotto `wiki/`,
`management/kanban/`, `raw/`, piu' HEAD), mai il tempo. L'impronta si ricalcola al
piu' ogni `CONTROLLO_SECONDS`. Se e' cambiata, si **serve il grafo vecchio** e si ricostruisce in un
thread, una ricostruzione alla volta; a costruzione finita si sostituisce. Solo la primissima
lettura (nessun grafo ancora) e una lettura non riuscita (dopo `RETRY_SECONDS`) attendono la
costruzione. `forza=True` costruisce sempre, in modo sincrono, e conserva l'esito; forzature
concorrenti si fondono in una sola costruzione. Una sola istanza per radice: `grafo_per_radice`.

Tempo di costruzione sul corpus reale di questa factory (2026-11-18, macchina di sviluppo, tre
misure con `Grafo(root).leggi()`): 1,53-1,60 s per 2637 nodi. Cresce con il corpus: ogni
risposta riporta `costruito_in_s`, il valore da leggere in esercizio.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import threading
import time
import weakref
from pathlib import Path

from visual.collectors.base import Reading
from visual.grafo_sorgente import SORGENTE

#: Ogni quanto, al piu', si ricalcola l'impronta (la validita' resta decisa dall'impronta).
CONTROLLO_SECONDS = 1.0
REFRESH_SECONDS = CONTROLLO_SECONDS   # nome storico del parametro `refresh_seconds` del costruttore
#: Gli alberi che `tools/graph/build_graph.py` legge (`ALBERI_LETTI`).
ALBERI_IMPRONTA = ("wiki", "management/kanban", "raw")
#: Dopo un fallo non si riprova a ogni richiesta: una costruzione che fallisce costa quanto una
#: che riesce (git log) e il pannello interroga ripetutamente.
RETRY_SECONDS = 5.0
LIBRERIA = Path(__file__).resolve().parents[1] / "tools" / "graph" / "build_graph.py"

#: Testo di ciascuna risoluzione. Gli archi non dichiarati non hanno risoluzione: «n/a».
RISOLUZIONE_TESTO = {
    "resolved": "fonte trovata",
    "unresolved-path": "percorso non risolto",
    "id-kanban": "id kanban non trovato",
    "placeholder": "segnaposto",
    None: "n/a",
}
NOTA_FONTE_TROVATA = "il file esiste; non verifica che la pagina dica cio' che la fonte dice"
ORDINE_TIPO = {"wiki": 0, "kanban": 1, "raw": 2}


def carica_libreria():
    """`build_graph` come libreria, dal repo che contiene questo pacchetto."""
    spec = importlib.util.spec_from_file_location("plancia_build_graph", str(LIBRERIA))
    if spec is None or spec.loader is None or not LIBRERIA.is_file():
        raise FileNotFoundError("tools/graph/build_graph.py non trovato")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _head(root: Path) -> str:
    """Commit di HEAD letto dai file di git (un sottoprocesso `git rev-parse` costa ~0,4 s qui).
    Funziona anche in un worktree (`.git` e' un file) e con riferimenti impacchettati."""
    try:
        git = root / ".git"
        comune = git
        if git.is_file():
            comune = git = (root / git.read_text().split(":", 1)[1].strip()).resolve()
            cd = git / "commondir"
            if cd.is_file():
                comune = (git / cd.read_text().strip()).resolve()
        testo = (git / "HEAD").read_text().strip()
        if not testo.startswith("ref:"):
            return testo
        rif = testo.split(":", 1)[1].strip()
        for base in (git, comune):
            f = base / rif
            if f.is_file():
                return f.read_text().strip()
        for riga in (comune / "packed-refs").read_text().splitlines():
            if riga.endswith(" " + rif):
                return riga.split()[0]
        return "?"
    except (OSError, IndexError, ValueError):
        return "?"


def impronta(root: Path) -> str:
    """Impronta economica dei file da cui nasce il grafo: (percorso, mtime_ns, dimensione) di ogni
    file sotto gli alberi letti, piu' HEAD. Non legge il contenuto dei file."""
    righe = []
    pila = [os.path.join(str(root), a) for a in ALBERI_IMPRONTA]
    while pila:
        d = pila.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    if e.name.startswith("."):
                        continue
                    if e.is_dir(follow_symlinks=False):
                        pila.append(e.path)
                    else:
                        st = e.stat()
                        righe.append(f"{e.path}\0{st.st_mtime_ns}\0{st.st_size}")
        except OSError:
            righe.append(f"{d}\0assente")
    righe.sort()
    head = _head(Path(root))
    h = hashlib.sha1("\n".join(righe).encode("utf-8", "replace"))
    h.update(head.encode())
    return h.hexdigest()


_REGISTRO: "weakref.WeakValueDictionary" = weakref.WeakValueDictionary()
_REGISTRO_LOCK = threading.Lock()


def registra(root: Path, grafo: "Grafo") -> "Grafo":
    """L'istanza della plancia diventa quella della sua radice (l'ultima registrata vince)."""
    with _REGISTRO_LOCK:
        _REGISTRO[str(Path(root))] = grafo
    return grafo


def grafo_per_radice(root: Path) -> "Grafo":
    """L'istanza di `Grafo` della radice: quella registrata dalla plancia, o una nuova registrata."""
    chiave = str(Path(root))
    with _REGISTRO_LOCK:
        g = _REGISTRO.get(chiave)
        if g is None:
            g = _REGISTRO[chiave] = Grafo(Path(root))
        return g


class Grafo:
    """Grafo in memoria con eta' e provenienza. Thread-safe: una sola costruzione alla volta;
    la lettura non attende mai una ricostruzione se un grafo precedente esiste."""

    def __init__(self, root: Path, refresh_seconds: float = CONTROLLO_SECONDS) -> None:
        self.root = Path(root)
        self.refresh_seconds = refresh_seconds   # intervallo minimo fra due calcoli dell'impronta
        self._lock = threading.Lock()          # stato: mai tenuto durante una costruzione
        self._build_lock = threading.Lock()    # serializza le costruzioni
        self._impronta = None   # type: str | None  # impronta vista all'inizio della costruzione
        self._controllata_a = 0.0
        self._in_sfondo = False
        self._thread = None
        self._lettura = None   # type: Reading | None
        self._avviata_a = None  # type: float | None  # inizio dell'ultima costruzione (monotonic)
        self._mappa = None      # type: tuple | None  # (lettura, proiezione) della mappa

    # -- costruzione ------------------------------------------------------------------
    def _costruisci(self) -> Reading:
        inizio = time.monotonic()
        try:
            libreria = carica_libreria()
            grafo, report = libreria.costruisci(str(self.root))
        except BaseException as problema:   # noqa: BLE001 — SystemExit incluso: e' un dato
            if isinstance(problema, KeyboardInterrupt):
                raise
            return Reading.unavailable("grafo", SORGENTE, f"{type(problema).__name__}: {problema}")
        durata = time.monotonic() - inizio
        return Reading.ok("grafo", _indicizza(grafo, report), SORGENTE, unit="pagine",
                          label="Grafo della conoscenza", costruito_in_s=round(durata, 3))

    def _costruisci_e_conserva(self, richiesta: float, forza: bool) -> Reading:
        with self._build_lock:
            with self._lock:
                ultima = self._lettura
            if ultima is not None and self._avviata_a is not None and self._avviata_a >= richiesta:
                return ultima          # una costruzione partita dopo la richiesta: la riusa
            if ultima is not None and not forza:
                return ultima
            ora = time.monotonic()
            firma = impronta(self.root)
            self._avviata_a = ora
            lettura = self._costruisci()
            with self._lock:
                self._lettura, self._impronta, self._controllata_a = lettura, firma, ora
            return lettura

    def _sfondo(self) -> None:
        """Controllo dell'impronta e, se e' cambiata, ricostruzione: fuori dalla richiesta."""
        try:
            with self._build_lock:
                with self._lock:
                    visto = self._impronta
                ora = time.monotonic()
                firma = impronta(self.root)
                if firma == visto:
                    return
                self._avviata_a = ora
                lettura = self._costruisci()
                with self._lock:
                    self._lettura, self._impronta = lettura, firma
        finally:
            with self._lock:
                self._in_sfondo = False

    def attendi_sfondo(self, timeout: "float | None" = None) -> bool:
        """Attende la fine del controllo/ricostruzione in corso (per i test e per chi vuole il
        grafo aggiornato). True se non resta nulla in corso."""
        t = self._thread
        if t is not None:
            t.join(timeout)
        return not self._in_sfondo

    def leggi(self, forza: bool = False) -> Reading:
        """`forza=True`: costruisce sempre, in modo sincrono, e conserva l'esito. Una forzatura
        riusa la costruzione in corso solo se e' **iniziata dopo** la richiesta (ha visto i file
        com'erano al momento della forzatura): chi forza ha probabilmente appena cambiato un file.
        Senza forza: si serve il grafo conservato; se l'impronta e' cambiata si avvia (una sola)
        ricostruzione in thread e si continua a servire il vecchio fino a costruzione finita."""
        richiesta = time.monotonic()
        if forza:
            return self._costruisci_e_conserva(richiesta, True)
        with self._lock:
            ultima = self._lettura
        if ultima is None:
            return self._costruisci_e_conserva(richiesta, False)
        if not ultima.available:
            if ultima.age_seconds() >= RETRY_SECONDS:
                return self._costruisci_e_conserva(richiesta, True)
            return ultima
        with self._lock:
            if self._in_sfondo or richiesta - self._controllata_a < self.refresh_seconds:
                return self._lettura
            self._controllata_a = richiesta
            self._in_sfondo = True
            self._thread = threading.Thread(target=self._sfondo, name="grafo-controllo", daemon=True)
            self._thread.start()
            return self._lettura

    # -- risposte ---------------------------------------------------------------------
    def _base(self, lettura: Reading) -> dict:
        base = {"fonte": lettura.source, "letto_da_s": round(lettura.age_seconds(), 1)}
        if lettura.available:
            base.update(osservabile=True, costruito_in_s=lettura.detail.get("costruito_in_s"))
        else:
            base.update(osservabile=False, ragione=lettura.reason)
        return base

    def cerca(self, q: str, forza: bool = False, da: int = 0, limite: "int | None" = None) -> dict:
        """Ricerca per id, titolo o id kanban. **Senza tetto**: senza `limite` restituisce tutti i
        risultati. Con `limite` (e `da`) la pagina e' dichiarata: `totale` e' sempre il numero dei
        trovati, `restituiti` quelli di questa pagina, `troncato` dice se ne restano fuori."""
        lettura = self.leggi(forza)
        risposta = self._base(lettura)
        risposta["q"] = q
        if not lettura.available:
            return risposta
        ago = q.strip().lower()
        trovati = []
        if ago:
            for nodo in lettura.value["nodi"].values():
                chiavi = (nodo["id"].lower(), (nodo.get("titolo") or "").lower(),
                          (nodo.get("kanban_id") or "").lower())
                if any(ago in k for k in chiavi):
                    esatto = ago in (chiavi[2], chiavi[1], chiavi[0])
                    trovati.append((0 if esatto else 1, nodo["id"], nodo))
        trovati.sort(key=lambda t: (t[0], t[1]))
        pagina, fine = _finestra(len(trovati), da, limite)
        risposta["risultati"] = [_nodo_breve(n) for _, _, n in trovati[da:fine]]
        risposta.update(totale=len(trovati), da=da, limite=limite, restituiti=len(risposta["risultati"]),
                        troncato=fine < len(trovati))
        return risposta

    def mappa(self, forza: bool = False) -> dict:
        """Mappa dell'intero corpus della wiki: tutte le pagine, tutti i collegamenti fra pagine.
        La proiezione si ricalcola solo quando cambia la lettura del grafo (stessa invalidazione:
        impronta o `forza`)."""
        lettura = self.leggi(forza)
        risposta = self._base(lettura)
        if not lettura.available:
            return risposta
        with self._lock:
            if self._mappa is None or self._mappa[0] is not lettura:
                self._mappa = (lettura, _proietta_mappa(lettura.value))
            proiezione = self._mappa[1]
        risposta.update(proiezione)
        risposta["letto_il"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(lettura.observed_at))
        return risposta

    def citazioni(self, ident: str, forza: bool = False, da: int = 0, limite: "int | None" = None) -> dict:
        """«Cosa cita» (`cita`, archi in uscita) e «Chi la cita» (`citata_da`, archi in ingresso) di
        un nodo, a un passo, **complete**; ciascuna lista ha il proprio `totale`/`troncato`."""
        lettura = self.leggi(forza)
        risposta = self._base(lettura)
        risposta.update(id=ident, da=da, limite=limite)
        if not lettura.available:
            return risposta
        indice = lettura.value
        nodo = indice["nodi"].get(ident)
        if nodo is None:
            risposta["nodo_trovato"] = False
            return risposta
        risposta["nodo_trovato"], risposta["nodo"] = True, _nodo_breve(nodo)
        for chiave, entrante in (("cita", False), ("citata_da", True)):
            righe = _vicini(indice, ident, 1, entrante=entrante)
            _, fine = _finestra(len(righe), da, limite)
            risposta[chiave] = {"righe": righe[da:fine], "totale": len(righe),
                                "restituite": len(righe[da:fine]), "troncato": fine < len(righe)}
        return risposta

    def nodo(self, ident: str, hop: int, forza: bool = False) -> dict:
        """Vicini in ingresso e in uscita a `hop` passi. `nodo_trovato: false` se l'id non esiste."""
        lettura = self.leggi(forza)
        risposta = self._base(lettura)
        risposta["id"], risposta["hop"] = ident, hop
        if not lettura.available:
            return risposta
        indice = lettura.value
        nodo = indice["nodi"].get(ident)
        if nodo is None:
            risposta["nodo_trovato"] = False
            return risposta
        risposta["nodo_trovato"] = True
        risposta["nodo"] = _nodo_breve(nodo)
        ingresso = _vicini(indice, ident, hop, entrante=True)
        uscita = _vicini(indice, ident, hop, entrante=False)
        risposta["in_ingresso"], risposta["in_uscita"] = ingresso, uscita
        risposta["conteggi"] = {"in_ingresso": _conta(ingresso), "in_uscita": _conta(uscita)}
        risposta["avvertenza"] = ("fonte trovata: " + NOTA_FONTE_TROVATA)
        return risposta


# -- indice e attraversamento (funzioni pure) --------------------------------------------

def _indicizza(grafo: dict, report: dict) -> dict:
    nodi = {n["id"]: n for n in grafo["nodi"]}
    entranti, uscenti = {}, {}
    for a in grafo["archi"]:
        entranti.setdefault(a["target"], []).append(a)
        uscenti.setdefault(a["source"], []).append(a)
    # chi deve riparare un arco non risolto: gli stessi gruppi del report dello stadio 1
    gruppi = {g["file_citante"]: g for g in report.get("non_risolti", [])}
    return {"nodi": nodi, "entranti": entranti, "uscenti": uscenti, "gruppi": gruppi}


def _nodo_breve(nodo: dict) -> dict:
    return {"id": nodo["id"], "titolo": nodo.get("titolo") or nodo["id"], "tipo": nodo["tipo"],
            "sottotipo": nodo.get("tipo_kanban") or nodo.get("sezione") or "",
            "status": nodo.get("status") or ""}


def _riga(indice: dict, arco: dict, altro: str, passo: int, via_nodo) -> dict:
    """Una riga di tabella: `altro` e' il nodo all'altro capo dell'arco."""
    nodo = indice["nodi"].get(altro)
    base = _nodo_breve(nodo) if nodo else {"id": altro, "titolo": altro, "tipo": "fuori dal grafo",
                                           "sottotipo": "", "status": ""}
    risoluzione = arco["resolution"]
    riga = dict(base, passo=passo, origin=arco["origin"], resolution=risoluzione,
                risoluzione_testo=RISOLUZIONE_TESTO.get(risoluzione, str(risoluzione)),
                citazioni=arco["count"], via_nodo=via_nodo)
    if risoluzione == "resolved":
        riga["nota"] = NOTA_FONTE_TROVATA
    elif arco["origin"] == "declared":
        g = indice["gruppi"].get(arco["source"])
        if g:
            riga.update(area=g["area"], status_citante=g["status"], a_chi_spetta=g["a_chi_spetta"],
                        file_citante=g["file_citante"])
    return riga


def _vicini(indice: dict, ident: str, hop: int, entrante: bool) -> list:
    """Visita in ampiezza: ogni nodo compare una volta, al passo piu' corto. `via_nodo` e' il
    vicino a un passo attraverso cui si arriva a un nodo a due passi (None a un passo)."""
    visti = {ident}
    frontiera = [(ident, None)]  # (nodo, da quale nodo ci si e' arrivati)
    righe = []
    adiacenza = indice["entranti"] if entrante else indice["uscenti"]
    for passo in range(1, hop + 1):
        prossima = []
        for corrente, _ in frontiera:
            for arco in adiacenza.get(corrente, ()):
                altro = arco["source"] if entrante else arco["target"]
                if altro in visti:
                    continue
                visti.add(altro)
                righe.append(_riga(indice, arco, altro, passo, corrente if passo > 1 else None))
                prossima.append((altro, corrente))
        frontiera = prossima
    righe.sort(key=lambda r: (r["passo"], ORDINE_TIPO.get(r["tipo"], 9), r["sottotipo"], r["id"]))
    return righe


def _conta(righe: list) -> dict:
    per_origin, per_res = {}, {}
    for r in righe:
        per_origin[r["origin"]] = per_origin.get(r["origin"], 0) + 1
        if r["resolution"]:
            per_res[r["resolution"]] = per_res.get(r["resolution"], 0) + 1
    return {"totale": len(righe), "per_origin": per_origin, "per_resolution": per_res}


def _finestra(totale: int, da: int, limite: "int | None") -> tuple:
    """(da, fine) di una pagina dichiarata. Senza `limite` la finestra arriva in fondo."""
    da = max(0, da)
    return da, totale if limite is None else min(totale, da + max(0, limite))


def _proietta_mappa(indice: dict) -> dict:
    """Solo le pagine di `wiki/` e gli archi fra pagine. Gli archi verso nodi fuori dalla wiki
    (kanban, raw, commit) o non risolti non si disegnano: si contano in `non_disegnati`, mai in
    silenzio. `archi` e' `[indice_sorgente, indice_bersaglio, citazioni]` sull'elenco `nodi`."""
    pagine = sorted((n for n in indice["nodi"].values() if n["tipo"] == "wiki"), key=lambda n: n["id"])
    posto = {n["id"]: i for i, n in enumerate(pagine)}
    archi, verso_fuori, non_risolti, totale = [], 0, 0, 0
    for n in pagine:
        for a in indice["uscenti"].get(n["id"], ()):
            totale += 1
            if a["target"] in posto:
                archi.append([posto[n["id"]], posto[a["target"]], a["count"]])
            elif a["resolution"] in ("unresolved-path", "placeholder", "id-kanban"):
                non_risolti += 1
            else:
                verso_fuori += 1
    nodi = [{"id": n["id"], "titolo": n.get("titolo") or n["id"], "tipo": n.get("sezione") or "",
             "status": n.get("status") or ""} for n in pagine]
    tipi = {}
    for n in nodi:
        tipi[n["tipo"]] = tipi.get(n["tipo"], 0) + 1
    return {
        "nodi": nodi, "archi": archi,
        "conteggi": {"pagine": len(nodi), "collegamenti": len(archi), "tipi": tipi,
                     "non_disegnati": {"verso_fuori_dalla_wiki": verso_fuori, "non_risolti": non_risolti,
                                       "totale_uscenti_dalle_pagine": totale}},
        "forma": {"nodi": "{id, titolo, tipo (sezione di wiki/), status}",
                  "archi": "[indice sorgente, indice bersaglio, citazioni] sull'elenco delle pagine"},
        "flusso": "non fornito: i flussi vengono dalle sessioni, non dalla wiki (nessun attributo della pagina)",
    }
