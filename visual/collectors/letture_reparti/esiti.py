"""Reparto Qualita', forma «esiti»: gli esiti dei report di revisione e dell'ultimo lint, per gravita'.

Fonti, entrambe lette dal disco e mai scritte:

- `code_quality/reports/`: per ogni report un esito, il verdetto. Se esiste la versione `.json`
  si legge quella (campo `verdict`, `findings[].severity`); un `.md` senza gemello `.json` si
  legge cercando la riga del verdetto. Un report che non si riesce a leggere non abbatte gli
  altri: e' contato come malformato e dichiarato.
- `wiki/lint/AAAA-MM-GG-lint-report.md`: l'ultimo per data nel nome. I conteggi `errors` e
  `warnings` del frontmatter sono due esiti (errore, avviso); un livello a zero non e' una
  lettura. Il lint non scrive gli INFO nel frontmatter: non sono contati.

Mappatura della gravita', dichiarata qui e nel payload (`regola_gravita`):

- verdetto: reject -> errore, conditional -> avviso, pass -> info;
- lint: ERROR -> errore, WARNING -> avviso;
- severita' dei finding (solo conteggio in `dati`): high/critical -> errore, medium -> avviso,
  low/info -> info.

Nessun totale senza gravita': i conteggi sono sempre divisi per livello. Fonte assente o senza
nulla di leggibile: `non_osservabile` con la ragione, mai zero.
"""
from __future__ import annotations

import json
import pathlib
import re
import time
from datetime import datetime, timezone

REPARTO = "qualita"
FORMA = "esiti"
FONTE = "code_quality/reports/*.json|*.md + wiki/lint/*-lint-report.md"

GRAVITA = ("errore", "avviso", "info")
GRAVITA_VERDETTO = {"reject": "errore", "conditional": "avviso", "pass": "info"}
GRAVITA_LINT = {"errors": "errore", "warnings": "avviso"}
GRAVITA_FINDING = {"critical": "errore", "high": "errore", "medium": "avviso",
                   "low": "info", "info": "info"}
REGOLA_GRAVITA = ("verdetto CQRL: reject -> errore, conditional -> avviso, pass -> info; "
                  "lint: ERROR -> errore, WARNING -> avviso; "
                  "severità dei finding (solo conteggio): high -> errore, medium -> avviso, "
                  "low/info -> info")
#: Oltre questa eta' del dato piu' recente, gli esiti non sono piu' una misura di adesso.
DATO_STANTIO_DOPO = 14 * 24 * 3600

