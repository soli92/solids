"""WER (word error rate) di una sessione di ascolto contro un testo di riferimento letto ad alta voce.

EP-117, US-450 AC4. Solo stdlib. L'audio non si salva per scelta (US-447 AC5): per questo la
misura usa un testo noto, letto da una persona, invece di una trascrizione umana dell'audio.

Uso:
    python3 -m voice.review.wer <trascrizione.jsonl> [--riferimento voice/review/testo_lettura_it.md]
        [--da S014] [--a S030]

Si confrontano solo i segmenti tenuti (`testo`), esclusi quelli che sono comandi con la parola
chiave. Normalizzazione: minuscole, senza accenti e punteggiatura, numeri lasciati come parole.
Il risultato riporta sostituzioni, cancellazioni e inserimenti, non solo la percentuale: un WER
fatto solo di inserimenti in coda (allucinazioni) e' un difetto diverso da uno di sostituzioni.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

RIF_DEFAULT = Path(__file__).with_name("testo_lettura_it.md")


def normalizza(testo: str) -> list[str]:
    s = unicodedata.normalize("NFKD", testo.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return s.split()


def allinea(rif: list[str], ipo: list[str]) -> dict:
    """Distanza di edit a livello di parola, con il conteggio per tipo di errore."""
    n, m = len(rif), len(ipo)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            costo = 0 if rif[i - 1] == ipo[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + costo)
    i, j, sost, canc, ins = n, m, [], [], []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (rif[i - 1] != ipo[j - 1]):
            if rif[i - 1] != ipo[j - 1]:
                sost.append((rif[i - 1], ipo[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            canc.append(rif[i - 1]); i -= 1
        else:
            ins.append(ipo[j - 1]); j -= 1
    errori = len(sost) + len(canc) + len(ins)
    return {"parole_riferimento": n, "parole_trascritte": m, "errori": errori,
            "wer": round(errori / n, 4) if n else None,
            "sostituzioni": sost[::-1], "cancellazioni": canc[::-1], "inserimenti": ins[::-1]}


def riferimento(path: Path) -> str:
    t = path.read_text(encoding="utf-8")
    a, b = t.index("<!-- RIFERIMENTO -->"), t.index("<!-- FINE -->")
    return t[a + len("<!-- RIFERIMENTO -->"):b]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("trascrizione")
    ap.add_argument("--riferimento", default=str(RIF_DEFAULT))
    ap.add_argument("--da", help="primo segmento incluso, es. S014")
    ap.add_argument("--a", help="ultimo segmento incluso")
    a = ap.parse_args(argv)
    segs = [json.loads(l) for l in open(a.trascrizione, encoding="utf-8") if l.strip()]
    num = lambda s: int(s[1:])
    if a.da:
        segs = [s for s in segs if num(s["id"]) >= num(a.da)]
    if a.a:
        segs = [s for s in segs if num(s["id"]) <= num(a.a)]
    usati = [s for s in segs if not s.get("comando") and s.get("testo")]
    ipotesi = " ".join(s["testo"] for s in usati)
    r = allinea(normalizza(riferimento(Path(a.riferimento))), normalizza(ipotesi))
    r["segmenti_usati"] = [s["id"] for s in usati]
    r["segmenti_esclusi"] = [s["id"] for s in segs if s not in usati]
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
