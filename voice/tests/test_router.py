"""voice/tests/test_router.py — EventRouter and spoken_summary_extractor tests.

Covers the critical invariants of the routing layer (US-145, EP-041 §Constraint):
  INV-1: Artifact does NOT reach tts_queue (AC3 — non-negotiable)
  INV-2: SpokenSummary, Acknowledgment, Question reach tts_queue (AC1)
  INV-3: Done and Error close the turn (route() returns False)
  INV-4: _to_tts discards types not in TTS_ALLOWED with a WARNING (AC5)
  INV-5: spoken_summary_extractor separates text from markdown fences (AC2)

Framework: pytest + a module loop (run_until_complete) — no pytest-asyncio required.
No audio hardware or LLM involved.
"""
from __future__ import annotations

import asyncio
import io
import logging
from unittest.mock import AsyncMock, patch

import pytest

from voice.core.router import EventRouter, spoken_summary_extractor
from voice.runtime.factory_runtime import (
    Acknowledgment,
    Artifact,
    Done,
    Error,
    Progress,
    Question,
    SpokenSummary,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


# A single loop for queue and coroutine. With asyncio.run() each call opened a new
# loop, while the Queue was born outside any loop: on Python 3.9 it binds to the current
# loop at construction and, after the first asyncio.run(), there is none left.
_LOOP = asyncio.new_event_loop()


def teardown_module(module) -> None:
    _LOOP.close()


def _make_router() -> tuple[EventRouter, asyncio.Queue, io.StringIO]:
    """Create an EventRouter with an inspectable sink and queue."""
    asyncio.set_event_loop(_LOOP)
    tts_queue: asyncio.Queue = asyncio.Queue()
    sink = io.StringIO()
    router = EventRouter(tts_queue=tts_queue, visual_sink=sink)
    return router, tts_queue, sink


def _run(coro):
    return _LOOP.run_until_complete(coro)


# ===========================================================================
# spoken_summary_extractor — pure unit, no IO
# ===========================================================================


class TestSpokenSummaryExtractor:
    def test_empty_string_returns_empty_lists(self):
        spoken, artifact = spoken_summary_extractor("")
        assert spoken == []
        assert artifact == []

    def test_plain_text_no_fence_goes_to_spoken(self):
        spoken, artifact = spoken_summary_extractor("Ho analizzato i task aperti.")
        assert spoken == ["Ho analizzato i task aperti."]
        assert artifact == []

    def test_code_fence_splits_correctly(self):
        text = "Ecco il risultato:\n```python\nprint('ciao')\n```\nFatto."
        spoken, artifact = spoken_summary_extractor(text)
        assert any("Ecco il risultato" in p for p in spoken)
        assert any("Fatto" in p for p in spoken)
        assert any("print('ciao')" in a for a in artifact)

    def test_only_fence_goes_to_artifact_not_spoken(self):
        text = "```diff\n+riga aggiunta\n```"
        spoken, artifact = spoken_summary_extractor(text)
        assert any("+riga aggiunta" in a for a in artifact)
        # no text outside fence
        assert all("diff" not in p for p in spoken)

    def test_multiple_fences_produce_multiple_artifacts(self):
        text = (
            "Prima parte.\n"
            "```python\ncodice_a()\n```\n"
            "Mezzo.\n"
            "```json\n{\"ok\": true}\n```\n"
            "Fine."
        )
        spoken, artifact = spoken_summary_extractor(text)
        assert len(artifact) == 2
        assert sum(1 for p in spoken if p) >= 1  # at least one spoken segment

    def test_whitespace_only_string_returns_empty(self):
        spoken, artifact = spoken_summary_extractor("   \n  ")
        assert spoken == []
        assert artifact == []


# ===========================================================================
# EventRouter.route() — routing invariants
# ===========================================================================


class TestEventRouterRoute:
    def test_spoken_summary_goes_to_tts_queue_and_continues(self):
        router, q, sink = _make_router()
        result = _run(router.route(SpokenSummary("Ho trovato tre task aperti.")))
        assert result is True
        assert q.get_nowait() == "Ho trovato tre task aperti."
        assert q.empty()

    def test_acknowledgment_goes_to_tts_queue_and_continues(self):
        router, q, sink = _make_router()
        result = _run(router.route(Acknowledgment("ricevuto, elaboro...")))
        assert result is True
        assert q.get_nowait() == "ricevuto, elaboro..."

    def test_question_goes_to_tts_queue_and_continues(self):
        router, q, sink = _make_router()
        result = _run(router.route(Question("Confermi l'operazione?")))
        assert result is True
        assert q.get_nowait() == "Confermi l'operazione?"

    def test_artifact_never_reaches_tts_queue(self):
        """INV-1: Artifact.content must NEVER reach tts_queue (AC3)."""
        router, q, sink = _make_router()
        result = _run(router.route(Artifact(kind="code", content="rm -rf /")))
        assert result is True
        assert q.empty(), "Artifact.content ha raggiunto tts_queue — invariante violata!"
        assert "rm -rf /" in sink.getvalue()

    def test_artifact_appears_in_visual_sink(self):
        router, q, sink = _make_router()
        _run(router.route(Artifact(kind="diff", content="+ riga aggiunta")))
        output = sink.getvalue()
        assert "ARTIFACT" in output or "riga aggiunta" in output

    def test_done_closes_turn_and_appears_in_sink(self):
        router, q, sink = _make_router()
        result = _run(router.route(Done()))
        assert result is False
        assert q.empty()
        assert "DONE" in sink.getvalue()

    def test_error_closes_turn_and_notifies_both_channels(self):
        router, q, sink = _make_router()
        result = _run(router.route(Error(message="connessione persa")))
        assert result is False
        # TTS riceve versione breve pronunciabile
        tts_text = q.get_nowait()
        assert "errore" in tts_text.lower() or "connessione persa" in tts_text.lower()
        # Visual channel receives full message
        assert "connessione persa" in sink.getvalue()

    def test_progress_full_to_screen_coarse_to_voice_one_per_interval(self):
        """Aligned with TSK-689 (2026-09-25), like tests/voice/test_router.py.

        Before: «Progress visual only, empty queue». It passed here only because the first
        Progress stayed silent due to a clock defect (0.0 sentinel against
        time.monotonic() near zero). Now: full screen, the voice says the activity class,
        and no more than one every PROGRESS_TTS_INTERVAL_S.
        """
        from voice.core.router import coarse_announcement

        router, q, sink = _make_router()
        result = _run(router.route(Progress(text="analisi in corso...", pct=0.5)))
        assert result is True
        assert "analisi in corso" in sink.getvalue()
        assert q.get_nowait() == coarse_announcement("analisi in corso...")
        # Second progress update right after: on screen yes, to the voice no (throttle).
        _run(router.route(Progress(text="analisi quasi finita", pct=0.9)))
        assert "analisi quasi finita" in sink.getvalue()
        assert q.empty()

    def test_progress_with_pct_shown_in_sink(self):
        router, q, sink = _make_router()
        _run(router.route(Progress(text="build", pct=0.75)))
        assert "75%" in sink.getvalue()

    def test_unknown_event_type_does_not_reach_tts_queue(self, caplog):
        """Unknown type: discarded with a WARNING, the queue stays empty."""
        router, q, sink = _make_router()

        class _UnknownEvent:
            pass

        with caplog.at_level(logging.WARNING, logger="voice.core.router"):
            result = _run(router.route(_UnknownEvent()))  # type: ignore[arg-type]
        assert result is True
        assert q.empty()
        assert any("sconosciuto" in r.message.lower() or "unknown" in r.message.lower()
                   for r in caplog.records)


# ===========================================================================
# EventRouter._to_tts — defense in depth (AC5)
# ===========================================================================


class TestToTtsDefensiveCheck:
    def test_artifact_type_discarded_with_warning(self, caplog):
        """_to_tts must discard Artifact even if called directly (AC5)."""
        router, q, _ = _make_router()
        artifact = Artifact(kind="code", content="codice segreto")
        with caplog.at_level(logging.WARNING, logger="voice.core.router"):
            _run(router._to_tts(artifact, "codice segreto"))
        assert q.empty(), "_to_tts queued an Artifact — AC5 defence violated!"
        assert any("non-parlato" in r.message or "non" in r.message.lower()
                   for r in caplog.records)

    def test_done_type_discarded(self, caplog):
        """Done is not in TTS_ALLOWED — _to_tts must discard it."""
        router, q, _ = _make_router()
        with caplog.at_level(logging.WARNING, logger="voice.core.router"):
            _run(router._to_tts(Done(), "fine"))
        assert q.empty()


# ===========================================================================
# EventRouter.extract_spoken_summary — pattern spoken fence + HTML comment
# ===========================================================================


class TestExtractSpokenSummary:
    def test_spoken_fence_extracted(self):
        router, _, _ = _make_router()
        md = "```spoken\nHo completato l'analisi.\n```"
        result = router.extract_spoken_summary(md)
        assert result == "Ho completato l'analisi."

    def test_html_comment_spoken_extracted(self):
        router, _, _ = _make_router()
        md = "<!-- spoken: Operazione completata con successo. -->"
        result = router.extract_spoken_summary(md)
        assert result == "Operazione completata con successo."

    def test_no_pattern_returns_none(self):
        router, _, _ = _make_router()
        result = router.extract_spoken_summary("Testo senza pattern speciali.")
        assert result is None

    def test_spoken_fence_priority_over_html_comment(self):
        """spoken fence takes priority over HTML comment."""
        router, _, _ = _make_router()
        md = "```spoken\nTesto fence.\n```\n<!-- spoken: Testo comment. -->"
        result = router.extract_spoken_summary(md)
        assert result == "Testo fence."

    def test_empty_spoken_fence_returns_none(self):
        router, _, _ = _make_router()
        result = router.extract_spoken_summary("```spoken\n\n```")
        assert result is None
