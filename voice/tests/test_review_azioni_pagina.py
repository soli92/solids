"""Elenco delle azioni disponibili dall'albero di accessibilita' della plancia.

Il browser e' Playwright (node). Senza, il test e' un fallimento con FACTORY_STRICT_VISUAL=1,
altrimenti uno skip dichiarato.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "voice/review/azioni_pagina.cjs"
SCHEMA = ROOT / "voice/review/azioni.schema.json"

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
        yield "http://127.0.0.1:1/"   # i test escono prima, dalla fixture autouse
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
        except subprocess.TimeoutExpired:   # sotto carico il server non sempre esce in tempo
            p.kill()
            p.wait(10)


def elenca(url, prima=None, larghezza=1280, altezza=800):
    cmd = ["node", str(SCRIPT), "--url", url, "--larghezza", str(larghezza), "--altezza", str(altezza)]
    if prima:
        cmd += ["--prima", prima]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def coppie(out):
    return {(a["ruolo"], a["nome"]) for a in out["azioni"]}


def test_elenco_contiene_i_controlli_di_navigazione_veri(url):
    out = elenca(url)
    assert out["compartimento"] == "panoramica"
    assert out["vista"] == {"larghezza": 1280, "altezza": 800}
    c = coppie(out)
    for nome in ("Panoramica", "Grafo della wiki", "Flusso degli agenti", "Stato dei dati", "Reparti"):
        assert ("link", nome) in c, nome
    assert ("button", "Impostazioni") in c          # icona della barra (TSK-1252), sempre visibile
    schema = json.loads(SCHEMA.read_text())
    assert set(out) == set(schema["required"])
    # `dove` solo sui controlli del menu dei settori chiuso (TSK-1271), sempre con lo stesso valore.
    assert all(set(a) - {"dove"} == {"id", "ruolo", "nome"} for a in out["azioni"])
    assert {a.get("dove") for a in out["azioni"]} <= {None, "nel menu Settori"}


def test_menu_chiuso_e_aperto(url):
    """TSK-1271: a menu chiuso le voci dei settori sono nell'elenco, segnate, dopo «Settori»; a menu aperto no."""
    chiuso = elenca(url)["azioni"]
    nomi = [a["nome"] for a in chiuso]
    i = nomi.index("Settori")
    settori = ["Panoramica", "Grafo della wiki", "Flusso degli agenti", "Stato dei dati", "Reparti", "Costi"]
    assert nomi[i + 1:i + 1 + len(settori)] == settori, nomi[i:i + 8]
    assert all(a["dove"] == "nel menu Settori" for a in chiuso[i + 1:i + 1 + len(settori)])
    assert "dove" not in chiuso[i]
    assert "Chiudi i settori" not in nomi                    # a menu chiuso non ha senso
    aperto = elenca(url, "document.getElementById('nav-btn').click()")["azioni"]
    voci = {a["nome"]: a for a in aperto if a["nome"] in settori}
    assert set(voci) == set(settori) and not any("dove" in a for a in voci.values())


def test_non_legge_il_sorgente_della_pagina():
    src = SCRIPT.read_text()
    assert "visual/static" not in src and "readFileSync" not in src and "require('fs')" not in src


def test_la_dimensione_della_vista_e_quella_richiesta(url):
    assert elenca(url, larghezza=900, altezza=700)["vista"] == {"larghezza": 900, "altezza": 700}


def test_mutazione_controllo_nascosto_sparisce(url):
    prima = elenca(url)
    assert ("link", "Reparti") in coppie(prima)          # guardia: prima e' presente
    dopo = elenca(url, "document.querySelector('a[data-nav=reparti]').style.display='none'")
    assert ("link", "Reparti") not in coppie(dopo)
    assert ("link", "Stato dei dati") in coppie(dopo)    # il resto resta


def test_mutazione_details_chiuso_non_porta_i_figli(url):
    iniezione = ("const d=document.createElement('details');d.id='prova-det';"
                 "d.innerHTML='<summary>Sezione prova</summary><button>Figlio prova</button>';"
                 "document.body.appendChild(d);%s")
    chiuso = elenca(url, iniezione % "")
    assert ("button", "Figlio prova") not in coppie(chiuso)
    aperto = elenca(url, iniezione % "d.open=true;")     # guardia: aperto, il figlio c'e'
    assert ("button", "Figlio prova") in coppie(aperto)


SCRIPT_ID = r"""
const { chromium } = require(process.cwd() + '/node_modules/playwright');
const { apri, elenca } = require(process.cwd() + '/voice/review/azioni_pagina.cjs');
(async () => {
  const b = await chromium.launch({ headless: true });
  const p = await apri(b, process.argv[1]);
  const a = await elenca(p);
  await p.evaluate(() => { document.getElementById('ricarica').textContent = 'Aggiorna 99 nuove'; });
  const c = await elenca(p);
  console.log(JSON.stringify({ a, c })); await b.close();
})();
"""


def test_id_stabili_per_la_sessione_e_non_derivati_dal_testo(url):
    r = subprocess.run(["node", "-e", SCRIPT_ID, url], cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    id_a = {x["nome"]: x["id"] for x in d["a"]["azioni"]}
    id_c = {x["nome"]: x["id"] for x in d["c"]["azioni"]}
    assert "Aggiorna adesso" in id_a and "Aggiorna 99 nuove" in id_c   # guardia: il nome e' cambiato
    assert id_a["Aggiorna adesso"] == id_c["Aggiorna 99 nuove"]
    assert id_a["Reparti"] == id_c["Reparti"]
    ids = [x["id"] for x in d["a"]["azioni"]]
    assert len(ids) == len(set(ids))
    assert all(x["id"].startswith("az-") and x["nome"] not in x["id"] for x in d["a"]["azioni"])
