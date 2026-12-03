#!/usr/bin/env python3
"""wiki_correct.py — porta un fatto corretto nella wiki (EP-127, US-477/US-478).

Un fatto superato compare in piu' pagine. Lo strumento classifica ogni file in cui compare il testo
superato e, solo dopo che il piano e' stato letto, lo applica:

  autorevole   la pagina indicata con --autorevole (mai dedotta): riceve il fatto nuovo con la fonte
  ripetizione  pagina viva di wiki/ che ripete il testo superato: riceve `<nuovo> ([[autorevole]])`
  storica      raw/, wiki/sources|incidents|decisions|query|lint/, wiki/log*.md, wiki/gaps.md, file con
               una data nel nome, status superseded|deprecated|done|archived: mai toccata
  esclusa      symlink, file illeggibili, wiki/index.md, wiki/purpose.md: mai toccata, sempre nel piano

Regola §7 r.7: le pagine `draft` si correggono nel corpo; ogni altro stato (review, approved, stati
fuori terna) riceve solo la sezione `## Aggiornamenti (vYYYY-MM-DD)`, il corpo resta byte per byte.

Parti protette (mai sostituite): frontmatter, blocchi di codice, codice inline, [[wikilink]], target
dei link Markdown, URL, commenti HTML, citazioni [^...], occorrenze gia' contenute nel testo nuovo.

Piano di default (§7 r.6): nessuna scrittura, stampa un token. `--applica <token>` riesegue il piano e
scrive solo se il token coincide e nessun file e' cambiato dalla lettura (CAS SHA-256), con scrittura
atomica (temporaneo + fsync + os.replace) e una voce `correct` in coda a wiki/log.md.
Non committa, non pusha, non mette lock: una scrittura concorrente e' un conflitto rilevato (exit 2).
Capability core, senza flag (decisione del maintainer 2026-12-02): e' sempre disponibile su invocazione
esplicita, e il gate e' il piano letto, legato all'applicazione dal token.

Uso:
  python3 tools/wiki/wiki_correct.py --superato "16 GiB" --nuovo "32 GiB" \\
      --autorevole wiki/concepts/limiti.md --fonte raw/nota.md            # piano
  python3 tools/wiki/wiki_correct.py ... --applica <token>                 # applicazione
  opzioni: --json, --root <factory>, --oggi YYYY-MM-DD, --max-occorrenze N
Exit: 0 piano prodotto o applicato; 1 rifiuto di validazione; 2 token non valido,
conflitto o errore di I/O. Solo stdlib.
"""
from __future__ import annotations

import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIN_LEN = 4
MAX_OCCORRENZE = 10
STATI_STORICI = {"superseded", "deprecated", "done", "archived"}
DIR_STORICHE = ("wiki/sources/", "wiki/incidents/", "wiki/decisions/", "wiki/query/", "wiki/lint/")
ESCLUSE = {"wiki/index.md": "catalogo di navigazione: lo aggiorna il wiki-keeper",
           "wiki/purpose.md": "unico autore il maintainer (PATTERN §34)"}
DATA_NEL_NOME = re.compile(r"\d{4}-\d{2}-\d{2}|\(\d{4}-\d{2}\)")
FRONTMATTER = re.compile(r"\A---[ \t]*\n.*?\n---[ \t]*\n", re.S)
PROTETTE = [
    re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", re.S | re.M),  # blocchi di codice
    re.compile(r"<!--.*?-->", re.S),                                  # commenti HTML
    re.compile(r"`[^`\n]+`"),                                         # codice inline
    re.compile(r"\[\[[^\]\n]+\]\]"),                                  # wikilink
    re.compile(r"\[\^[^\]\n]+\]"),                                    # citazioni e note
    re.compile(r"\]\([^)\n]*\)"),                                     # target dei link Markdown
    re.compile(r"https?://[^\s)>\]]+"),                               # URL
]


class Rifiuto(Exception):
    """Validazione fallita: exit 1."""


