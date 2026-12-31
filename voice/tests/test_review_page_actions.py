"""List of the actions available from the accessibility tree of the dashboard.

The browser is Playwright (node). Without it the test is a failure with FACTORY_STRICT_VISUAL=1,
otherwise a declared skip.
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
SCRIPT = ROOT / "voice/review/page_actions.cjs"
SCHEMA = ROOT / "voice/review/azioni.schema.json"

ABSENT = not (ROOT / "node_modules/playwright").is_dir() or shutil.which("node") is None
STRICT = os.environ.get("FACTORY_STRICT_VISUAL", "").strip() == "1"


@pytest.fixture(autouse=True)
def _playwright_present():
    if ABSENT:
        if STRICT:
            pytest.fail("FACTORY_STRICT_VISUAL=1: node or Playwright missing (symlink to node_modules)",
                        pytrace=False)
        pytest.skip("[playwright-assente] node + Playwright needed")


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def url():
    if ABSENT:
        yield "http://127.0.0.1:1/"   # the tests exit earlier, from the autouse fixture
        return
    port = _port()
    p = subprocess.Popen([sys.executable, "-m", "visual", "--force", "--port", str(port)],
                         cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}/"
    try:
        deadline = time.monotonic() + 30
        while True:   # wait for the signal: the server answers
            try:
                urllib.request.urlopen(base, timeout=1).read()
                break
            except Exception:
                assert p.poll() is None, "the dashboard server exited"
                assert time.monotonic() < deadline, "the server does not answer"
        yield base
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:   # under load the server does not always exit in time
            p.kill()
            p.wait(10)


def list_actions(url, before=None, width=1280, height=800):
    cmd = ["node", str(SCRIPT), "--url", url, "--width", str(width), "--height", str(height)]
    if before:
        cmd += ["--before", before]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def pairs(out):
    return {(a["ruolo"], a["nome"]) for a in out["azioni"]}


def test_list_contains_the_real_navigation_controls(url):
    out = list_actions(url)
    assert out["compartimento"] == "panoramica"
    assert out["vista"] == {"larghezza": 1280, "altezza": 800}
    c = pairs(out)
    for name in ("Panoramica", "Grafo della wiki", "Flusso degli agenti", "Stato dei dati", "Reparti"):
        assert ("link", name) in c, name
    assert ("button", "Impostazioni") in c          # bar icon (TSK-1252), always visible
    schema = json.loads(SCHEMA.read_text())
    assert set(out) == set(schema["required"])
    # `dove` only on the controls of the closed sectors menu (TSK-1271), always with the same value.
    assert all(set(a) - {"dove"} == {"id", "ruolo", "nome"} for a in out["azioni"])
    assert {a.get("dove") for a in out["azioni"]} <= {None, "nel menu Settori"}


def test_does_not_read_the_page_source():
    src = SCRIPT.read_text()
    assert "visual/static" not in src and "readFileSync" not in src and "require('fs')" not in src


def test_the_view_size_is_the_requested_one(url):
    assert list_actions(url, width=900, height=700)["vista"] == {"larghezza": 900, "altezza": 700}


def test_mutation_hidden_control_disappears(url):
    before = list_actions(url)
    assert ("link", "Reparti") in pairs(before)          # guard: before it is present
    after = list_actions(url, "document.querySelector('a[data-nav=reparti]').style.display='none'")
    assert ("link", "Reparti") not in pairs(after)
    assert ("link", "Stato dei dati") in pairs(after)    # the rest stays


def test_mutation_closed_details_does_not_bring_the_children(url):
    injection = ("const d=document.createElement('details');d.id='prova-det';"
                 "d.innerHTML='<summary>Sezione prova</summary><button>Figlio prova</button>';"
                 "document.body.appendChild(d);%s")
    closed = list_actions(url, injection % "")
    assert ("button", "Figlio prova") not in pairs(closed)
    opened = list_actions(url, injection % "d.open=true;")     # guard: open, the child is there
    assert ("button", "Figlio prova") in pairs(opened)
