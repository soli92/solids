"""tools/tutor/tests/test_retrieval_tool.py — Test retrieval-protocol (US-160 AC1-AC6).

6 test cases corresponding to the US-160 Acceptance Criteria:

  Test 1 (AC1): hit wiki + structured citation (source + section)
  Test 2 (AC2): miss wiki → empty list (the tool does not invent content)
  Test 3 (AC3): emit_gap_record → schema {concept, original_query, ISO-8601 Z timestamp}
  Test 4 (AC4): codebase hit → quote with file path + class detected
  Test 5 (AC5): session freshness — change visible immediately without reboot
  Test 6 (AC6): _ep042_enabled() reads factory.config.yaml with toggle enabled true/false

Testing strategy:
- Test 1, 2, 4: monkeypatch on _run_search for deterministic and CI-safe results
  (no rg/grep dependencies available in CI environment).
- Test 3, 6: no subprocess — direct invocations of pure functions.
- Test 5: real subprocess (grep/rg) to genuinely verify the absence of cache
  (The whole point of AC5 is that the tool rereads the filesystem on every call.)

Framework: pytest + stdlib. No external dependencies.
Fixture: tmp_path (pytest built-in) for isolated filesystem structures.

[^src: management/kanban/EP-045-capability-formativa/US-160-retrieval-vivo-citato/TSK-349-test-retrieval-protocol.md]


"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import tools.tutor.retrieval_tool as rt


# ---------------------------------------------------------------------------
# Helpers for building filesystem fixtures

# ---------------------------------------------------------------------------

def _create_wiki_file(tmp_path: Path, filename: str, content: str) -> Path:
    """Create tmp_path/wiki/concepts/<filename> with the given content."""
    target = tmp_path / "wiki" / "concepts" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def _create_src_file(tmp_path: Path, filename: str, content: str) -> Path:
    """Create tmp_path/src/<filename> with the given content."""
    target = tmp_path / "src" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


# ---------------------------------------------------------------------------
# Test 1 — AC1: hit wiki + citazione strutturata
# ---------------------------------------------------------------------------

def test_ac1_wiki_hit_returns_citation(tmp_path: Path, monkeypatch) -> None:
    """AC1: search_wiki returns a citation with correct 'source' and 'section'.

    Setup: fake wiki with heading ## Test Section.
    _run_search is mocked to return a deterministic hit on line 3
    of the file (where the text that matches the query appears).
    Assert: source ends with test-concept.md, section == 'Test Section'.
    """
    wiki_file = _create_wiki_file(
        tmp_path,
        "test-concept.md",
        "## Test Section\n\nQuesta e' una definizione di test concept.\n",
    )

    # Monkeypatch _run_search: Returns a hit on line 3 of the wiki file.

    # The path is absolute and resolved (as grep would do with an absolute target).

    def _fake_run_search(pattern, target, **kwargs):
        return [(str(wiki_file), 3, "test concept")]

    monkeypatch.setattr(rt, "_run_search", _fake_run_search)

    result = rt.search_wiki("test concept", repo_root=str(tmp_path))

    assert len(result) > 0, "Atteso almeno un risultato per una query che matcha il file"
    first = result[0]

    assert "source" in first, f"Citation deve contenere il campo 'source', got keys: {list(first.keys())}"
    assert "section" in first, f"Citation deve contenere il campo 'section', got keys: {list(first.keys())}"

    assert first["source"].endswith("test-concept.md"), (
        f"'source' deve terminare con 'test-concept.md', got: {first['source']!r}"
    )
    assert first["section"] == "Test Section", (
        f"'section' deve essere 'Test Section', got: {first['section']!r}"
    )


# ---------------------------------------------------------------------------
# Test 2 — AC2: miss wiki → empty list

# ---------------------------------------------------------------------------

def test_ac2_wiki_miss_returns_empty_list(tmp_path: Path, monkeypatch) -> None:
    """AC2: search_wiki returns [] when no file matches the query.

    The tool must not invent content — the empty list is the explicit
    signal for the caller to declare a gap (gap-record).
    """
    # Wiki with irrelevant content

    _create_wiki_file(tmp_path, "unrelated.md", "Questo file non contiene nulla di utile.\n")

    # _run_search finds nothing (no grep/rg match)

    monkeypatch.setattr(rt, "_run_search", lambda *a, **kw: [])

    result = rt.search_wiki("concetto inesistente xyz987", repo_root=str(tmp_path))

    assert result == [], (
        f"Attesa lista vuota per miss totale, got: {result}"
    )


# ---------------------------------------------------------------------------
# Test 3 — AC3: gap-record strutturato
# ---------------------------------------------------------------------------

def test_ac3_emit_gap_record_schema() -> None:
    """AC3: emit_gap_record returns a dict with the keys concept, original_query, timestamp.

    timestamp must be an ISO-8601 UTC string with a Z suffix.
    No subprocess involved — pure function.
    """
    concept = "concetto inesistente"
    query = "Cos'e' il concetto inesistente?"

    record = rt.emit_gap_record(concept, query)

    assert isinstance(record, dict), f"Atteso dict, got: {type(record)}"

    for key in ("concept", "original_query", "timestamp"):
        assert key in record, f"Chiave '{key}' mancante nel gap-record: {list(record.keys())}"

    assert record["concept"] == concept, (
        f"concept deve essere {concept!r}, got: {record['concept']!r}"
    )
    assert record["original_query"] == query, (
        f"original_query deve essere {query!r}, got: {record['original_query']!r}"
    )

    # ISO-8601 UTC timestamp with trailing Z: YYYY-MM-DDTHH:MM:SSZ

    iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    assert iso_pattern.match(record["timestamp"]), (
        f"timestamp non conforme al formato ISO-8601Z, got: {record['timestamp']!r}"
    )


# ---------------------------------------------------------------------------
# Test 4 — AC4: hit codebase + percorso file
# ---------------------------------------------------------------------------

def test_ac4_codebase_hit_returns_file_citation(tmp_path: Path, monkeypatch) -> None:
    """AC4: search_codebase returns a citation with 'file' and the detected 'class'.

    Setup: fake codebase with class MyClass and method my_function.
    _run_search is mocked to return a deterministic hit on line 1
    (where the declaration 'class MyClass:' is).
    Assert: 'file' contains mymodule.py, 'class' == 'MyClass'.
    """
    py_file = _create_src_file(
        tmp_path,
        "mymodule.py",
        "class MyClass:\n    def my_function(self):\n        pass\n",
    )

    # Hit on line 1 (1-based) where "class MyClass:" is located

    def _fake_run_search(pattern, target, **kwargs):
        return [(str(py_file), 1, "class MyClass:")]

    monkeypatch.setattr(rt, "_run_search", _fake_run_search)

    result = rt.search_codebase("MyClass", repo_root=str(tmp_path))

    assert len(result) > 0, "Atteso almeno un risultato per la query 'MyClass'"
    first = result[0]

    assert "file" in first, f"Citation codebase deve contenere il campo 'file', got: {list(first.keys())}"
    assert "mymodule.py" in first["file"], (
        f"'file' deve contenere 'mymodule.py', got: {first['file']!r}"
    )

    # _nearest_scope finds MyClass going back from line 1

    assert first.get("class") == "MyClass", (
        f"'class' deve essere 'MyClass', got: {first.get('class')!r}"
    )


# ---------------------------------------------------------------------------
# Test 5 — AC5: session freshness (real subprocess)

# ---------------------------------------------------------------------------

def test_ac5_freshness_change_visible_without_restart(tmp_path: Path) -> None:
    """AC5: a change to the wiki file is visible in the next call without restart.

    Verify the absence of intra-process cache: the tool re-reads the filesystem
    at every invocation (retrieval-protocol §Constraints 1).
    The test uses a real subprocess (grep/rg) — the only AC that requires real integration
    to be meaningful.
    """
    fresh_file = _create_wiki_file(
        tmp_path,
        "fresh.md",
        "Placeholder content\n",
    )

    # --- First search: no match expected ---

    result_before = rt.search_wiki("parola unica", repo_root=str(tmp_path))
    assert result_before == [], (
        f"Attesa lista vuota prima della modifica del file, got: {result_before}"
    )

    # --- Edit the file in the same Python session ---

    fresh_file.write_text(
        "## parola unica\n\nDescrizione della parola unica.\n",
        encoding="utf-8",
    )

    # --- Second search: must find updated content ---
    result_after = rt.search_wiki("parola unica", repo_root=str(tmp_path))
    assert len(result_after) > 0, (
        "Atteso almeno un risultato dopo la modifica — freshness garantita dal tool "
        "(nessuna cache intra-processo)"
    )
    assert any("fresh.md" in r["source"] for r in result_after), (
        f"fresh.md non trovato nelle source dei risultati: "
        f"{[r['source'] for r in result_after]}"
    )


# ---------------------------------------------------------------------------
# Test 6 — AC6: toggle EP-042 via factory.config.yaml
# ---------------------------------------------------------------------------

def test_ac6_ep042_enabled_now_requires_the_double_gate(tmp_path: Path) -> None:
    """AC6, updated by US-175 (TSK-675): `wiki_search.enabled` is no longer enough.

    **What it asserted before, and why it changed.** This test required that
    `wiki_search.enabled: true` alone opened semantic retrieval. It was the real
    behavior, and it was a defect: `capability_formativa.wiki_search_integration`
    was declared in `factory.config.yaml` and **governed nothing** — the tutor
    queried the index even with the integration explicitly off.

    US-175 fixes it with a double gate plus the integration switch.
    The assertion changes because **the requirement** changed, not because the code became
    inconvenient to test: coverage does not drop, it moves to
    `test_retrieval_gate.py`, which tests all five combinations of the three flags.
    """
    config_path = tmp_path / "factory.config.yaml"
    tre_flag = ("capability_formativa:\n  enabled: {cf}\n  wiki_search_integration: {i}\n"
                "wiki_search:\n  enabled: {ws}\n")

    # `wiki_search` alone is NO longer enough: it is the heart of the change.
    config_path.write_text("wiki_search:\n  enabled: true\n", encoding="utf-8")
    assert rt._ep042_enabled(repo_root=str(tmp_path)) is False

    # The two capabilities on but the integration off: still closed.
    config_path.write_text(tre_flag.format(cf="true", ws="true", i="false"), encoding="utf-8")
    assert rt._ep042_enabled(repo_root=str(tmp_path)) is False

    # Tutti e tre: aperto.
    config_path.write_text(tre_flag.format(cf="true", ws="true", i="true"), encoding="utf-8")
    assert rt._ep042_enabled(repo_root=str(tmp_path)) is True

    # Fail-closed: a missing config does not raise and does not open.
    assert rt._ep042_enabled(repo_root=str(tmp_path / "vuota")) is False


