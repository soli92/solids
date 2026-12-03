"""Rilascio, forma «gate»: i passi del gate di release, letti dalla skill che li dichiara.

I passi non sono scritti qui. Numero e testo vengono dalle intestazioni `## Step N — <testo>`
di `.claude/skills/release-validation-gate.md`; per ciascuno il modulo guarda le fonti che il
passo nomina (RUN-REPORT, GATE-REPORT, CHANGELOG) rispetto all'ultimo tag, e dichiara l'esito
con la parola: `fatto`, `mancante`, `non_osservabile`.

Il passo 2 (validazione dello schema dei RUN-REPORT) lo esegue la skill; questo modulo non lo
ricalcola e quindi lo dichiara `non_osservabile`, con la ragione. Per lo stesso motivo il
conteggio del passo 3 conta i RUN-REPORT con `pre_check_status: pass` e `review_status: pass`
senza aver validato lo schema: la ragione del passo lo dice.

Il modulo non scrive nulla: legge file e interroga git in sola lettura, con timeout.
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

REPARTO = "rilascio"
FORMA = "gate"
FONTE = ".claude/skills/release-validation-gate.md + validation/ + CHANGELOG.md + git tag"

#: Oltre questa eta' dell'ultimo dato del gate (rapporto del gate o, in sua assenza, ultimo
#: tag), la lettura e' «stantia». Costante dichiarata, non decisa dal committente.
STANTIO_DOPO = 30 * 24 * 3600
TIMEOUT_GIT = 5
#: Solo i tag di release (`vX.Y.Z`): un tag di lavoro non e' un gate.
TAG_DI_RELEASE = "v[0-9]*"
SKILL = ".claude/skills/release-validation-gate.md"
REGOLA_GRAVITA = ("esito mancante -> avviso; esito fatto -> info; esito non_osservabile -> avviso "
                  "(la scala errore/avviso/info del contratto non ha un livello fuori scala: "
                  "l'esito resta non_osservabile e non è mai info). Nessuna lettura è errore: "
                  "provvisoria, da confermare dal committente")
_GRAVITA = {"fatto": "info", "mancante": "avviso", "non_osservabile": "avviso"}
_STEP = re.compile(r"^## Step (\d+) — (.+?)\s*$", re.M)


def _risposta(stato: str, ragione: str | None, data_at: float | None = None,
              letture: list | None = None, dati: dict | None = None) -> dict:
    ok = stato in ("leggibile", "stantia")
    return {"reparto": REPARTO, "forma": FORMA, "fonte": FONTE, "stato": stato, "ragione": ragione,
            "data_at": data_at,
            "eta_secondi": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "letture": letture if ok and letture else [], "dati": dati if ok and dati else {},
            "regola_gravita": REGOLA_GRAVITA}


def _frontmatter(testo: str) -> dict:
    """Le coppie `chiave: valore` di primo livello del frontmatter, senza YAML."""
    m = re.match(r"---\s*\n(.*?)\n---", testo, re.S)
    out: dict = {}
    for riga in (m.group(1).splitlines() if m else []):
        c = re.match(r"([A-Za-z_]+):\s*(.*?)\s*$", riga)
        if c and c.group(2) not in (">-", ">", "|"):
            out[c.group(1)] = c.group(2).strip("'\"")
    return out


def _epoch(valore) -> float | None:
    """Epoch da `YYYY-MM-DD` o ISO-8601; `None` se non databile."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2}))?", str(valore or ""))
    if not m:
        return None
    import calendar
    a, me, g, h, mi, s = (int(x) if x else 0 for x in m.groups())
    try:
        return float(calendar.timegm((a, me, g, h, mi, s)))
    except (ValueError, OverflowError):
        return None


