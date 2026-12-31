"""voice/vad/wake_word.py — detector of the «prometeus» keyword (TSK-1233).

It recognises the word, not the timbre. The TSK-1207 detector compared the mean FFT spectrum of
80 ms windows with that of the first 256 ms of the samples: on real audio it never fired (that
stretch of the samples is silence) and, once the sample was fixed, it fired on 42 speech pieces
out of 99. The mean spectrum does not keep the order of the sounds: «prometeus» and «suetemorp»
have the same spectrum.

Approach (option A, chosen by the user on 2026-11-26):
  1. every sample is trimmed with the silero VAD (`faster_whisper.vad`), so what counts is where the
     word falls and not where the file starts; a sample without speech is an error, not a silence print;
  2. the trimmed sample becomes a sequence of openWakeWord speech embeddings (Google
     speech_embedding: 96 dimensions every 80 ms, trained to tell speech sounds apart);
  3. the audio to judge becomes a sequence of the same kind; a subsequence DTW looks for the
     sample wherever it falls inside the audio, and the distance is the mean cost along the path
     (1 - cosine per frame). The sequence keeps the order of the sounds.
  It fires if the minimum distance against the samples is <= `soglia_dtw`.

The threshold is NOT measured: until AC2 of TSK-1233 derives it from the curve on real labelled
audio, `PROVISIONAL_DTW_THRESHOLD` applies, with its provenance in `THRESHOLD_PROVENANCE`.

Everything is local: ONNX models already downloaded with openwakeword, no network, nothing is
written to disk. The module can be imported without openwakeword: the import happens in `load()`.

Usage:
    detector = WakeWordDetector("voice/wake_word_samples")
    detector.load()
    detector.detect_segment(audio)        # a whole segment (review gate)
    detector.process_chunk(chunk)          # streaming, 80 ms at a time (turn-based channel)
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
PAD_S = 0.5                 # silence added on both sides of samples and segments: the embedding looks at 760 ms
STREAM_WINDOW_S = 2.0     # how much history the streaming path looks at
RMS_SILENCE = 0.003        # below this energy the stream is not judged

# Threshold on the DTW distance (0 = identical, lower = stricter).
PROVISIONAL_DTW_THRESHOLD = 0.45
THRESHOLD_PROVENANCE = (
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
# Pure functions: trimming, WAV, DTW
# ---------------------------------------------------------------------------

def load_wav(path: Path) -> np.ndarray:
    """WAV int16/int32, mono or stereo, at 16 kHz -> mono float32 in [-1, 1]."""
    with wave.open(str(path), "rb") as wf:
        n, channels, width, sr = wf.getnframes(), wf.getnchannels(), wf.getsampwidth(), wf.getframerate()
        raw = wf.readframes(n)
    if sr != SR:
        raise ValueError(f"{path}: sample rate {sr} Hz, expected {SR}")
    if width == 2:
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif width == 4:
        x = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2_147_483_648.0
    else:
        raise ValueError(f"{path}: sample width {width} bytes, expected 2 or 4")
    return x.reshape(-1, channels)[:, 0] if channels > 1 else x


def vad_silero(audio: np.ndarray) -> List[dict]:
    """Speech stretches [{start, end}] in samples, using faster_whisper's silero VAD (local)."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps  # noqa: PLC0415
    return get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=200, speech_pad_ms=60))


def trim(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]]) -> Optional[np.ndarray]:
    """From the first to the last speech stretch; None if the VAD finds no speech."""
    stretches = vad(audio)
    if not stretches:
        return None
    return audio[int(stretches[0]["start"]):int(stretches[-1]["end"])]


def touches_end(audio: np.ndarray, vad: Callable[[np.ndarray], List[dict]], margin_s: float = 0.05) -> bool:
    """True if speech reaches within `margine_s` of the end: the word may be truncated."""
    stretches = vad(audio)
    return bool(stretches) and int(stretches[-1]["end"]) >= len(audio) - int(margin_s * SR)


def with_margins(audio: np.ndarray, pad_s: float = PAD_S) -> np.ndarray:
    pad = np.zeros(int(pad_s * SR), dtype=np.float32)
    return np.concatenate([pad, audio.astype(np.float32), pad])


