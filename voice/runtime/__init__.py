# voice/runtime — FactoryRuntime adapters (the only contact with the LLM runtime)
#
# Exports the public contract of the sub-package:
#   - FactoryRuntime (ABC) + event taxonomy (factory_runtime.py)
#   - MockAdapter — test adapter, no LLM dependency (always available)
#   - CustomLoopAdapter (Option B) — available only if 'anthropic' is installed
#   - OllamaAdapter — local runtime via Ollama HTTP ndjson; needs httpx
#     (transitive dependency of 'anthropic') or urllib.request as a fallback
#
# Lazy import of the LLM adapters: do not import them at module level
# if their dependencies are not installed (EP-041, optional dependencies).
from voice.runtime.factory_runtime import (
    Acknowledgment,
    Artifact,
    Done,
    Error,
    FactoryRuntime,
    Progress,
    Question,
    RuntimeEvent,
    SpokenSummary,
)
from voice.runtime.mock_adapter import MockAdapter

__all__ = [
    "FactoryRuntime",
    "RuntimeEvent",
    "Acknowledgment",
    "Progress",
    "SpokenSummary",
    "Artifact",
    "Question",
    "Done",
    "Error",
    "MockAdapter",
    # CustomLoopAdapter: imported explicitly by the consumer when anthropic is available
    # from voice.runtime.custom_loop_adapter import CustomLoopAdapter
    # OllamaAdapter: imported explicitly by the consumer (httpx is a transitive dependency)
    # from voice.runtime.ollama_adapter import OllamaAdapter
]