def _config_gate(testo: str) -> dict:
    """`release_governance.battle_test_gate`: `enabled`, `mode`, `min_run_reports`."""
    stato, out = 0, {}
    for riga in testo.splitlines():
        if not riga.strip() or riga.lstrip().startswith("#"):
            continue
        rientro = len(riga) - len(riga.lstrip())
        nome = riga.strip().split(":")[0]
        if stato == 0 and rientro == 0:
            stato = 1 if nome == "release_governance" else 0
        elif stato >= 1 and rientro == 0:
            break
        elif stato == 1 and rientro == 2 and nome == "battle_test_gate":
            stato = 2
        elif stato == 2 and rientro <= 2:
            stato = 1 if nome != "battle_test_gate" else 2
        elif stato == 2:
            c = re.match(r"\s+([a-z_]+):\s*([^#\n]*)", riga)
            if c:
                out[c.group(1)] = c.group(2).strip().strip("'\"")
    return out


def _git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                       timeout=TIMEOUT_GIT, check=True)
    return r.stdout.strip()


def _run_report(root: Path) -> list:
    """Tutti i RUN-REPORT presenti: `[(path, frontmatter)]`. Un file illeggibile solleva."""
    base = root / "validation" / "runs"
    if not base.is_dir():
        return []
    files = sorted(base.glob("RUN-REPORT*.md")) + sorted(base.glob("*/RUN-REPORT.md"))
    return [(f, _frontmatter(f.read_text(encoding="utf-8"))) for f in files]


def _passo(numero: int, testo: str, esito: str, ragione: str, fonte: str,
           data_at: float | None, eta_di: str = "dato") -> dict:
    return {"eta_di": eta_di, "testo": testo, "agente": None, "fonte": fonte, "gravita": _GRAVITA[esito],
            "data_at": data_at,
            "eta_secondi": None if data_at is None else round(max(0.0, time.time() - data_at), 1),
            "numero": numero, "esito": esito, "ragione": ragione}


def leggi(root: Path) -> dict:
    """Lettura del gate di release. Non solleva mai: un guasto e' un dato."""
    try:
        return _leggi(Path(root))
    except Exception as e:  # noqa: BLE001 - il contratto vieta di sollevare
        return _risposta("non_osservabile", f"lettura non riuscita: {type(e).__name__}: {e}")


