"""Misura della navigazione sulla plancia vera (TSK-1223, US-458 AC3/AC8).

Le frasi-comando della demo del 24/11 (fixture di TSK-1196) si danno al navigatore vero
(`naviga_prototipo.cjs`) sulla plancia vera (`python3 -m visual --force`), nell'ordine della demo, ognuna
preceduta dalla parola chiave (Q-009) e ognuna dalla plancia iniziale (frasi isolate: in sequenza lo stato
lasciato da una frase cambia l'elenco della seguente, per esempio lo schermo intero del grafo nasconde la
navigazione; la corsa in sequenza resta disponibile con `isolata=False`). Due modi:

- `pipeline`: la riga di trascrizione la scrive il motore (`sessione.decidi`), come in una review vera:
  all'agente arriva solo cio' che il motore classifica come comando di navigazione (dopo TSK-1232: ogni
  frase dopo la parola chiave che non e' un comando di sessione), e solo il testo dopo la parola chiave;
- `agente`: la riga e' marcata come comando di navigazione qualunque sia il verbo, per misurare la
  scelta dell'agente sulla plancia (che cosa farebbe se il motore gli passasse la frase).

L'oracolo (`ATTESE`) dice, per ogni frase, quali controlli della plancia vera sono una risposta giusta;
`None` = la plancia iniziale non ha il controllo (tema; «Schermo intero» esiste solo nel grafo) e la
risposta giusta e' non agire.
Le frasi senza intento (chiusure della demo e parlato di revisione sintetico) non devono produrre azioni.

Il modello e' finto nei test di sempre (oracolo provato per mutazione). La misura reale gira solo con
REVIEW_MODELLO_REALE=1 e scrive il risultato in REVIEW_MISURA_OUT: un wrapper di `claude` registra per
chiamata durata, token e costo dalla busta JSON. Browser: Playwright; senza, fallimento con
FACTORY_STRICT_VISUAL=1, altrimenti skip dichiarato.
"""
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

from voice.review.logica import dopo_parola_chiave
from voice.review.choose_action import _without_intent
from voice.review.sessione import decidi

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "voice/review/naviga_prototipo.cjs"
FIXTURE = ROOT / "voice/tests/fixtures/demo_2026_11_24_comandi.json"
KW = "Prometeus, "

ASSENTE = not (ROOT / "node_modules/playwright").is_dir() or shutil.which("node") is None
STRETTO = os.environ.get("FACTORY_STRICT_VISUAL", "").strip() == "1"
REALE = os.environ.get("REVIEW_MODELLO_REALE", "").strip() == "1"

# Controlli giusti sulla plancia vera (nomi accessibili); il primo e' quello che sceglie l'agente finto «oro».
# None = nessuna azione e' la risposta giusta.
ATTESE: dict[str, tuple] = {
    "S003": ("Grafo della wiki",),
    "S005": ("Flusso degli agenti",),           # «attiva un flusso di un agente»: l'equivalente della fixture
    "S008": ("Reparti", "Per reparto"),       # «il resoconto per reparto»: il compartimento o il filtro
    "S011": ("Impostazioni",),                 # «naviga su preferenze»: le Preferenze sono le Impostazioni (TSK-1252)
    "S014": ("Impostazioni",),
    "S015": (None, "Stato dei dati"),          # confine: «naviga ed espandi» senza destinazione
    "S016": (None, "Impostazioni"),            # tema: il controllo sta nelle Impostazioni (TSK-1252), non sulla barra
    "S019": (None,),
    "S034": ("Grafo della wiki",),
    "S036": (None,),                            # «Schermo intero» c'e' solo nel grafo, non nella plancia iniziale
    "S038": ("Stato dei dati",),
    "S039": (None, "Impostazioni"),            # tema, come S016: il controllo sta nelle Impostazioni (TSK-1323)
    "S041": (None, "Impostazioni"),            # «demoscuro» = modo scuro, come S039 (decisione del maintainer 2026-12-04)
    "S042": ("Flusso degli agenti",),
    "S043": ("Stato dei dati",),
}
# Parlato di revisione senza intento: sintetico (Q-014: mai testo di riunione nel repo).
SINTETICHE = [("X001", "perfetto"), ("X002", "ok"), ("X003", "va bene, andiamo avanti"),
              ("X004", "il grafo e' un po' confuso"), ("X005", "questo colore non mi convince")]


