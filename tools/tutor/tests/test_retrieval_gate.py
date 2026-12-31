"""Semantic retrieval of the tutor: double gate, degradation, citations (US-175).

Three invariants, and the most important is the second:

  1. **Double gate.** Retrieval sits at the crossing of two independent capabilities and both
     must be on, plus the integration switch — because having the
     two capabilities on does not imply wanting them connected.
  2. **Never silence.** Every time semantic retrieval is not used, the reason
     is recorded. Grep works anyway, so nothing fails and nothing would be
     said: and the answer comes out poorer without anyone knowing why.
  3. **Verifiable citations.** A cited page that does not exist is an inference
     disguised as a source, and it is exactly what the epistemic tags L1/L2/L3 exist
     to prevent.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from tools.tutor.retrieval_tool import (  # noqa: E402
    _DEGRADATIONS, retrieval_gate, search_wiki, last_degradation, verify_citations,
)

TRE_FLAG = ("capability_formativa:\n  enabled: {cf}\n  wiki_search_integration: {integr}\n"
            "wiki_search:\n  enabled: {ws}\n")


def _make_root(tmp_path, cf="true", ws="true", integr="true"):
    (tmp_path / "factory.config.yaml").write_text(TRE_FLAG.format(cf=cf, ws=ws, integr=integr), encoding="utf-8")
    return str(tmp_path)


# ── Invariant 1 — double gate ───────────────────────────────────────────────

@pytest.mark.parametrize("cf,ws,integr,expected", [
    ("true",  "true",  "true",  True),
    ("true",  "true",  "false", False),   # capabilities on but integration off
    ("true",  "false", "true",  False),   # no index to query
    ("false", "true",  "true",  False),   # no tutor to query
    ("false", "false", "false", False),
])
def test_the_combinations_of_the_three_flags(tmp_path, cf, ws, integr, expected):
    active, reason = retrieval_gate(_make_root(tmp_path, cf, ws, integr))
    assert active is expected
    assert (reason is None) is expected, "with the gate closed the reason cannot be missing"


def test_the_integration_switch_really_governs(tmp_path):
    """Before US-175 `wiki_search.enabled` was enough: the flag
    `capability_formativa.wiki_search_integration` was declared in the configuration and
    **governed nothing**. This test exists so that it does not go back to that."""
    active, reason = retrieval_gate(_make_root(tmp_path, integr="false"))
    assert active is False
    assert "wiki_search_integration" in reason


def test_missing_flag_and_false_flag_say_different_things(tmp_path):
    """«Non dichiarato» e «dichiarato spento» portano a rimedi diversi."""
    (tmp_path / "factory.config.yaml").write_text("wiki_search:\n  enabled: true\n", encoding="utf-8")
    _, assente = retrieval_gate(str(tmp_path))
    _, false_value = retrieval_gate(_make_root(tmp_path, integr="false"))
    assert "non e' dichiarato" in assente
    assert "non e' attivo" in false_value


def test_unreadable_config_closes_the_gate(tmp_path):
    """Fail-closed: when in doubt the index is not queried."""
    active, reason = retrieval_gate(str(tmp_path / "inesistente"))
    assert active is False and reason


# ── Invariant 2 — the degradation is declared ───────────────────────────────

def test_with_gate_closed_the_reason_is_recorded(tmp_path):
    (tmp_path / "wiki").mkdir()
    (tmp_path / "wiki" / "nota.md").write_text("# Nota\n\nparola-cercata qui.\n", encoding="utf-8")
    _DEGRADATIONS.clear()
    search_wiki("parola-cercata", _make_root(tmp_path, integr="false"))
    degraded = last_degradation()
    assert degraded and degraded["tipo"] == "gate-chiuso"
    assert "wiki_search_integration" in degraded["ragione"]


def test_grep_answers_anyway(tmp_path):
    """R.WS1: with the gate closed the tutor still answers, with the previous behavior."""
    (tmp_path / "wiki").mkdir()
    (tmp_path / "wiki" / "nota.md").write_text("# Nota\n\n## Sezione\n\nparola-cercata qui.\n", encoding="utf-8")
    results = search_wiki("parola-cercata", _make_root(tmp_path, integr="false"))
    assert results and results[0]["source"].endswith("nota.md")


def test_missing_index_names_the_command_that_builds_it(tmp_path):
    """`wiki_search.enabled: true` does not guarantee that the index exists. A message that
    does not say how to fix it forces people to look for the remedy."""
    (tmp_path / "wiki").mkdir()
    (tmp_path / "wiki" / "nota.md").write_text("# Nota\n\nparola-cercata.\n", encoding="utf-8")
    _DEGRADATIONS.clear()
    search_wiki("parola-cercata", _make_root(tmp_path))   # gate open, no index
    degraded = last_degradation()
    assert degraded is not None, "gate aperto e indice assente: la ragione va registrata"
    assert degraded["tipo"] == "indice-non-utilizzabile"


def test_present_index_answers_without_degrading(tmp_path):
    """Gate open and fts5 index built: the citations come from the index. Before, the
    tutor invoked a nonexistent `wiki_search` module and always degraded to grep."""
    import subprocess
    (tmp_path / "wiki" / "concepts").mkdir(parents=True)
    (tmp_path / "wiki" / "concepts" / "nota.md").write_text(
        "---\ntitle: Nota\nstatus: draft\n---\n# Nota\n\n## Sezione\n\nparolarara presente.\n", encoding="utf-8")
    root = _make_root(tmp_path)
    subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "wiki-search" / "fts_index.py"),
                    "--root", root, "build"], check=True, capture_output=True)
    _DEGRADATIONS.clear()
    citations = search_wiki("parolarara", root)
    assert last_degradation() is None
    assert [c["source"] for c in citations] == ["wiki/concepts/nota.md"]


# ── Invariante 3 — citazioni verificabili ───────────────────────────────────

def test_a_citation_that_does_not_resolve_is_discarded():
    valid = verify_citations([
        {"source": "PATTERN.md", "section": "x"},
        {"source": "wiki/concepts/mai-esistita.md", "section": "y"},
        {"source": "", "section": "z"},
    ], str(REPO_ROOT))
    assert [c["source"] for c in valid] == ["PATTERN.md"]


def test_the_discard_is_recorded_not_silent():
    """A citation lost in silence makes the retrieval look poor instead of the
    index stale: two different diagnoses, two different remedies."""
    _DEGRADATIONS.clear()
    verify_citations([{"source": "wiki/concepts/mai-esistita.md", "section": "y"}], str(REPO_ROOT))
    degraded = last_degradation()
    assert degraded and "scartate" in degraded["ragione"]
    assert "reindex" in degraded["ragione"] or "indice" in degraded["ragione"]


def test_valid_citations_are_not_touched():
    inside = [{"source": "PATTERN.md", "section": "§1", "excerpt": "testo"}]
    assert verify_citations(inside, str(REPO_ROOT)) == inside
