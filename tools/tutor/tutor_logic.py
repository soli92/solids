"""
tutor_logic.py — Tutor core logic (TSK-362, EP-045 US-161)

Exposes the helper functions that implement the tutor's behavior rules:
  - select_scaffold_level(): select the scaffolding level based on mastery
    of the node in the StudentModel (AC4 US-161)
  - should_ask_recall(): Determines whether the session requires a recall question
    based on modality (AC5 US-161)

Dependencies: stdlib Python 3.10+ only.
Type hint on StudentModel use `from __future__ import annotations` to avoid
the mandatory import at runtime (forward reference).

Scaffolding Thresholds (from scaffolding-protocol.md, TSK-352):
  mastery < 0.4 → level 1 (worked example)
  mastery 0.4..0.7 → level 2 (example with holes)
  mastery >= 0.7 → level 3 (autonomous problem)

[^src: management/kanban/EP-045-capability-formativa/US-161-tutor-modello-epistemico/TSK-362-test-integration-tutor-student-model.md]
"""

from __future__ import annotations

__all__ = ["select_scaffold_level", "should_ask_recall"]

# Soglie di scaffolding — allineate a scaffolding-protocol.md (TSK-352)
_THRESHOLD_LOW = 0.4    # below this threshold → level 1
_THRESHOLD_HIGH = 0.7   # from here up → level 3


def select_scaffold_level(student_model: StudentModel, node_id: str) -> int:  # type: ignore[name-defined]
    """Select the scaffolding level based on the mastery of the node.

    Read the ``mastery`` value of the node ``node_id`` in the ``student_model``.
    If the node is absent from the model, use mastery=0.0 as the default (node not
    yet studied → maximum scaffolding).

    Thresholds:
        mastery < 0.4  → 1 (worked example — full support)
        0.4 <= mastery < 0.7 → 2 (example with gaps — partial support)
        mastery >= 0.7 → 3 (autonomous problem — no support)

    Args:
        student_model: ``StudentModel`` instance with the current data.
        node_id: unique slug of the competence node to read.

    Returns:
        Scaffolding level: 1, 2 or 3.
    """
    node = student_model.get_node(node_id)
    if node is None:
        mastery = 0.0
    else:
        mastery = float(node.get("mastery", 0.0))

    if mastery < _THRESHOLD_LOW:
        return 1
    elif mastery < _THRESHOLD_HIGH:
        return 2
    else:
        return 3


def should_ask_recall(session_mode: str) -> bool:
    """Determine whether the session includes a recall question.

    In "Apprendimento" mode the tutor asks a recall question
    before presenting the new content (memory consolidation).
    In "Sblocco" mode (targeted help on a specific block) the recall
    question is not pertinent.

    Args:
        session_mode: string that identifies the session mode
                      (e.g. ``"Apprendimento"`` or ``"Sblocco"``).

    Returns:
        ``True`` if ``session_mode == "Apprendimento"``, ``False`` otherwise.
    """
    return session_mode == "Apprendimento"
