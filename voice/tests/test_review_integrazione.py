"""Integrazione dei moduli della review nel motore: componenti finti, nessun microfono, nessuna rete.

Percorso intero: avvio con consenso -> fuori sessione nessuna trascrizione -> parola chiave e comandi ->
rilievi -> blocco all'estrattore -> direttive della plancia -> verbale -> cancellazione.
"""
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from voice.review import ascolto_spike, avvio, cancella, direttive, estrattore
from voice.review.consenso import ConsensoMancanteError
from voice.review.sessione import SR
from visual import catalogo

CH = 0.1
RADICE = Path(__file__).resolve().parents[2]
MODELLO_VERBALE = RADICE / "deliverables" / "_template-smaf" / "modello-verbale-revisione.md"
RILIEVO_1 = "Il pulsante di conferma e' troppo piccolo sul telefono"
RILIEVO_2 = "La tabella dei reparti non si legge sul portatile"


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class TtsFinto:
    def __init__(self):
        self.frasi = []

    def parla(self, f):
        self.frasi.append(f)

    def in_corso(self):
        return False


class Rilevatore:
    """Scatta solo sull'audio con ampiezza alta: i segmenti con la parola chiave."""
    def __init__(self):
        self.chiamate = 0

    def process_chunk(self, chunk, sample_rate=16000):
        self.chiamate += 1
        return float(np.abs(chunk).max()) > 0.15


def parte(text):
    return SimpleNamespace(text=text, no_speech_prob=0.05, avg_logprob=-0.3, compression_ratio=1.2)


def vad(buf):
    idx = np.nonzero(np.abs(buf) > 0.01)[0]
    return [{"start": int(idx[0]), "end": int(idx[-1]) + 1}] if len(idx) else []


def chunks(ampiezza, secondi):
    return [np.full(int(SR * CH), ampiezza, dtype=np.float32)] * int(round(secondi / CH))


def config(tmp_path, claude_bin=""):
    return SimpleNamespace(review=SimpleNamespace(transcript_dir=str(tmp_path / "rev"), claude_bin=claude_bin))


@pytest.fixture(autouse=True)
def senza_tmutil(monkeypatch):
    monkeypatch.setattr(cancella, "escludi_dai_backup", lambda cartella: False)


# ---- AC1: avvio ----------------------------------------------------------------------------------

def test_senza_conferma_la_sessione_non_parte(tmp_path):
    tts = TtsFinto()
    a = ascolto_spike.argomenti(["--sessione", "s1"])            # nessun --consenso
    with pytest.raises(ConsensoMancanteError):
        ascolto_spike.apri(a, config(tmp_path), tts)
    assert tts.frasi == [] and not (tmp_path / "rev").exists()   # niente parola, niente cartella


def test_con_esterni_serve_l_informativa(tmp_path):
    a = ascolto_spike.argomenti(["--sessione", "s1", "--consenso", "--esterni"])
    with pytest.raises(ConsensoMancanteError):
        ascolto_spike.apri(a, config(tmp_path), TtsFinto())


def test_con_conferma_parte_e_l_avviso_si_pronuncia(tmp_path):
    tts = TtsFinto()
    a = ascolto_spike.argomenti(["--sessione", "s1", "--consenso"])
    t = ascolto_spike.apri(a, config(tmp_path), tts)
    assert t == (tmp_path / "rev" / "s1.jsonl").resolve() and len(tts.frasi) == 1 and "trascritta" in tts.frasi[0]
    assert (tmp_path / "rev").stat().st_mode & 0o777 == 0o700


def test_il_nome_non_esce_dalla_cartella(tmp_path):
    with pytest.raises(cancella.PercorsoFuoriCartellaError):
        avvio.apri_sessione(str(tmp_path / "rev"), "../fuori", __import__("voice.review.parlato", fromlist=["x"])
                            .Annunciatore(backend=lambda f: None), confermato=True)


# ---- percorso intero (AC2, AC3, AC4, AC5, AC6, AC8) -----------------------------------------------

