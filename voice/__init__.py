"""
voice — Voice Channel Factory module (EP-041).

Opt-in voice interaction channel (STT/TTS) for the multi-agent factory.
The module is an alternative front-end: it sits in front of the existing LLM runtime
without modifying the factory. Enabled only when voice_channel.enabled: true
in factory.config.yaml.

Structure:
    audio/      I/O audio real-time (capture, playback, devices, aec)
    vad/        Voice Activity Detection + endpointing
    stt/        Speech-to-Text (faster-whisper)
    tts/        Text-to-Speech (piper-tts)
    runtime/    FactoryRuntime adapters (the only contact with the runtime)
    core/       Orchestration: state_machine, router, cancellation, session
    app.py      CLI entry point (python -m voice.app)
    config.py   Reads the voice_channel: section of factory.config.yaml
"""

__version__ = "0.1.0"
