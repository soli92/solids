"""
voice/audio/aec.py — AECProcessor: abstract interface + concrete implementations.

Position in the chain:  capture → AEC → VAD → ...  (US-147 AC5)

Architecture (US-147 Technical Notes, implementations):
    AEC (echo cancellation) != noise reduction.
    A real AEC needs the far-end reference (the TTS frames being played) to
    subtract the correlated echo from the microphone signal. Noise reduction
    (NoiseReduceProcessor) has no far-end reference: on its own it does not cancel
    the echo correlated with the TTS; it is only a complementary pre-filter or a
    degraded fallback.

    | Class                 | Far-end reference | What it removes               |
    |-----------------------|-------------------|-------------------------------|
    | WebRTCAPMProcessor    | Yes               | echo correlated with the TTS  |
    | SpeexDSPProcessor     | Yes               | echo correlated with the TTS (lite) |
    | NoiseReduceProcessor  | No                | stationary ambient noise      |
    | NoOpProcessor         | —                 | pure pass-through             |

Graceful degradation (US-147 AC3, AC4):
    If aec.enabled=False → NoOpProcessor (no import, zero overhead).
    If aec.enabled=True but the provider cannot be installed:
        webrtc-apm → speexdsp → noisereduce (noise only) → NoOp + headphones WARNING.

Frame format:
    mic_frame / reference_frame: numpy float32, shape (N,) — mono 1D.
    The caller is responsible for flattening (N, 1) to (N,) if needed
    (cf. voice/audio/capture.py: indata shape = (blocksize, channels)).

Uso:
    from voice.config import load_config
    from voice.audio.aec import create_aec_processor

    cfg = load_config()
    processor = create_aec_processor(cfg.aec)   # usa cfg.aec (AECConfig)
    filtered = processor.process(mic_frame, reference_frame)
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# Expected sampling rate (consistent with the AudioCapture default)
_DEFAULT_SAMPLE_RATE: int = 16_000


# ---------------------------------------------------------------------------
# Abstract interface
# ---------------------------------------------------------------------------

class AECProcessor(ABC):
    """
    Abstract interface for Acoustic Echo Cancellation.

    Filters the acoustic echo out of the audio captured by the microphone (near-end)
    using the TTS signal being played (far-end reference) when available.

    Concrete implementations are responsible for:
    - lazily importing third-party libraries;
    - managing their own internal state (resettable via reset());
    - keeping the same shape on input/output: (N,) float32.
    """

    @abstractmethod
    def process(
        self,
        mic_frame: np.ndarray,
        reference_frame: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """
        Filter the echo out of the microphone frame.

        Args:
            mic_frame:       PCM float32, shape (N,) — near-end signal (microphone).
            reference_frame: PCM float32, shape (N,) — far-end signal (TTS being
                             played); None if unavailable. Real AEC implementations
                             (WebRTC, Speex) need this reference to cancel the
                             echo correlated with the TTS.

        Returns:
            PCM float32, shape (N,) — filtered frame (echo-cancelled or pass-through).
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """
        Reinitialise the internal state of the processor.

        Call it between distinct voice sessions or after long pauses so that
        leftover AEC state does not contaminate the following frames.
        """
        ...


# ---------------------------------------------------------------------------
# NoOpProcessor — pure pass-through (default when aec.enabled: false)
# ---------------------------------------------------------------------------

