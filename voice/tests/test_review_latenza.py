"""Riscontro «ricevuto» entro 300 ms e latenza per stadio, con il carico della macchina accanto.

Il browser e' Playwright (node). Senza, il test e' un fallimento con FACTORY_STRICT_VISUAL=1,
altrimenti uno skip dichiarato. Il riscontro si misura dal segnale (il sottotitolo che cambia).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "voice/review/riscontro.cjs"
ASSENTE = not (ROOT / "node_modules/playwright").is_dir() or shutil.which("node") is None
STRETTO = os.environ.get("FACTORY_STRICT_VISUAL", "").strip() == "1"


@pytest.fixture(autouse=True)
def _playwright_presente():
    if ASSENTE:
        if STRETTO:
            pytest.fail("FACTORY_STRICT_VISUAL=1: node o Playwright mancano (symlink a node_modules)",
                        pytrace=False)
        pytest.skip("[playwright-assente] serve node + Playwright")


def _node(*args: str) -> dict:
    p = subprocess.run(["node", str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_ricevuto_entro_300ms_dal_segnale():
    r = _node("--misura")
    print(f"\nricevuto in {r['ricevuto_ms']} ms (soglia {r['soglia_ms']}) | carico: {r['carico']['uptime']}")
    assert r["esito"] == "pass", r
    assert r["carico"]["uptime"] and len(r["carico"]["loadavg"]) == 3   # il carico e' accanto alla misura


@pytest.mark.parametrize("muta,atteso", [("ritardo", "fail"), ("assente", "non_osservato")])
def test_mutazione_rende_rosso_l_oracolo(muta, atteso):
    r = _node("--misura", f"--muta={muta}")
    print(f"\nmutazione {muta}: {r['esito']} ({r['ricevuto_ms']} ms)")
    assert r["esito"] == atteso, r
    assert r["esito"] != "pass"


def test_mutazione_sconosciuta_e_un_errore_non_un_lancio_pulito():
    p = subprocess.run(["node", str(SCRIPT), "--misura", "--muta=inesistente"], cwd=ROOT,
                       capture_output=True, text=True, timeout=30)
    assert p.returncode == 2 and "sconosciuta" in p.stderr


def test_latenze_separate_con_carico():
    riga = {"t_ricevuto": 100.0, "t_trascritto": 102.5, "t_scelto": 103.0, "t_eseguito": 103.4}
    r = _node("--latenze", json.dumps(riga))
    assert (r["trascrizione_s"], r["scelta_s"], r["esecuzione_s"]) == (2.5, 0.5, 0.4)
    assert r["carico"]["uptime"] and len(r["carico"]["loadavg"]) == 3
    print("\nlatenze:", r)


def test_senza_t_scelto_non_si_inventa_la_separazione():
    riga = {"t_ricevuto": 100.0, "t_trascritto": 102.5, "t_eseguito": 103.4}
    r = _node("--latenze", json.dumps(riga))
    assert r["trascrizione_s"] == 2.5 and r["scelta_s"] is None and r["esecuzione_s"] is None
    assert r["scelta_piu_esecuzione_s"] == 0.9 and "non_separabile" in r


def test_campo_mancante_e_null_non_zero():
    r = _node("--latenze", json.dumps({"t_ricevuto": 100.0}))
    assert r["trascrizione_s"] is None