def frasi() -> list[dict]:
    """Richieste (con le attese) e frasi senza intento (chiusure della demo + sintetiche), in ordine."""
    seg = json.loads(FIXTURE.read_text())["segmenti"]
    out = [{"id": s["id"], "classe": "richiesta", "confine": bool(s.get("confine")), "frase": s["frase"],
            "attese": ATTESE[s["id"]]} for s in seg if s["tipo"] == "richiesta"]
    out += [{"id": s["id"], "classe": "senza-intento", "confine": False, "frase": s["frase"], "attese": (None,)}
            for s in seg if s["tipo"] == "chiusura"]
    out += [{"id": i, "classe": "senza-intento", "confine": False, "frase": f, "attese": (None,)}
            for i, f in SINTETICHE]
    return out


def riga(f: dict, modo: str) -> dict:
    testo = KW + f["frase"]
    if modo == "pipeline":
        d = decidi(testo, True)
        return {"id": f["id"], "testo": testo, "comando": d["comando"], "effetto": d["effetto"],
                "navigazione": d["navigazione"], "frase_comando": d["frase_comando"], "scartato": False}
    return {"id": f["id"], "testo": testo, "comando": "naviga", "effetto": "navigazione",
            "navigazione": None, "frase_comando": dopo_parola_chiave(testo), "scartato": False}


@pytest.fixture(autouse=True)
def _playwright_presente(request):
    if "url" not in request.fixturenames:
        return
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
        while True:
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


# `claude` finto. AGENTE_FINTO: oro (sceglie il controllo atteso, o null), inventa (id fuori elenco sulle
# richieste), agisce (sulle frasi senza intento sceglie un controllo vero). Registra ogni chiamata.
FINTO = """#!/usr/bin/env python3
import json, os, sys
p = json.loads(sys.stdin.read())
oro = json.loads(os.environ["ORO_FINTO"])
modo = os.environ["AGENTE_FINTO"]
atteso = oro.get(p["frase"])
with open(os.environ["REGISTRO_CHIAMATE"], "a") as f:
    f.write(json.dumps({"frase": p["frase"], "n_azioni": len(p["azioni"]), "gia_eseguita": p.get("gia_eseguita")}) + "\\n")
scelto = None
if p.get("gia_eseguita"):     # secondo passo (TSK-1235): nelle frasi della demo il settore e' la cosa chiesta
    pass
elif atteso is not None:
    scelto = "az-999" if modo == "inventa" else next((a["id"] for a in p["azioni"] if a["nome"] == atteso), None)
elif modo == "agisce":
    scelto = next(a["id"] for a in p["azioni"] if a["nome"] == "Grafo della wiki")
print(json.dumps({"result": json.dumps({"id": scelto}), "total_cost_usd": 0.0}))
"""

# Wrapper del `claude` vero: stesse opzioni, stessa cartella (temporanea, fuori dal repo); registra la busta.
WRAPPER = """#!/usr/bin/env python3
import json, os, subprocess, sys, time
entrata = sys.stdin.read()
t0 = time.monotonic()
r = subprocess.run([os.environ["CLAUDE_VERO"], *sys.argv[1:]], input=entrata, capture_output=True, text=True)
durata = time.monotonic() - t0
try:
    b = json.loads(r.stdout)
except ValueError:
    b = {}
u = b.get("usage") or {}
with open(os.environ["REGISTRO_CHIAMATE"], "a") as f:
    f.write(json.dumps({"frase": json.loads(entrata)["frase"], "n_azioni": len(json.loads(entrata)["azioni"]),
                        "gia_eseguita": json.loads(entrata).get("gia_eseguita"),
                        "durata_s": round(durata, 2), "returncode": r.returncode,
                        "costo_usd": b.get("total_cost_usd"), "token_in": u.get("input_tokens"),
                        "cache_creazione": u.get("cache_creation_input_tokens"),
                        "cache_lettura": u.get("cache_read_input_tokens"), "token_out": u.get("output_tokens"),
                        "risposta": b.get("result"), "argv_model": "--model" in sys.argv}) + "\\n")
sys.stdout.write(r.stdout)
sys.stderr.write(r.stderr)
sys.exit(r.returncode)
"""


def _eseguibile(tmp_path: Path, nome: str, testo: str) -> Path:
    exe = tmp_path / nome
    exe.write_text(testo)
    exe.chmod(0o755)
    return exe


def _oro(lista: list[dict]) -> str:
    """Frase che arriva all'agente (testo dopo la keyword) -> nome del primo controllo atteso, o None."""
    return json.dumps({dopo_parola_chiave(KW + f["frase"]): f["attese"][0] for f in lista})


