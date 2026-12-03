"""voice/vad/wake_word.py — rilevatore della parola chiave «prometeus» (TSK-1233).

Riconosce la parola, non il timbro. Il rilevatore di TSK-1207 confrontava lo spettro medio FFT di
finestre da 80 ms con quello dei primi 256 ms dei campioni: su audio vero non scattava mai (quel
tratto dei campioni e' silenzio) e, corretto il campione, scattava su 42 pezzi di parlato su 99. Lo
spettro medio non conserva l'ordine dei suoni: «prometeus» e «suetemorp» hanno lo stesso spettro.

Approccio (opzione A, scelta dall'utente il 2026-11-26):
  1. ogni campione si ritaglia col VAD silero (`faster_whisper.vad`), cosi' conta dove cade la parola
     e non dove comincia il file; un campione senza parlato e' un errore, non un'impronta di silenzio;
  2. il campione ritagliato diventa una sequenza di embedding vocali di openWakeWord (Google
     speech_embedding: 96 dimensioni ogni 80 ms, addestrato a distinguere i suoni del parlato);
  3. l'audio da giudicare diventa una sequenza dello stesso tipo; un DTW a sottosequenza cerca il
     campione dovunque cada dentro l'audio, e la distanza e' il costo medio lungo il percorso
     (1 - coseno per frame). La sequenza conserva l'ordine dei suoni.
  Scatta se la distanza minima contro i campioni e' <= `soglia_dtw`.

La soglia NON e' misurata: finche' AC2 di TSK-1233 non la ricava dalla curva su audio reale
etichettato, vale `SOGLIA_DTW_PROVVISORIA` con la provenienza in `PROVENIENZA_SOGLIA`.

Tutto in locale: modelli ONNX gia' scaricati con openwakeword, nessuna rete, niente si scrive su
disco. Il modulo si importa anche senza openwakeword: l'import avviene in `load()`.

Uso:
    detector = WakeWordDetector("voice/wake_word_samples")
    detector.load()
    detector.rileva_segmento(audio)        # un segmento intero (gate della review)
    detector.process_chunk(chunk)          # a flusso, 80 ms alla volta (canale a turni)
"""
from __future__ import annotations

import asyncio
import logging
import queue
import threading
import wave
from pathlib import Path
from typing import TYPE_CHECKING, Callable, List, Optional

import numpy as np

if TYPE_CHECKING:
    from voice.audio.capture import AudioCapture

log = logging.getLogger(__name__)

SR = 16000
PAD_S = 0.5                 # silenzio aggiunto ai lati di campioni e segmenti: l'embedding guarda 760 ms
FINESTRA_FLUSSO_S = 2.0     # quanta storia guarda il percorso a flusso
RMS_SILENZIO = 0.003        # sotto questa energia il flusso non si giudica

# Soglia sulla distanza DTW (0 = identico, piu' basso = piu' severo).
SOGLIA_DTW_PROVVISORIA = 0.45
PROVENIENZA_SOGLIA = (
    "provvisoria, NON misurata su parlato reale etichettato: sonda del 2026-11-26 con embedding centrati. "
    "Positivi: i 5 campioni del maintainer, uno escluso a turno, massimo 0,396 (campioni troncati a 2 s). "
    "Negativi: gli stessi rovesciati, minimo 0,528; parlato sintetico di `say` (6 voci it_IT, con "
    "«prometeo» e «promemoria»), minimo 0,500; rumore bianco, minimo 0,794. Va sostituita dal valore "
    "ricavato dalla curva di AC2 (TSK-1233)."
)


# ---------------------------------------------------------------------------
# Utility: Levenshtein edit distance
# ---------------------------------------------------------------------------

def levenshtein(a: str, b: str) -> int:
    """Levenshtein edit distance between two strings (case-sensitive).

    Case-insensitive comparison must be applied by caller
    (es. ``levenshtein(a.lower(), b.lower())``).

    Two-array optimized DP algorithm: O(min(len(a), len(b))) space.
    No external dependencies.

    Examples:
        >>> levenshtein("prometeus", "prometeus")
        0
        >>> levenshtein("prometeus", "prometheus")
        1
        >>> levenshtein("apri il kanban", "prometeus") > 3
        True
    """
    if len(a) < len(b):
        return levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


# ---------------------------------------------------------------------------
# Funzioni pure: ritaglio, WAV, DTW
# ---------------------------------------------------------------------------

