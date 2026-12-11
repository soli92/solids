"""Tests of tools/private_wiki/signatures.py: sources, outcomes, matching rules, memory only."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from private_wiki import config as pwc  # noqa: E402
from private_wiki import signatures as sg  # noqa: E402

SCRIPT = REPO_ROOT / "tools" / "private_wiki" / "signatures.py"

PAGE = (
    "---\n"
    "title: Trattativa con il collega X\n"
    "sensibile: [Quarantamila, collega X]\n"
    "---\n\n"
    "# Titolo nel corpo, ignorato\n\ntesto\n"
)


def _private(tmp_path: Path) -> Path:
    priv = tmp_path / "private"
    (priv / "persone").mkdir(parents=True)
    (priv / "persone" / "appunti-collega-x.md").write_text(PAGE, encoding="utf-8")
    (priv / "riunione.md").write_text("# Riunione di sprint con il gruppo\n", encoding="utf-8")
    (priv / "signatures.txt").write_text("# commento\n\nProgetto Fenice\nab\n", encoding="utf-8")
    return priv


def _factory(tmp_path: Path, priv: Path, enabled: bool = True) -> Path:
    root = tmp_path / "factory"
    root.mkdir()
    (root / "factory.config.yaml").write_text(
        "private_wiki:\n"
        f"  enabled: {'true' if enabled else 'false'}\n"
        "  profile: consultabile\n"
        f"  path: \"{priv.as_posix()}\"\n",
        encoding="utf-8",
    )
    return root


# --- AC1: sources -----------------------------------------------------------------------------

def test_sources_are_slugs_titles_sensibile_and_signatures_file(tmp_path):
    sig = sg.collect(_private(tmp_path))
    assert sig.outcome == sg.PRESENTI
    assert set(sig.terms) == {
        "appunti-collega-x",                       # slug
        "trattativa con il collega x",             # frontmatter title
        "riunione di sprint con il gruppo",        # first H1
        "quarantamila", "collega x",               # sensibile:
        "progetto fenice",                         # signatures.txt
    }
    assert "riunione" not in sig.terms             # single-token slug: dropped
    assert sig.dropped_short == 1                  # "ab" from signatures.txt
    assert sig.pages == 2


def test_order_is_deterministic_and_sorted(tmp_path):
    a = sg.collect(_private(tmp_path))
    b = sg.collect(tmp_path / "private")
    assert a.terms == b.terms == tuple(sorted(a.terms))


def test_hidden_folders_and_raw_private_are_skipped(tmp_path):
    priv = tmp_path / "p"
    for sub in (".git", ".search", "raw-private"):
        (priv / sub).mkdir(parents=True)
        (priv / sub / "pagina-nascosta-uno.md").write_text("# Pagina nascosta uno\n", encoding="utf-8")
    sig = sg.collect(priv)
    assert sig.outcome == sg.VUOTO and sig.pages == 0


def test_date_named_and_single_word_pages_give_no_derived_signature(tmp_path):
    priv = tmp_path / "p"
    priv.mkdir()
    (priv / "2026-12-04.md").write_text("# Log\n", encoding="utf-8")
    (priv / "index.md").write_text("# Indice\n", encoding="utf-8")
    assert sg.collect(priv).outcome == sg.VUOTO


# --- AC3: three outcomes ----------------------------------------------------------------------

def test_missing_path_is_non_verificabile(tmp_path):
    sig = sg.collect(tmp_path / "assente")
    assert sig.outcome == sg.NON_VERIFICABILE and sig.terms == ()


def test_file_instead_of_folder_is_non_verificabile(tmp_path):
    f = tmp_path / "file"
    f.write_text("x", encoding="utf-8")
    assert sg.collect(f).outcome == sg.NON_VERIFICABILE


def test_empty_folder_is_vuoto(tmp_path):
    (tmp_path / "vuota").mkdir()
    sig = sg.collect(tmp_path / "vuota")
    assert sig.outcome == sg.VUOTO and sig.terms == ()


def test_unreadable_page_is_non_verificabile_fail_closed(tmp_path):
    priv = _private(tmp_path)
    (priv / "rotta.md").write_text("---\nsensibile: [aperta\n---\n", encoding="utf-8")
    sig = sg.collect(priv)
    assert sig.outcome == sg.NON_VERIFICABILE and sig.unreadable == 1
    (priv / "rotta.md").write_bytes(b"\xff\xfe\x00 not utf-8")
    assert sg.collect(priv).outcome == sg.NON_VERIFICABILE


def test_load_raises_when_disabled(tmp_path):
    root = _factory(tmp_path, _private(tmp_path), enabled=False)
    with pytest.raises(pwc.PrivateWikiDisabled):
        sg.load(pwc.load(root))


def test_load_uses_the_configured_path(tmp_path):
    root = _factory(tmp_path, _private(tmp_path))
    assert sg.load(pwc.load(root)).outcome == sg.PRESENTI


# --- matching rules ---------------------------------------------------------------------------

@pytest.mark.parametrize("text,hit", [
    ("vedi Progetto Fenice per i dettagli", True),
    ("vedi progetto   FENICE", True),                 # case and whitespace
    ("progetto fenicei", False),                      # word boundary on the right
    ("superprogetto fenice", False),                  # word boundary on the left
    ("(progetto fenice).", True),
    ("path/appunti-collega-x.md", True),              # slug inside a path
    ("appunti-collega-xy", False),
    ("collega_x", False),                             # different term: underscore is not a space
    ("collega x_note", True),                         # underscore is a boundary
])
def test_matcher_rules(tmp_path, text, hit):
    sig = sg.collect(_private(tmp_path))
    found = sg.Matcher(sig.terms).find(text)
    assert bool(found) is hit, found


def test_matcher_returns_indices_not_terms(tmp_path):
    sig = sg.collect(_private(tmp_path))
    found = sg.Matcher(sig.terms).find("progetto fenice")
    assert found == [sig.terms.index("progetto fenice") + 1]


# --- AC2: memory only -------------------------------------------------------------------------

def _snapshot(*roots: Path):
    out = {}
    for r in roots:
        for dirpath, _d, files in os.walk(str(r)):
            for f in files:
                p = Path(dirpath) / f
                out[str(p)] = p.read_bytes()
    return out


def test_repr_shows_counts_not_terms(tmp_path):
    sig = sg.collect(_private(tmp_path))
    for text in (repr(sig), str(sig)):
        assert "fenice" not in text.lower() and "collega" not in text.lower()


def test_nothing_is_written_outside_the_private_path(tmp_path):
    priv = _private(tmp_path)
    root = _factory(tmp_path, priv)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    before = _snapshot(root, priv)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for extra in ([], ["--check"]):
        r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)] + extra,
                           capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stderr
        out = (r.stdout + r.stderr).lower()
        assert "fenice" not in out and "collega" not in out and "quarantamila" not in out
        assert "PRESENTI" in r.stdout
    after = _snapshot(root, priv)
    assert before == after


def test_check_reports_indices_already_in_tracked_files(tmp_path):
    priv = _private(tmp_path)
    root = _factory(tmp_path, priv)
    for c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(root)] + c, check=True)
    (root / "nota.md").write_text("il progetto fenice e' gia' qui\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--check"],
                       capture_output=True, text=True)
    idx = sg.collect(priv).terms.index("progetto fenice") + 1
    assert f"firma #{idx}: gia' presente in 1 file tracciati" in r.stdout
    assert "fenice" not in r.stdout.lower()


def test_show_prints_the_term_only_on_request(tmp_path):
    priv = _private(tmp_path)
    root = _factory(tmp_path, priv)
    idx = sg.collect(priv).terms.index("progetto fenice") + 1
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--show", str(idx)],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "progetto fenice"
    assert "output privato" in r.stderr


def test_cli_missing_path_exits_3_and_disabled_exits_0(tmp_path):
    root = _factory(tmp_path, tmp_path / "assente")
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
    assert r.returncode == 3 and "NON_VERIFICABILE" in r.stdout
    (root / "factory.config.yaml").write_text("private_wiki:\n  enabled: false\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
    assert r.returncode == 0 and "spento" in r.stdout