class NoOpProcessor(AECProcessor):
    """
    Pure pass-through: returns mic_frame unchanged.

    Zero imports, zero overhead. Used by default when aec.enabled=False
    (US-147 AC3) or as the last fallback of the graceful cascade (AC4).
    With headphones this is the correct behaviour (physically separate channels).
    """

    def process(
        self,
        mic_frame: np.ndarray,
        reference_frame: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        return mic_frame

    def reset(self) -> None:
        pass  # no internal state


# ---------------------------------------------------------------------------
# WebRTCAPMProcessor — primary provider (webrtc-apm)
# ---------------------------------------------------------------------------

class WebRTCAPMProcessor(AECProcessor):
    """
    AEC through the WebRTC Audio Processing Module (APM).

    Uses the Python binding of the WebRTC APM for echo cancellation.
    It needs the far-end reference (the TTS frames being played) for correlation.

    INSTALLATION NOTE: the webrtc_audio_processing binding is not on PyPI as a
    standard package. Install through a prebuilt wheel or build from
    source (documented in the runbook voice-channel-installation.md, Phase 4).
    If it is not installed, this constructor raises ImportError with a clear message.

    Parameters:
        sample_rate: sampling rate (default 16000 Hz).
        frame_size:  frame size in samples (default 160 = 10 ms @ 16kHz).
    """

    def __init__(
        self,
        sample_rate: int = _DEFAULT_SAMPLE_RATE,
        frame_size: int = 160,
    ) -> None:
        # Lazy import: do not import at module level (US-147 AC3).
        try:
            import webrtc_audio_processing as webrtc_apm  # noqa: PLC0415
            self._webrtc_apm = webrtc_apm
        except ImportError as exc:
            raise ImportError(
                "WebRTC APM is not installed. Use headphones or install the binding. "
                "See the runbook voice-channel-installation.md, section 'Phase 4 (optional): "
                "AEC for speakers' for the installation instructions."
            ) from exc

        self._sample_rate = sample_rate
        self._frame_size = frame_size
        self._apm = self._build_apm()

    def _build_apm(self) -> object:
        """Build and configure the APM instance with AEC enabled."""
        try:
            apm = self._webrtc_apm.AudioProcessingModule()
            # Enable AEC (echo cancellation)
            if hasattr(apm, "enable_echo_cancellation"):
                apm.enable_echo_cancellation(True)
            elif hasattr(apm, "set_config"):
                # Alternative API present in some versions of the binding
                cfg = self._webrtc_apm.Config()
                if hasattr(cfg, "echo_canceller"):
                    cfg.echo_canceller.enabled = True
                apm.set_config(cfg)
            return apm
        except Exception as exc:  # noqa: BLE001
            # If the APM instance does not support AEC, log a WARNING and pass through.
            logger.warning(
                "WebRTC APM is installed but AEC is not supported by the available API. "
                "The processor will act as a pass-through. "
                "Detail: %s", exc
            )
            return None

    def process(
        self,
        mic_frame: np.ndarray,
        reference_frame: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        if self._apm is None:
            # APM not working: pass-through (already logged in the constructor)
            return mic_frame

        if reference_frame is None:
            # Without a far-end reference the AEC cannot operate: pass-through.
            logger.debug(
                "WebRTCAPMProcessor.process: reference_frame=None, pass-through."
            )
            return mic_frame

        try:
            # Convert to int16 PCM for the WebRTC APM API (expected by many versions
            # of the binding as int16 linear PCM).
            mic_i16 = (np.clip(mic_frame, -1.0, 1.0) * 32767).astype(np.int16)
            ref_i16 = (np.clip(reference_frame, -1.0, 1.0) * 32767).astype(np.int16)

            # Process in chunks of frame_size if the frame is longer.
            if len(mic_i16) <= self._frame_size:
                mic_chunks = [mic_i16]
                ref_chunks = [ref_i16]
            else:
                mic_chunks = [
                    mic_i16[i : i + self._frame_size]
                    for i in range(0, len(mic_i16), self._frame_size)
                ]
                ref_chunks = [
                    ref_i16[i : i + self._frame_size]
                    for i in range(0, len(ref_i16), self._frame_size)
                ]

            out_chunks = []
            for m_chunk, r_chunk in zip(mic_chunks, ref_chunks):
                # Pad the last chunk if it is not a multiple of frame_size
                if len(m_chunk) < self._frame_size:
                    pad = self._frame_size - len(m_chunk)
                    m_chunk = np.pad(m_chunk, (0, pad))
                    r_chunk = np.pad(r_chunk, (0, pad)) if len(r_chunk) < self._frame_size else r_chunk[: self._frame_size]

                # API 1: process_capture_frame + set_stream_delay (standard binding)
                if hasattr(self._apm, "process_capture_frame"):
                    if hasattr(self._apm, "set_stream_delay_ms"):
                        self._apm.set_stream_delay_ms(0)
                    out_chunk = self._apm.process_capture_frame(m_chunk, r_chunk)
                # API 2: process with signature (mic, ref), alternative versions
                elif hasattr(self._apm, "process"):
                    out_chunk = self._apm.process(m_chunk, r_chunk)
                else:
                    # Unrecognised API: pass the chunk through
                    out_chunk = m_chunk

                out_chunks.append(out_chunk)

            # Reassemble and convert to float32
            out_i16 = np.concatenate(out_chunks)[: len(mic_frame)]
            return out_i16.astype(np.float32) / 32767.0

        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "WebRTCAPMProcessor.process: error while processing (%s). "
                "Pass-through for this frame.", exc
            )
            return mic_frame

    def reset(self) -> None:
        """Reinitialise the APM for a new session."""
        if self._apm is not None:
            try:
                if hasattr(self._apm, "initialize"):
                    self._apm.initialize()
            except Exception as exc:  # noqa: BLE001
                logger.debug("WebRTCAPMProcessor.reset: %s", exc)
            # Rebuild the instance on error or when reset is not supported
            self._apm = self._build_apm()


# ---------------------------------------------------------------------------
# SpeexDSPProcessor — lightweight alternative (speexdsp)
# ---------------------------------------------------------------------------

class SpeexDSPProcessor(AECProcessor):
    """
    AEC through the SpeexDSP EchoCanceller.

    Lightweight alternative to WebRTC APM. It also needs the far-end reference
    (the TTS frames being played) to cancel the correlated echo.
    Installation: pip install speexdsp

    Lower quality than WebRTC APM but enough to mitigate the VAD false triggers
    caused by TTS on speakers (US-147 Technical Notes).

    Parameters:
        sample_rate:   sampling rate (default 16000 Hz).
        frame_size:    frame size in samples (default 160 = 10 ms @ 16kHz).
        filter_length: AEC filter length in samples (default 1600 = 100 ms).
    """

    def __init__(
        self,
        sample_rate: int = _DEFAULT_SAMPLE_RATE,
        frame_size: int = 160,
        filter_length: int = 1600,
    ) -> None:
        # Lazy import: do not import at module level (US-147 AC3).
        try:
            import speexdsp  # noqa: PLC0415
            self._speexdsp = speexdsp
        except ImportError as exc:
            raise ImportError(
                "speexdsp is not installed. "
                "Install with: pip install speexdsp"
            ) from exc

        self._sample_rate = sample_rate
        self._frame_size = frame_size
        self._filter_length = filter_length
        self._echo_canceller = self._build_canceller()

    def _build_canceller(self) -> object:
        """Build the SpeexEchoState instance."""
        try:
            # Standard speexdsp API: EchoCanceller(frame_size, filter_length)
            if hasattr(self._speexdsp, "EchoCanceller"):
                return self._speexdsp.EchoCanceller(
                    self._frame_size, self._filter_length
                )
            # Alternative API: SpeexEchoState
            elif hasattr(self._speexdsp, "SpeexEchoState"):
                return self._speexdsp.SpeexEchoState(
                    self._frame_size, self._filter_length
                )
            else:
                logger.warning(
                    "speexdsp is installed but no EchoCanceller API was found. "
                    "The processor will act as a pass-through."
                )
                return None
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "SpeexDSPProcessor: error while building the canceller "
                "(%s). Pass-through active.", exc
            )
            return None

    def process(
        self,
        mic_frame: np.ndarray,
        reference_frame: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        if self._echo_canceller is None:
            return mic_frame

        if reference_frame is None:
            logger.debug(
                "SpeexDSPProcessor.process: reference_frame=None, pass-through."
            )
            return mic_frame

        try:
            # speexdsp opera su int16 PCM
            mic_i16 = (np.clip(mic_frame, -1.0, 1.0) * 32767).astype(np.int16)
            ref_i16 = (np.clip(reference_frame, -1.0, 1.0) * 32767).astype(np.int16)

            # Process in chunks of frame_size
            out_chunks = []
            for i in range(0, len(mic_i16), self._frame_size):
                m_chunk = mic_i16[i : i + self._frame_size]
                r_chunk = ref_i16[i : i + self._frame_size]

                # Pad if necessary
                if len(m_chunk) < self._frame_size:
                    pad = self._frame_size - len(m_chunk)
                    m_chunk = np.pad(m_chunk, (0, pad))
                if len(r_chunk) < self._frame_size:
                    pad = self._frame_size - len(r_chunk)
                    r_chunk = np.pad(r_chunk, (0, pad))

                # API speexdsp: echo_cancel(mic_frame, reference_frame)
                if hasattr(self._echo_canceller, "echo_cancel"):
                    out_chunk = self._echo_canceller.echo_cancel(m_chunk, r_chunk)
                elif hasattr(self._echo_canceller, "process"):
                    out_chunk = self._echo_canceller.process(m_chunk, r_chunk)
                else:
                    out_chunk = m_chunk

                out_chunks.append(np.asarray(out_chunk, dtype=np.int16))

            out_i16 = np.concatenate(out_chunks)[: len(mic_frame)]
            return out_i16.astype(np.float32) / 32767.0

        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "SpeexDSPProcessor.process: error (%s). Pass-through for this frame.",
                exc,
            )
            return mic_frame

    def reset(self) -> None:
        """Reinitialise the AEC filter (new voice session)."""
        try:
            if self._echo_canceller is not None and hasattr(
                self._echo_canceller, "reset"
            ):
                self._echo_canceller.reset()
            else:
                # Rebuild the instance if reset() is not available
                self._echo_canceller = self._build_canceller()
        except Exception as exc:  # noqa: BLE001
            logger.debug("SpeexDSPProcessor.reset: %s", exc)
            self._echo_canceller = self._build_canceller()


