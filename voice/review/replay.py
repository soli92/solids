"""Replay della demo di review in ascolto continuo: classifica le richieste di navigazione non eseguite.

Rilegge le frasi-comando di una sessione registrata e le rimette nella `logica.py` di oggi, senza
microfono e senza modello. Non e' lo strumento della demo: e' un oracolo che dice, per ogni
richiesta, se oggi verrebbe eseguita e, se no, perche'.

Uso:
    python3 -m voice.review.replay --corpus voice/tests/fixtures/demo_2026_11_24_comandi.json --json

Classi di una richiesta non eseguita (la prima sonda che riesce decide):
- ``asr``: la stessa frase con la grafia corretta verrebbe eseguita;
- ``posizione``: il comando isolato, a inizio frase, verrebbe eseguito (la frase lo nasconde);
- ``vocabolario``: la richiesta detta con parole gia' note alla grammatica verrebbe eseguita;
- ``contesto-pagina``: neanche cosi': l'azione richiesta non esiste nella grammatica fissa.
"""
from __future__ import annotations

import argparse
import json
import sys

from voice.review import logica

# Sinonimi che una patch di solo vocabolario porterebbe a parole gia' note (verbi di navigazione,
# riempitivi, singolare di un compartimento). Nessuna nuova azione, nessuna nuova destinazione.
_PATCH_VERBI = {"imposta", "seleziona", "fai", "switch", "rinavica", "rinaviga", "cambia"}
_PATCH_RIEMPITIVI = {"vabbe"}
_PATCH_LESSICO = {"reparto": "reparti"}


def _esito(testo: str, in_review: bool) -> tuple[str | None, str | None, dict | None]:
    """(comando, parola chiave, navigazione) come li calcola l'ascolto, sul solo testo."""
    cmd, kw = logica.comando(testo) if testo else (None, None)
    nav = None
    if cmd == "naviga":
        nav = logica.navigazione(testo)
    if in_review and cmd is None and testo:
        nav = logica.navigazione_libera(testo)
        if nav:
            cmd = "naviga"
    return cmd, kw, nav


def _nav_libera(testo: str) -> dict | None:
    return _esito(testo, True)[2]


def _con_patch_vocabolario(testo: str) -> str:
    """La frase come la leggerebbe una grammatica con piu' vocabolario (stessa logica, parole mappate)."""
    parole = []
    for p in testo.split():
        n = logica._normalizza(p).strip()
        if n in _PATCH_RIEMPITIVI and not parole:
            continue
        parole.append("vai" if n in _PATCH_VERBI else _PATCH_LESSICO.get(n, p))
    return " ".join(parole)


def classifica(r: dict) -> dict:
    """Esito e classe di una richiesta: ogni sonda e' un comando sulla logica, non un giudizio."""
    intento = r["intento"]
    prove = {
        "frase": _nav_libera(r["frase"]),
        "corretta": _nav_libera(r["corretta"]),
        "clausola": _nav_libera(r["clausola"]),
        "equivalente": _nav_libera(r["equivalente"]),
    }
    if prove["frase"] == intento:
        classe = "eseguita"
    elif prove["corretta"] == intento:
        classe = "asr"
    elif prove["clausola"] == intento:
        classe = "posizione"
    elif prove["equivalente"] == intento:
        classe = "vocabolario"
    else:
        classe = "contesto-pagina"
    patch = _nav_libera(_con_patch_vocabolario(r["frase"]))
    return {"id": r["id"], "frase": r["frase"], "intento": intento, "classe": classe,
            "prove": prove, "patch_vocabolario_recupera": classe != "eseguita" and patch == intento,
            "confine": bool(r.get("confine"))}


def replay(corpus: dict) -> dict:
    """Riesegue il corpus in ordine, con lo stato di sessione come nell'ascolto."""
    in_review = False
    registro, richieste, chiusure, divergenze = [], [], [], []
    for r in corpus["segmenti"]:
        cmd, _kw, nav = _esito(r["frase"], in_review)
        interruttore = cmd == "review"
        if interruttore:
            cmd = "fine" if in_review else "inizio"
        if cmd == "inizio":
            effetto = "ignorato: sessione gia' aperta" if in_review else "sessione aperta"
            in_review = True
        elif cmd == "fine":
            effetto = "sessione chiusa" if in_review else "ignorato: nessuna sessione aperta"
            in_review = False
        elif cmd == "naviga":
            effetto = "navigazione"
        else:
            effetto = "ignorata: senza keyword" if in_review else "ignorata: fuori sessione"
        rec = r.get("registrato") or {}
        if rec and (rec.get("navigazione") or None) != (nav or None):
            divergenze.append({"id": r["id"], "registrato": rec.get("navigazione"), "replay": nav})
        registro.append({"id": r["id"], "tipo": r["tipo"], "effetto": effetto, "navigazione": nav})
        if r["tipo"] == "richiesta":
            richieste.append(classifica(r))
        elif r["tipo"] == "chiusura":
            con_kw = [logica.comando("Prometheus, " + t)[0] for t in (r["frase"], r["corretta"])]
            chiusure.append({"id": r["id"], "effetto": effetto, "asr": bool(r["asr"]),
                             "con_keyword_frase": con_kw[0], "con_keyword_corretta": con_kw[1]})
    classi: dict[str, int] = {}
    for q in richieste:
        classi[q["classe"]] = classi.get(q["classe"], 0) + 1
    fallite = [q for q in richieste if q["classe"] != "eseguita"]
    certe = [q for q in richieste if not q["confine"]]
    fallite_certe = [q for q in certe if q["classe"] != "eseguita"]
    return {
        "eseguite": [q["id"] for q in richieste if q["classe"] == "eseguita"],
        "richieste": len(richieste), "richieste_certe": len(certe),
        "classi": classi, "classi_certe": _conta(certe),
        "fallite": len(fallite), "recuperabili_con_vocabolario": sum(q["patch_vocabolario_recupera"] for q in fallite),
        "fallite_certe": len(fallite_certe),
        "recuperabili_con_vocabolario_certe": sum(q["patch_vocabolario_recupera"] for q in fallite_certe),
        "dettaglio": richieste, "chiusure": chiusure,
        "chiusure_ignorate_senza_keyword": sum(c["effetto"] == "ignorata: senza keyword" for c in chiusure),
        "chiusure_asr": sum(c["asr"] for c in chiusure),
        "divergenze_dal_registrato": divergenze, "registro": registro,
    }


def _conta(qs: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for q in qs:
        out[q["classe"]] = out.get(q["classe"], 0) + 1
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--json", action="store_true", help="esito completo in JSON")
    a = ap.parse_args(argv)
    with open(a.corpus, encoding="utf-8") as f:
        esito = replay(json.load(f))
    if a.json:
        print(json.dumps(esito, ensure_ascii=False, indent=1))
    else:
        print(f"eseguite {len(esito['eseguite'])}/{esito['richieste']}  classi {esito['classi']}")
        for q in esito["dettaglio"]:
            print(f"  {q['id']}  {q['classe']:<16} {q['frase']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
