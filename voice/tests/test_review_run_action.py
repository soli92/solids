"""Runner of an action of the list: the effect is observed on the page, not assumed.

The browser is Playwright (node). Without it the test is a failure with FACTORY_STRICT_VISUAL=1,
otherwise a declared skip. The dashboard is the local one, served by `python -m visual`.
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
SCRIPT = ROOT / "voice/review/run_action.cjs"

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
        yield "http://127.0.0.1:1/"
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


# Steps: {"before": js} or {"find": [role, name(, 'prefix')], "action": {...}} or {"action": {...}}.
# With 'prefix' the name is compared by prefix (the cards of Reparti carry live data in the name).
# Every step with an action produces a result; for the steps with `find` the id is taken from the list.
DRIVER = r"""
const { chromium } = require(process.cwd() + '/node_modules/playwright');
const { openWindow, list, run } = require(process.cwd() + '/voice/review/run_action.cjs');
(async () => {
  const b = await chromium.launch({ headless: true });
  const p = await openWindow(b, process.argv[1]);
  const out = [];
  for (const s of JSON.parse(process.argv[2])) {
    if (s.before) { await p.evaluate(s.before); continue; }
    let act = { ...s.action };
    if (s.find) {
      const actions = (await list(p))['azioni'];
      const t = actions.find((a) => a['ruolo'] === s.find[0] &&
        (s.find[2] === 'prefix' ? a['nome'].startsWith(s.find[1]) : a['nome'] === s.find[1]));
      if (!t) { out.push({ not_found: s.find }); continue; }
      act.id = t.id;
    }
    const r = await run(p, act);
    r.page = await p.evaluate(() => ({ w: innerWidth, h: innerHeight, hash: location.hash,
      menu: (document.getElementById('nav-btn') || { getAttribute: () => null }).getAttribute('aria-expanded') }));
    out.push(r);
  }
  console.log(JSON.stringify(out)); await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def steps(url, *p):
    r = subprocess.run(["node", "-e", DRIVER, url, json.dumps(p)], cwd=ROOT,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ── TSK-1271: closed sectors menu (TSK-1248) ──────────────────────────────────────────────


def test_go_to_leads_to_another_section_and_says_so(url):
    [r] = steps(url, {"find": ["link", "Grafo della wiki"], "action": {"tipo": "vai-a"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "compartimento"
    assert e["compartimento"] == "grafo-wiki" and e["da"] == "panoramica"
    assert r["azione"]["tipo"] == "vai-a" and r["azione"]["id"].startswith("az-")


def test_activate_changes_the_page_state(url):
    [r] = steps(url, {"find": ["button", "Impostazioni"], "action": {"tipo": "attiva"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato", e
    assert e["cambiato"]


def test_write_modifies_the_field(url):
    # TSK-1253 (DECISIONI I7): the search sits in the «Tutti i comandi» accordion, closed on opening. Who
    # navigates by voice opens it from its summary (a control of the list), then writes in the field.
    opened, r = steps(url, {"find": ["button", "Mostra tutti i comandi", "prefix"], "action": {"tipo": "attiva"}},
                    {"find": ["searchbox", "Cerca un comando"],
                     "action": {"tipo": "scrivi", "testo": "help"}})
    assert "not_found" not in opened, opened
    assert opened["effetto_osservato"]["effetto"] == "stato", opened
    assert "not_found" not in r, r
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato" and "stati" in e["cambiato"], e


def test_scroll_effect_measured_on_the_scroll(url):
    [r] = steps(url, {"action": {"tipo": "scorri", "verso": "giu"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato" and "scroll" in e["cambiato"], e


def test_scroll_on_a_page_that_does_not_scroll_has_no_effect(url):
    frozen = ("const s=document.createElement('style');s.textContent='*{overflow:hidden !important}';"
             "document.head.appendChild(s);")
    [r] = steps(url, {"before": frozen}, {"action": {"tipo": "scorri", "verso": "giu"}})
    assert r["effetto_osservato"]["effetto"] == "nessuno"


# --- AC2: precondition guard and mutations -----------------------------------------------------


def test_mutation_neutralised_click_the_link_has_no_effect(url):
    """Same link as the positive test, but the click is intercepted: the click starts, the page does not."""
    block = ("document.querySelector('a[data-nav=grafo-wiki]').addEventListener('click',"
              "e=>{e.preventDefault();e.stopImmediatePropagation();},true);")
    [r] = steps(url, {"before": block},
                {"find": ["link", "Grafo della wiki"], "action": {"tipo": "vai-a"}})
    assert r["effetto_osservato"]["effetto"] == "nessuno"


def test_mutation_inert_element_not_run(url):
    injection = ("const b=document.createElement('button');b.textContent='Inerte';"
           "b.style.pointerEvents='none';document.body.appendChild(b);")
    [r] = steps(url, {"before": injection}, {"find": ["button", "Inerte"], "action": {"tipo": "attiva"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "non eseguita" and e["perche"]


def test_id_outside_the_list_not_run(url):
    [r] = steps(url, {"action": {"tipo": "attiva", "id": "az-9999"}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"
    assert "az-9999" in r["effetto_osservato"]["perche"]


def test_unknown_type_not_run(url):
    [r] = steps(url, {"action": {"tipo": "formatta-disco"}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"


# --- AC3: the page follows the window --------------------------------------------------------------

@pytest.mark.parametrize("width", [320, 375, 1280])
def test_resize_the_page_follows_the_window(url, width):
    # It starts from a width different from the requested one, so the change is real.
    start = 900 if width != 900 else 800
    r = steps(url,
              {"action": {"tipo": "ridimensiona", "larghezza": start, "altezza": 700}},
              {"action": {"tipo": "ridimensiona", "larghezza": width, "altezza": 700}})
    assert r[0]["page"]["w"] == start, r[0]
    assert r[1]["page"]["w"] == width, r[1]
    assert r[1]["effetto_osservato"]["effetto"] == "stato"
    assert "larghezza" in r[1]["effetto_osservato"]["cambiato"]


def test_resize_invalid_measures_not_run(url):
    [r] = steps(url, {"action": {"tipo": "ridimensiona", "larghezza": 0, "altezza": 700}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"


# --- TSK-1236: the detail of a card of Reparti is a measured effect ---------------------------------
# The card button declares `aria-controls="rc-det"`: the effect is the change of the title of the
# controlled region. Before TSK-1236 the same click came out as «nessuno» (verbale 22, T3).

def _departments(url):
    return url + "#reparti"


def test_department_card_opens_the_detail(url):
    r = steps(_departments(url),
              {"find": ["button", "Esercizio", "prefix"], "action": {"tipo": "attiva"}},
              {"find": ["button", "Conoscenza", "prefix"], "action": {"tipo": "attiva"}})
    e1, e2 = r[0]["effetto_osservato"], r[1]["effetto_osservato"]
    # TSK-1251 (DECISIONI Q2): the title of the detail is fixed, «Dettaglio del reparto», with the name of the department.
    d = "Dettaglio del reparto: "
    assert e1["effetto"] == "dettaglio" and e1["titolo"] == d + "Esercizio" and e1["compartimento"] == "reparti", e1
    assert e2 == {"effetto": "dettaglio", "titolo": d + "Conoscenza", "da": d + "Esercizio",
                  "compartimento": "reparti"}, e2


def test_card_already_shown_is_not_a_new_detail(url):
    r = steps(_departments(url),
              {"find": ["button", "Esercizio", "prefix"], "action": {"tipo": "attiva"}},
              {"find": ["button", "Esercizio", "prefix"], "action": {"tipo": "attiva"}})
    assert r[0]["effetto_osservato"]["effetto"] == "dettaglio"
    assert r[1]["effetto_osservato"]["effetto"] != "dettaglio", r[1]
