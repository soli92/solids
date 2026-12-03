"""Motore della sessione di review: audio sintetico, trascrittore e sintesi finti, nessun modello."""
import json
import os
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest

from voice.review import sessione as S
from voice.review.replay import replay
from voice.review.sessione import SR, Sessione, decidi

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "demo_2026_11_24_comandi.json")
CH = 0.1   # secondi per chunk


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class TtsFinto:
    def __init__(self):
        self.frasi, self.attivo = [], False

    def parla(self, f):
        self.frasi.append(f)

    def in_corso(self):
        return self.attivo


def parte(text, nsp=0.05, lp=-0.3, cr=1.2):
    return SimpleNamespace(text=text, no_speech_prob=nsp, avg_logprob=lp, compression_ratio=cr)


def vad(buf):
    idx = np.nonzero(np.abs(buf) > 0.01)[0]
    return [{"start": int(idx[0]), "end": int(idx[-1]) + 1}] if len(idx) else []


def voce(secondi=2.0):
    return [np.full(int(SR * CH), 0.1, dtype=np.float32)] * int(round(secondi / CH))


def silenzio(secondi=1.5):
    return [np.zeros(int(SR * CH), dtype=np.float32)] * int(round(secondi / CH))


def esegui(tmp_path, copioni, tts=None, out=None):
    """copioni: una lista di parti per segmento, in ordine. Ritorna (righe, stato, sessione)."""
    out = out or str(tmp_path / "s.jsonl")
    clock, tts = Clock(), tts or TtsFinto()
    it = iter(copioni)
    chiamate = []

    def trascrivi(a):
        chiamate.append(len(a))
        return next(it)

    chunks = [c for _ in copioni for c in voce() + silenzio()]

    def sorgente():
        for c in chunks:
            clock.t += CH
            yield c

    s = Sessione(out, sorgente(), trascrivi, vad, tts, clock=clock)
    s.chiamate = chiamate
    s.esegui()
    righe = [json.loads(r) for r in open(out)] if os.path.exists(out) else []
    return righe, json.load(open(out + ".stato.json")), s


APRI = [parte("Prometheus, inizia la review")]


def test_ogni_segmento_in_sessione_e_una_riga_anche_se_scartato(tmp_path):
    righe, _, s = esegui(tmp_path, [APRI, [], [parte("rumore", nsp=0.9, lp=-2.0)], [parte("un rilievo vero")]])
    assert len(righe) == 4 == len(s.chiamate)
    assert [r["scartato"] for r in righe] == [False, True, True, False]
    assert righe[1]["motivo"] == "testo vuoto" and righe[2]["motivo"] == "tutte le parti scartate"
    assert righe[2]["parti"][0]["motivo"].startswith("no_speech_prob")


def test_nessun_audio_su_disco_e_la_numerazione_prosegue(tmp_path):
    esegui(tmp_path, [APRI, [parte("uno")]])
    trovati = subprocess.run(["find", str(tmp_path), "-name", "*.wav", "-o", "-name", "*.flac"],
                             capture_output=True, text=True).stdout
    assert trovati == ""
    # riavvio: la sessione riparte chiusa, si riapre; gli id continuano da S003
    righe, _, _ = esegui(tmp_path, [APRI, [parte("due")]])
    assert [r["id"] for r in righe] == ["S001", "S002", "S003", "S004"]


def test_ogni_riga_ha_rms_e_il_filtro_marca_senza_cancellare(tmp_path):
    righe, _, _ = esegui(tmp_path, [APRI, [parte("un rilievo"), parte("Grazie per la visione", nsp=0.85)]])
    assert all(r["rms"] > 0.03 for r in righe)
    r = righe[1]
    assert r["testo"] == "un rilievo" and r["testo_scartato"] == "Grazie per la visione"
    assert len(r["parti"]) == 2 and any(p["scartata"] for p in r["parti"])
    # una frase non in lista, ma con la forma delle chiusure: la prende il filtro (TSK-1197)
    nuova = parte("Sottotitoli e revisione a cura di QTSS", nsp=0.85, lp=-0.35)
    righe, _, _ = esegui(tmp_path, [APRI, [nuova]], out=str(tmp_path / "b.jsonl"))
    assert righe[1]["scartato"] and righe[1]["testo_scartato"].startswith("Sottotitoli")
    assert "allucinazione" in righe[1]["parti"][0]["motivo"]


