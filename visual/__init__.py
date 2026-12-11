"""visual/ — the factory's visual channel (EP-067, US-279..US-281).

Twin of `voice/`. The contract is the same: `voice.runtime.factory_runtime.FactoryRuntime`
declares seven event types and routes `Progress`, `Artifact` and `Error` to «the visual
channel», implemented so far as «structured stdout in the MVP». This package is that channel.

INVARIANTS (EP-067 §What it does NOT do, US-288):

  1. READ-ONLY. No module here opens for writing a file under `wiki/`,
     `management/` or `analytics/`. Checked by tests, not just declared.
     ONLY EXCEPTION, named: `visual/access_log.py` writes
     `analytics/plancia-accessi-YYYYMMDD.jsonl` (timestamp, method, normalised route),
     only with `visual_channel.registro_accessi.enabled: true`; off by default.
  2. WRITES ONLY WITHIN THE PERIMETER OF ADR-EP121-001 (revokes US-288, 2026-11-26): the
     deterministic actions (Findings directives) go through a single write point that
     refuses a file changed after it was read; model actions are a `submit()`.
  3. `Artifact.content` NEVER reaches a speech-synthesis component. It is the contract's
     non-negotiable invariant, inherited here in the opposite direction.
  4. NEVER ZERO IN PLACE OF «I DON'T KNOW». An unreadable source yields
     `Reading(available=False, reason=...)`, not `0`. The two read the same
     and mean the opposite.

Zero external dependencies: stdlib only.
"""

__version__ = "0.1.0"
# 2.48 (release v2.48.0): strict visual suite 156 passed from the release worktree, smoke on the real repo
# to be repeated from the main checkout after the merge (0 environment waivers). 2.47 verified on 2026-11-19 on the REAL kanban (not on the suite's synthetic factory):
# `collect()` of every collector without exceptions, no unavailable `Reading` for an
# unexpected reason (only cost_alert, off by config), 184 data anomalies = the engine's own.
# Repeatable: tests/visual/test_fumo_repo_reale.py.
PATTERN_VERSION_EXPECTED = "2.51"
