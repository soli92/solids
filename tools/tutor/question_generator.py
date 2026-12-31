"""
QuestionGenerator — generates recall questions calibrated to scaffold_level.

BE module for EP-045 US-163. First step of the retrieval practice loop: produce
a question whose text depends on the level of scaffolding already resolved by the
tutor logic (tutor_logic.py, TSK-362) and an epistemic classification
node content heuristic.

INVARIANT G-1: the question text depends on scaffold_level; the three levels
they always produce distinct and non-interchangeable templates.

INVARIANT G-2: This component NEVER evaluates responses — no function
verification is displayed. The Generator/Validator separation is invariant (US-163
Principle P5 / AC2). Only `generate_recall_question` is part of the public API.

Requirements: Python 3.10+, stdlib only.

[^src: management/kanban/EP-045-capability-formativa/US-163-loop-retrieval-practice/TSK-387-question-generator.md §Technical Specs]
[^src: management/kanban/EP-045-capability-formativa/US-163-loop-retrieval-practice/US-163.md §Business Rules §AC1 §AC2]
[^src: .claude/skills/scaffolding-protocol.md §Recall demand calibration]


"""

__all__ = ["generate_recall_question"]

# ---------------------------------------------------------------------------
# Costanti livelli epistemic_level
# ---------------------------------------------------------------------------

_EPISTEMIC_L1_CODE = 1   # node contains code snippet
_EPISTEMIC_L2_CITE = 2   # node contains wiki references / citations
_EPISTEMIC_L3_CLAIM = 3  # node is a generic textual claim / concept

# Heuristic indicators for L1 and L2

_CODE_MARKERS: tuple[str, ...] = ("```", "def ", "class ")
_CITE_MARKERS: tuple[str, ...] = ("wiki/", "[^src:")


# ---------------------------------------------------------------------------
# Funzioni interne
# ---------------------------------------------------------------------------

def _infer_epistemic_level(node_content: str) -> int:
    """
    Heuristic estimate of the epistemic level of the node based on its textual content.

    Scale:
      L1 (1) — the content contains code snippets (`` ``` ``, ``def ``, ``class ``).
      L2 (2) — the content contains wiki references (``wiki/``, ``[^src:``).
      L3 (3) — default: generic textual claim / concept.

    Priority is L1 > L2 > L3: if the content has both code and citations
    it is classified L1 (code dominance).

    Args:
        node_content: text of the competence node (free string).

    Returns:
        Integer 1, 2 or 3 corresponding to the epistemic level.
    """
    if any(marker in node_content for marker in _CODE_MARKERS):
        return _EPISTEMIC_L1_CODE
    if any(marker in node_content for marker in _CITE_MARKERS):
        return _EPISTEMIC_L2_CITE
    return _EPISTEMIC_L3_CLAIM


def _build_question_text(node_id: str, node_content: str, scaffold_level: int) -> str:
    """
    Build the text of the recall question based on the scaffolding level.

    Template per level (INVARIANT G-1 — never an identical generic text):
      L1 (worked_example): shows an excerpt and asks for the steps applied.
      L2 (fill_in_blank):  asks to complete the conceptual gap.
      L3 (autonomous):     synthetic open question without guided structure.

    Args:
        node_id:       identifier of the competence node.
        node_content:  text of the node (used for the excerpt in L1).
        scaffold_level: 1 | 2 | 3 already resolved by tutor_logic.py.

    Returns:
        String with the text of the question.

    Raises:
        ValueError: if scaffold_level is not 1, 2 or 3.
    """
    if scaffold_level == 1:
        # Level 1 — worked example: shows a short excerpt of the node.

        # Truncate content to 200 characters to keep the question readable.

        excerpt = node_content[:200].strip()
        if len(node_content) > 200:
            excerpt += "..."
        return (
            f"Osserva questo esempio relativo a `{node_id}`: {excerpt} "
            f"Quali passi applica?"
        )

    if scaffold_level == 2:
        # Level 2 — fill-in-blank: question with a conceptual gap.

        return f"Completa la lacuna: `{node_id}` funziona perche' ___."

    if scaffold_level == 3:
        # Level 3 — autonomous: open problem without guided structure.
        return (
            f"Spiega con parole tue come funziona `{node_id}` e quando usarlo."
        )

    raise ValueError(
        f"scaffold_level deve essere 1, 2 o 3; ricevuto: {scaffold_level!r}"
    )


# ---------------------------------------------------------------------------
# API pubblica
# ---------------------------------------------------------------------------

def generate_recall_question(
    node_id: str,
    node_content: str,
    scaffold_level: int,  # 1=worked_example, 2=fill_in_blank, 3=autonomous
) -> dict:
    """
    Generate a recall question calibrated for the node.

    The ``scaffold_level`` is already resolved by the tutor logic (tutor_logic.py,
    TSK-362) based on the mastery read from the Student Model (US-162 / TSK-357):
      mastery < 0.4   → scaffold_level=1 (worked_example)
      0.4..0.7        → scaffold_level=2 (fill_in_blank)
      >= 0.7          → scaffold_level=3 (autonomous)

    Args:
        node_id:       identifier of the competence node.
        node_content:  full text of the node (used for excerpt and heuristic).
        scaffold_level: 1 | 2 | 3 — scaffolding level already determined.

    Returns:
        Dictionary with exactly 4 fields::

            {
              "node_id":         str,  # node identifier
              "question":        str,  # retrieval-practice question text
              "scaffold_level":  int,  # 1 | 2 | 3
              "epistemic_level": int,  # 1=L1(code) | 2=L2(citation) | 3=L3(claim)
            }

    INVARIANT G-1: the text of the question depends on scaffold_level and is never
    generic or identical across different levels.

    INVARIANT G-2: this component NEVER evaluates answers. No answer verification
    function is exposed (Generator/Validator separation,
    US-163 Principle P5 / AC2).

    Raises:
        ValueError: if scaffold_level is not 1, 2 or 3.

    Example::

        >>> q = generate_recall_question(
        ...     node_id="list-comprehension",
        ...     node_content="```python\\n[x*2 for x in range(5)]\\n```",
        ...     scaffold_level=1,
        ... )
        >>> q["scaffold_level"]
        1
        >>> q["epistemic_level"]
        1
        >>> "list-comprehension" in q["question"]
        True
    """
    epistemic_level = _infer_epistemic_level(node_content)
    question = _build_question_text(node_id, node_content, scaffold_level)

    return {
        "node_id": node_id,
        "question": question,
        "scaffold_level": scaffold_level,
        "epistemic_level": epistemic_level,
    }
