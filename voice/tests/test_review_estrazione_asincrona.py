"""Estrazione fuori dal ciclo audio: con un modello finto lento i segmenti successivi entrano nel JSONL
senza attendere, il risultato arriva dopo e un blocco non parte due volte. Orologio e audio finti."""
import json
import threading
import time

from voice.review.blocchi import TriggerBlocchi
from voice.review.sessione import Sessione
from voice.tests.test_review_sessione import CH, Clock, TtsFinto, parte, silenzio, vad, voce

LENTEZZA_S = 5.0     # durata del modello finto: il test non la aspetta, la rilascia a mano


def _esegui(tmp_path, n_segmenti=6, asincrono=True):
    out = str(tmp_path / "s.jsonl")
    clock = Clock()
    copione = iter([[parte("Prometheus, inizia la review")]] + [[parte(f"rilievo numero {i}")] for i in range(n_segmenti)])
    rilascio = threading.Event()
    stato = {"chiamate": [], "in_volo": 0, "max_in_volo": 0, "finito": False, "terminate": 0}

    def modello(segmenti):
        stato["chiamate"].append([s["id"] for s in segmenti])
        stato["in_volo"] += 1
        stato["max_in_volo"] = max(stato["max_in_volo"], stato["in_volo"])
        rilascio.wait(LENTEZZA_S)                        # modello lento: 5 s, o prima se rilasciato
        stato["in_volo"] -= 1
        stato["terminate"] += 1
        return []

    chunks = [c for _ in range(n_segmenti + 1) for c in voce() + silenzio()]
    visto = {}

    def sorgente():
        for c in chunks:
            clock.t += CH
            yield c
        # audio finito: quanti segmenti sono nel file e il modello e' ancora al lavoro?
        visto["righe"] = sum(1 for _ in open(out))
        visto["terminate_a_fine_audio"] = stato["terminate"]
        visto["t"] = time.monotonic() - visto["t0"]
        rilascio.set()

    s = Sessione(out, sorgente(), lambda a: next(copione), vad, TtsFinto(), clock=clock, modello=modello,
                 trigger=TriggerBlocchi(n_minuti=5, pausa_s=1, orologio=clock), asincrono=asincrono)
    visto["t0"] = time.monotonic()
    s.esegui()
    return s, out, stato, visto


def test_i_segmenti_entrano_nel_jsonl_senza_attendere_il_modello(tmp_path):
    s, out, stato, visto = _esegui(tmp_path)
    assert stato["chiamate"], "l'estrattore doveva partire almeno una volta"
    # a fine audio tutti i segmenti sono scritti e il modello lento non ha ancora finito
    assert visto["righe"] == 7          # l'apertura e 6 rilievi
    assert visto["terminate_a_fine_audio"] == 0
    assert visto["t"] < LENTEZZA_S - 1, f"il ciclo audio ha atteso il modello ({visto['t']:.1f} s)"


def test_un_blocco_non_parte_due_volte_e_i_risultati_arrivano_dopo(tmp_path):
    s, out, stato, visto = _esegui(tmp_path)
    assert stato["max_in_volo"] == 1                      # mai due blocchi insieme
    visti = [i for blocco in stato["chiamate"] for i in blocco]
    assert len(visti) == len(set(visti)), f"un segmento e' andato due volte al modello: {stato['chiamate']}"
    assert visti and visti[-1] == "S007"                  # alla chiusura anche i segmenti arrivati durante il volo
    assert json.load(open(out + ".stato.json"))["stato"] == "fermo"
    assert json.load(open(out + ".estrattore.json"))["cursore"] == "S007"
