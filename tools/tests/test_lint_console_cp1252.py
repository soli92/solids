"""TSK-1167 (EP-119 US-462): gli script di lint non muoiono su console cp1252.

Su Windows la console e' cp1252: un print con «—» dava UnicodeEncodeError. Qui si forza lo
stesso ambiente (PYTHONIOENCODING=cp1252, PYTHONUTF8=0) e si lancia il runner e ogni entrypoint.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parents[2]
LINT = RADICE / 'tools' / 'lint'
NON_ENTRYPOINT = {'italian_words.py', 'lint_cfg_percorso.py', 'lint_comune.py', 'lint_config.py', 'lint_event_store.py', 'lint_fe.py',
                  'pattern_modules.py', 'wikilink.py'}
ENTRYPOINT = sorted(p.name for p in LINT.glob('*.py') if p.name not in NON_ENTRYPOINT)


def _cp1252():
    return dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONUTF8='0')


def test_run_deterministic_exit_0_su_cp1252():
    r = subprocess.run([sys.executable, str(LINT / 'run-deterministic.py')], cwd=str(RADICE),
                       env=_cp1252(), capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert 'UnicodeEncodeError' not in r.stderr, r.stderr
    assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]


@pytest.mark.parametrize('script', ENTRYPOINT)
def test_entrypoint_help_senza_unicode_error_su_cp1252(script):
    # --help e' la modalita' innocua; il caso reale (print con «—») e' coperto dal test del runner.
    # Un entrypoint senza argparse puo' uscire != 0 su --help: conta solo l'assenza del crash.
    r = subprocess.run([sys.executable, str(LINT / script), '--help'], cwd=str(RADICE),
                       env=_cp1252(), capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    assert 'UnicodeEncodeError' not in r.stderr, r.stderr[-500:]


@pytest.mark.parametrize('script', ENTRYPOINT)
def test_entrypoint_chiama_helper_utf8(script):
    # Guardia statica: ogni entrypoint dichiara la reconfigure nel blocco __main__.
    testo = (LINT / script).read_text(encoding='utf-8')
    assert 'stdout_utf8()' in testo.split('__main__', 1)[1]