def carica_wav(percorso: Path) -> np.ndarray:
    """WAV int16/int32, mono o stereo, a 16 kHz -> float32 mono in [-1, 1]."""
    with wave.open(str(percorso), "rb") as wf:
        n, canali, larghezza, sr = wf.getnframes(), wf.getnchannels(), wf.getsampwidth(), wf.getframerate()
        grezzo = wf.readframes(n)
    if sr != SR:
        raise ValueError(f"{percorso}: frequenza {sr} Hz, attesa {SR}")
    if larghezza == 2:
        x = np.frombuffer(grezzo, dtype=np.int16).astype(np.float32) / 32768.0
    elif larghezza == 4:
        x = np.frombuffer(grezzo, dtype=np.int32).astype(np.float32) / 2_147_483_648.0
    else:
        raise ValueError(f"{percorso}: sample width {larghezza} byte, atteso 2 o 4")
    return x.reshape(-1, canali)[:, 0] if canali > 1 else x


def vad_silero(audio: np.ndarray) -> List[dict]:
    """Tratti di parlato [{start, end}] in campioni, col VAD silero di faster_whisper (locale)."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps  # noqa: PLC0415
    return get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=200, speech_pad_ms=60))


def ritaglia(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]]) -> Optional[np.ndarray]:
    """Dal primo all'ultimo tratto di parlato; None se il VAD non trova parlato."""
    tratti = vad(audio)
    if not tratti:
        return None
    return audio[int(tratti[0]["start"]):int(tratti[-1]["end"])]


def tocca_la_fine(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]], margine_s: float = 0.05) -> bool:
    """True se il parlato arriva a meno di `margine_s` dalla fine: la parola puo' essere troncata."""
    tratti = vad(audio)
    return bool(tratti) and int(tratti[-1]["end"]) >= len(audio) - int(margine_s * SR)


def con_margini(audio: np.ndarray, pad_s: float = PAD_S) -> np.ndarray:
    pad = np.zeros(int(pad_s * SR), dtype=np.float32)
    return np.concatenate([pad, audio.astype(np.float32), pad])