# ---------------------------------------------------------------------------
# NoiseReduceProcessor — complementary pre-filter (noisereduce)
# ---------------------------------------------------------------------------

class NoiseReduceProcessor(AECProcessor):
    """
    Stationary-noise pre-filter based on noisereduce (spectral gating).

    IMPORTANT: this is NOT a real AEC: it uses no far-end reference and does
    not remove the echo correlated with the TTS. It is only useful as an extra
    stage after a real AEC to clean up ambient noise, or as a degraded
    fallback when no AEC with a far-end reference can be installed. In the
    latter case the runbook must recommend "headphones as mitigation", since
    this processor does NOT solve the false triggers caused by TTS played on
    speakers (US-147 Technical Notes, graceful degradation).

    Installation: pip install noisereduce

    Parameters:
        sample_rate:      sampling rate (default 16000 Hz).
        stationary:       True = stationary-noise reduction (more stable,
                          fewer artefacts); False = non-stationary (more
                          aggressive, better suited to varying noise).
        prop_decrease:    reduction factor (0.0-1.0, default 0.9).
    """

    def __init__(
        self,
        sample_rate: int = _DEFAULT_SAMPLE_RATE,
        stationary: bool = True,
        prop_decrease: float = 0.9,
    ) -> None:
        # Lazy import: do not import at module level (US-147 AC3).
        try:
            import noisereduce as nr  # noqa: PLC0415
            self._nr = nr
        except ImportError as exc:
            raise ImportError(
                "noisereduce is not installed. "
                "Install with: pip install noisereduce"
            ) from exc

        self._sample_rate = sample_rate
        self._stationary = stationary
        self._prop_decrease = prop_decrease

    def process(
        self,
        mic_frame: np.ndarray,
        reference_frame: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """
        Apply spectral gating to reduce stationary noise.

        reference_frame is IGNORED: this processor has no far-end reference
        and does not cancel the echo correlated with the TTS. The parameter
        is there only to honour the AECProcessor interface.
        """
        # reference_frame ignored, as documented above
        try:
            out = self._nr.reduce_noise(
                y=mic_frame,
                sr=self._sample_rate,
                stationary=self._stationary,
                prop_decrease=self._prop_decrease,
            )
            return out.astype(np.float32)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "NoiseReduceProcessor.process: error (%s). Pass-through for this frame.",
                exc,
            )
            return mic_frame

    def reset(self) -> None:
        """No-op: noisereduce is stateless (each call is independent)."""
        pass