def test_muto_durante_il_tts_e_coda(tmp_path):
    tts, clock, trascritti = TtsFinto(), Clock(), []
    chunks = voce(2.0) + voce(1.0) + silenzio()      # i primi 2 s: la factory parla

    def sorgente():
        for i, c in enumerate(chunks):
            clock.t += CH
            tts.attivo = i < 20
            yield c

    s = Sessione(str(tmp_path / "m.jsonl"), sorgente(), lambda a: trascritti.append(len(a)) or APRI, vad, tts, clock=clock)
    s.esegui()
    # 2 s di TTS + coda 0,5 s: il chunk 20 (t=2,1 s dall'inizio) e' ancora dentro la coda
    assert 2.4 <= s.muto_scartati_s <= 2.7
    assert trascritti and trascritti[0] <= int(1.0 * SR)   # muto e coda non entrano nel segmento


def test_il_buffer_riparte_a_ogni_chunk_muto(tmp_path):
    clock, tts = Clock(), TtsFinto()
    tts.attivo = True
    s = Sessione(str(tmp_path / "p.jsonl"), iter(()), lambda a: [], vad, tts, clock=clock)
    for c in voce(1.0):
        clock.t += CH
        s.alimenta(c)
        assert s.buf.size == 0 and s.pausa


def test_navigazione_vale_solo_dopo_la_keyword(tmp_path):
    righe, _, _ = esegui(tmp_path, [APRI, [parte("naviga sulla sezione grafo della wiki")],
                                    [parte("Prometheus, naviga sulla sezione grafo della wiki")]])
    assert righe[1]["navigazione"] is None and righe[1]["comando"] is None
    assert righe[2]["navigazione"] == {"vai": "grafo-wiki"} and righe[2]["effetto"] == "navigazione"


def test_navigazione_fuori_sessione_non_esegue_e_non_scrive_testo(tmp_path):
    righe, stato, _ = esegui(tmp_path, [[parte("Prometheus, naviga sul grafo della wiki")]])
    assert righe == [] and stato["comandi_fuori_totale"] == 1
    assert stato["comandi_fuori_sessione"][0]["effetto"] == "ignorato: nessuna sessione aperta"


def test_mutazione_se_cade_il_gating_la_frase_libera_naviga(tmp_path, monkeypatch):
    """Prova della mutazione: con un decidi che accetta la navigazione libera, il test sul gating diventa rosso."""
    from voice.review.logica import navigazione_libera
    orig = S.decidi

    def mutata(testo, in_review, in_pausa=False):
        e = orig(testo, in_review, in_pausa)
        n = navigazione_libera(testo) if (e["comando"] is None and in_review) else None
        if n:
            e.update(comando="naviga", navigazione=n, effetto="navigazione")
        return e
    monkeypatch.setattr(S, "decidi", mutata)
    righe, _, _ = esegui(tmp_path, [APRI, [parte("naviga sulla sezione grafo della wiki")]])
    assert righe[1]["navigazione"] is not None


def test_chiusura_senza_keyword_suggerisce_e_la_sessione_resta_aperta(tmp_path):
    righe, stato, s = esegui(tmp_path, [APRI, [parte("Chiudi la review.")], [parte("altro rilievo")]])
    assert righe[1]["suggerimento"] and righe[1]["comando"] is None
    # il suggerimento resta nella riga ma non e' un evento dell'allowlist: l'Annunciatore non lo pronuncia
    assert s.tts.frasi.count(righe[1]["suggerimento"]) == 0 and s.annunciatore.scartati == 1
    assert righe[2]["suggerimento"] is None and stato["fase"] == "review"


