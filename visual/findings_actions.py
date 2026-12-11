"""Findings directives executed by the dashboard (ADR-EP121-001).

Confirm, reclassify and discard are deterministic operations: `voice.review.direttive.esegui`.
The dashboard runs them in its own process, without `claude -p` and without the single turn of
`visual/submit.py`. All the logic stays in `direttive` (class, paraphrase, first free Cn,
transcript deletion): none of it is rewritten here.

How, step by step:
1. session = the latest listening session (same criterion as `/api/rilievi`);
2. minutes = the one **declared** for the session in `<transcript_dir>/<session>.verbale.json`
   (`{"verbale": "<absolute path of the .md>"}`). The session writes it (`/review-vocale avvia`),
   never the dashboard. Without a declaration the action is disabled, with the reason;
3. the minutes and the candidates state are read through the single point (`visual/writer.py`, which
   takes their fingerprint) and copied into a temporary directory; `direttive.esegui` runs on the
   copies. The transcript is never copied: the temporary directory holds only its name;
4. if `direttive` refuses, nothing changed and the refusal reaches the person with its text;
5. otherwise the updated copies go back to their place through the single point, after checking
   that neither file changed since the read. If all findings are decided and `direttive` deleted
   the session in the copy, the dashboard deletes the real session files, always through the single
   point.

The dashboard actions run one at a time in this process (a local mutex). It is not a lock between
sessions: another writer remains possible and the single point detects it.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Optional, Tuple

from visual import writer
from visual.catalog import FindingError, finding_directive
from visual.collectors.review_listening import SUFFIX, latest_state

MINUTES_SUFFIX = ".verbale.json"
_MUTEX = threading.Lock()


class ActionUnavailable(RuntimeError):
    """A precondition is missing (session, declared minutes): nothing was attempted."""


def current_transcript() -> Optional[Path]:
    """`<transcript_dir>/<session>.jsonl` of the latest listening session, or None."""
    state = latest_state()
    if state is None:
        return None
    return state.with_name(state.name[: -len(SUFFIX)])


def declaration_file(transcript: Path) -> Path:
    name = transcript.name[: -len(".jsonl")] if transcript.name.endswith(".jsonl") else transcript.name
    return transcript.with_name(name + MINUTES_SUFFIX)


def declared_minutes(transcript: Optional[Path]) -> Tuple[Optional[Path], Optional[str]]:
    """(path of the minutes, None) or (None, reason why the actions are disabled).

    The reasons are shown to people: they stay in Italian."""
    if transcript is None:
        return None, "nessuna sessione di ascolto"
    declaration = declaration_file(transcript)
    if not declaration.is_file():
        return None, f"nessun verbale dichiarato per la sessione: manca {declaration.name} accanto alla trascrizione"
    try:
        value = json.loads(declaration.read_text(encoding="utf-8"))["verbale"]
        minutes = Path(value)
    except (OSError, ValueError, KeyError, TypeError):
        return None, f"{declaration.name} non è leggibile (atteso {{\"verbale\": \"<percorso del .md>\"}})"
    if not minutes.is_absolute() or minutes.suffix != ".md":
        return None, f"{declaration.name}: il verbale deve essere un percorso assoluto a un file .md"
    if not minutes.is_file():
        return None, f"il verbale dichiarato non esiste: {minutes.name}"
    return minutes, None


def actions_status() -> dict:
    """For `/api/rilievi`: can the actions be done? Only the name of the minutes, never the path."""
    minutes, reason = declared_minutes(current_transcript())
    if minutes is None:
        return {"available": False, "reason": reason, "minutes": None}
    return {"available": True, "reason": None, "minutes": minutes.name}


#: Keys of the outcome of `direttive.esegui` (kept as they are: the review CLI prints them) and the
#: names the dashboard serves for them.
_OUTCOME_KEYS = {"azione": "action", "motivo": "reason", "classe": "class", "segmenti": "segments",
                 "ora": "time", "cancellata": "deleted"}


def _served_outcome(outcome: dict) -> dict:
    return {_OUTCOME_KEYS.get(k, k): v for k, v in outcome.items()}


def execute(action: str, candidate_id: str, *, finding_class: Optional[str] = None,
            reason: Optional[str] = None) -> dict:
    """Execute the directive. Return the outcome of `direttive` with the keys the dashboard serves.

    Raises ActionUnavailable, FindingError or DirettivaRifiutata (refusals with the reason, nothing
    modified) or writer.WriteConflict (another writer changed a file)."""
    from voice.review import cancella, direttive, estrattore   # lazy import: the voice module is optional

    text = finding_directive(action, candidate_id, finding_class=finding_class, reason=reason)
    with _MUTEX:
        transcript = current_transcript()
        minutes, unavailable_reason = declared_minutes(transcript)
        if minutes is None:
            raise ActionUnavailable(unavailable_reason)
        state_path = estrattore.percorso_stato(transcript)
        data_m, read_m = writer.read(minutes)
        data_s, read_s = writer.read(state_path)
        if data_s is None:
            raise ActionUnavailable("nessuno stato dei candidati per questa sessione")
        state_name = transcript.name + ".estrattore.json"
        with writer.temp_area({state_name: data_s, "verbale.md": data_m}) as d:
            copy_t = d / transcript.name                           # only the name: no transcript is copied
            copy_s, copy_m = d / state_name, d / "verbale.md"
            outcome = direttive.esegui(text, copy_t, copy_m)
            new_m = copy_m.read_bytes()
            new_s = copy_s.read_bytes() if copy_s.exists() else None
        writer.verify([read_m, read_s])                            # every fingerprint, before writing
        if new_m != data_m:
            writer.write(read_m, new_m)
        if outcome.get("cancellata"):
            # All findings decided: `direttive` deleted the session in the copy. The real files are
            # deleted, each through the single point; the state is the one read, verified above.
            for f in cancella.file_della_sessione(transcript):
                writer.delete(read_s if f.resolve() == state_path.resolve() else writer.read(f)[1])
        elif new_s is not None and new_s != data_s:
            writer.write(read_s, new_s)
        return _served_outcome(outcome)


__all__ = ["ActionUnavailable", "FindingError", "execute", "actions_status", "declared_minutes",
           "current_transcript", "declaration_file"]
