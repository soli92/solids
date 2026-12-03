"""Test di tools/wiki/wiki_correct.py (EP-127, TSK-1327..1332).

La classificazione attesa della wiki di prova e' scritta a mano, prima di eseguire lo strumento.
Le mutazioni (classi storiche, parti protette) devono far cambiare la classificazione: se non la
cambiassero, il test non proverebbe niente.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("wiki_correct", _REPO_ROOT / "tools" / "wiki" / "wiki_correct.py")
wc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wc)

OGGI = "2026-12-02"
SUP = "16 GiB"
NUO = "32 GiB"
AUT = "wiki/concepts/limiti-memoria.md"
FONTE = "raw/nota-limiti.md"


def fm(status, extra=""):
    return "---\ntype: concept\nstatus: %s\ncreated: 2026-06-01\nupdated: 2026-06-01\n%s---\n\n" % (status, extra)


PAGINE = {
    AUT: fm("draft") + "# Limiti\n\nIl servizio supporta 16 GiB di memoria.\n",
    "wiki/concepts/servizio.md": fm("draft") + "# Servizio\n\nCon 16 GiB di RAM regge il carico.\n",
    "wiki/concepts/approvata.md": fm("approved") + "# Approvata\n\nLimite: 16 GiB.\n",
    "wiki/concepts/stato-strano.md": fm("current") + "# Strano\n\nLimite noto: 16 GiB.\n",
    "wiki/concepts/solo-codice.md": fm("draft") + (
        "# Codice\n\n```yaml\nmem: 16 GiB\n```\n\nInline `16 GiB`, link [[16 GiB]], "
        "url https://x.test/16 GiB, nota [^src: 16 GiB doc] <!-- 16 GiB -->\n"),
    "wiki/concepts/archiviata.md": fm("superseded") + "Vecchio limite 16 GiB.\n",
    "wiki/concepts/nota-2026-06-01.md": fm("draft") + "Il 1 giugno: 16 GiB.\n",
    "wiki/decisions/ADR-001.md": fm("accepted") + "Decidemmo 16 GiB.\n",
    "wiki/sources/nota-limiti.md": fm("draft") + "La nota dice 16 GiB.\n",
    "wiki/query/domanda.md": "Risposta: 16 GiB.\n",
    "wiki/gaps.md": "- gap: 16 GiB non verificato\n",
    "wiki/index.md": "- [[limiti-memoria]] — 16 GiB\n",
    "wiki/concepts/senza.md": fm("draft") + "Nessun numero qui.\n",
    "raw/nota-limiti.md": "Ora il limite e' 32 GiB, prima 16 GiB.\n",
    "wiki/log.md": "# Log\n\n## [2026-12-01] ingest | qualcosa\n\n- **cosa**: prova\n",
}

ATTESA = {
    AUT: "autorevole",
    "wiki/concepts/servizio.md": "ripetizione",
    "wiki/concepts/approvata.md": "ripetizione",
    "wiki/concepts/stato-strano.md": "ripetizione",
    "wiki/concepts/solo-codice.md": "esclusa",
    "wiki/concepts/archiviata.md": "storica",
    "wiki/concepts/nota-2026-06-01.md": "storica",
    "wiki/decisions/ADR-001.md": "storica",
    "wiki/sources/nota-limiti.md": "storica",
    "wiki/query/domanda.md": "storica",
    "wiki/gaps.md": "storica",
    "wiki/index.md": "esclusa",
    "raw/nota-limiti.md": "storica",
}


@pytest.fixture
def wiki(tmp_path):
    for rel, testo in PAGINE.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(testo, encoding="utf-8")
    return tmp_path


def impronte(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def classi(p):
    return {v["path"]: v["classe"] for v in p["voci"]}


def fai_piano(root, **kw):
    args = dict(superato=SUP, nuovo=NUO, autorevole=AUT, fonte=FONTE, oggi=OGGI)
    args.update(kw)
    return wc.piano(root, **args)


def leggi(root, rel):
    return (root / rel).read_text(encoding="utf-8")


# --- US-477: classificazione, parti protette, piano --------------------------------------------

def test_classificazione_attesa(wiki):
    assert classi(fai_piano(wiki)) == ATTESA


def test_mutazione_classi_storiche_cambia_la_classificazione(wiki, monkeypatch):
    monkeypatch.setattr(wc, "DIR_STORICHE", ())
    monkeypatch.setattr(wc, "STATI_STORICI", set())
    c = classi(fai_piano(wiki))
    assert c["wiki/decisions/ADR-001.md"] == "ripetizione"
    assert c["wiki/concepts/archiviata.md"] == "ripetizione"
    assert c != ATTESA


def test_mutazione_parti_protette_cambia_la_classificazione(wiki, monkeypatch):
    monkeypatch.setattr(wc, "PROTETTE", [])
    assert classi(fai_piano(wiki))["wiki/concepts/solo-codice.md"] == "ripetizione"


def test_parti_protette_contate(wiki):
    v = {x["path"]: x for x in fai_piano(wiki)["voci"]}["wiki/concepts/solo-codice.md"]
    assert v["occorrenze"] == 0 and v["protette"] == 6


def test_piano_non_scrive_niente(wiki):
    prima = impronte(wiki)
    p = fai_piano(wiki)
    assert len(p["token"]) == 16
    assert impronte(wiki) == prima


def test_token_stabile_e_legato_al_contenuto(wiki):
    t1 = fai_piano(wiki)["token"]
    assert fai_piano(wiki)["token"] == t1
    (wiki / "wiki/concepts/servizio.md").write_text(PAGINE["wiki/concepts/servizio.md"] + "altro\n", encoding="utf-8")
    assert fai_piano(wiki)["token"] != t1


@pytest.mark.parametrize("kw, frammento", [
    ({"superato": "16G"}, "troppo corto"),
    ({"nuovo": SUP}, "coincidono"),
    ({"fonte": " "}, "senza fonte"),
    ({"autorevole": "CLAUDE.md"}, "dentro wiki/"),
    ({"autorevole": "wiki/concepts/manca.md"}, "non esiste"),
    ({"autorevole": "wiki/decisions/ADR-001.md"}, "storica"),
    ({"autorevole": "wiki/index.md"}, "esclusa"),
])
def test_rifiuti(wiki, kw, frammento):
    with pytest.raises(wc.Rifiuto, match=frammento):
        fai_piano(wiki, **kw)


def test_troppe_occorrenze(wiki):
    with pytest.raises(wc.Rifiuto, match="troppo generico"):
        fai_piano(wiki, max_occ=0)


def test_symlink_escluso(wiki):
    (wiki / "wiki/concepts/link.md").symlink_to(wiki / "wiki/concepts/servizio.md")
    v = {x["path"]: x for x in fai_piano(wiki)["voci"]}["wiki/concepts/link.md"]
    assert v["classe"] == "esclusa" and v["motivo"] == "symlink"


def test_confini_di_parola(wiki):
    (wiki / "wiki/concepts/parola.md").write_text(fm("draft") + "Valore 116 GiB e 16 GiBx.\n", encoding="utf-8")
    assert "wiki/concepts/parola.md" not in classi(fai_piano(wiki))


# --- US-478: applicazione ----------------------------------------------------------------------

def test_applicazione_completa(wiki):
    prima = {rel: leggi(wiki, rel) for rel in PAGINE}
    p = fai_piano(wiki)
    scritti = wc.applica(wiki, p, p["token"])
    assert set(scritti) == {AUT, "wiki/concepts/servizio.md", "wiki/concepts/approvata.md",
                            "wiki/concepts/stato-strano.md"}
    aut = leggi(wiki, AUT)
    assert "supporta 32 GiB [^src: raw/nota-limiti.md] di memoria" in aut
    assert "updated: %s" % OGGI in aut and SUP not in aut
    assert "Con 32 GiB ([[limiti-memoria]]) di RAM" in leggi(wiki, "wiki/concepts/servizio.md")
    for rel in ("wiki/concepts/approvata.md", "wiki/concepts/stato-strano.md"):
        nuovo = leggi(wiki, rel)
        _, corpo_prima = wc.dividi(prima[rel])
        _, corpo_dopo = wc.dividi(nuovo)
        assert corpo_dopo.startswith(corpo_prima.rstrip("\n")), "il corpo di %s e' stato riscritto" % rel
        assert "## Aggiornamenti (v%s)" % OGGI in corpo_dopo
        assert "«16 GiB» → «32 GiB», vedi [[limiti-memoria]]" in corpo_dopo
        assert "§7 r.7" in corpo_dopo
    for rel, cls in ATTESA.items():
        if cls in ("storica", "esclusa"):
            assert leggi(wiki, rel) == prima[rel], rel


def test_nessuna_perdita_di_informazione(wiki):
    p = fai_piano(wiki)
    wc.applica(wiki, p, p["token"])
    for v in p["voci"]:
        if v["classe"] in ("autorevole", "ripetizione"):
            assert NUO in leggi(wiki, v["path"]), v["path"]


def test_voce_di_log_in_coda(wiki):
    log_prima = leggi(wiki, "wiki/log.md")
    p = fai_piano(wiki)
    wc.applica(wiki, p, p["token"])
    log = leggi(wiki, "wiki/log.md")
    assert log.startswith(log_prima.rstrip("\n"))
    coda = log[len(log_prima.rstrip("\n")):]
    assert "## [%s] correct | «16 GiB» → «32 GiB»" % OGGI in coda
    assert "- **entry_type**: correct" in coda
    assert "[[servizio]] (corpo)" in coda and "[[approvata]] (aggiornamenti)" in coda
    assert "- **storiche preservate**: 7" in coda
    righe_prima = log_prima.splitlines()
    assert log.splitlines()[:len(righe_prima)] == righe_prima


def test_idempotenza(wiki):
    p = fai_piano(wiki)
    wc.applica(wiki, p, p["token"])
    log = leggi(wiki, "wiki/log.md")
    p2 = fai_piano(wiki, oggi="2026-12-03")
    assert [v["path"] for v in p2["voci"] if v.get("_nuovo_testo") is not None] == []
    assert wc.applica(wiki, p2, p2["token"]) == []
    assert leggi(wiki, "wiki/log.md") == log


def test_nuovo_che_contiene_il_superato_e_idempotente(wiki):
    p = fai_piano(wiki, nuovo="16 GiB (poi 32 GiB)")
    wc.applica(wiki, p, p["token"])
    p2 = fai_piano(wiki, nuovo="16 GiB (poi 32 GiB)")
    assert [v["path"] for v in p2["voci"] if v.get("_nuovo_testo") is not None] == []


def test_token_sbagliato_non_scrive(wiki):
    prima = impronte(wiki)
    p = fai_piano(wiki)
    with pytest.raises(wc.Conflitto, match="token non valido"):
        wc.applica(wiki, p, "0" * 16)
    assert impronte(wiki) == prima


def test_file_cambiato_dopo_il_piano_non_scrive_niente(wiki):
    p = fai_piano(wiki)
    bersaglio = wiki / "wiki/concepts/approvata.md"
    bersaglio.write_text(PAGINE["wiki/concepts/approvata.md"] + "modifica di un'altra chat\n", encoding="utf-8")
    prima = impronte(wiki)
    with pytest.raises(wc.Conflitto, match="cambiato dopo la lettura"):
        wc.applica(wiki, p, p["token"])
    assert impronte(wiki) == prima


def test_sezione_aggiornamenti_dello_stesso_giorno_estesa(wiki):
    rel = "wiki/concepts/approvata.md"
    (wiki / rel).write_text(PAGINE[rel] + "\n## Aggiornamenti (v%s)\n\n- voce precedente\n\n## Fonti\n\n- x\n" % OGGI,
                            encoding="utf-8")
    p = fai_piano(wiki)
    wc.applica(wiki, p, p["token"])
    testo = leggi(wiki, rel)
    assert testo.count("## Aggiornamenti (v%s)" % OGGI) == 1
    sezione = testo.split("## Aggiornamenti (v%s)" % OGGI)[1].split("## Fonti")[0]
    assert "- voce precedente" in sezione and "«16 GiB» → «32 GiB»" in sezione


def test_autorevole_senza_occorrenza_riceve_aggiornamenti(wiki):
    rel = "wiki/concepts/senza.md"
    p = fai_piano(wiki, autorevole=rel)
    v = {x["path"]: x for x in p["voci"]}[rel]
    assert v["classe"] == "autorevole" and v["modo"] == "aggiornamenti"
    wc.applica(wiki, p, p["token"])
    assert "«16 GiB» → «32 GiB» [^src: raw/nota-limiti.md]" in leggi(wiki, rel)


# --- CLI e flag ---------------------------------------------------------------------------------

def argv(wiki, *extra):
    return ["--root", str(wiki), "--superato", SUP, "--nuovo", NUO, "--autorevole", AUT,
            "--fonte", FONTE, "--oggi", OGGI, *extra]


def test_cli_senza_flag_e_senza_config(wiki, capsys):
    """Capability core: nessuna config richiesta, il piano non scrive niente."""
    assert not (wiki / "factory.config.yaml").exists()
    prima = impronte(wiki)
    assert wc.main(argv(wiki)) == 0
    assert "Token:" in capsys.readouterr().out
    assert impronte(wiki) == prima


def test_cli_exit_code(wiki, capsys):
    assert wc.main(argv(wiki, "--json")) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["applicato"] is False and all("_nuovo_testo" not in v for v in out["voci"])
    assert wc.main(argv(wiki, "--applica", "f" * 16)) == 2
    assert wc.main(["--root", str(wiki), "--superato", "16G", "--nuovo", NUO, "--autorevole", AUT,
                    "--fonte", FONTE]) == 1
    assert wc.main(argv(wiki, "--applica", out["token"])) == 0
    assert "Applicato: 4 file scritti" in capsys.readouterr().out


def test_status_tra_virgolette(wiki):
    rel = "wiki/concepts/quotata.md"
    (wiki / rel).write_text(fm('"approved"') + "Limite: 16 GiB.\n", encoding="utf-8")
    v = {x["path"]: x for x in fai_piano(wiki)["voci"]}[rel]
    assert v["stato"] == "approved" and v["modo"] == "aggiornamenti"
