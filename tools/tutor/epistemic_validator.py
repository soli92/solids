"""
epistemic_validator.py — Guard Python for tutor epistemic model (EP-045).

Implements the 3 validation functions corresponding to the guards INV-T1, INV-T2, INV-T3
defined in `.claude/skills/epistemic-tag-protocol.md`.

Used by tools/tutor/tests/test_epistemic_tag_protocol.py (TSK-355).
stdlib only. No external dependencies.

[^src: .claude/skills/epistemic-tag-protocol.md §Guard]
[^src: management/kanban/EP-045-capability-formativa/US-161-tutor-modello-epistemico/TSK-355-test-invarianti-epistemiche.md §Technical Specs]
"""

from __future__ import annotations


def validate_l1_response(
    response: str,
    exec_output: dict | None,
) -> tuple[bool, str]:
    """Validate an L1 response (assertion about executable code behavior).

    An L1 response is valid if:
    - exec_output is not None (the tutor ran sandbox_exec_tool)
    - the tag [L1:exec] is present in the response

    Guard INV-T1 (epistemic-tag-protocol §Guard): if exec_output is None the response
    is rejected regardless of the content, because no real execution
    took place.

    Args:
        response:    text of the tutor's response.
        exec_output: dict with exit_code/stdout/stderr/elapsed_ms/timed_out,
                     or None if sandbox_exec_tool was not invoked.

    Returns:
        (True, "OK") if valid.
        (False, reason) if not valid; reason contains the diagnostic string.
    """
    if exec_output is None:
        return (
            False,
            "[REJECT:INV-T1] esecuzione effettiva richiesta — vedi sandbox_exec_tool",
        )
    if "[L1:exec" not in response:
        return False, "tag [L1:exec] assente nella risposta pur avendo exec_output"
    return True, "OK"


def validate_l2_response(
    response: str,
    citations: list[dict],
) -> tuple[bool, str]:
    """Validate an L2 response (assertion about a concept documented in the wiki or codebase).

    An L2 response is valid if:
    - citations is not empty (the tutor retrieved at least one citation from retrieval-protocol)
    - the tag [L2:fonte] is present in the response

    Guard INV-T2 (epistemic-tag-protocol §Guard): if citations is empty the response
    is rejected because no documented source supports the claim.

    Args:
        response:  text of the tutor's response.
        citations: list of wiki_citation or code_citation (retrieval-protocol schema).
                   An empty list means RETRIEVAL_NOT_FOUND.

    Returns:
        (True, "OK") if valid.
        (False, reason) if not valid.
    """
    if not citations:
        return (
            False,
            "[REJECT:INV-T2] citazione alla fonte richiesta — nessun hit da retrieval-protocol",
        )
    if "[L2:fonte" not in response:
        return False, "tag [L2:fonte] assente nella risposta pur avendo citazioni"
    return True, "OK"


def validate_l3_response(response: str) -> tuple[bool, str]:
    """Validate an L3 response (team judgment on a convention not formally documented).

    An L3 response is valid if the tag [L3:giudizio-team] is visible in the response.
    Guard INV-T3 (epistemic-tag-protocol §Guard): the tag is mandatory for any
    L3 claim. There is no REJECT for L3, but the absence of the tag is a violation.

    Args:
        response: text of the tutor's response.

    Returns:
        (True, "OK") if the tag is present.
        (False, reason) if the tag is absent; reason contains "tag [L3:giudizio-team] richiesto".
    """
    if "[L3:giudizio-team" not in response:
        return (
            False,
            "[INV-T3] tag [L3:giudizio-team] richiesto — risposta L3 non conforme",
        )
    return True, "OK"
