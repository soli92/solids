"""record_inprocess.py - scrive un evento con `record-event.py` senza avviare un altro interprete.

`record-event.py` ha un nome con il trattino (non si importa con `import`) e legge `sys.argv`.
Qui lo si carica una volta con `importlib` e lo si chiama in-process, con lo stesso lock, gli
stessi exit code e lo stesso stdout/stderr che avrebbe il sottoprocesso: il chiamante riceve
`(returncode, stdout, stderr)` come da `subprocess.run(..., capture_output=True)`.

Se `record` non e' il `record-event.py` accanto a questo file (altro scrittore, file mancante o
non importabile) si ricade sul sottoprocesso, cosi' il comportamento resta quello di prima.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORD = HERE / "record-event.py"

_moduli: dict[str, object] = {}


def _carica(record: Path):
    chiave = str(record)
    if chiave not in _moduli:
        spec = importlib.util.spec_from_file_location("record_event_inprocess", record)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
        _moduli[chiave] = mod
    return _moduli[chiave]


def scrivi(record: Path, evento_json: str, config: Path | None = None, timeout: float = 30):
    """Esegue `record --event <json> [--config <path>]`; ritorna (returncode, stdout, stderr)."""
    argv = ["--event", evento_json] + (["--config", str(config)] if config is not None else [])
    if Path(record).resolve() != RECORD.resolve() or not Path(record).is_file():
        r = subprocess.run([sys.executable, str(record), *argv], capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout, r.stderr
    out, err = io.StringIO(), io.StringIO()
    salvato = sys.argv
    sys.argv = [str(record), *argv]
    codice = 0
    try:
        mod = _carica(Path(record))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                codice = mod.main()
            except SystemExit as exc:
                codice = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    finally:
        sys.argv = salvato
    return codice, out.getvalue(), err.getvalue()