def test_chiusura_con_keyword_chiude(tmp_path):
    righe, stato, s = esegui(tmp_path, [APRI, [parte("Prometheus, chiudi la review")]])
    assert righe[1]["effetto"] == "sessione chiusa"
    assert s.tts.frasi[-1].startswith("Fine della review. 2 segmenti")


def test_schema_dello_stato_a_fine_ascolto(tmp_path):
    _, stato, _ = esegui(tmp_path, [APRI])
    assert stato["stato"] == "fermo" and {"aggiornato", "segmenti", "inizio", "device"} <= set(stato)
    assert stato["fase"] == "review" and stato["aggiornato"].endswith("+00:00")


def test_stato_attivo_e_pausa_anche_nel_silenzio(tmp_path):
    visti, clock, tts = [], Clock(), TtsFinto()
    s = Sessione(str(tmp_path / "x.jsonl"), iter(()), lambda a: [], vad, tts, clock=clock)
    for i, c in enumerate(silenzio(2.0)):
        clock.t += CH
        tts.attivo = i >= 10
        s.alimenta(c)
        if os.path.exists(s.stato_path):
            visti.append(json.load(open(s.stato_path)))
    assert {v["stato"] for v in visti} == {"attivo", "pausa"} or visti[-1]["stato"] in ("attivo", "pausa")
    assert visti[0]["fase"] == "attesa_parola_chiave" and "in_buffer_s" in visti[0]


# --- il refactor non rompe il replay della demo del 24/11 ---------------------------------

@pytest.fixture(scope="module")
def corpus():
    with open(FIXTURE, encoding="utf-8") as f:
        return json.load(f)


def test_il_replay_della_logica_resta_3_su_15(corpus):
    e = replay(corpus)
    assert e["eseguite"] == ["S003", "S034", "S038"] and e["richieste"] == 15


def test_il_motore_con_q009_non_naviga_senza_keyword_e_naviga_con(corpus):
    richieste = [r for r in corpus["segmenti"] if r["tipo"] == "richiesta"]
    assert [r["id"] for r in richieste if decidi(r["frase"], True)["navigazione"]] == []
    con = {r["id"] for r in richieste if decidi("Prometheus, " + r["frase"], True)["navigazione"]}
    assert {"S003", "S034", "S038"} <= con


# ── TSK-1237: esito della navigazione detto dall'Annunciatore dell'ascolto ──────────────────────────────
ESITI = ["eseguita", "ripiego", "nessuna_azione", "agente_non_disponibile", "errore", "sconosciuto"]


def _scrivi_esiti(out, esiti, **extra):
    with open(out + ".esiti.jsonl", "a") as f:
        for i, e in enumerate(esiti):
            f.write(json.dumps({"id": f"S{i + 2:03d}", "esito": e, "t": 0, **extra}, ensure_ascii=False) + "\n")


def test_esiti_solo_nessuna_azione_e_agente_non_disponibile_con_evento_in_allowlist(tmp_path):
    from voice.review.parlato import Annunciatore
    out, tts = str(tmp_path / "e.jsonl"), TtsFinto()
    eventi = []
    ann = Annunciatore(backend=tts.parla)
    orig = ann.annuncia
    ann.annuncia = lambda tipo, frase: eventi.append(tipo) or orig(tipo, frase)
    s = Sessione(out, iter(()), lambda a: [], vad, tts, clock=Clock(), annunciatore=ann)
    # il testo della richiesta, se mai finisse sul canale, non si pronuncia: si usa solo la categoria
    _scrivi_esiti(out, ESITI, testo="Prometeus, apri il pannello segreto", frase="apri il pannello segreto")
    s.esiti()
    assert tts.frasi == ["Non c'è un comando per questo sulla pagina.", "L'agente non è disponibile."]
    assert eventi == ["esito_navigazione", "esito_navigazione"] and s.esiti_pronunciati == 2
    assert not any("segreto" in f for f in tts.frasi)


