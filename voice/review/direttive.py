"""Direttive dei rilievi (conferma, riclassifica, scarta) eseguite dalla sessione.

Arrivano dalla plancia come testo (`/review-vocale <azione> <id> [classe=<A-D>] [motivo: <testo>]`,
costruito da `visual.catalogo.direttiva_rilievo`). La plancia non scrive: scrive questo modulo, e
solo sul gesto di una persona. Un candidato `proposto` non entra mai nel verbale.

- `conferma` / `riclassifica`: assegna il primo Cn libero in R2, segna lo stato locale e scrive in R2
  la PARAFRASI (mai la citazione verbatim), con id del segmento e ora.
- `scarta`: segna lo stato locale con il motivo; nel verbale non scrive nulla.
- Dopo ogni gesto, se nessun candidato resta da decidere e almeno uno e' confermato, la trascrizione
  si cancella (`cancella.cancella_se_confermata`).

Solo libreria standard: si lancia anche col Python di sistema.
    python3 -m voice.review.direttive "<direttiva>" --sessione <nome> --verbale <file.md> [--dir <cartella>]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from voice.config import DEFAULT_REVIEW_TRANSCRIPT_DIR
from voice.review import cancella, estrattore

COMANDO = "/review-vocale"
AZIONI = ("conferma", "riclassifica", "scarta")
CLASSI = estrattore.CLASSI
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
_RIGA_CN = re.compile(r"^\|\s*C(\d+)\s*\|")


class DirettivaRifiutata(ValueError):
    """La direttiva non si esegue: la ragione va detta alla persona. Nulla e' stato modificato."""