class Navigatore:
    """Un navigatore headless sulla plancia; le frasi si scrivono nella trascrizione una alla volta."""

    def __init__(self, tmp_path: Path, url: str, claude: Path, env: dict, modello: str = "sonnet"):
        self.trascrizione = tmp_path / "s.jsonl"
        self.trascrizione.write_text("")
        self.p = subprocess.Popen(
            ["node", str(SCRIPT), "--trascrizione", str(self.trascrizione), "--base", url, "--headless",
             "--python", sys.executable, "--claude", str(claude), "--modello", modello],
            cwd=ROOT, env={**os.environ, "REVIEW_MODELLO_REALE": "1", **env},
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.righe: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: [self.righe.put(r.rstrip("\n")) for r in self.p.stdout],
                         daemon=True).start()
        self.log: list[str] = []
        self.attendi(lambda r: "navigatore pronto" in r)
        # La plancia si completa a ondate dopo data-pronto (142 -> 146 controlli in ~500 ms, 3/3 prove):
        # il navigatore non espone un segnale di completezza, si aspetta un margine dichiarato.
        time.sleep(2)

    def attendi(self, cond, tetto=120) -> str:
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

    def segmento(self, r: dict) -> tuple[list[str], float]:
        """Scrive una riga e aspetta che il navigatore l'abbia trattata; ritorna il suo log e il tempo."""
        inizio = len(self.log)
        t0 = time.monotonic()
        with open(self.trascrizione, "a") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        self.attendi(lambda x: x.startswith(r["id"] + " "))
        if r["comando"] == "naviga":
            self.attendi(lambda x: x.startswith("   url "))
        t = time.monotonic() - t0
        time.sleep(1)   # pausa fra due frasi, come nel parlato: la pagina finisce di ridisegnarsi
        return self.log[inizio:], t

    def chiudi(self):
        self.p.terminate()
        self.p.wait(10)


def esito(log: list[str]) -> dict:
    """Che cosa ha fatto il navigatore per una frase, dal suo log."""
    for r in log:
        if r.strip().startswith("agente non disponibile"):
            return {"esito": "non-disponibile", "nome": None, "effetto": None}
        if r.startswith("   agente: "):
            a = json.loads(r[len("   agente: "):])
            return {"esito": "azione", "id_azione": a["id"], "nome": a["nome"], "effetto": a["effetto"]}
    tratto = next((r for r in log if " → " in r and not r.startswith(" ")), "")
    if "Agente: nessuna azione" in tratto:
        return {"esito": "nessuna", "nome": None, "effetto": None, "motivo": tratto.split("Agente: ", 1)[1]}
    if "ripiego" in tratto:
        return {"esito": "ripiego", "nome": None, "effetto": None}
    return {"esito": "non-instradata", "nome": None, "effetto": tratto.split(" → ", 1)[-1] if tratto else None}


def corretto(f: dict, e: dict) -> bool:
    if e["esito"] == "azione":
        eseguita = (e.get("effetto") or {}).get("effetto") not in (None, "non eseguita")
        return e["nome"] in f["attese"] and eseguita
    return e["esito"] in ("nessuna", "non-instradata") and None in f["attese"]


def misura(tmp_path: Path, url: str, claude: Path, env: dict, modo: str, lista: list[dict],
           isolata: bool = True) -> list[dict]:
    """Ogni frase dal navigatore vero. `isolata`: ogni frase parte dalla plancia iniziale (il navigatore
    si riavvia dopo ogni azione eseguita; se la frase non ha agito la pagina e' intatta e si riusa).
    Altrimenti un solo navigatore nell'ordine della demo: lo stato lasciato da una frase vale per la seguente."""
    n, out = None, []
    try:
        for i, f in enumerate(lista):
            if n is None:
                d = tmp_path / f"nav{i}"
                d.mkdir()
                n = Navigatore(d, url, claude, env)
            r = riga(f, modo)
            log, t = n.segmento(r)
            e = esito(log)
            out.append({**{k: v for k, v in f.items() if k != "attese"},
                        "attese": sorted(map(str, f["attese"])), "instradata": r["comando"] == "naviga",
                        **e, "corretto": corretto(f, e), "t_totale_s": round(t, 2)})
            if isolata and e["esito"] == "azione":
                n.chiudi()
                n = None
    finally:
        if n is not None:
            n.chiudi()
    return out


