"""Navigatore della review sulla plancia locale: l'azione la sceglie l'agente (modello finto) e la valida
`scegli_azione`; la grammatica fissa e' solo il ripiego dichiarato. Browser: Playwright (node).
Senza, il test e' un fallimento con FACTORY_STRICT_VISUAL=1, altrimenti uno skip dichiarato."""
from __future__ import annotations

import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "voice/review/naviga_prototipo.cjs"

ASSENTE = not (ROOT / "node_modules/playwright").is_dir() or shutil.which("node") is None
STRETTO = os.environ.get("FACTORY_STRICT_VISUAL", "").strip() == "1"


@pytest.fixture(autouse=True)
def _playwright_presente():
    if ASSENTE:
        if STRETTO:
            pytest.fail("FACTORY_STRICT_VISUAL=1: node o Playwright mancano (symlink a node_modules)",
                        pytrace=False)
        pytest.skip("[playwright-assente] serve node + Playwright")


def _porta() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def url():
    if ASSENTE:
        yield "http://127.0.0.1:1/"
        return
    porta = _porta()
    p = subprocess.Popen([sys.executable, "-m", "visual", "--force", "--port", str(porta)],
                         cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{porta}/"
    try:
        fine = time.monotonic() + 30
        while True:   # attesa del segnale: il server risponde
            try:
                urllib.request.urlopen(base, timeout=1).read()
                break
            except Exception:
                assert p.poll() is None, "il server della plancia e' uscito"
                assert time.monotonic() < fine, "il server non risponde"
        yield base
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()


# `claude` finto: legge frase ed elenco da stdin, registra le chiamate, sceglie il controllo di nome FINTO_NOME
# (o un id inventato se FINTO_NOME vale "@inventato").
FINTO = """#!/usr/bin/env python3
import json, os, sys
payload = json.loads(sys.stdin.read())
with open(os.environ["REGISTRO_FINTO"], "a") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "frase": payload["frase"],
                        "gia_eseguita": payload.get("gia_eseguita")}) + "\\n")
nome = os.environ["FINTO_NOME"]
if payload.get("gia_eseguita"):        # secondo passo dopo un cambio di settore: il settore era la cosa chiesta
    scelto = None
elif nome == "@inventato":
    scelto = "az-999"
else:
    scelto = next(a["id"] for a in payload["azioni"] if a["nome"] == nome)
print(json.dumps({"result": json.dumps({"id": scelto}), "total_cost_usd": 0.0}))
"""

RIGA = {"id": "S002", "inizio": "2026-11-25T10:00:00+00:00", "testo": "Prometeus, apri il grafo della wiki",
        "comando": "naviga", "effetto": "navigazione", "navigazione": {"vai": "grafo-wiki"}, "scartato": False}


class Navigatore:
    """Avvia il navigatore headless sulla plancia, gli passa una riga di trascrizione e raccoglie il log."""

    def __init__(self, tmp_path, url, claude, nome, extra=(), reale=True):
        self.registro = tmp_path / "registro.jsonl"
        self.trascrizione = tmp_path / "s.jsonl"
        self.trascrizione.write_text("")
        env = {k: v for k, v in os.environ.items() if k not in ("REVIEW_MODELLO_REALE", "REVIEW_NAV_CLAUDE_REALE")}
        env.update({"REGISTRO_FINTO": str(self.registro), "FINTO_NOME": nome})
        if reale:
            env["REVIEW_MODELLO_REALE"] = "1"
        self.p = subprocess.Popen(
            ["node", str(SCRIPT), "--trascrizione", str(self.trascrizione), "--base", url, "--headless",
             "--python", sys.executable, "--claude", str(claude), "--modello", "sonnet", *extra],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.righe: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: [self.righe.put(r.rstrip("\n")) for r in self.p.stdout], daemon=True).start()
        self.log: list[str] = []
        self.pronto = self.attendi(lambda r: "navigatore pronto" in r)

    def attendi(self, cond, tetto=60):
        fine = time.monotonic() + tetto
        while time.monotonic() < fine:
            try:
                r = self.righe.get(timeout=0.5)
            except queue.Empty:
                assert self.p.poll() is None, "il navigatore e' uscito:\n" + "\n".join(self.log)
                continue
            self.log.append(r)
            if cond(r):
                return r
        raise AssertionError("segnale non arrivato:\n" + "\n".join(self.log))

    def segmento(self, riga=RIGA):
        with open(self.trascrizione, "a") as f:
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")
        self.attendi(lambda r: r.startswith("   url "))     # il navigatore ha finito il comando
        return "\n".join(self.log)

    def esiti(self):
        f = Path(str(self.trascrizione) + ".esiti.jsonl")
        return [json.loads(r) for r in f.read_text().splitlines()] if f.exists() else []

    def chiudi(self):
        self.p.terminate()
        self.p.wait(10)

    def chiamate(self):
        return [json.loads(r) for r in self.registro.read_text().splitlines()] if self.registro.exists() else []


@pytest.fixture
def finto(tmp_path):
    exe = tmp_path / "claude"
    exe.write_text(FINTO)
    exe.chmod(0o755)
    return exe


def test_la_frase_la_sceglie_l_agente_e_l_effetto_e_osservato(tmp_path, url, finto):
    n = Navigatore(tmp_path, url, finto, "Grafo della wiki")
    try:
        log = n.segmento()
    finally:
        n.chiudi()
    c, secondo = n.chiamate()          # primo passo, poi il secondo dopo il cambio di settore (TSK-1235)
    assert c["gia_eseguita"] is None and secondo["gia_eseguita"] == "Grafo della wiki"
    assert c["frase"] == RIGA["testo"] and "--model" in c["argv"]
    assert not Path(c["cwd"]).resolve().is_relative_to(ROOT)
    assert "   agente: {" in log and '"effetto":"compartimento"' in log, log
    assert '"compartimento":"grafo-wiki"' in log, log
    assert "ripiego" not in log
    assert [(e["id"], e["esito"]) for e in n.esiti()] == [("S002", "eseguita")]   # TSK-1237: riuscita, muta


def test_un_id_inventato_dal_modello_non_si_esegue(tmp_path, url, finto):
    n = Navigatore(tmp_path, url, finto, "@inventato")
    try:
        log = n.segmento()
    finally:
        n.chiudi()
    assert len(n.chiamate()) == 1
    assert "nessun controllo" in log and "az-999" in log, log
    assert "   agente: {" not in log and "ripiego" not in log  # nessuna azione eseguita, nessun ripiego silenzioso
    assert "#grafo-wiki" not in log
    # TSK-1237 AC1: l'esito va all'ascolto sul canale locale, come categoria e senza il testo della richiesta
    (e,) = n.esiti()
    assert e["id"] == "S002" and e["esito"] == "nessuna_azione" and set(e) == {"id", "esito", "t"}


def test_agente_non_disponibile_ripiego_dichiarato_sulla_grammatica(tmp_path, url):
    n = Navigatore(tmp_path, url, tmp_path / "non-esiste", "Grafo della wiki")
    try:
        log = n.segmento()
    finally:
        n.chiudi()
    assert "agente non disponibile" in log
    assert "[ripiego: grammatica fissa]" in log, log
    assert "#grafo-wiki" in log, log                          # il ripiego esegue davvero la grammatica
    assert [e["esito"] for e in n.esiti()] == ["ripiego"]     # si vede: resta muto


def test_agente_non_disponibile_senza_ripiego_lo_dice_all_ascolto(tmp_path, url):
    n = Navigatore(tmp_path, url, tmp_path / "non-esiste", "Grafo della wiki")
    try:
        log = n.segmento({**RIGA, "testo": "Prometeus, fammi un caffe'", "frase_comando": "fammi un caffe'",
                          "navigazione": None})
    finally:
        n.chiudi()
    assert "nessun ripiego" in log, log
    (e,) = n.esiti()
    assert e["esito"] == "agente_non_disponibile" and "caffe" not in json.dumps(e)


def test_senza_agente_dichiarato_usa_solo_la_grammatica(tmp_path, url, finto):
    n = Navigatore(tmp_path, url, finto, "Grafo della wiki", extra=("--senza-agente",))
    try:
        log = n.segmento()
    finally:
        n.chiudi()
    assert n.chiamate() == []
    assert "[ripiego: grammatica fissa]" in log


# TSK-1234: la riga «navigatore pronto» dice se l'agente c'e', prima di qualunque frase.
def test_pronto_dichiara_l_agente_disponibile(tmp_path, url, finto):
    n = Navigatore(tmp_path, url, finto, "Grafo della wiki")
    n.chiudi()
    assert "agente: sì (sonnet)" in n.pronto, n.pronto
    assert n.chiamate() == []                                  # la verifica non chiama il modello


@pytest.mark.parametrize("caso", ["senza-variabile", "eseguibile-assente", "senza-agente"])
def test_pronto_dichiara_l_agente_non_disponibile(tmp_path, url, finto, caso):
    claude, extra, reale = finto, (), True
    if caso == "senza-variabile":
        reale = False
    elif caso == "eseguibile-assente":
        claude = tmp_path / "non-esiste"
    else:
        extra = ("--senza-agente",)
    n = Navigatore(tmp_path, url, claude, "Grafo della wiki", extra=extra, reale=reale)
    n.chiudi()
    assert "agente: sì" not in n.pronto, n.pronto
    atteso = {"senza-variabile": "NON DISPONIBILE (chiamata reale spenta (manca REVIEW_MODELLO_REALE=1))",
              "eseguibile-assente": "NON DISPONIBILE (claude non eseguibile",
              "senza-agente": "agente: no (--senza-agente)"}[caso]
    assert atteso in n.pronto, n.pronto
    assert n.chiamate() == []


# --- TSK-1235: secondo passo dopo un cambio di settore ---------------------------------------------------
# `claude` finto in due passi: «vai al flusso» -> «Flusso degli agenti» (e null al secondo passo); la frase dei
# costi (S009 del verbale 22) -> «Panoramica»; col nome gia' eseguito -> il collegamento «Apri Stato dei dati»
# (il pannello dei costi non sta piu' nella Panoramica: i costi hanno il loro settore, vedi sotto).
FINTO_DUE_PASSI = """#!/usr/bin/env python3
import json, os, sys
p = json.loads(sys.stdin.read())
with open(os.environ["REGISTRO_FINTO"], "a") as f:
    f.write(json.dumps({"frase": p["frase"], "gia_eseguita": p.get("gia_eseguita"), "n": len(p["azioni"])}) + "\\n")
def per_nome(pezzo):
    return next(a["id"] for a in p["azioni"] if pezzo in a["nome"])
if "flusso" in p["frase"]:
    r = {"id": None} if p.get("gia_eseguita") else {"id": per_nome("Flusso degli agenti")}
elif p.get("gia_eseguita"):
    r = {"id": next(a["id"] for a in p["azioni"] if a["nome"] == "Apri Stato dei dati")}
else:
    r = {"id": next(a["id"] for a in p["azioni"] if a["nome"] == "Panoramica")}
print(json.dumps({"result": json.dumps(r), "total_cost_usd": 0.0}))
"""
S009 = "fammi vedere quanto stiamo spendendo per fare questa review"


def _riga(id_, frase):
    return {"id": id_, "inizio": "2026-11-26T11:05:00+00:00", "testo": "Prometeus, " + frase, "frase_comando": frase,
            "comando": "naviga", "effetto": "navigazione", "navigazione": None, "scartato": False}


def test_s009_da_flusso_due_passi_apre_il_costo_della_sessione(tmp_path, url):
    exe = tmp_path / "claude"
    exe.write_text(FINTO_DUE_PASSI)
    exe.chmod(0o755)
    n = Navigatore(tmp_path, url, exe, "-")
    try:
        n.segmento(_riga("S008", "vai al flusso degli agenti"))
        inizio = len(n.log)
        n.segmento(_riga("S009", S009))
        tratto = "\n".join(n.log[inizio:])                # solo le righe prodotte da S009
    finally:
        n.chiudi()
    ch = n.chiamate()
    assert [c["gia_eseguita"] for c in ch] == [None, "Flusso degli agenti", None, "Panoramica"], ch   # 2 + 2
    assert ch[3]["n"] > ch[2]["n"]                       # rilette le azioni della pagina nuova (settore di apertura)
    assert '   agente: {' in tratto and '"nome":"Panoramica"' in tratto and '"effetto":"compartimento"' in tratto, tratto
    secondo = [r for r in tratto.splitlines() if r.startswith("   agente, secondo passo: ")]
    assert len(secondo) == 1 and "Apri Stato dei dati" in secondo[0], tratto
    e = json.loads(secondo[0].split(": ", 1)[1])["effetto"]
    assert e["effetto"] not in ("nessuno", "non eseguita"), e            # il secondo passo si e' eseguito davvero
    assert "Agente: Panoramica → compartimento · poi Apri Stato dei dati" in tratto, tratto   # sottotitolo: due passi


# Il costo della sessione ha il suo settore (TSK-1249): la frase dei costi porta al settore «Costi» e il navigatore
# non ha bisogno di un secondo passo, perche' il settore e' la cosa chiesta.
FINTO_COSTI = """#!/usr/bin/env python3
import json, os, sys
p = json.loads(sys.stdin.read())
with open(os.environ["REGISTRO_FINTO"], "a") as f:
    f.write(json.dumps({"frase": p["frase"], "gia_eseguita": p.get("gia_eseguita"), "n": len(p["azioni"])}) + "\\n")
nome = "Flusso degli agenti" if "flusso" in p["frase"] else "Costi"
if p.get("gia_eseguita"):
    r = {"id": None}
else:
    r = {"id": next(a["id"] for a in p["azioni"] if a["nome"] == nome)}
print(json.dumps({"result": json.dumps(r), "total_cost_usd": 0.0}))
"""


def test_la_frase_dei_costi_porta_al_settore_costi(tmp_path, url):
    exe = tmp_path / "claude"
    exe.write_text(FINTO_COSTI)
    exe.chmod(0o755)
    n = Navigatore(tmp_path, url, exe, "-")
    try:
        n.segmento(_riga("S008", "vai al flusso degli agenti"))
        inizio = len(n.log)
        n.segmento(_riga("S009", S009))
        tratto = "\n".join(n.log[inizio:])
    finally:
        n.chiudi()
    assert any(c["frase"] == S009 for c in n.chiamate())
    # il nome esiste fra le azioni della pagina e l'esecuzione e' un cambio di settore
    assert '"nome":"Costi"' in tratto and '"effetto":"compartimento"' in tratto, tratto
    assert "Agente: Costi" in tratto, tratto


def test_vai_al_grafo_secondo_passo_chiesto_e_nessuna_seconda_azione(tmp_path, url, finto):
    """«vai al grafo»: il settore e' la cosa chiesta. Il secondo passo si chiede, l'agente risponde null e il
    sottotitolo lo dice; nessuna seconda azione eseguita."""
    n = Navigatore(tmp_path, url, finto, "Grafo della wiki")
    try:
        log = n.segmento()
    finally:
        n.chiudi()
    assert [c["gia_eseguita"] for c in n.chiamate()] == [None, "Grafo della wiki"]
    assert "secondo passo:" not in log and "· poi nessuna azione" in log, log