def _spazi(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def analizza(direttiva: str) -> dict:
    testo = _spazi(direttiva)
    motivo = None
    if "motivo:" in testo:
        testo, motivo = (x.strip() for x in testo.split("motivo:", 1))
    parti = testo.split()
    if len(parti) < 3 or parti[0] != COMANDO:
        raise DirettivaRifiutata(f"direttiva non riconosciuta: {direttiva!r}")
    azione, id_candidato, extra = parti[1], parti[2], parti[3:]
    if azione not in AZIONI:
        raise DirettivaRifiutata(f"azione sconosciuta: {azione!r}")
    if not _ID.fullmatch(id_candidato):
        raise DirettivaRifiutata(f"id del candidato non valido: {id_candidato!r}")
    classe = None
    for e in extra:
        if e.startswith("classe="):
            classe = e.split("=", 1)[1]
        else:
            raise DirettivaRifiutata(f"parametro non riconosciuto: {e!r}")
    if azione == "riclassifica" and classe not in CLASSI:
        raise DirettivaRifiutata(f"classe non ammessa (solo {'-'.join(CLASSI)}): {classe!r}")
    if azione != "riclassifica" and classe is not None:
        raise DirettivaRifiutata(f"{azione} non porta una classe")
    return {"azione": azione, "id": id_candidato, "classe": classe, "motivo": motivo or None}


def _sezione_r2(righe: list[str]) -> tuple[int, int]:
    """(indice dell'intestazione R2, indice della prima riga oltre la sezione)."""
    inizio = next((i for i, r in enumerate(righe) if re.match(r"##\s+R2\b", r)), None)
    if inizio is None:
        raise DirettivaRifiutata("il verbale non ha la sezione R2")
    fine = next((i for i in range(inizio + 1, len(righe)) if righe[i].startswith("#")), len(righe))
    return inizio, fine


def prossimo_cn(verbale: Path) -> str:
    righe = verbale.read_text(encoding="utf-8").splitlines()
    a, b = _sezione_r2(righe)
    usati = [int(m.group(1)) for r in righe[a:b] if (m := _RIGA_CN.match(r)) and "<" not in r]
    return f"C{max(usati, default=0) + 1}"


def scrivi_riga_r2(verbale: Path, cn: str, parafrasi: str, segmenti: list[str], ora: str, classe: str) -> None:
    """Aggiunge una riga alla tabella di R2 (sostituendo la riga segnaposto del modello, se c'e')."""
    righe = verbale.read_text(encoding="utf-8").splitlines()
    a, b = _sezione_r2(righe)
    tabella = [i for i in range(a, b) if righe[i].startswith("|")]
    if not tabella:
        raise DirettivaRifiutata("la sezione R2 del verbale non ha la tabella dei rilievi")
    nuova = f"| {cn} | {_spazi(parafrasi).replace('|', '/')} | {' '.join(segmenti)} · {ora} | {classe} | accolto |"
    ultimo = tabella[-1]
    if "<" in righe[ultimo]:          # riga segnaposto del modello
        righe[ultimo] = nuova
    else:
        righe.insert(ultimo + 1, nuova)
    verbale.write_text("\n".join(righe) + "\n", encoding="utf-8")


def esegui(direttiva: str, trascrizione: Path, verbale: Path) -> dict:
    """Esegue la direttiva. Solleva DirettivaRifiutata (nulla modificato) o ritorna l'esito."""
    d = analizza(direttiva)
    stato_p = estrattore.percorso_stato(trascrizione)
    if not stato_p.exists():
        raise DirettivaRifiutata("nessuno stato dei candidati per questa sessione")
    stato = estrattore.carica(stato_p)
    c = next((x for x in stato["candidati"] if x["id"] == d["id"]), None)
    if c is None:
        raise DirettivaRifiutata(f"nessun candidato {d['id']!r} nello stato: non ne invento uno")
    if c["stato"] != "proposto":
        raise DirettivaRifiutata(f"il candidato {d['id']} e' gia' {c['stato']}")
    esito = {"azione": d["azione"], "id": d["id"]}
    if d["azione"] == "scarta":
        if not d["motivo"]:
            raise DirettivaRifiutata("lo scarto vuole un motivo: chiedilo alla persona")
        estrattore.scarta(stato, d["id"], d["motivo"])
        esito["motivo"] = d["motivo"]
    else:
        classe = d["classe"] or c.get("classe_proposta")
        if classe not in CLASSI:
            raise DirettivaRifiutata("manca la classe: usa riclassifica con una classe A-D")
        parafrasi = c.get("testo", "")
        if not parafrasi.strip() or _spazi(c["citazione"]) in _spazi(parafrasi):
            raise DirettivaRifiutata("manca la parafrasi (o ripete la citazione verbatim): nel verbale non entra")
        cn = prossimo_cn(verbale)
        scrivi_riga_r2(verbale, cn, parafrasi, c["segmenti"], c.get("ora") or "", classe)   # prima il verbale
        estrattore.conferma(stato, d["id"], cn, d["classe"])
        esito.update(cn=cn, classe=classe, segmenti=c["segmenti"], ora=c.get("ora"))
    estrattore.salva(stato, stato_p)
    esito["cancellata"] = cancella.cancella_se_confermata(trascrizione)
    return esito


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m voice.review.direttive")
    ap.add_argument("direttiva", nargs="?")
    ap.add_argument("--sessione")
    ap.add_argument("--verbale")
    ap.add_argument("--dir", default=DEFAULT_REVIEW_TRANSCRIPT_DIR)
    ap.add_argument("--stato", action="store_true", help="elenca le sessioni con rilievi non confermati")
    a = ap.parse_args(argv)
    if a.stato:
        for nome in cancella.non_confermate(a.dir):
            print(nome)
        return 0
    if not (a.direttiva and a.sessione and a.verbale):
        ap.error("servono direttiva, --sessione e --verbale (oppure --stato)")
    try:
        t = cancella.trascrizione_di(a.sessione, a.dir)
        print(json.dumps(esegui(a.direttiva, t, Path(a.verbale)), ensure_ascii=False))
    except (DirettivaRifiutata, cancella.PercorsoFuoriCartellaError) as e:
        print(f"rifiutato: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
