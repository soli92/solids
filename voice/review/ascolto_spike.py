"""Lanciatore dell'ascolto continuo per la review (EP-117, US-447).

Sottile: microfono, Whisper e sintesi vocale veri sopra il motore `voice/review/sessione.py`, che e'
testato. Nessun audio su disco. Schema di `<sessione>.stato.json` e regole: docstring di sessione.py.

Montaggio (tutto qui, ognuno dei moduli e' provato a parte):
- avvio: `avvio.apri_sessione` e' l'unica via; senza `--consenso` la sessione non parte e non si dice nulla;
- ascolto: `GateParola` davanti a Whisper; fuori sessione senza parola chiave non si trascrive;
- estrazione: `TriggerBlocchi` decide quando, `ModelloEstrattore` (`claude -p`) estrae sul blocco nuovo;
  parte solo con REVIEW_MODELLO_REALE=1 (altrimenti l'estrazione e' spenta e lo stato lo dichiara).

Uso, dalla radice della factory, con l'ambiente vocale (faster-whisper + sounddevice + openwakeword):
    ~/.local/share/soli-voice/venv/bin/python -m voice.review.ascolto_spike \
        --sessione <nome> --consenso [--esterni --informativa <riferimento>] [--device NOME] [--model medium]
La trascrizione sta in `voice_channel.review.transcript_dir` (fuori da ogni repo).
Stop: crea il file <trascrizione>.stop, oppure SIGTERM.
"""
import argparse
import queue
import signal
import subprocess

from voice.review import avvio
from voice.review.blocchi import TriggerBlocchi
from voice.review.gate_parola import GateParola
from voice.review.modello_estrattore import ModelloEstrattore
from voice.review.parlato import Annunciatore
from voice.review.sessione import SILENZIO_MS, SR, Sessione


class TtsSay:
    def __init__(self):
        self.p = None

    def parla(self, frase):
        self.p = subprocess.Popen(["say", "-v", "Alice", frase])

    def in_corso(self):
        return self.p is not None and self.p.poll() is None


def argomenti(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessione", required=True, help="nome della sessione (file <nome>.jsonl)")
    ap.add_argument("--consenso", action="store_true",
                    help="i presenti hanno confermato di essere ascoltati e trascritti; senza, non si parte")
    ap.add_argument("--esterni", action="store_true", help="ci sono persone esterne all'azienda")
    ap.add_argument("--informativa", default=None, help="riferimento all'informativa scritta (con --esterni)")
    ap.add_argument("--device", default=None)
    ap.add_argument("--model", default="medium")
    return ap.parse_args(argv)


def apri(a, config, tts):
    """Apre la sessione con il consenso: ritorna il percorso della trascrizione o solleva."""
    return avvio.apri_sessione(config.review.transcript_dir, a.sessione, Annunciatore(backend=tts.parla),
                               confermato=a.consenso, esterni=a.esterni, informativa=a.informativa,
                               frase=getattr(config.review, "consent_phrase", "") or None)


def monta(trascrizione, sorgente, trascrittore, vad, tts, rilevatore, config, *, device=None,
          ferma=lambda: False, clock=None, modello=None, orologio=None):
    """Sessione completa con i componenti dati. `modello` default: `claude -p` col percorso di configurazione."""
    ref = []
    gate = GateParola(trascrittore, rilevatore, lambda: bool(ref) and ref[0].in_review)
    kw = {"clock": clock} if clock else {}
    s = Sessione(str(trascrizione), sorgente, gate, vad, tts, device=device, ferma=ferma,
                 modello=modello or ModelloEstrattore(eseguibile=config.review.claude_bin or None,
                                           modello=getattr(config.review, "modello", "") or None),
                 trigger=TriggerBlocchi(n_minuti=getattr(config.review, "blocco_minuti", 5),
                                        pausa_s=getattr(config.review, "pausa_blocco_s", 30), orologio=orologio), **kw)
    ref.append(s)
    s.gate = gate
    return s


def main(argv=None):
    from voice.config import load_config
    a = argomenti(argv)
    config = load_config()
    try:
        avvio.verifica_abilitata(config)         # review spenta: rifiuto prima di toccare audio o disco
    except avvio.ReviewSpentaError as e:
        raise SystemExit(f"{e}") from None       # messaggio su stderr, exit 1
    tts = TtsSay()
    trascrizione = apri(a, config, tts)          # solleva senza consenso: nulla parte, nulla e' creato

    import sounddevice as sd
    from faster_whisper import WhisperModel
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    from voice.vad.wake_word import WakeWordDetector

    w = config.wake_word
    rilevatore = WakeWordDetector(w.samples_dir, w.keyword, w.sensitivity, w.min_detections, w.soglia_dtw)
    rilevatore.load()                            # senza rilevatore non si parte: mai «trascrivi tutto»

    fermo = []
    signal.signal(signal.SIGTERM, lambda *_: fermo.append(1))
    modello = WhisperModel(a.model, device="cpu", compute_type="int8")
    opz = VadOptions(min_silence_duration_ms=SILENZIO_MS, threshold=0.35)
    from voice.audio.capture import CodaFrame

    q = CodaFrame()   # limitata: a consumatore fermo scarta i frame piu' vecchi

    def sorgente():
        while True:
            try:
                yield q.get(timeout=0.5)
            except queue.Empty:
                yield None

    def trascrivi(audio):
        segs, _ = modello.transcribe(audio, language="it", vad_filter=False, beam_size=5)
        return segs

    s = monta(trascrizione, sorgente(), trascrivi, lambda b: get_speech_timestamps(b, opz), tts, rilevatore,
              config, device=a.device, ferma=lambda: bool(fermo))
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", device=a.device,
                        callback=lambda indata, *_: q.put_nowait(indata[:, 0].copy()), blocksize=SR // 10):
        s.esegui()


if __name__ == "__main__":
    main()
