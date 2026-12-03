"""Reparto Governo, forma «soglia»: le regole di costo contro il costo misurato.

Il valore misurato e il verdetto (superata o no) sono quelli di
`tools/analytics/cost_alert.py check --json`, gli stessi del collettore `cost_alert`: qui non si
rifanno i conti. Il testo verbatim della regola e' il blocco della regola in
`analytics/alert-rules.yaml`, copiato com'e'.

Gravita' FISSA, decisa dal committente (2026-11-23): soglia superata = `avviso`, sotto soglia =
`info`. Non dipende dall'`action` della regola.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import time
from datetime import datetime

REPARTO = "governo"
FORMA = "soglia"
FONTE = "tools/analytics/cost_alert.py check --json + analytics/alert-rules.yaml"

# Come il collettore `cost_alert`: il controllo settimanale rilegge i transcript.
TIMEOUT = 15
#: Oltre questa eta' del verdetto (`generated_at`) la lettura e' «stantia».
STANTIA_DOPO = 15 * 60
REGOLA_GRAVITA = ("soglia di costo superata: avviso; sotto soglia: info "
                  "(committente, 2026-11-23); non derivata dall'action della regola")
UNITA = "USD"
PERIODO = {"session": "sessione", "daily": "giorno", "weekly": "settimana", "monthly": "mese"}


def _esito(root, stato, ragione, data_at=None, letture=None, dati=None) -> dict:
    return {
        "reparto": REPARTO, "forma": FORMA, "fonte": FONTE, "stato": stato, "ragione": ragione,
        "data_at": data_at,
        "eta_secondi": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
        "letture": letture or [], "dati": dati or {}, "regola_gravita": REGOLA_GRAVITA,
    }


def _blocchi_regole(testo: str) -> list[str]:
    """I blocchi `- period: ...` sotto `rules:`, verbatim (righe di commento escluse)."""
    out, cur, dentro = [], None, False
    for riga in testo.splitlines():
        if re.match(r"^rules:\s*$", riga):
            dentro = True
            continue
        if not dentro:
            continue
        if riga.startswith("  - "):
            if cur:
                out.append(cur)
            cur = [riga]
        elif cur is not None and riga.startswith("    ") and riga.strip():
            cur.append(riga)
        elif riga.strip() and not riga.startswith(" ") and not riga.startswith("#"):
            break
        elif cur is not None and (not riga.strip() or riga.lstrip().startswith("#")):
            if not riga.strip() or not riga.startswith("  "):
                if cur:
                    out.append(cur)
                    cur = None
    if cur:
        out.append(cur)
    return ["\n".join(b) for b in out]


def _testo_regola(blocchi: list[str], r: dict) -> str | None:
    per = re.compile(rf"period:\s*{re.escape(str(r.get('period')))}\b")
    soglia = r.get("threshold_usd")
    for b in blocchi:
        m = re.search(r"threshold_usd:\s*([0-9.]+)", b)
        if per.search(b) and m and soglia is not None and float(m.group(1)) == float(soglia):
            return b
    return None


def _epoch(iso) -> float | None:
    try:
        return datetime.fromisoformat(str(iso)).timestamp()
    except (ValueError, TypeError):
        return None


def leggi(root: pathlib.Path) -> dict:
    """Non solleva mai: un guasto e' un dato."""
    try:
        return _leggi(pathlib.Path(root))
    except Exception as exc:  # noqa: BLE001 — la lettura di dettaglio non deve rompere la plancia
        return _esito(root, "non_osservabile", f"lettura non riuscita: {type(exc).__name__}: {exc}")


def _leggi(root: pathlib.Path) -> dict:
    tool = root / "tools/analytics/cost_alert.py"
    if not tool.is_file():
        return _esito(root, "non_osservabile", "tools/analytics/cost_alert.py non presente")
    try:
        done = subprocess.run([sys.executable, str(tool), "check", "--json"],
                              capture_output=True, text=True, timeout=TIMEOUT, cwd=str(root),
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return _esito(root, "non_osservabile", f"cost_alert.py non ha risposto entro {TIMEOUT}s")
    try:
        v = json.loads((done.stdout or "").strip() or "{}")
        if not isinstance(v, dict):
            raise ValueError("non un oggetto")
    except (json.JSONDecodeError, ValueError):
        return _esito(root, "non_osservabile", "cost_alert.py non ha restituito JSON")
    if not v.get("enabled"):
        ragione = "analytics.cost_alert.enabled è false: capability spenta"
        # la nota del tool si accoda solo se aggiunge qualcosa: sul repo reale ripeteva la frase
        note = [str(n) for n in v.get("notes") or [] if "enabled" not in str(n)]
        if note:
            ragione += " (" + "; ".join(note) + ")"
        return _esito(root, "spenta", ragione)

    risultati = v.get("results")
    if not isinstance(risultati, list) or not risultati:
        return _esito(root, "non_osservabile", "cost_alert.py non ha valutato nessuna regola")

    quando = _epoch(v.get("generated_at"))
    try:
        rules_txt = (root / "analytics/alert-rules.yaml").read_text(encoding="utf-8")
        blocchi = _blocchi_regole(rules_txt)
    except OSError:
        blocchi = []
    fonte_regole = "analytics/alert-rules.yaml"
    eta = None if quando is None else round(max(0.0, time.time() - quando), 1)

    letture, dati = [], []
    for r in risultati:
        superata = bool(r.get("breached"))
        periodo = PERIODO.get(r.get("period"), str(r.get("period")))
        regola = _testo_regola(blocchi, r)
        misura = (f"{periodo}: {r['cost_usd']:.2f} {UNITA} su soglia {r['threshold_usd']:.2f} {UNITA}"
                  f" ({'superata' if superata else 'sotto soglia'})")
        testo = f"{regola}\n→ {misura}" if regola else misura
        letture.append({
            "testo": testo, "agente": None, "fonte": f"{FONTE}",
            "gravita": "avviso" if superata else "info", "data_at": quando, "eta_secondi": eta,
            "valore": r["cost_usd"], "soglia": r["threshold_usd"], "unita": UNITA,
            "periodo": r.get("period"), "superata": superata, "regola_fonte": fonte_regole,
            "regola_testo": regola, "action": r.get("action"),
        })
        dati.append({"valore": r["cost_usd"], "soglia": r["threshold_usd"], "unita": UNITA,
                     "periodo": r.get("period")})

    stato, ragione = "leggibile", None
    if eta is not None and eta > STANTIA_DOPO:
        stato, ragione = "stantia", f"verdetto di {int(eta // 60)} min fa (oltre {STANTIA_DOPO // 60} min)"
    return {**_esito(root, stato, ragione, quando, letture), "dati": {"regole": dati}}