def monta_sessione(tmp_path, copione, modello_calls):
    clock, tts, rilevatore = Clock(), TtsFinto(), Rilevatore()
    a = ascolto_spike.argomenti(["--sessione", "riunione", "--consenso"])
    trascrizione = ascolto_spike.apri(a, config(tmp_path), tts)
    chiamate = []
    it = iter(copione)

    def trascrittore(audio):
        chiamate.append(len(audio))
        clock.t += 0.4                       # costo della trascrizione, visibile nei tempi della riga
        return next(it)

    def modello(segmenti):
        modello_calls.append([s["id"] for s in segmenti])
        if len(modello_calls) == 1:
            return [
                {"testo": "Sul telefono il pulsante di conferma ha un'area di tocco troppo piccola.",
                 "citazione": RILIEVO_1, "segmenti": [s["id"] for s in segmenti if RILIEVO_1 in s["testo"]],
                 "ora": "10:00", "classe_proposta": "A", "motivazione": "difetto concreto", "parlante": "non attribuito"},
                {"testo": "La tabella dei reparti e' illeggibile su schermo medio.",
                 "citazione": RILIEVO_2, "segmenti": [s["id"] for s in segmenti if RILIEVO_2 in s["testo"]],
                 "ora": "10:01", "classe_proposta": "B", "motivazione": "leggibilita'", "parlante": "non attribuito"},
            ]
        return []

    def sorgente():
        for c in (chunks(0.1, 2) + chunks(0, 1.5)                # 1: chiacchiera, senza parola chiave
                  + chunks(0.2, 2) + chunks(0, 1.5)              # 2: «prometeus, inizia la review»
                  + chunks(0.1, 2) + chunks(0, 1.5)              # 3: comando di navigazione
                  + chunks(0.1, 2) + chunks(0, 1.5)              # 4: rilievo uno
                  + chunks(0.1, 2) + chunks(0, 1.5)              # 5: rilievo due
                  + chunks(0, 40)                                # pausa lunga: il blocco scatta qui
                  + chunks(0, 40)                                # altro silenzio: non scatta di nuovo
                  + chunks(0.1, 2) + chunks(0, 1.5)):            # 6: «prometeus, fine review»
            clock.t += CH
            yield c

    s = ascolto_spike.monta(trascrizione, sorgente(), trascrittore, vad, tts, rilevatore, config(tmp_path),
                            clock=clock, modello=modello, orologio=clock)
    return s, trascrizione, tts, rilevatore, chiamate


COPIONE = [
    [parte("Prometheus, inizia la review")],
    [parte("Prometeus, vai al grafo della wiki")],
    [parte(RILIEVO_1)],
    [parte(RILIEVO_2)],
    [parte("Prometeus, fine review")],
]


class Submitter:
    def __init__(self):
        self.inviate = []

    def invia(self, direttiva, conferma=False):
        self.inviate.append(direttiva)
        return {"stato": "inviata"}


def test_percorso_intero(tmp_path):
    blocchi = []
    s, trascrizione, tts, rilevatore, chiamate = monta_sessione(tmp_path, COPIONE, blocchi)
    s.esegui()
    righe = [json.loads(r) for r in trascrizione.read_text().splitlines()]

    # AC2: la prima chiacchiera (fuori sessione, senza parola chiave) non e' mai stata trascritta
    assert rilevatore.chiamate > 0 and s.gate.trattenuti >= 1
    assert len(chiamate) == len(COPIONE)
    assert righe[0]["id"] == "S001"      # la prima riga e' l'apertura: la chiacchiera non ne ha una
    assert "chiacchiera" not in trascrizione.read_text()

    # comandi dopo la parola chiave: apertura, navigazione, chiusura
    assert [r["comando"] for r in righe] == ["inizio", "naviga", None, None, "fine"]
    assert righe[1]["navigazione"] and righe[0]["effetto"] == "sessione aperta" and righe[4]["effetto"] == "sessione chiusa"

    # AC6: i tre tempi, in ordine, con il costo della trascrizione dentro
    for r in righe:
        assert r["t_ricevuto"] <= r["t_trascritto"] <= r["t_eseguito"]
        assert r["t_trascritto"] - r["t_ricevuto"] == pytest.approx(0.4, abs=0.01)

    # AC3: due giri, il secondo legge solo i segmenti nuovi; il blocco non parte due volte
    assert len(blocchi) == 2
    assert blocchi[0] == ["S001", "S002", "S003", "S004"] and blocchi[1] == ["S005"]
    stato = estrattore.carica(estrattore.percorso_stato(trascrizione))
    assert [c["id"] for c in stato["candidati"]] == ["K1", "K2"] and all(c["stato"] == "proposto" for c in stato["candidati"])

    # AC4: direttive costruite da invia_rilievo, eseguite dalla sessione senza toccare i file a mano
    verbale = tmp_path / "verbale.md"
    shutil.copy(MODELLO_VERBALE, verbale)
    sub = Submitter()
    catalogo.invia_rilievo(sub, "conferma", "K1")
    catalogo.invia_rilievo(sub, "scarta", "K2", motivo="ripetuto in un'altra riunione")
    d_conferma, d_scarta = sub.inviate
    assert d_conferma == "/review-vocale conferma K1"

    # AC5: dopo la prima conferma la sessione resta e `stato` la elenca
    e1 = direttive.esegui(d_conferma, trascrizione, verbale)
    assert e1["cn"] == "C1" and e1["classe"] == "A" and e1["cancellata"] is False
    assert trascrizione.exists() and cancella.non_confermate(tmp_path / "rev") == ["riunione.jsonl"]
    v = verbale.read_text()
    riga = next(r for r in v.splitlines() if r.startswith("| C1 |"))
    assert "area di tocco troppo piccola" in riga and "S003" in riga and "10:00" in riga
    assert RILIEVO_1 not in v                                    # la citazione verbatim non entra nel verbale
    assert "<…>" not in riga                                     # il segnaposto e' stato sostituito

    # alla decisione dell'ultimo candidato la trascrizione sparisce, con lo stato e gli altri file
    e2 = direttive.esegui(d_scarta, trascrizione, verbale)
    assert e2["cancellata"] is True
    assert not trascrizione.exists() and list((tmp_path / "rev").iterdir()) == []
    assert cancella.non_confermate(tmp_path / "rev") == []
    assert verbale.read_text() == v                              # lo scarto non scrive nel verbale
    assert RILIEVO_2 not in verbale.read_text()                  # e dopo la cancellazione resta solo il verbale