def _normalize(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.where(n == 0, 1.0, n)


STEPS = ((1, 1), (1, 2), (2, 1))   # slope between 1/2 and 2: no model frame stretched to infinity


def dtw_subsequence(model: np.ndarray, sequence: np.ndarray, center: Optional[np.ndarray] = None) -> float:
    """Mean cost of the best alignment of `modello` (n, d) inside `sequenza` (m, d).

    Free start and end on the sequence: the model is looked for wherever it falls. Cost per frame
    1 - cosine; steps (1,1), (1,2), (2,1), so the speaking rate can vary between half
    and double but no frame repeats without limit (with free steps white noise reached
    0.125 against positives up to 0.137: probe of 2026-11-26). `centro` is subtracted from the frames
    before the cosine: raw embeddings have a strong common component (all distances between 0.04
    and 0.24) that flattens the differences between sounds. Among the predecessors the
    lowest mean cost is chosen; the result is the accumulated cost divided by the frames of the path.
    inf if no alignment is possible.
    """
    if len(model) == 0 or len(sequence) == 0:
        return float("inf")
    if center is not None:
        model, sequence = model - center, sequence - center
    C = 1.0 - _normalize(model) @ _normalize(sequence).T
    n, m = C.shape
    # The inner loop runs on Python lists: per-scalar numpy indexing costs far more.
    Cl = C.tolist()
    inf = float("inf")
    D = [[inf] * m for _ in range(n)]
    L = [[0.0] * m for _ in range(n)]
    D[0], L[0] = Cl[0][:], [1.0] * m                # free start
    for i in range(1, n):
        Ci, Di, Li = Cl[i], D[i], L[i]
        for j in range(1, m):
            best, lung = inf, 0.0
            for di, dj in STEPS:
                a, b = i - di, j - dj
                if a >= 0 and b >= 0:
                    la = L[a][b]
                    if la and D[a][b] / la < (best / lung if lung else inf):
                        best, lung = D[a][b], la
            if lung:
                Di[j], Li[j] = best + Ci[j], lung + 1
    D, L = np.array(D), np.array(L)
    last_row = np.where(L[-1] > 0, D[-1] / np.where(L[-1] > 0, L[-1], 1.0), np.inf)
    return float(last_row.min())                      # free end


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------

# Maximum wait on a single get() of the microphone queue.
FRAME_WAIT_S = 0.2


class WakeWordDetector:
    """Keyword detector: openWakeWord embeddings + DTW against the trimmed samples.

    Args:
        samples_dir: root of the samples, `<samples_dir>/<keyword>/*.wav` (16 kHz).
        keyword: keyword (default «prometeus»).
        sensitivity: not used by this detector (it was the cosine threshold of TSK-1207); it stays
            in the signature for existing callers.
        min_detections: consecutive evaluations under the threshold to confirm, streaming only.
        soglia_dtw: threshold on the distance; None = `PROVISIONAL_DTW_THRESHOLD`.
        vad: function audio -> speech stretches; default silero (faster_whisper).
        extractor: function int16 audio -> embedding (k, 96); default openWakeWord, injectable for tests.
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
        extractor: Optional[Callable[[np.ndarray], np.ndarray]] = None,
    ) -> None:
        self._samples_dir = Path(samples_dir)
        self._keyword = keyword
        self._sensitivity = sensitivity
        self._min_detections = max(1, min_detections)
        self.soglia_dtw = PROVISIONAL_DTW_THRESHOLD if soglia_dtw is None else float(soglia_dtw)
        self._vad = vad
        self._extractor = extractor
        self._af = None                       # openwakeword AudioFeatures, streaming
        self.models: List[np.ndarray] = []
        self.center: Optional[np.ndarray] = None
        self.last_distance: float = float("inf")
        self._consecutive = 0
        self._loaded = False

    # -- loading ------------------------------------------------------

    def load(self) -> None:
        """Trim the samples and compute their embedding sequences.

        Raises:
            ImportError: openwakeword (or faster_whisper for the VAD) not installed.
            FileNotFoundError: samples directory missing or without WAV files.
            ValueError: a sample without speech (it would be a silence print).
        """
        if self._loaded:
            return
        if self._extractor is None:
            try:
                from openwakeword.utils import AudioFeatures  # noqa: PLC0415
            except ImportError as exc:
                raise ImportError(
                    "openwakeword not found. Install the voice dependencies:\n"
                    "    pip install 'openwakeword>=0.6.0'"
                ) from exc
            af = AudioFeatures(inference_framework="onnx")
            self._extractor = lambda pcm: af._get_embeddings(pcm)
            self._af = AudioFeatures(inference_framework="onnx")
        if self._vad is None:
            self._vad = vad_silero

        directory = self._samples_dir / self._keyword
        if not directory.exists():
            raise FileNotFoundError(
                f"Samples directory not found: {directory}\n"
                "Record the samples with:\n    python voice/tools/record_samples.py"
            )
        paths = sorted(directory.glob("*.wav"))
        if not paths:
            raise FileNotFoundError(
                f"No WAV file found in {directory}\n"
                "Record the samples with:\n    python voice/tools/record_samples.py"
            )
        self.models = [self.model_from_audio(load_wav(p), name=p.name) for p in paths]
        # Centre: mean of the model frames, of 4 s of white noise (fixed seed) and of 2 s of silence.
        noise = np.random.RandomState(0).randn(4 * SR).astype(np.float32) * 0.05
        self.center = np.vstack(self.models + [self.embedding(noise), self.embedding(np.zeros(2 * SR, np.float32))]).mean(0)
        self._loaded = True

    def model_from_audio(self, audio: np.ndarray, name: str = "sample") -> np.ndarray:
        """Embedding sequence of a sample trimmed with the VAD."""
        word = trim(audio, self._vad)
        if word is None or len(word) < int(0.1 * SR):
            raise ValueError(f"{name}: no speech found by the VAD; record the sample again")
        if touches_end(audio, self._vad):
            log.warning("%s: speech reaches the end of the file, the word may be truncated", name)
        return self.embedding(with_margins(word))

    def embedding(self, audio: np.ndarray) -> np.ndarray:
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        return np.asarray(self._extractor(pcm), dtype=np.float32).reshape(-1, 96)

    def is_loaded(self) -> bool:
        return self._loaded

    def _require_loaded(self) -> None:
        if not self._loaded:
            raise RuntimeError("WakeWordDetector not loaded. Call load() first.")

    # -- judgment -----------------------------------------------------

    def distance(self, sequence: np.ndarray) -> float:
        """Minimum distance of the embedding sequence from the samples."""
        return min((dtw_subsequence(m, sequence, self.center) for m in self.models), default=float("inf"))

    def segment_distance(self, audio: np.ndarray) -> float:
        self._require_loaded()
        mono = audio[:, 0] if audio.ndim > 1 else audio.ravel()
        self.last_distance = self.distance(self.embedding(with_margins(mono)))
        return self.last_distance

    def detect_segment(self, audio: np.ndarray, sample_rate: int = SR) -> bool:
        """True if the word falls inside the segment (anywhere)."""
        if sample_rate != SR:
            raise ValueError(f"sample rate {sample_rate} Hz, expected {SR}")
        return self.segment_distance(audio) <= self.soglia_dtw

    def process_chunk(self, audio_chunk: np.ndarray, sample_rate: int = SR) -> bool:
        """Streaming: add the piece and judge the last `STREAM_WINDOW_S` seconds.

        Confirms after `min_detections` consecutive evaluations under the threshold; after a hit the
        history is reset, so the same utterance does not fire twice.
        """
        self._require_loaded()
        if sample_rate != SR:
            raise ValueError(f"sample rate {sample_rate} Hz, expected {SR}")
        mono = audio_chunk[:, 0] if audio_chunk.ndim > 1 else audio_chunk.ravel()
        if self._af is None:                       # injected extractor: window recomputed
            self._history = np.concatenate([getattr(self, "_history", np.zeros(0, np.float32)), mono])
            self._history = self._history[-int(STREAM_WINDOW_S * SR):]
            latest = self._history
            if float(np.sqrt(np.mean(mono ** 2))) < RMS_SILENCE:
                self._consecutive = 0
                return False
            self.last_distance = self.distance(self.embedding(latest))
        else:
            self._af((np.clip(mono, -1.0, 1.0) * 32767).astype(np.int16))
            if float(np.sqrt(np.mean(mono ** 2))) < RMS_SILENCE:
                self._consecutive = 0
                return False
            n = int(STREAM_WINDOW_S * SR / 1280)
            self.last_distance = self.distance(self._af.get_features(n)[0])
        if self.last_distance <= self.soglia_dtw:
            self._consecutive += 1
            if self._consecutive >= self._min_detections:
                self.reset()
                return True
        else:
            self._consecutive = 0
        return False

    def reset(self) -> None:
        self._consecutive = 0
        self._history = np.zeros(0, np.float32)
        if self._af is not None:
            self._af.reset()

    async def wait_for_wake_word(self, capture: "AudioCapture") -> None:
        """Read from the AudioCapture queue until the word fires (streaming path)."""
        self._require_loaded()
        loop = asyncio.get_running_loop()
        self.reset()
        stop_event = threading.Event()

        def _read() -> Optional[np.ndarray]:
            # Timed wait with retry: if the task is cancelled the pool thread
            # exits within FRAME_WAIT_S instead of staying on get() and consuming the next frame.
            while not stop_event.is_set():
                try:
                    return capture.queue.get(timeout=FRAME_WAIT_S)
                except queue.Empty:
                    continue
            return None

        try:
            while True:
                frame = await loop.run_in_executor(None, _read)
                if frame is None:
                    return
                if self.process_chunk(frame, SR):
                    log.debug("WakeWord: fired (distance=%.3f, threshold=%.3f)", self.last_distance, self.soglia_dtw)
                    return
        finally:
            stop_event.set()