def test_esiti_gia_presenti_all_avvio_si_saltano_e_la_riga_a_meta_aspetta(tmp_path):
    out, tts = str(tmp_path / "v.jsonl"), TtsFinto()
    _scrivi_esiti(out, ["nessuna_azione"])                     # di un ascolto precedente
    s = Sessione(out, iter(()), lambda a: [], vad, tts, clock=Clock())
    s.esiti()
    assert tts.frasi == []
    with open(out + ".esiti.jsonl", "a") as f:                  # scrittura in corso: niente a capo
        f.write('{"id": "S009", "esito": "agente_non')
    s.esiti()
    assert tts.frasi == []
    with open(out + ".esiti.jsonl", "a") as f:
        f.write('_disponibile", "t": 0}\nnon json\n')
    s.esiti()
    assert tts.frasi == ["L'agente non è disponibile."]


class TtsEco(TtsFinto):
    """Parla per `durata` chunk: intanto il microfono riceve la sua stessa voce (nessuna cancellazione dell'eco)."""

    def __init__(self, durata):
        super().__init__()
        self.durata, self.resta = durata, 0

    def parla(self, f):
        super().parla(f)
        self.resta = self.durata

    def in_corso(self):
        return self.resta > 0


def test_mentre_l_annunciatore_parla_la_frase_non_entra_nella_trascrizione(tmp_path):
    """AC2: la frase dell'esito esce dal TTS della sessione; l'audio di quel tempo si scarta e il
    trascrittore (che la trascriverebbe) non lo riceve."""
    out, clock, tts = str(tmp_path / "a.jsonl"), Clock(), TtsEco(durata=20)
    frase = "Non c'è un comando per questo sulla pagina."
    chiamate = []

    def trascrivi(a):
        chiamate.append(len(a))
        return APRI if len(chiamate) == 1 else [parte(frase)]    # l'eco, se arrivasse, verrebbe trascritta

    def sorgente():
        for c in voce() + silenzio():                            # apre la sessione
            clock.t += CH
            yield c
        _scrivi_esiti(out, ["nessuna_azione"])                   # il navigatore: nessuna azione
        for c in voce(2.0) + silenzio(1.5):                      # il microfono sente la frase detta (2 s)
            clock.t += CH
            if tts.resta:
                tts.resta -= 1
            yield c

    s = Sessione(out, sorgente(), trascrivi, vad, tts, clock=clock)
    s.esegui()
    righe = [json.loads(r) for r in open(out)]
    assert tts.frasi == ["Ascolto la review.", frase]
    assert len(chiamate) == 1 and len(righe) == 1               # solo l'apertura: l'eco non e' trascritta
    assert not any(frase in r["testo"] for r in righe)
    assert s.muto_scartati_s >= 2.0
    assert json.load(open(out + ".stato.json"))["esiti_navigazione_pronunciati"] == 1


# --- Il TTS in review parla solo dall'allowlist dell'Annunciatore; comandi pausa e riprendi ---

class TtsChePretende(TtsFinto):
    """Il motore non deve chiamarlo direttamente: ogni frase passa dall'Annunciatore (backend a parte)."""

    def parla(self, f):
        raise AssertionError(f"chiamata diretta a tts.parla fuori dall'Annunciatore: {f!r}")