def test_riclassifica_usa_la_classe_della_persona(tmp_path):
    t, verbale = _sessione_con_candidati(tmp_path)
    sub = Submitter()
    catalogo.invia_rilievo(sub, "riclassifica", "K1", classe="C")
    e = direttive.esegui(sub.inviate[0], t, verbale)
    assert e["classe"] == "C"
    assert re.search(r"^\| C1 \|.*\| C \| accolto \|$", verbale.read_text(), re.M)
    assert estrattore.carica(estrattore.percorso_stato(t))["candidati"][0]["classe_confermata"] == "C"


def _sessione_con_candidati(tmp_path):
    d = tmp_path / "rev"
    d.mkdir()
    t = d / "x.jsonl"
    t.write_text('{"id":"S001"}\n')
    st = estrattore.stato_vuoto()
    st["candidati"] = [{"id": "K1", "testo": "Parafrasi del primo.", "citazione": "frase verbatim uno",
                        "segmenti": ["S001"], "ora": "10:00", "classe_proposta": "A", "stato": "proposto"},
                       {"id": "K2", "testo": "Secondo.", "citazione": "frase verbatim due", "segmenti": ["S001"],
                        "ora": "10:02", "classe_proposta": None, "stato": "proposto"}]
    estrattore.salva(st, estrattore.percorso_stato(t))
    v = tmp_path / "v.md"
    shutil.copy(MODELLO_VERBALE, v)
    return t, v


def test_rifiuti_non_modificano_niente(tmp_path):
    t, v = _sessione_con_candidati(tmp_path)
    prima = (v.read_text(), estrattore.percorso_stato(t).read_text())
    for dirett in ("/review-vocale conferma K9",                  # id inesistente: non si inventa
                   "/review-vocale scarta K1",                    # senza motivo
                   "/review-vocale conferma K2",                  # senza classe proposta
                   "/review-vocale riclassifica K1 classe=Z",     # classe non ammessa
                   "/review-vocale cancella K1"):                 # azione sconosciuta
        with pytest.raises(direttive.DirettivaRifiutata):
            direttive.esegui(dirett, t, v)
    assert (v.read_text(), estrattore.percorso_stato(t).read_text()) == prima and t.exists()


def test_candidato_gia_deciso_non_si_riesegue(tmp_path):
    t, v = _sessione_con_candidati(tmp_path)
    direttive.esegui("/review-vocale conferma K1", t, v)
    with pytest.raises(direttive.DirettivaRifiutata, match="gia'"):
        direttive.esegui("/review-vocale conferma K1", t, v)
    assert v.read_text().count("| C1 |") == 1


def test_parafrasi_uguale_alla_citazione_non_entra_nel_verbale(tmp_path):
    t, v = _sessione_con_candidati(tmp_path)
    st = estrattore.carica(estrattore.percorso_stato(t))
    st["candidati"][0]["testo"] = "frase verbatim uno"
    estrattore.salva(st, estrattore.percorso_stato(t))
    prima = v.read_text()
    with pytest.raises(direttive.DirettivaRifiutata, match="parafrasi"):
        direttive.esegui("/review-vocale conferma K1", t, v)
    assert v.read_text() == prima