# ---------------------------------------------------------------------------
# Factory function: fallback cascade
# ---------------------------------------------------------------------------

def create_aec_processor(config) -> AECProcessor:
    """
    Create the appropriate AEC processor from the AECConfig config.

    Fallback cascade (US-147 AC4, Technical Notes, graceful degradation):
        webrtc-apm → speexdsp → noisereduce (noise only) → NoOp + headphones warning.

    Args:
        config: AECConfig (from VoiceConfig.aec).
                It must have the attributes:
                  - enabled: bool
                  - provider: str ('webrtc-apm' | 'speexdsp' | 'noisereduce')

    Returns:
        The most capable AECProcessor instance installable on the current system.

    Notes:
        - If config.enabled=False: returns NoOpProcessor without importing (AC3).
        - If config.enabled=True but the provider cannot be installed: graceful
          fallback with a WARNING, no crash (AC4).
        - The 'webrtc-apm' provider is the only MVP provider (US-147 AC2).
    """
    # AC3: aec.enabled=False → NoOpProcessor, zero import
    if not config.enabled:
        return NoOpProcessor()

    provider = getattr(config, "provider", "webrtc-apm")

    # ---- webrtc-apm (primary provider) -------------------------------------
    if provider == "webrtc-apm":
        try:
            processor = WebRTCAPMProcessor()
            logger.info("AEC: WebRTCAPMProcessor active.")
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC webrtc-apm not available: %s. "
                "Trying speexdsp.", exc
            )

        # Fallback 1: speexdsp
        try:
            processor = SpeexDSPProcessor()
            logger.warning(
                "AEC: WebRTC APM not available. Using SpeexDSPProcessor (lower "
                "quality). For better results install the WebRTC APM binding "
                "(see the runbook voice-channel-installation.md, Phase 4)."
            )
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC speexdsp not available: %s. "
                "Trying noisereduce (noise reduction ONLY, NOT AEC).", exc
            )

        # Fallback 2: noisereduce (degraded: not a real AEC)
        try:
            processor = NoiseReduceProcessor()
            logger.warning(
                "AEC: WebRTC APM and SpeexDSP not available. "
                "Using NoiseReduceProcessor (stationary noise reduction ONLY; "
                "it does NOT cancel the TTS echo). "
                "RECOMMENDATION: use headphones to avoid VAD false triggers from "
                "speakers, or install webrtc-apm or speexdsp "
                "(see the runbook voice-channel-installation.md, Phase 4)."
            )
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC noisereduce not available: %s. "
                "Degrading to NoOpProcessor.", exc
            )

        # Final fallback: NoOp + headphones warning
        logger.warning(
            "AEC: no AEC provider installed (webrtc-apm, speexdsp, noisereduce). "
            "The system starts without echo cancellation. "
            "CRITICAL RECOMMENDATION: use headphones to avoid VAD false triggers and "
            "self barge-in caused by TTS audio on speakers. "
            "To enable AEC, see the runbook voice-channel-installation.md, Phase 4."
        )
        return NoOpProcessor()

    # ---- speexdsp (explicit provider) -------------------------------------
    elif provider == "speexdsp":
        try:
            processor = SpeexDSPProcessor()
            logger.info("AEC: SpeexDSPProcessor active.")
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC speexdsp not available: %s. "
                "Trying noisereduce (noise reduction ONLY, NOT AEC).", exc
            )

        try:
            processor = NoiseReduceProcessor()
            logger.warning(
                "AEC: SpeexDSP not available. "
                "Using NoiseReduceProcessor (NOT a real AEC). "
                "RECOMMENDATION: use headphones."
            )
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC noisereduce not available: %s. NoOpProcessor active.", exc
            )
        logger.warning(
            "AEC: no provider available. Starting without AEC. Use headphones."
        )
        return NoOpProcessor()

    # ---- noisereduce (explicit provider, noise reduction only) -------------
    elif provider == "noisereduce":
        try:
            processor = NoiseReduceProcessor()
            logger.warning(
                "AEC: NoiseReduceProcessor active (provider='noisereduce'). "
                "WARNING: this is NOT a real AEC and does not cancel the TTS echo. "
                "Use headphones or choose provider='webrtc-apm' for a real AEC."
            )
            return processor
        except ImportError as exc:
            logger.warning(
                "AEC noisereduce not available: %s. NoOpProcessor active.", exc
            )
        return NoOpProcessor()

    # ---- unknown provider: safe fallback -----------------------------------
    else:
        logger.warning(
            "AEC: unknown provider %r. Falling back to the webrtc-apm cascade.", provider
        )
        # Run again with the default provider
        from dataclasses import replace  # noqa: PLC0415
        try:
            config_default = replace(config, provider="webrtc-apm")
            return create_aec_processor(config_default)
        except TypeError:
            # config is not a dataclass: set the attribute directly
            object.__setattr__(config, "provider", "webrtc-apm")
            return create_aec_processor(config)


# Alias kept for compatibility (create_processor)
create_processor = create_aec_processor