def _normalizza(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.where(n == 0, 1.0, n)


PASSI = ((1, 1), (1, 2), (2, 1))   # pendenza fra 1/2 e 2: niente frame del modello stirati all'infinito


def dtw_sottosequenza(modello: np.ndarray, sequenza: np.ndarray, centro: Optional[np.ndarray] = None) -> float:
    """Costo medio del miglior allineamento di `modello` (n, d) dentro `sequenza` (m, d).

    Inizio e fine liberi sulla sequenza: il modello si cerca dovunque cada. Costo per frame
    1 - coseno; passi (1,1), (1,2), (2,1), cosi' la velocita' di pronuncia puo' variare fra la meta'
    e il doppio ma nessun frame si ripete senza limite (con passi liberi il rumore bianco arrivava
    a 0,125 contro positivi fino a 0,137: sonda del 2026-11-26). `centro` si sottrae ai frame prima
    del coseno: gli embedding grezzi hanno una forte componente comune (tutte le distanze fra 0,04
    e 0,24) che schiaccia le differenze fra i suoni. Fra i predecessori si sceglie il
    costo medio piu' basso; il risultato e' l'accumulato diviso per i frame del percorso. inf se
    nessun allineamento e' possibile.
    """
    if len(modello) == 0 or len(sequenza) == 0:
        return float("inf")
    if centro is not None:
        modello, sequenza = modello - centro, sequenza - centro
    C = 1.0 - _normalizza(modello) @ _normalizza(sequenza).T
    n, m = C.shape
    # Il ciclo interno gira su liste Python: l'indicizzazione numpy per scalare costa molto di piu'.
    Cl = C.tolist()
    inf = float("inf")
    D = [[inf] * m for _ in range(n)]
    L = [[0.0] * m for _ in range(n)]
    D[0], L[0] = Cl[0][:], [1.0] * m                # inizio libero
    for i in range(1, n):
        Ci, Di, Li = Cl[i], D[i], L[i]
        for j in range(1, m):
            migliore, lung = inf, 0.0
            for di, dj in PASSI:
                a, b = i - di, j - dj
                if a >= 0 and b >= 0:
                    la = L[a][b]
                    if la and D[a][b] / la < (migliore / lung if lung else inf):
                        migliore, lung = D[a][b], la
            if lung:
                Di[j], Li[j] = migliore + Ci[j], lung + 1
    D, L = np.array(D), np.array(L)
    ultima = np.where(L[-1] > 0, D[-1] / np.where(L[-1] > 0, L[-1], 1.0), np.inf)
    return float(ultima.min())                      # fine libera


# ---------------------------------------------------------------------------
# Rilevatore
# ---------------------------------------------------------------------------

# Intervallo massimo di attesa su una singola get() della coda del microfono.
ATTESA_FRAME_S = 0.2


class WakeWordDetector:
    """Rilevatore della parola chiave: embedding openWakeWord + DTW contro i campioni ritagliati.

    Args:
        samples_dir: radice dei campioni, `<samples_dir>/<keyword>/*.wav` (16 kHz).
        keyword: parola chiave (default «prometeus»).
        sensitivity: non usata da questo rilevatore (era la soglia di coseno di TSK-1207); resta
            nella firma per i chiamanti esistenti.
        min_detections: valutazioni consecutive sotto soglia per confermare, solo a flusso.
        soglia_dtw: soglia sulla distanza; None = `SOGLIA_DTW_PROVVISORIA`.
        vad: funzione audio -> tratti di parlato; default silero (faster_whisper).
        estrattore: funzione audio int16 -> embedding (k, 96); default openWakeWord, per i test.
    """

    def __init__(
        self,
        samples_dir: str,
        keyword: str = "prometeus",
        sensitivity: float = 0.5,
        min_detections: int = 2,
        soglia_dtw: Optional[float] = None,
        *,
        vad: Optional[Callable[[np.ndarray], List[dict]]] = None,
        estrattore: Optional[Callable[[np.ndarray], np.ndarray]] = None,
    ) -> None:
        self._samples_dir = Path(samples_dir)
        self._keyword = keyword
        self._sensitivity = sensitivity
        self._min_detections = max(1, min_detections)
        self.soglia_dtw = SOGLIA_DTW_PROVVISORIA if soglia_dtw is None else float(soglia_dtw)
        self._vad = vad
        self._estrattore = estrattore
        self._af = None                       # openwakeword AudioFeatures, a flusso
        self.modelli: List[np.ndarray] = []
        self.centro: Optional[np.ndarray] = None
        self.ultima_distanza: float = float("inf")
        self._consecutivi = 0
        self._loaded = False

    # -- caricamento --------------------------------------------------

    def load(self) -> None:
        """Ritaglia i campioni e ne calcola le sequenze di embedding.

        Raises:
            ImportError: openwakeword (o faster_whisper per il VAD) non installato.
            FileNotFoundError: cartella dei campioni assente o senza WAV.
            ValueError: un campione senza parlato (sarebbe un'impronta di silenzio).
        """
        if self._loaded:
            return
        if self._estrattore is None:
            try:
                from openwakeword.utils import AudioFeatures  # noqa: PLC0415
            except ImportError as exc:
                raise ImportError(
                    "openwakeword non trovato. Installa le dipendenze vocali:\n"
                    "    pip install 'openwakeword>=0.6.0'"
                ) from exc
            af = AudioFeatures(inference_framework="onnx")
            self._estrattore = lambda pcm: af._get_embeddings(pcm)
            self._af = AudioFeatures(inference_framework="onnx")
        if self._vad is None:
            self._vad = vad_silero

        cartella = self._samples_dir / self._keyword
        if not cartella.exists():
            raise FileNotFoundError(
                f"Directory sample non trovata: {cartella}\n"
                "Registra i campioni con:\n    python voice/tools/record_samples.py"
            )
        percorsi = sorted(cartella.glob("*.wav"))
        if not percorsi:
            raise FileNotFoundError(
                f"Nessun file WAV trovato in {cartella}\n"
                "Registra i campioni con:\n    python voice/tools/record_samples.py"
            )
        self.modelli = [self.modello_da_audio(carica_wav(p), nome=p.name) for p in percorsi]
        # Centro: media dei frame dei modelli, di 4 s di rumore bianco (seme fisso) e di 2 s di silenzio.
        rumore = np.random.RandomState(0).randn(4 * SR).astype(np.float32) * 0.05
        self.centro = np.vstack(self.modelli + [self.embedding(rumore), self.embedding(np.zeros(2 * SR, np.float32))]).mean(0)
        self._loaded = True

    def modello_da_audio(self, audio: np.ndarray, nome: str = "campione") -> np.ndarray:
        """Sequenza di embedding di un campione ritagliato col VAD."""
        parola = ritaglia(audio, self._vad)
        if parola is None or len(parola) < int(0.1 * SR):
            raise ValueError(f"{nome}: nessun parlato trovato dal VAD; registra di nuovo il campione")
        if tocca_la_fine(audio, self._vad):
            log.warning("%s: il parlato arriva fino alla fine del file, la parola puo' essere troncata", nome)
        return self.embedding(con_margini(parola))

    def embedding(self, audio: np.ndarray) -> np.ndarray:
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        return np.asarray(self._estrattore(pcm), dtype=np.float32).reshape(-1, 96)

    def is_loaded(self) -> bool:
        return self._loaded

    def _richiedi_caricato(self) -> None:
        if not self._loaded:
            raise RuntimeError("WakeWordDetector non caricato. Chiama load() prima.")

    # -- giudizio -----------------------------------------------------

    def distanza(self, sequenza: np.ndarray) -> float:
        """Distanza minima della sequenza di embedding dai campioni."""
        return min((dtw_sottosequenza(m, sequenza, self.centro) for m in self.modelli), default=float("inf"))

    def distanza_segmento(self, audio: np.ndarray) -> float:
        self._richiedi_caricato()
        mono = audio[:, 0] if audio.ndim > 1 else audio.ravel()
        self.ultima_distanza = self.distanza(self.embedding(con_margini(mono)))
        return self.ultima_distanza

    def rileva_segmento(self, audio: np.ndarray, sample_rate: int = SR) -> bool:
        """True se la parola cade dentro il segmento (in qualunque punto)."""
        if sample_rate != SR:
            raise ValueError(f"frequenza {sample_rate} Hz, attesa {SR}")
        return self.distanza_segmento(audio) <= self.soglia_dtw

    def process_chunk(self, audio_chunk: np.ndarray, sample_rate: int = SR) -> bool:
        """A flusso: aggiunge il pezzo e giudica gli ultimi `FINESTRA_FLUSSO_S` secondi.

        Conferma dopo `min_detections` valutazioni consecutive sotto soglia; dopo uno scatto la
        storia si azzera, cosi' la stessa pronuncia non scatta due volte.
        """
        self._richiedi_caricato()
        if sample_rate != SR:
            raise ValueError(f"frequenza {sample_rate} Hz, attesa {SR}")
        mono = audio_chunk[:, 0] if audio_chunk.ndim > 1 else audio_chunk.ravel()
        if self._af is None:                       # estrattore iniettato: finestra ricalcolata
            self._storia = np.concatenate([getattr(self, "_storia", np.zeros(0, np.float32)), mono])
            self._storia = self._storia[-int(FINESTRA_FLUSSO_S * SR):]
            ultimi = self._storia
            if float(np.sqrt(np.mean(mono ** 2))) < RMS_SILENZIO:
                self._consecutivi = 0
                return False
            self.ultima_distanza = self.distanza(self.embedding(ultimi))
        else:
            self._af((np.clip(mono, -1.0, 1.0) * 32767).astype(np.int16))
            if float(np.sqrt(np.mean(mono ** 2))) < RMS_SILENZIO:
                self._consecutivi = 0
                return False
            n = int(FINESTRA_FLUSSO_S * SR / 1280)
            self.ultima_distanza = self.distanza(self._af.get_features(n)[0])
        if self.ultima_distanza <= self.soglia_dtw:
            self._consecutivi += 1
            if self._consecutivi >= self._min_detections:
                self.azzera()
                return True
        else:
            self._consecutivi = 0
        return False

    def azzera(self) -> None:
        self._consecutivi = 0
        self._storia = np.zeros(0, np.float32)
        if self._af is not None:
            self._af.reset()

    async def wait_for_wake_word(self, capture: "AudioCapture") -> None:
        """Legge dalla coda di AudioCapture finche' la parola non scatta (percorso a flusso)."""
        self._richiedi_caricato()
        loop = asyncio.get_running_loop()
        self.azzera()
        fermo = threading.Event()

        def _leggi() -> Optional[np.ndarray]:
            # Attesa a tempo con ripetizione: se il task e' cancellato il thread del pool
            # esce entro ATTESA_FRAME_S invece di restare su get() e consumare il frame successivo.
            while not fermo.is_set():
                try:
                    return capture.queue.get(timeout=ATTESA_FRAME_S)
                except queue.Empty:
                    continue
            return None

        try:
            while True:
                frame = await loop.run_in_executor(None, _leggi)
                if frame is None:
                    return
                if self.process_chunk(frame, SR):
                    log.debug("WakeWord: scattato (distanza=%.3f, soglia=%.3f)", self.ultima_distanza, self.soglia_dtw)
                    return
        finally:
            fermo.set()
