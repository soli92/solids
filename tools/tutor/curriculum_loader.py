"""
curriculum_loader.py — CurriculumLoader (TSK-393, EP-045 US-164)

Upload a YAML resume (schema v1.0, wiki/concepts/curriculum-schema.md)
and injects the nodes into the prerequisite graph of the StudentModel as a seed
beginning of the learning path.

Dependencies: pyyaml ​​(with informative ImportError fallback if absent).
Reading occurs every time load() is called — no persistent cache (AC4).
Expected schema: schema_version "1.0", field 'nodes' list not empty.


"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# PyYAML with informative fallback if not available

try:
    import yaml as _yaml_lib

    _YAML_AVAILABLE = True
except ImportError:  # pragma: no cover
    _YAML_AVAILABLE = False
    _yaml_lib = None  # type: ignore[assignment]

from tools.tutor.student_model import StudentModel

__all__ = ["CurriculumLoader"]


class CurriculumLoader:
    """Load a YAML curriculum (schema v1.0) and inject it into the prerequisite
    graph of the Student Model as an initial seed.

    The file is read on every call of load(): changes to the curriculum file
    are visible to the next call without changes to the code (AC4).

    Args:
        curriculum_path: path to the curriculum YAML file (e.g.
            ``tools/tutor/curriculum/factory-onboarding.yaml``).
    """

    SUPPORTED_VERSIONS: tuple[str, ...] = ("1.0",)

    def __init__(self, curriculum_path: str) -> None:
        self.curriculum_path = curriculum_path

    # ------------------------------------------------------------------
    # Lettura e validazione YAML
    # ------------------------------------------------------------------

    def _read_yaml(self) -> dict:
        """Read and validate the top-level structure of the YAML file.

        Checks:
          - the file exists
          - ``schema_version`` is "1.0"
          - ``nodes`` is a non-empty list

        Returns:
            Dictionary with the curriculum data.

        Raises:
            FileNotFoundError: if the file does not exist.
            ImportError: if pyyaml is not installed.
            ValueError: if the structure does not respect the v1.0 schema.
        """
        p = Path(self.curriculum_path)
        if not p.exists():
            raise FileNotFoundError(
                f"curriculum file non trovato: {self.curriculum_path}"
            )

        if not _YAML_AVAILABLE:  # pragma: no cover
            raise ImportError(
                "pyyaml non disponibile. Installa con: pip install pyyaml"
            )

        with p.open("r", encoding="utf-8") as fh:
            data = _yaml_lib.safe_load(fh)

        if not isinstance(data, dict):
            raise ValueError(
                "il file curriculum non e' un dizionario YAML valido"
            )

        # Valid schema_version

        version = data.get("schema_version")
        if version not in self.SUPPORTED_VERSIONS:
            raise ValueError(
                f"schema_version non supportata: '{version}'. "
                f"Attese: {self.SUPPORTED_VERSIONS}"
            )

        # Validate nodes: non-empty list

        nodes = data.get("nodes")
        if not isinstance(nodes, list) or len(nodes) == 0:
            raise ValueError(
                "il campo 'nodes' deve essere una lista non vuota"
            )

        return data

    # ------------------------------------------------------------------
    # Iniezione nodi
    # ------------------------------------------------------------------

    def _inject_node(
        self, node_data: dict, student_model: StudentModel
    ) -> bool:
        """Inject a single node into the Student Model.

        Strategy:
          - New node: upsert with ``mastery=0.0``, ``prerequisite_ids``
            from the curriculum prerequisites, ``source_ref`` from the first
            entry of ``sources``.
          - Existing node: update ONLY ``prerequisite_ids`` (the curriculum
            is the source of truth for the graph structure — AC3).
            It does NOT overwrite ``mastery``, ``errors``, ``next_review``
            (learning history of the student).

        Args:
            node_data: node dictionary from the curriculum YAML.
            student_model: StudentModel instance to update.

        Returns:
            True if injected/updated successfully, False if skipped.
        """
        node_id = node_data.get("id")
        if not node_id or not isinstance(node_id, str):
            return False

        prereqs: list[str] = node_data.get("prerequisites", [])
        if not isinstance(prereqs, list):
            prereqs = []

        existing = student_model.get_node(node_id)

        if existing is None:
            # New node: create with mastery=0.0 and source_ref from the first sources

            sources: list[Any] = node_data.get("sources", [])
            source_ref: dict[str, str] = {"path": "", "version_hash": ""}
            if sources and isinstance(sources[0], dict):
                source_ref["path"] = sources[0].get("path", "")

            student_model.upsert_node(
                node_id,
                mastery=0.0,
                prerequisite_ids=prereqs,
                source_ref=source_ref,
            )
        else:
            # Existing node: ONLY update prerequisite_ids via upsert_node

            # (upsert_node calls dict.update(**fields), then just tap

            # le chiavi esplicitamente passate — mastery/errors/next_review
            # rimangono invariati).
            student_model.upsert_node(node_id, prerequisite_ids=prereqs)

        return True

    # ------------------------------------------------------------------
    # Validate references
    # ------------------------------------------------------------------

    def validate_refs(self, curriculum_root: str | None = None) -> list[str]:
        """Verify the existence of all paths in sources[*].path of the curriculum.

        Args:
            curriculum_root: base path from which to resolve the relative paths of the
                sources. Default: repo root (parent directory of ``tools/``),
                computed by climbing 3 levels from the curriculum file.

        Returns:
            List of warning strings (one for each ref not found), e.g.:
            ``["WARNING: nodo 'repo-structure': sources[0].path non trovato: "
            "'wiki/runbooks/getting-started.md'", ...]``
            Empty list = all paths exist.

        INVARIANT R-1: an invalid ref produces an EXPLICIT warning,
            NOT a silent error.
        INVARIANT R-2: the validation does NOT block the loading of the node
            (warning-only; nodes are injected into the Student Model anyway).
        """
        if curriculum_root is None:
            # risale di 3 livelli: tools/tutor/curriculum/ → root repo
            curriculum_root = os.path.abspath(
                os.path.join(os.path.dirname(self.curriculum_path), "../../..")
            )

        data = self._read_yaml()
        warnings: list[str] = []
        for node in data.get("nodes", []):
            for i, source in enumerate(node.get("sources", [])):
                path = source.get("path", "")
                full_path = os.path.join(curriculum_root, path)
                if not os.path.exists(full_path):
                    warnings.append(
                        f"WARNING: nodo '{node['id']}': "
                        f"sources[{i}].path non trovato: '{path}'"
                    )
        return warnings

    # ------------------------------------------------------------------
    # API pubblica
    # ------------------------------------------------------------------

    def load(self, student_model: StudentModel) -> dict:
        """Read the YAML file and inject nodes + edges into the student_model.

        The file is read on every call (no persistent cache — AC4).

        For each node of the curriculum:
          - If the node does NOT exist in the Student Model: upsert with mastery=0.0,
            prerequisite_ids from the curriculum prerequisites, source_ref
            from the first entry of sources.
          - If the node ALREADY exists in the Student Model: update prerequisite_ids
            (the curriculum is the source of truth for the graph structure — AC3)
            but do NOT overwrite mastery, errors, next_review.

        Args:
            student_model: StudentModel instance to update.

        Returns:
            dict with three fields:
              - ``loaded``   (int):       nodes injected or updated successfully
              - ``skipped``  (int):       nodes skipped (schema errors, duplicate ids)
              - ``warnings`` (list[str]): non-blocking warning messages
        """
        loaded = 0
        skipped = 0
        warnings: list[str] = []

        try:
            data = self._read_yaml()
        except (FileNotFoundError, ValueError, ImportError) as exc:
            warnings.append(f"Lettura curriculum fallita: {exc}")
            return {"loaded": loaded, "skipped": skipped, "warnings": warnings}

        # AC6 — explicit warnings for invalid source refs (R-1 + R-2: non-blocking)

        warnings.extend(self.validate_refs())

        nodes = data.get("nodes", [])
        seen_ids: set[str] = set()

        for node_data in nodes:
            if not isinstance(node_data, dict):
                skipped += 1
                warnings.append(
                    f"nodo non valido (atteso dict, trovato "
                    f"{type(node_data).__name__}): {node_data!r}"
                )
                continue

            node_id = node_data.get("id")

            # Rule 1 — uniqueness of identifiers (non-blocking warning)
            if node_id and node_id in seen_ids:
                skipped += 1
                warnings.append(
                    f"id duplicato nel curriculum: '{node_id}' — secondo nodo skipped"
                )
                continue

            if node_id:
                seen_ids.add(node_id)

            ok = self._inject_node(node_data, student_model)
            if ok:
                loaded += 1
            else:
                skipped += 1
                warnings.append(
                    f"nodo skippato (id mancante o non valido): {node_data!r}"
                )

        return {"loaded": loaded, "skipped": skipped, "warnings": warnings}

    def reload(self, student_model: StudentModel) -> dict:
        """Force a re-read of the file + re-injection.

        Equivalent to load() but explicitly signals the intent of a
        mid-session update. Useful to apply changes to the YAML file
        without restarting the tutor session.

        Args:
            student_model: StudentModel instance to update.

        Returns:
            Same format as load(): {"loaded", "skipped", "warnings"}.
        """
        return self.load(student_model)