def esegui_con_annunciatore(tmp_path, copioni):
    from voice.review.parlato import Annunciatore
    dette = []
    ann = Annunciatore(backend=dette.append)
    out = str(tmp_path / "s.jsonl")
    clock, it = Clock(), iter(copioni)
    chunks = [c for _ in copioni for c in voce() + silenzio()]

    def sorgente():
        for c in chunks:
            clock.t += CH
            yield c

    s = Sessione(out, sorgente(), lambda a: next(it), vad, TtsChePretende(), clock=clock, annunciatore=ann)
    s.esegui()
    righe = [json.loads(r) for r in open(out)] if os.path.exists(out) else []
    return righe, dette, ann, s


def test_in_review_il_tts_diretto_non_si_chiama_mai(tmp_path):
    copioni = [APRI, [parte("Prometeus, perfetto")], [parte("Prometeus, pausa")], [parte("Prometeus, riprendi")],
               [parte("Prometeus, fine review")]]
    righe, dette, ann, _ = esegui_con_annunciatore(tmp_path, copioni)
    assert dette[0] == "Ascolto la review." and dette[-1].startswith("Fine della review.")
    # «Comando non riconosciuto.» non e' in allowlist: scartata e contata, mai pronunciata
    assert "Comando non riconosciuto." not in dette and ann.scartati >= 1


def test_il_suggerimento_di_chiusura_non_e_ammesso(tmp_path):
    copioni = [APRI, [parte("ok, abbiamo finito, chiudi la review")]]
    _, dette, ann, _ = esegui_con_annunciatore(tmp_path, copioni)
    assert dette == ["Ascolto la review."] and ann.scartati == 1


def test_pausa_sospende_la_trascrizione_e_riprendi_la_riprende(tmp_path):
    copioni = [APRI, [parte("Prometeus, pausa")], [parte("parlato in pausa uno")], [parte("parlato in pausa due")],
               [parte("Prometeus, riprendi")], [parte("parlato dopo la ripresa")]]
    righe, dette, _, s = esegui_con_annunciatore(tmp_path, copioni)
    assert [r["testo"] for r in righe] == ["Prometheus, inizia la review", "Prometeus, pausa",
                                           "parlato dopo la ripresa"]
    assert dette == ["Ascolto la review.", "In pausa.", "Riprendo."]
    assert righe[1]["effetto"] == "trascrizione in pausa"
    assert s.pausa_scartati == 3 and not s.in_pausa     # due segmenti + il comando che riprende


def test_in_pausa_gli_altri_comandi_non_valgono_e_la_chiusura_si(tmp_path):
    copioni = [APRI, [parte("Prometeus, pausa")], [parte("Prometeus, rilievo importante")],
               [parte("Prometeus, fine review")]]
    righe, dette, _, s = esegui_con_annunciatore(tmp_path, copioni)
    assert [r["comando"] for r in righe] == ["inizio", "pausa", "fine"]
    assert dette[-1].startswith("Fine della review.") and not s.in_pausa


def test_pausa_senza_sessione_e_riprendi_senza_pausa_sono_ignorati():
    assert decidi("Prometeus, pausa", False)["effetto"] == "ignorato: nessuna sessione aperta"
    assert decidi("Prometeus, riprendi", True)["effetto"] == "ignorato: non in pausa"
    e = decidi("Prometeus, pausa", True)
    assert e["nuova_in_pausa"] and e["parla_tipo"] == "pausa"
    assert decidi("Prometeus, riprendi", True, True)["parla_tipo"] == "riprendi"


def test_lo_stato_scrive_pausa_a_voce_e_muto_tts_come_campi_distinti(tmp_path):
    copioni = [APRI, [parte("Prometeus, pausa")]]
    _, _, _, s = esegui_con_annunciatore(tmp_path, copioni)
    s.in_pausa, s.pausa = True, False
    s._stato()
    d = json.load(open(s.stato_path))
    assert d["in_pausa"] is True and d["muto_durante_tts"] is False
    s.in_pausa, s.pausa = False, True
    s._stato()
    d = json.load(open(s.stato_path))
    assert d["in_pausa"] is False and d["muto_durante_tts"] is True and "inizio" in d