def test_se_tutti_scartati_la_sessione_resta(tmp_path):
    t, v = _sessione_con_candidati(tmp_path)
    direttive.esegui("/review-vocale scarta K1 motivo: fuori tema", t, v)
    e = direttive.esegui("/review-vocale scarta K2 motivo: fuori tema", t, v)
    assert e["cancellata"] is False and t.exists() and cancella.non_confermate(tmp_path / "rev") == ["x.jsonl"]


def test_le_azioni_sono_quelle_del_catalogo():
    assert direttive.AZIONI == catalogo.AZIONI_RILIEVO and direttive.CLASSI == catalogo.CLASSI_RILIEVO
    assert direttive.COMANDO == catalogo.COMANDO_RILIEVI


def test_cn_nuovo_e_il_primo_libero(tmp_path):
    t, v = _sessione_con_candidati(tmp_path)
    direttive.esegui("/review-vocale conferma K1", t, v)
    e = direttive.esegui("/review-vocale riclassifica K2 classe=B", t, v)
    assert e["cn"] == "C2"


def test_errore_del_modello_non_ferma_l_ascolto(tmp_path):
    from voice.review.modello_estrattore import NonOsservabile

    def rotto(segmenti):
        raise NonOsservabile("modello reale spento")

    clock, tts = Clock(), TtsFinto()
    a = ascolto_spike.argomenti(["--sessione", "e", "--consenso"])
    t = ascolto_spike.apri(a, config(tmp_path), tts)
    copione = iter([[parte("Prometheus, inizia la review")], [parte(RILIEVO_1)]])

    def sorgente():
        for c in chunks(0.2, 2) + chunks(0, 1.5) + chunks(0.1, 2) + chunks(0, 1.5):
            clock.t += CH
            yield c

    s = ascolto_spike.monta(t, sorgente(), lambda a_: next(copione), vad, tts, Rilevatore(), config(tmp_path),
                            clock=clock, modello=rotto, orologio=clock)
    s.esegui()
    assert len(t.read_text().splitlines()) == 2
    stato = json.loads(Path(str(t) + ".stato.json").read_text())
    assert "NonOsservabile" in stato["estrattore_errore"]


# ---- AC7: percorso dell'eseguibile in configurazione ----------------------------------------------

def test_claude_bin_in_configurazione():
    from voice.config import ReviewConfig
    assert ReviewConfig().claude_bin == ""                                   # default: dal PATH
    assert ReviewConfig.from_dict({"claude_bin": "/x/claude"}).claude_bin == "/x/claude"
    s = ascolto_spike.monta(Path("/nonexistent/x.jsonl"), iter(()), lambda a: [], vad, TtsFinto(), Rilevatore(),
            config(Path("/nonexistent"), claude_bin="/x/claude"))
    assert s.modello.eseguibile == "/x/claude"


def test_il_trasporto_usa_l_eseguibile_dato(tmp_path, monkeypatch):
    from voice.review import modello_estrattore as m
    exe = tmp_path / "claude"
    exe.write_text('#!/bin/sh\ncat > /dev/null\necho \'{"result": "{\\"candidati\\": []}", "total_cost_usd": 0.01, '
                   '"usage": {"input_tokens": 3, "output_tokens": 4}}\'\n')
    exe.chmod(0o755)
    monkeypatch.setenv(m.VARIABILE, "1")
    me = m.ModelloEstrattore(eseguibile=str(exe))
    assert me([{"id": "S001", "testo": "x"}]) == [] and me.costi[0]["costo"] == 0.01
    monkeypatch.setenv("PATH", "/nonexistent")
    monkeypatch.setenv("HOME", str(tmp_path))          # niente estensione VS Code da trovare
    with pytest.raises(m.NonOsservabile):
        m.ModelloEstrattore()([{"id": "S001", "testo": "x"}])


def test_trova_claude_ripiega_sull_estensione_vscode(tmp_path, monkeypatch):
    """claude_bin vuoto: fuori dal PATH si prende l'estensione VS Code piu' recente (nessun percorso in config)."""
    from voice.review import modello_estrattore as m
    monkeypatch.setenv("PATH", "/nonexistent")
    monkeypatch.setenv("HOME", str(tmp_path))
    assert m.trova_claude() is None
    for v in ("2.1.331", "2.1.332"):
        b = tmp_path / f".vscode/extensions/anthropic.claude-code-{v}-darwin-arm64/resources/native-binary/claude"
        b.parent.mkdir(parents=True)
        b.write_text("#!/bin/sh\n")
    assert m.trova_claude().endswith("anthropic.claude-code-2.1.332-darwin-arm64/resources/native-binary/claude")