_REPORTS = pathlib.Path("code_quality") / "reports"
_LINT = pathlib.Path("wiki") / "lint"
_LINT_NOME = re.compile(r"^(\d{4}-\d{2}-\d{2})-lint-report\.md$")
_VERDETTO = "|".join(GRAVITA_VERDETTO)
_RIGA_VERDETTO = re.compile(rf"^\W*Verdict\W{{0,6}}({_VERDETTO})\b", re.I)
_SOLO_VERDETTO = re.compile(rf"^\W*({_VERDETTO})\b", re.I)
_INTESTAZIONE = re.compile(r"^\W*Verdict\W*$", re.I)
_DATA = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def _epoch(valore: str) -> float | None:
    try:
        d = datetime.fromisoformat(valore.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def _epoch_giorno(giorno: str) -> float | None:
    """Un giorno senza ora vale mezzanotte UTC: l'eta' e' approssimata al giorno."""
    return _epoch(giorno + "T00:00:00+00:00")


def _verdetto_md(testo: str) -> tuple[str, str] | None:
    """(verdetto, riga verbatim) dal markdown, o None. La riga del verdetto o, sotto
    un'intestazione «Verdict» da sola, la prima riga non vuota che comincia col verdetto."""
    righe = testo.splitlines()
    for i, riga in enumerate(righe):
        m = _RIGA_VERDETTO.match(riga)
        if m:
            return m.group(1).lower(), riga.strip()
        if _INTESTAZIONE.match(riga):
            for dopo in righe[i + 1:i + 4]:
                if dopo.strip():
                    m = _SOLO_VERDETTO.match(dopo)
                    if m:
                        return m.group(1).lower(), dopo.strip()
                    break
    return None


def _data_md(testo: str) -> float | None:
    for riga in testo.splitlines()[:12]:
        m = _DATA.search(riga)
        if m:
            return _epoch_giorno(m.group(1))
    return None


def _report_json(path: pathlib.Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError("radice non è un oggetto")
    verdetto = str(d.get("verdict", "")).strip().lower()
    if verdetto not in GRAVITA_VERDETTO:
        raise ValueError(f"verdetto assente o fuori scala: {d.get('verdict')!r}")
    testo = d.get("verdict_rationale")
    if not isinstance(testo, str) or not testo.strip():
        riassunto = d.get("summary")
        testo = riassunto.get("rationale") if isinstance(riassunto, dict) else None
    if not isinstance(testo, str) or not testo.strip():
        testo = str(d["verdict"])
    finding = {g: 0 for g in GRAVITA}
    for f in d.get("findings") or []:
        livello = GRAVITA_FINDING.get(str(f.get("severity", "")).lower()) if isinstance(f, dict) else None
        if livello:
            finding[livello] += 1
    quando = _epoch(d["generated_at"]) if isinstance(d.get("generated_at"), str) else None
    return {"verdetto": verdetto, "testo": testo.strip(), "data_at": quando, "finding": finding}


def _report_md(path: pathlib.Path) -> dict:
    testo = path.read_text(encoding="utf-8")
    trovato = _verdetto_md(testo)
    if trovato is None:
        raise ValueError("riga del verdetto non trovata")
    return {"verdetto": trovato[0], "testo": trovato[1], "data_at": _data_md(testo),
            "finding": None}


def _lettura(testo, fonte, gravita, quando, adesso, **campi) -> dict:
    return {"testo": testo, "agente": None, "fonte": fonte, "gravita": gravita,
            "data_at": quando,
            "eta_secondi": None if quando is None else round(max(0.0, adesso - quando), 1),
            **campi}


def _leggi_reports(root: pathlib.Path, adesso: float):
    """(letture, conteggio verdetti, conteggio finding, letti, malformati, cartella_presente)."""
    cartella = root / _REPORTS
    if not cartella.is_dir():
        return [], None, None, 0, [], False
    letture, verdetti, finding = [], {g: 0 for g in GRAVITA}, {g: 0 for g in GRAVITA}
    malformati, letti = [], 0
    per_nome: dict[str, pathlib.Path] = {}
    for p in sorted(cartella.iterdir()):
        if p.is_file() and p.suffix in (".json", ".md"):
            if p.stem not in per_nome or p.suffix == ".json":
                per_nome[p.stem] = p
    for stem, p in per_nome.items():
        rel = p.relative_to(root).as_posix()
        try:
            r = _report_json(p) if p.suffix == ".json" else _report_md(p)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            malformati.append({"fonte": rel, "ragione": str(exc)})
            continue
        letti += 1
        g = GRAVITA_VERDETTO[r["verdetto"]]
        verdetti[g] += 1
        if r["finding"]:
            for livello, n in r["finding"].items():
                finding[livello] += n
        letture.append(_lettura(r["testo"], rel, g, r["data_at"], adesso,
                                report=stem, verdetto=r["verdetto"]))
    return letture, verdetti, finding, letti, malformati, True


def _leggi_lint(root: pathlib.Path, adesso: float):
    """(letture, conteggio, ragione_se_non_leggibile) dell'ultimo report di lint."""
    cartella = root / _LINT
    if not cartella.is_dir():
        return [], None, f"{_LINT.as_posix()} assente"
    nomi = sorted(p.name for p in cartella.iterdir() if p.is_file() and _LINT_NOME.match(p.name))
    if not nomi:
        return [], None, f"nessun report di lint in {_LINT.as_posix()}"
    p = cartella / nomi[-1]
    rel = p.relative_to(root).as_posix()
    try:
        righe = p.read_text(encoding="utf-8").splitlines()
        if not righe or righe[0].strip() != "---":
            raise ValueError("frontmatter assente")
        fm: dict[str, tuple[str, str]] = {}
        for riga in righe[1:]:
            if riga.strip() == "---":
                break
            chiave, sep, valore = riga.partition(":")
            if sep:
                fm[chiave.strip()] = (chiave.strip() + ": " + valore.strip(), valore.strip())
        else:
            raise ValueError("frontmatter non chiuso")
        conteggio, letture = {}, []
        quando = _epoch_giorno(_LINT_NOME.match(p.name).group(1))
        for chiave, g in GRAVITA_LINT.items():
            if chiave not in fm:
                raise ValueError(f"campo {chiave} assente")
            riga_verbatim, valore = fm[chiave]
            n = int(valore)
            conteggio[g] = n
            if n:
                letture.append(_lettura(riga_verbatim, rel, g, quando, adesso, report=p.name))
        return letture, conteggio, None
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return [], None, f"{rel} illeggibile: {exc}"


def _chiuso(stato: str, ragione: str, data_at=None, adesso=None) -> dict:
    return {"reparto": REPARTO, "forma": FORMA, "fonte": FONTE, "stato": stato,
            "ragione": ragione, "data_at": data_at,
            "eta_secondi": None if data_at is None else round(max(0.0, adesso - data_at), 1),
            "letture": [], "dati": {}, "regola_gravita": REGOLA_GRAVITA}


def leggi(root: pathlib.Path) -> dict:
    """Esiti per gravita' di Qualita'. Non solleva mai: un guasto e' un dato."""
    adesso = time.time()
    try:
        root = pathlib.Path(root)
        letture, verdetti, finding, letti, malformati, presente = _leggi_reports(root, adesso)
        lett_lint, conteggio_lint, ragione_lint = _leggi_lint(root, adesso)
        letture += lett_lint
        if not letture and conteggio_lint is None and not letti:
            motivi = []
            if not presente:
                motivi.append(f"{_REPORTS.as_posix()} assente")
            elif malformati:
                motivi.append(f"{len(malformati)} report in {_REPORTS.as_posix()}, nessuno leggibile")
            else:
                motivi.append(f"{_REPORTS.as_posix()} senza report")
            motivi.append(ragione_lint)
            return _chiuso("non_osservabile", "; ".join(motivi))
        date = [l["data_at"] for l in letture if l["data_at"] is not None]
        recente = max(date) if date else None
        letture.sort(key=lambda l: (l["data_at"] is None, -(l["data_at"] or 0), l["fonte"]))
        dati = {
            "cqrl": {"verdetti": verdetti, "finding": finding, "report_letti": letti,
                     "report_malformati": len(malformati)} if presente else None,
            "lint": conteggio_lint,
            "malformati": malformati,
        }
        stantia = recente is not None and adesso - recente > DATO_STANTIO_DOPO
        ragione = None
        if stantia:
            ragione = (f"il dato più recente ha {round((adesso - recente) / 86400, 1)} giorni; "
                       f"soglia {DATO_STANTIO_DOPO // 86400}")
        parti = []
        if malformati:
            parti.append(f"{len(malformati)} report illeggibili, non contati")
        if ragione_lint:
            parti.append(f"lint: {ragione_lint}")
        if parti:
            ragione = "; ".join(([ragione] if ragione else []) + parti)
        return {"reparto": REPARTO, "forma": FORMA, "fonte": FONTE,
                "stato": "stantia" if stantia else "leggibile", "ragione": ragione,
                "data_at": recente,
                "eta_secondi": None if recente is None else round(max(0.0, adesso - recente), 1),
                "letture": letture, "dati": dati, "regola_gravita": REGOLA_GRAVITA}
    except Exception as exc:  # noqa: BLE001 - il contratto: un guasto e' un dato
        return _chiuso("non_osservabile", f"lettura fallita: {type(exc).__name__}: {exc}")