def _leggi(root: Path) -> dict:
    cfg_path = root / "factory.config.yaml"
    try:
        cfg = _config_gate(cfg_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        return _risposta("non_osservabile", f"factory.config.yaml non leggibile: {e}")
    if cfg.get("enabled", "").lower() != "true":
        return _risposta("spenta", "release_governance.battle_test_gate.enabled non è true "
                                   "in factory.config.yaml")
    try:
        minimo = int(cfg.get("min_run_reports", ""))
    except ValueError:
        return _risposta("non_osservabile", "release_governance.battle_test_gate.min_run_reports "
                                            "assente o non numerico in factory.config.yaml")

    try:
        skill = (root / SKILL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return _risposta("non_osservabile", f"{SKILL} non leggibile: {e}")
    step = [(int(n), t) for n, t in _STEP.findall(skill)]
    if not step:
        return _risposta("non_osservabile", f"{SKILL} non dichiara passi `## Step N — ...`")

    try:
        tag = _git(root, "describe", "--tags", "--abbrev=0", "--match", TAG_DI_RELEASE)
        tag_at = float(_git(root, "log", "-1", "--format=%ct", tag))
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return _risposta("non_osservabile", f"ultimo tag non leggibile con git: {type(e).__name__}")

    esiti = {n: _esito(root, n, tag, minimo) for n, _ in step}
    letture = [_passo(n, t, *_datato(esiti[n], tag_at)) for n, t in step]

    gate_dir = root / "validation" / "release-gates" / tag
    bypass = None
    if (gate_dir / "BYPASS.md").is_file():
        fm = _frontmatter((gate_dir / "BYPASS.md").read_text(encoding="utf-8"))
        bypass = {"presente": True, "fonte": f"validation/release-gates/{tag}/BYPASS.md",
                  "motivo": fm.get("reason"), "adr": fm.get("adr"),
                  "data_at": _epoch(fm.get("bypassed_at"))}
    gate_at = None
    if (gate_dir / "GATE-REPORT.md").is_file():
        gate_at = _epoch(_frontmatter((gate_dir / "GATE-REPORT.md").read_text(
            encoding="utf-8")).get("generated_at"))
    data_at = gate_at if gate_at is not None else tag_at
    dati = {"tag": tag, "tag_data_at": tag_at, "min_run_reports": minimo,
            "mode": cfg.get("mode") or None, "bypass": bypass or {"presente": False},
            "passi": [{k: l[k] for k in ("numero", "testo", "esito", "fonte", "eta_secondi", "eta_di")}
                      for l in letture]}
    stantia = time.time() - data_at > STANTIO_DOPO
    return _risposta("stantia" if stantia else "leggibile",
                     f"ultimo dato del gate di {tag} più vecchio di {STANTIO_DOPO // 86400} giorni"
                     if stantia else None, data_at, letture, dati)


def _datato(esito: tuple, tag_at: float) -> tuple:
    """Aggiunge a un esito la data e dichiara DI CHE COSA e' l'eta': il dato letto o, se la
    fonte non porta una data propria, il tag che il passo riguarda (mai l'mtime del file:
    in un checkout e' l'ora del checkout)."""
    e, ragione, fonte, data_at = esito
    return (e, ragione, fonte, data_at, "dato") if data_at is not None \
        else (e, ragione, fonte, tag_at, "tag")


def _esito(root: Path, n: int, tag: str, minimo: int) -> tuple:
    """`(esito, ragione, fonte, data_at)` del passo `n` rispetto all'ultima versione taggata."""
    gate = f"validation/release-gates/{tag}"
    try:
        if n == 1 or n == 3:
            tutti = _run_report(root)
            mie = [(f, fm) for f, fm in tutti if fm.get("framework_version") == tag]
            fonte = "validation/runs/"
            date = [_epoch(fm.get("completed_at")) for _, fm in mie]
            data_at = max([d for d in date if d is not None], default=None)
            if n == 1:
                return (("fatto" if mie else "mancante"),
                        f"{len(mie)} RUN-REPORT con framework_version {tag}", fonte, data_at)
            validi = [1 for _, fm in mie if fm.get("pre_check_status") == "pass"
                      and fm.get("review_status") == "pass"]
            return (("fatto" if len(validi) >= minimo else "mancante"),
                    f"{len(validi)} su {minimo} RUN-REPORT con pre_check_status e review_status "
                    f"pass (schema non ricalcolato)", fonte, data_at)
        if n == 2:
            return ("non_osservabile", "la validazione dello schema la esegue la skill; "
                    "il pannello non la ricalcola", SKILL, None)
        if n == 4:
            p = root / gate / "GATE-REPORT.md"
            if not p.is_file():
                return ("mancante", f"{gate}/GATE-REPORT.md assente", gate + "/", None)
            fm = _frontmatter(p.read_text(encoding="utf-8"))
            return ("fatto", f"GATE-REPORT presente, verdict {fm.get('verdict') or 'non dichiarato'}",
                    f"{gate}/GATE-REPORT.md", _epoch(fm.get("generated_at")))
        if n == 5:
            testo = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            if re.search(rf"^## Validation evidence \({re.escape(tag)}\)", testo, re.M):
                return ("fatto", f"sezione «Validation evidence ({tag})» presente",
                        "CHANGELOG.md", None)
            return ("mancante", f"sezione «Validation evidence ({tag})» assente",
                    "CHANGELOG.md", None)
    except (OSError, UnicodeDecodeError) as e:
        return ("non_osservabile", f"fonte non leggibile: {type(e).__name__}", "validation/", None)
    return ("non_osservabile", "passo non previsto dal modulo: nessuna fonte da leggere",
            SKILL, None)