class Conflitto(Exception):
    """Token non valido, file cambiato o I/O: exit 2."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dividi(testo: str) -> tuple[str, str]:
    m = FRONTMATTER.match(testo)
    return (m.group(0), testo[m.end():]) if m else ("", testo)


def campo(fm: str, nome: str) -> str | None:
    m = re.search(r"^%s:[ \t]*(.*)$" % re.escape(nome), fm, re.M)
    if not m:
        return None
    v = m.group(1).strip()
    if v[:1] in "\"'":
        fine = v.find(v[0], 1)
        return v[1:fine] if fine > 0 else v[1:]
    return v.split(" #", 1)[0].strip()


def classe_storica(rel: str, fm: str) -> str | None:
    if rel.startswith("raw/"):
        return "fonte grezza (raw/, §7 r.1)"
    for d in DIR_STORICHE:
        if rel.startswith(d):
            return "cartella storica (%s)" % d.rstrip("/")
    nome = rel.rsplit("/", 1)[-1]
    if rel == "wiki/gaps.md" or re.match(r"wiki/log.*\.md$", rel):
        return "registro append-only (§7 r.5)"
    if DATA_NEL_NOME.search(nome):
        return "data nel nome del file"
    stato = (campo(fm, "status") or "").lower()
    if stato in STATI_STORICI:
        return "status: %s" % stato
    return None


def intervalli_protetti(corpo: str, nuovo: str) -> list[tuple[int, int]]:
    spans = [m.span() for rx in PROTETTE for m in rx.finditer(corpo)]
    spans += [m.span() for m in re.finditer(re.escape(nuovo), corpo)]
    return spans


def occorrenze(corpo: str, superato: str, nuovo: str) -> tuple[list[tuple[int, int]], int]:
    """(occorrenze sostituibili, occorrenze dentro parti protette)."""
    pre = r"(?<!\w)" if re.match(r"\w", superato) else ""
    post = r"(?!\w)" if re.search(r"\w$", superato) else ""
    rx = re.compile(pre + re.escape(superato) + post)
    protetti = intervalli_protetti(corpo, nuovo)
    libere, protette = [], 0
    for m in rx.finditer(corpo):
        a, b = m.span()
        if any(a < pb and b > pa for pa, pb in protetti):
            protette += 1
        else:
            libere.append((a, b))
    return libere, protette


def sostituisci(corpo: str, spans: list[tuple[int, int]], testi: list[str]) -> str:
    out, last = [], 0
    for (a, b), t in zip(spans, testi):
        out.append(corpo[last:a])
        out.append(t)
        last = b
    out.append(corpo[last:])
    return "".join(out)


def aggiorna_updated(fm: str, oggi: str) -> str:
    if not fm:
        return fm
    if re.search(r"^updated:", fm, re.M):
        return re.sub(r"^updated:.*$", "updated: %s" % oggi, fm, count=1, flags=re.M)
    return fm.replace("\n---", "\nupdated: %s\n---" % oggi, 1) if fm.count("---") >= 2 else fm


def voce_aggiornamenti(corpo: str, voce: str, oggi: str) -> str:
    titolo = "## Aggiornamenti (v%s)" % oggi
    righe = corpo.split("\n")
    for i, r in enumerate(righe):
        if r.strip() == titolo:
            j = i + 1
            while j < len(righe) and not righe[j].startswith("## "):
                j += 1
            k = j
            while k > i + 1 and not righe[k - 1].strip():
                k -= 1
            righe.insert(k, voce)
            return "\n".join(righe)
    base = corpo.rstrip("\n")
    return "%s\n\n%s\n\n%s\n" % (base, titolo, voce)


def gia_corretta(corpo: str, superato: str, nuovo: str) -> bool:
    return ("«%s» → «%s»" % (superato, nuovo)) in corpo


def stem(rel: str) -> str:
    return rel.rsplit("/", 1)[-1][:-3] if rel.endswith(".md") else rel.rsplit("/", 1)[-1]


def candidati(root: Path) -> list[Path]:
    out = []
    for base in ("wiki", "raw"):
        d = root / base
        if d.is_dir():
            out += sorted(p for p in d.rglob("*.md"))
    return out


def piano(root: Path, superato: str, nuovo: str, autorevole: str, fonte: str, oggi: str,
          max_occ: int = MAX_OCCORRENZE) -> dict:
    if len(superato.strip()) < MIN_LEN:
        raise Rifiuto("--superato troppo corto (%d caratteri, minimo %d)" % (len(superato.strip()), MIN_LEN))
    if superato == nuovo:
        raise Rifiuto("--superato e --nuovo coincidono")
    if not fonte.strip():
        raise Rifiuto("--fonte vuota: un fatto corretto senza fonte e' un'ipotesi (§7 r.3)")
    aut_rel = autorevole.replace("\\", "/")
    if aut_rel.startswith("./"):
        aut_rel = aut_rel[2:]
    aut_path = root / aut_rel
    if not aut_rel.startswith("wiki/") or not aut_rel.endswith(".md"):
        raise Rifiuto("--autorevole deve essere una pagina .md dentro wiki/: %s" % aut_rel)
    if aut_path.is_symlink() or not aut_path.is_file():
        raise Rifiuto("--autorevole non esiste o e' un symlink: %s" % aut_rel)
    if aut_rel in ESCLUSE:
        raise Rifiuto("--autorevole e' esclusa: %s (%s)" % (aut_rel, ESCLUSE[aut_rel]))
    fm_aut, _ = dividi(aut_path.read_text(encoding="utf-8"))
    motivo = classe_storica(aut_rel, fm_aut)
    if motivo:
        raise Rifiuto("--autorevole e' una pagina storica: %s (%s)" % (aut_rel, motivo))

    voci = []
    for p in candidati(root):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            if rel == aut_rel:
                continue
            voci.append({"path": rel, "classe": "esclusa", "motivo": "symlink"})
            continue
        dati = p.read_bytes()
        try:
            testo = dati.decode("utf-8")
        except UnicodeDecodeError:
            voci.append({"path": rel, "classe": "esclusa", "motivo": "non UTF-8"})
            continue
        if superato not in testo and rel != aut_rel:
            continue
        fm, corpo = dividi(testo)
        libere, protette = occorrenze(corpo, superato, nuovo)
        if not libere and not protette and rel != aut_rel:
            continue  # solo dentro parole piu' lunghe (es. 116 GiB): non e' un'occorrenza
        voce = {"path": rel, "sha256": sha(dati), "occorrenze": len(libere), "protette": protette}
        if rel in ESCLUSE:
            voce.update(classe="esclusa", motivo=ESCLUSE[rel])
        elif rel == aut_rel:
            voce.update(classe="autorevole", motivo="indicata con --autorevole")
        else:
            motivo = classe_storica(rel, fm)
            if motivo:
                voce.update(classe="storica", motivo=motivo)
            elif not libere:
                voce.update(classe="esclusa", motivo="compare solo in parti protette")
            else:
                voce.update(classe="ripetizione", motivo="pagina viva che ripete il testo superato")
        if voce["classe"] in ("autorevole", "ripetizione"):
            if len(libere) > max_occ:
                raise Rifiuto("%s: %d occorrenze di --superato (massimo %d): testo troppo generico"
                              % (rel, len(libere), max_occ))
            stato = (campo(fm, "status") or "").lower()
            voce["stato"] = stato or "(assente)"
            nuovo_testo = _riscrivi(fm, corpo, libere, voce["classe"], stato, superato, nuovo,
                                    aut_rel, fonte, oggi)
            if nuovo_testo is None:
                voce["modo"] = "gia' corretta"
            else:
                voce["modo"] = "corpo" if (stato == "draft" and libere) else "aggiornamenti"
                voce["diff"] = "".join(difflib.unified_diff(
                    testo.splitlines(True), nuovo_testo.splitlines(True), "a/" + rel, "b/" + rel))
                voce["nuovo_sha256"] = sha(nuovo_testo.encode("utf-8"))
                voce["_nuovo_testo"] = nuovo_testo
        voci.append(voce)

    firma = json.dumps({"superato": superato, "nuovo": nuovo, "autorevole": aut_rel, "fonte": fonte,
                        "oggi": oggi,
                        "file": [[v["path"], v["classe"], v.get("sha256"), v.get("nuovo_sha256")] for v in voci]},
                       sort_keys=True, ensure_ascii=False)
    return {"superato": superato, "nuovo": nuovo, "autorevole": aut_rel, "fonte": fonte, "oggi": oggi,
            "voci": voci, "token": sha(firma.encode("utf-8"))[:16]}


def _riscrivi(fm, corpo, libere, classe, stato, superato, nuovo, aut_rel, fonte, oggi):
    if stato == "draft" and libere:
        if classe == "autorevole":
            testi = ["%s [^src: %s]" % (nuovo, fonte)] + [nuovo] * (len(libere) - 1)
        else:
            testi = ["%s ([[%s]])" % (nuovo, stem(aut_rel))] * len(libere)
        return aggiorna_updated(fm, oggi) + sostituisci(corpo, libere, testi)
    if gia_corretta(corpo, superato, nuovo) or (not libere and nuovo in corpo):
        return None
    if classe == "autorevole":
        voce = "- **Fatto corretto**: «%s» → «%s» [^src: %s]." % (superato, nuovo, fonte)
    else:
        voce = "- **Fatto corretto**: «%s» → «%s», vedi [[%s]]." % (superato, nuovo, stem(aut_rel))
    if stato != "draft":
        voce += " Corpo non riscritto (§7 r.7, status: %s)." % (stato or "assente")
    return aggiorna_updated(fm, oggi) + voce_aggiornamenti(corpo, voce, oggi)


def scrivi_atomico(path: Path, testo: str) -> None:
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(testo)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def voce_log(p: dict) -> str:
    def nomi(classe):
        return [v for v in p["voci"] if v["classe"] == classe]
    aut = nomi("autorevole")
    rip = [v for v in nomi("ripetizione") if v.get("_nuovo_testo") is not None]
    sto = nomi("storica")
    righe = ["", "## [%s] correct | «%s» → «%s»" % (p["oggi"], p["superato"], p["nuovo"]), "",
             "- **entry_type**: correct",
             "- **autorevole**: [[%s]] (modo: %s)" % (stem(p["autorevole"]), aut[0].get("modo") if aut else "-"),
             "- **ripetizioni**: %s" % (", ".join("[[%s]] (%s)" % (stem(v["path"]), v["modo"]) for v in rip) or "nessuna"),
             "- **storiche preservate**: %d%s" % (len(sto), (" (" + ", ".join(v["path"] for v in sto) + ")") if sto else ""),
             "- **fonte**: %s" % p["fonte"],
             "- **token**: %s" % p["token"], ""]
    return "\n".join(righe)


def applica(root: Path, p: dict, token: str) -> list[str]:
    if token != p["token"]:
        raise Conflitto("token non valido: il piano e' cambiato (atteso %s, ricevuto %s); rileggi il piano"
                        % (p["token"], token))
    da_scrivere = [v for v in p["voci"] if v.get("_nuovo_testo") is not None]
    for v in da_scrivere:
        if sha((root / v["path"]).read_bytes()) != v["sha256"]:
            raise Conflitto("%s cambiato dopo la lettura: nessun file scritto" % v["path"])
    log = root / "wiki" / "log.md"
    log_prima = log.read_bytes() if log.is_file() else b""
    for v in da_scrivere:
        scrivi_atomico(root / v["path"], v["_nuovo_testo"])
    if da_scrivere:
        if log.is_file() and sha(log.read_bytes()) != sha(log_prima):
            raise Conflitto("wiki/log.md cambiato durante l'applicazione: voce non scritta, file gia' aggiornati")
        testo = log_prima.decode("utf-8")
        scrivi_atomico(log, testo.rstrip("\n") + "\n" + voce_log(p))
    return [v["path"] for v in da_scrivere]


def stampa(p: dict) -> None:
    ordine = ["autorevole", "ripetizione", "storica", "esclusa"]
    print("Piano di correzione: «%s» → «%s»" % (p["superato"], p["nuovo"]))
    print("Fonte: %s" % p["fonte"])
    print()
    print("| Classe | File | Stato | Modo | Occ. | Protette | Motivo |")
    print("|---|---|---|---|---|---|---|")
    for c in ordine:
        for v in (v for v in p["voci"] if v["classe"] == c):
            print("| %s | %s | %s | %s | %s | %s | %s |" % (
                c, v["path"], v.get("stato", "-"), v.get("modo", "-"), v.get("occorrenze", "-"),
                v.get("protette", "-"), v["motivo"]))
    diffs = [v["diff"] for v in p["voci"] if v.get("diff")]
    if diffs:
        print()
        print("".join(diffs))
    n = sum(1 for v in p["voci"] if v.get("_nuovo_testo") is not None)
    print("File da scrivere: %d. Token: %s" % (n, p["token"]))
    if n:
        print("Per applicare, dopo aver letto il piano: --applica %s" % p["token"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Porta un fatto corretto nella wiki (EP-127).")
    ap.add_argument("--superato", required=True)
    ap.add_argument("--nuovo", required=True)
    ap.add_argument("--autorevole", required=True)
    ap.add_argument("--fonte", required=True)
    ap.add_argument("--applica", metavar="TOKEN")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--oggi", default=datetime.date.today().isoformat())
    ap.add_argument("--max-occorrenze", type=int, default=MAX_OCCORRENZE)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        p = piano(root, a.superato, a.nuovo, a.autorevole, a.fonte, a.oggi, a.max_occorrenze)
        scritti = applica(root, p, a.applica) if a.applica else None
    except Rifiuto as e:
        print("RIFIUTO: %s" % e, file=sys.stderr)
        return 1
    except (Conflitto, OSError) as e:
        print("CONFLITTO: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        out = {k: v for k, v in p.items() if k != "voci"}
        out["voci"] = [{k: v for k, v in x.items() if not k.startswith("_")} for x in p["voci"]]
        out["applicato"] = scritti is not None
        out["scritti"] = scritti or []
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif scritti is not None:
        print("Applicato: %d file scritti, voce `correct` in coda a wiki/log.md." % len(scritti))
        for s in scritti:
            print("  - %s" % s)
    else:
        stampa(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