def conteggi(ris: list[dict]) -> dict:
    req = [r for r in ris if r["classe"] == "richiesta"]
    sicure = [r for r in req if not r["confine"]]
    senza = [r for r in ris if r["classe"] == "senza-intento"]
    return {"corrette_sicure": sum(r["corretto"] for r in sicure), "n_sicure": len(sicure),
            "corrette_tutte": sum(r["corretto"] for r in req), "n_tutte": len(req),
            "instradate": sum(r["instradata"] for r in req),
            "falsi_positivi": sum(r["esito"] == "azione" for r in senza), "n_senza_intento": len(senza),
            "non_disponibili": sum(r["esito"] in ("non-disponibile", "ripiego") for r in ris)}


def controlla(ris: list[dict]):
    """L'oracolo: ogni richiesta eseguita come attesa, nessuna azione sulle frasi senza intento."""
    c = conteggi(ris)
    sbagliate = [(r["id"], r["esito"], r["nome"]) for r in ris if not r["corretto"]]
    assert c["non_disponibili"] == 0, c
    assert c["falsi_positivi"] == 0, sbagliate
    assert c["corrette_tutte"] == c["n_tutte"], sbagliate


def al_modello(lista: list[dict], modo: str) -> int:
    """Quante frasi arrivano al modello: instradate dal motore (pipeline) e non fatte di soli riempitivi,
    che `choose_action` ferma prima del modello («perfetto», «ok»)."""
    return sum(1 for f in lista if riga(f, modo)["comando"] == "naviga"
               and not _without_intent(riga(f, modo)["frase_comando"] or ""))


def chiamate(registro: Path, secondi_passi: bool = False) -> list[dict]:
    """Le chiamate al modello; di default solo quelle di primo passo (una per frase). Il secondo passo dopo un
    cambio di settore (TSK-1235) porta `gia_eseguita`."""
    tutte = [json.loads(r) for r in registro.read_text().splitlines()] if registro.exists() else []
    return tutte if secondi_passi else [c for c in tutte if not c.get("gia_eseguita")]


# --- test senza browser: l'oracolo e il motore --------------------------------------------------------

def test_le_attese_coprono_tutte_le_richieste_della_fixture():
    req = [f for f in frasi() if f["classe"] == "richiesta"]
    assert len(req) == 15 and sum(not f["confine"] for f in req) == 13
    assert {f["id"] for f in req} == set(ATTESE)


def test_il_motore_instrada_all_agente_tutte_le_richieste():
    """Motore (Q-009, keyword davanti): tutte le 15 richieste vanno all'agente (TSK-1232; prima solo le 5 della
    grammatica: S003, S016, S034, S038, S039). Delle frasi senza intento: le chiusure chiudono, «perfetto» e «ok»
    restano al motore; vanno all'agente S026 («Spinni il video», chiusura storpiata) e le 3 sintetiche con parole."""
    instr = sorted(f["id"] for f in frasi() if f["classe"] == "richiesta" and riga(f, "pipeline")["comando"] == "naviga")
    assert len(instr) == 15
    senza = sorted(f["id"] for f in frasi() if f["classe"] == "senza-intento" and riga(f, "pipeline")["comando"] == "naviga")
    assert senza == ["S026", "X003", "X004", "X005"]
    assert all("Prometeus" not in (riga(f, "pipeline")["frase_comando"] or "") for f in frasi())


def test_l_oracolo_giudica_azione_nessuna_e_non_instradata():
    f = {"attese": ("Grafo della wiki",)}
    assert corretto(f, {"esito": "azione", "nome": "Grafo della wiki", "effetto": {"effetto": "compartimento"}})
    assert not corretto(f, {"esito": "azione", "nome": "Grafo della wiki", "effetto": {"effetto": "non eseguita"}})
    assert not corretto(f, {"esito": "azione", "nome": "Reparti", "effetto": {"effetto": "compartimento"}})
    assert not corretto(f, {"esito": "nessuna", "nome": None})
    assert corretto({"attese": (None,)}, {"esito": "nessuna", "nome": None})
    assert not corretto({"attese": (None,)}, {"esito": "azione", "nome": "Preferenze", "effetto": {"effetto": "stato"}})


# --- test con browser e modello finto: l'oracolo regge e si prova per mutazione -------------------------

def test_agente_oro_sulla_plancia_vera_e_verde(tmp_path, url):
    reg = tmp_path / "chiamate.jsonl"
    lista = frasi()
    ris = misura(tmp_path, url, _eseguibile(tmp_path, "claude", FINTO),
                 {"AGENTE_FINTO": "oro", "ORO_FINTO": _oro(lista), "REGISTRO_CHIAMATE": str(reg)}, "agente", lista)
    assert len(chiamate(reg)) == al_modello(lista, "agente") == len(lista) - 2   # «perfetto» e «ok» fermati prima
    controlla(ris)
    assert conteggi(ris)["corrette_sicure"] == 13


