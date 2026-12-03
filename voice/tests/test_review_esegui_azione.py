"""Esecutore di una azione dell'elenco: l'effetto e' osservato sulla pagina, non presunto.

Il browser e' Playwright (node). Senza, il test e' un fallimento con FACTORY_STRICT_VISUAL=1,
altrimenti uno skip dichiarato. La plancia e' quella locale, servita da `python -m visual`.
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
SCRIPT = ROOT / "voice/review/esegui_azione.cjs"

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
        except subprocess.TimeoutExpired:   # sotto carico il server non sempre esce in tempo
            p.kill()
            p.wait(10)


# Passi: {"prima": js} oppure {"cerca": [ruolo, nome(, 'inizio')], "azione": {...}} oppure {"azione": {...}}.
# Con 'inizio' il nome si confronta per prefisso (le card di Reparti portano nel nome dati vivi).
# Ogni passo con azione produce un risultato; per i passi con `cerca` l'id si prende dall'elenco.
DRIVER = r"""
const { chromium } = require(process.cwd() + '/node_modules/playwright');
const { apriFinestra, elenca, esegui } = require(process.cwd() + '/voice/review/esegui_azione.cjs');
(async () => {
  const b = await chromium.launch({ headless: true });
  const p = await apriFinestra(b, process.argv[1]);
  const out = [];
  for (const s of JSON.parse(process.argv[2])) {
    if (s.prima) { await p.evaluate(s.prima); continue; }
    let az = { ...s.azione };
    if (s.cerca) {
      const { azioni } = await elenca(p);
      const t = azioni.find((a) => a.ruolo === s.cerca[0] &&
        (s.cerca[2] === 'inizio' ? a.nome.startsWith(s.cerca[1]) : a.nome === s.cerca[1]));
      if (!t) { out.push({ introvabile: s.cerca }); continue; }
      az.id = t.id;
    }
    const r = await esegui(p, az);
    r.pagina = await p.evaluate(() => ({ w: innerWidth, h: innerHeight, hash: location.hash,
      menu: (document.getElementById('nav-btn') || { getAttribute: () => null }).getAttribute('aria-expanded') }));
    out.push(r);
  }
  console.log(JSON.stringify(out)); await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def passi(url, *p):
    r = subprocess.run(["node", "-e", DRIVER, url, json.dumps(p)], cwd=ROOT,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ── TSK-1271: menu dei settori chiuso (TSK-1248) ──────────────────────────────────────────────

def test_voce_del_menu_chiuso_apre_il_menu_e_lo_richiude(url):
    [r] = passi(url, {"cerca": ["link", "Reparti"], "azione": {"tipo": "vai-a"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "compartimento" and e["compartimento"] == "reparti", e
    assert r["pagina"]["menu"] == "false", r["pagina"]       # la pagina resta come era, salvo il settore


def test_menu_gia_aperto_non_si_riapre_ne_si_chiude(url):
    [r] = passi(url, {"prima": "document.getElementById('nav-btn').click()"},
                {"cerca": ["link", "Reparti"], "azione": {"tipo": "vai-a"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "compartimento" and e["compartimento"] == "reparti", e
    assert r["pagina"]["menu"] == "true", r["pagina"]        # l'aveva aperto chi guarda: resta aperto


def test_cassetto_modale_sotto_840_px(url):
    _, r = passi(url, {"azione": {"tipo": "ridimensiona", "larghezza": 700, "altezza": 800}},
                 {"cerca": ["link", "Flusso degli agenti"], "azione": {"tipo": "vai-a"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "compartimento" and e["compartimento"] == "flusso-agenti", e
    assert r["pagina"]["menu"] == "false", r["pagina"]


def test_controllo_del_menu_che_non_cambia_settore_lascia_il_menu_aperto(url):
    # Dopo TSK-1252 nel menu restano solo i settori: un controllo che cambia altro si inietta (TSK-1271 AC2).
    inj = ("const b=document.createElement('button');b.id='prova-menu';b.textContent='Prova del menu';"
           "b.setAttribute('aria-expanded','false');b.onclick=()=>b.setAttribute('aria-expanded',"
           "String(b.getAttribute('aria-expanded')!=='true'));document.getElementById('nav').appendChild(b);")
    [r] = passi(url, {"prima": inj}, {"cerca": ["button", "Prova del menu"], "azione": {"tipo": "attiva"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato", e
    assert r["pagina"]["menu"] == "true", r["pagina"]        # quello che si e' aperto deve vedersi


def test_vai_a_porta_in_un_altro_compartimento_e_lo_dichiara(url):
    [r] = passi(url, {"cerca": ["link", "Grafo della wiki"], "azione": {"tipo": "vai-a"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "compartimento"
    assert e["compartimento"] == "grafo-wiki" and e["da"] == "panoramica"
    assert r["azione"]["tipo"] == "vai-a" and r["azione"]["id"].startswith("az-")


def test_attiva_cambia_lo_stato_della_pagina(url):
    [r] = passi(url, {"cerca": ["button", "Impostazioni"], "azione": {"tipo": "attiva"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato", e
    assert e["cambiato"]


def test_scrivi_modifica_il_campo(url):
    # TSK-1253 (DECISIONI I7): la ricerca sta nell'accordion «Tutti i comandi», chiuso all'apertura. Chi
    # naviga a voce lo apre dal suo riassunto (un controllo dell'elenco), poi scrive nel campo.
    apri, r = passi(url, {"cerca": ["button", "Mostra tutti i comandi", "inizio"], "azione": {"tipo": "attiva"}},
                    {"cerca": ["searchbox", "Cerca un comando"],
                     "azione": {"tipo": "scrivi", "testo": "help"}})
    assert "introvabile" not in apri, apri
    assert apri["effetto_osservato"]["effetto"] == "stato", apri
    assert "introvabile" not in r, r
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato" and "stati" in e["cambiato"], e


def test_scorri_effetto_misurato_sullo_scroll(url):
    [r] = passi(url, {"azione": {"tipo": "scorri", "verso": "giu"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "stato" and "scroll" in e["cambiato"], e


def test_scorri_su_pagina_che_non_scorre_e_nessun_effetto(url):
    fermo = ("const s=document.createElement('style');s.textContent='*{overflow:hidden !important}';"
             "document.head.appendChild(s);")
    [r] = passi(url, {"prima": fermo}, {"azione": {"tipo": "scorri", "verso": "giu"}})
    assert r["effetto_osservato"]["effetto"] == "nessuno"


# --- AC2: guardia di precondizione e mutazioni -----------------------------------------------------

def test_azione_che_non_cambia_nulla_e_nessuno_non_successo(url):
    inj = ("const b=document.createElement('button');b.textContent='Muto';"
           "b.addEventListener('click',()=>{});document.body.appendChild(b);")
    [r] = passi(url, {"prima": inj}, {"cerca": ["button", "Muto"], "azione": {"tipo": "attiva"}})
    assert r["effetto_osservato"]["effetto"] == "nessuno"


def test_mutazione_clic_neutralizzato_il_link_non_produce_effetto(url):
    """Stesso link della prova positiva, ma il clic e' intercettato: il clic parte, la pagina no."""
    blocca = ("document.querySelector('a[data-nav=grafo-wiki]').addEventListener('click',"
              "e=>{e.preventDefault();e.stopImmediatePropagation();},true);")
    [r] = passi(url, {"prima": blocca},
                {"cerca": ["link", "Grafo della wiki"], "azione": {"tipo": "vai-a"}})
    assert r["effetto_osservato"]["effetto"] == "nessuno"


def test_mutazione_elemento_inerte_non_eseguita(url):
    inj = ("const b=document.createElement('button');b.textContent='Inerte';"
           "b.style.pointerEvents='none';document.body.appendChild(b);")
    [r] = passi(url, {"prima": inj}, {"cerca": ["button", "Inerte"], "azione": {"tipo": "attiva"}})
    e = r["effetto_osservato"]
    assert e["effetto"] == "non eseguita" and e["perche"]


def test_id_fuori_elenco_non_eseguita(url):
    [r] = passi(url, {"azione": {"tipo": "attiva", "id": "az-9999"}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"
    assert "az-9999" in r["effetto_osservato"]["perche"]


def test_tipo_sconosciuto_non_eseguita(url):
    [r] = passi(url, {"azione": {"tipo": "formatta-disco"}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"


# --- AC3: la pagina segue la finestra --------------------------------------------------------------

@pytest.mark.parametrize("larghezza", [320, 375, 1280])
def test_ridimensiona_la_pagina_segue_la_finestra(url, larghezza):
    # Si parte da una larghezza diversa da quella richiesta, cosi' il cambiamento e' reale.
    via = 900 if larghezza != 900 else 800
    r = passi(url,
              {"azione": {"tipo": "ridimensiona", "larghezza": via, "altezza": 700}},
              {"azione": {"tipo": "ridimensiona", "larghezza": larghezza, "altezza": 700}})
    assert r[0]["pagina"]["w"] == via, r[0]
    assert r[1]["pagina"]["w"] == larghezza, r[1]
    assert r[1]["effetto_osservato"]["effetto"] == "stato"
    assert "larghezza" in r[1]["effetto_osservato"]["cambiato"]


def test_ridimensiona_misure_non_valide_non_eseguita(url):
    [r] = passi(url, {"azione": {"tipo": "ridimensiona", "larghezza": 0, "altezza": 700}})
    assert r["effetto_osservato"]["effetto"] == "non eseguita"


# --- TSK-1236: il dettaglio di una card di Reparti e' un effetto misurato --------------------------
# Il pulsante della card dichiara `aria-controls="rc-det"`: l'effetto e' il cambio del titolo della
# regione controllata. Prima di TSK-1236 lo stesso clic risultava «nessuno» (verbale 22, T3).

def _reparti(url):
    return url + "#reparti"


def test_card_di_reparti_apre_il_dettaglio(url):
    r = passi(_reparti(url),
              {"cerca": ["button", "Esercizio", "inizio"], "azione": {"tipo": "attiva"}},
              {"cerca": ["button", "Conoscenza", "inizio"], "azione": {"tipo": "attiva"}})
    e1, e2 = r[0]["effetto_osservato"], r[1]["effetto_osservato"]
    # TSK-1251 (DECISIONI Q2): il titolo del dettaglio e' fisso, «Dettaglio del reparto», con il nome del reparto.
    d = "Dettaglio del reparto: "
    assert e1["effetto"] == "dettaglio" and e1["titolo"] == d + "Esercizio" and e1["compartimento"] == "reparti", e1
    assert e2 == {"effetto": "dettaglio", "titolo": d + "Conoscenza", "da": d + "Esercizio",
                  "compartimento": "reparti"}, e2


def test_mutazione_card_che_non_apre_il_dettaglio_e_nessuno(url):
    """Stessa card della prova positiva, ma il clic e' intercettato: il dettaglio non si apre."""
    blocca = ("document.addEventListener('click',e=>{if(e.target.closest('button.rc-it'))"
              "{e.preventDefault();e.stopImmediatePropagation();}},true);")
    [r] = passi(_reparti(url), {"prima": blocca},
                {"cerca": ["button", "Esercizio", "inizio"], "azione": {"tipo": "attiva"}})
    # Non «== nessuno»: la plancia ha dati vivi e in 1,5 s puo' cambiare da se' un attributo ARIA
    # (osservato: «stato» con `stati` cambiati). Cio' che conta qui: il dettaglio non risulta aperto.
    assert r["effetto_osservato"]["effetto"] != "dettaglio", r


def test_card_gia_mostrata_non_e_un_dettaglio_nuovo(url):
    r = passi(_reparti(url),
              {"cerca": ["button", "Esercizio", "inizio"], "azione": {"tipo": "attiva"}},
              {"cerca": ["button", "Esercizio", "inizio"], "azione": {"tipo": "attiva"}})
    assert r[0]["effetto_osservato"]["effetto"] == "dettaglio"
    assert r[1]["effetto_osservato"]["effetto"] != "dettaglio", r[1]
