"""Marker condivisi dei test di tools/tests.

`richiede_symlink` (TSK-1168, issue #286): su Windows `os.symlink` richiede un privilegio
(WinError 1314) che un utente normale, senza Developer Mode, non ha. Il marker prova un
symlink vero in una cartella temporanea e, se fallisce, salta il test con il motivo, come
per i test visivi senza Playwright (seed v2-48 §0.3). L'esito della prova e' calcolato una
volta per sessione. Dove il symlink funziona il marker non cambia nulla.
"""
import os
import tempfile

import pytest

_ESITO = {}


def _prova_symlink():
    """None se os.symlink funziona, altrimenti il motivo (testo dell'eccezione)."""
    if "v" not in _ESITO:
        with tempfile.TemporaryDirectory() as d:
            try:
                bersaglio = os.path.join(d, "bersaglio")
                with open(bersaglio, "w") as f:
                    f.write("x")
                os.symlink(bersaglio, os.path.join(d, "link"))
                _ESITO["v"] = None
            except (OSError, NotImplementedError) as e:
                _ESITO["v"] = "%s: %s" % (type(e).__name__, e)
    return _ESITO["v"]


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "richiede_symlink: salta il test se os.symlink non e' disponibile (Windows senza privilegio)")


def pytest_runtest_setup(item):
    if item.get_closest_marker("richiede_symlink") is not None:
        motivo = _prova_symlink()
        if motivo is not None:
            pytest.skip("os.symlink non disponibile (%s): su Windows serve il privilegio o Developer Mode" % motivo)


@pytest.fixture
def richiede_symlink():
    """Stessa prova del marker, per le fixture che creano symlink (un marker non si applica alle fixture)."""
    motivo = _prova_symlink()
    if motivo is not None:
        pytest.skip("os.symlink non disponibile (%s): su Windows serve il privilegio o Developer Mode" % motivo)
