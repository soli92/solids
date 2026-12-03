"""Sigillo e confronto per misurare l'estrattore: i candidati si sigillano prima del riferimento.

`sigilla` scrive i candidati con il loro SHA-256; `verifica` fallisce se cambiano dopo il sigillo;
`confronta` rifiuta di girare se il sigillo e' posteriore all'elenco umano (data dei file) e poi conta:
ritrovati/totale, candidati corrispondenti/totale, citazioni scartate.

Formati: candidati = JSON con elenco `candidati` (come lo stato dell'estrattore; `scartati` opzionale);
elenco umano = JSON elenco di {"id", "segmenti": [...]}. Un rilievo e' ritrovato se un candidato
condivide almeno un segmento.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class SigilloErrore(Exception):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def percorso_sigillo(candidati: Path) -> Path:
    return candidati.with_name(candidati.name + ".sha256")


def sigilla(candidati: str | Path) -> str:
    c = Path(candidati)
    h = _sha(c)
    percorso_sigillo(c).write_text(h + "\n", encoding="utf-8")
    return h


def verifica(candidati: str | Path) -> str:
    c = Path(candidati)
    s = percorso_sigillo(c)
    if not s.exists():
        raise SigilloErrore(f"nessun sigillo per {c}")
    atteso, trovato = s.read_text(encoding="utf-8").strip(), _sha(c)
    if atteso != trovato:
        raise SigilloErrore("i candidati sono cambiati dopo il sigillo")
    return trovato


def confronta(candidati: str | Path, elenco_umano: str | Path) -> dict:
    c, u = Path(candidati), Path(elenco_umano)
    verifica(c)
    if percorso_sigillo(c).stat().st_mtime_ns > u.stat().st_mtime_ns:
        raise SigilloErrore("il sigillo e' posteriore all'elenco umano: il confronto non vale")
    dati = json.loads(c.read_text(encoding="utf-8"))
    cands = dati["candidati"]
    umano = json.loads(u.read_text(encoding="utf-8"))
    seg_cand = [set(x["segmenti"]) for x in cands]
    seg_umani = [set(r["segmenti"]) for r in umano]
    ritrovati = sum(1 for r in seg_umani if any(r & s for s in seg_cand))
    corrisp = sum(1 for s in seg_cand if any(s & r for r in seg_umani))
    return {"ritrovati": ritrovati, "totale_umano": len(umano),
            "candidati_corrispondenti": corrisp, "totale_candidati": len(cands),
            "citazioni_scartate": len(dati.get("scartati", []))}