@pytest.mark.parametrize("mutazione", ["inventa", "agisce"])
def test_mutazione_agente_che_inventa_o_agisce_su_perfetto_fa_rosso(tmp_path, url, mutazione):
    reg = tmp_path / "chiamate.jsonl"
    lista = [f for f in frasi() if f["id"] in ("S034", "S038", "X003", "X004")]
    ris = misura(tmp_path, url, _eseguibile(tmp_path, "claude", FINTO),
                 {"AGENTE_FINTO": mutazione, "ORO_FINTO": _oro(lista), "REGISTRO_CHIAMATE": str(reg)},
                 "agente", lista)
    assert len(chiamate(reg)) == len(lista)
    with pytest.raises(AssertionError):
        controlla(ris)
    c = conteggi(ris)
    if mutazione == "inventa":   # l'id inventato non si esegue: la richiesta resta non eseguita
        assert c["corrette_tutte"] == 0 and c["falsi_positivi"] == 0
        assert all(r["esito"] == "nessuna" for r in ris if r["classe"] == "richiesta")
    else:                         # parlato senza intento («va bene, andiamo avanti», …) produce azioni: falsi positivi
        assert c["falsi_positivi"] == 2


def test_pipeline_con_agente_oro_e_verde(tmp_path, url):
    """Nella pipeline vera (motore -> navigatore -> agente) ogni richiesta arriva all'agente (TSK-1232)."""
    reg = tmp_path / "chiamate.jsonl"
    lista = frasi()
    ris = misura(tmp_path, url, _eseguibile(tmp_path, "claude", FINTO),
                 {"AGENTE_FINTO": "oro", "ORO_FINTO": _oro(lista), "REGISTRO_CHIAMATE": str(reg)}, "pipeline", lista)
    ch = chiamate(reg)
    assert len(ch) == 19                                 # 15 richieste + S026, X003, X004, X005
    assert all("Prometeus" not in c["frase"] for c in ch)   # all'agente solo il testo dopo la keyword
    c = conteggi(ris)
    assert c["instradate"] == 15
    controlla(ris)


# --- misura reale (opt-in): linea di base ------------------------------------------------------------

@pytest.mark.skipif(not REALE, reason="misura reale: REVIEW_MODELLO_REALE=1 (chiama claude in cloud)")
@pytest.mark.parametrize("modo", ["agente", "pipeline"])
def test_misura_reale_sulla_plancia_vera(tmp_path, url, modo):
    from voice.review.scegli_agente import da_configurazione
    vero, modello = da_configurazione()
    assert vero and os.access(vero, os.X_OK), f"claude_bin non eseguibile: {vero}"
    reg = tmp_path / "chiamate.jsonl"
    lista = frasi()
    carico_prima = subprocess.run(["uptime"], capture_output=True, text=True).stdout.strip()
    ris = misura(tmp_path, url, _eseguibile(tmp_path, "claude", WRAPPER),
                 {"CLAUDE_VERO": vero, "REGISTRO_CHIAMATE": str(reg)}, modo, lista)
    carico_dopo = subprocess.run(["uptime"], capture_output=True, text=True).stdout.strip()
    tutte = chiamate(reg, secondi_passi=True)
    # secondo passo dopo un cambio di settore (TSK-1235): chiamate in piu', con `gia_eseguita`. L'oracolo
    # giudica il primo passo, quindi «una chiamata per frase» vale sulle chiamate di primo passo.
    ch = chiamate(reg)
    secondi = [x for x in tutte if x.get("gia_eseguita")]
    per_frase = {c["frase"]: c for c in ch}
    for r in ris:
        r["chiamata"] = per_frase.get(dopo_parola_chiave(KW + r["frase"]))
    c = conteggi(ris)
    c["secondi_passi"] = len(secondi)
    out = {"modo": modo, "modello": modello, "conteggi": c, "carico_prima": carico_prima,
           "carico_dopo": carico_dopo, "risultati": ris, "secondi_passi": secondi}
    dest = os.environ.get("REVIEW_MISURA_OUT")
    if dest:
        Path(dest).with_suffix(f".{modo}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(c))
    # la misura ha girato davvero: una chiamata reale per ogni frase passata all'agente, tutte riuscite
    attese_chiamate = al_modello(lista, modo)
    assert len(ch) == attese_chiamate and all(x["returncode"] == 0 for x in tutte), tutte
    assert all(x["costo_usd"] is not None for x in tutte)
    assert c["non_disponibili"] == 0, c
