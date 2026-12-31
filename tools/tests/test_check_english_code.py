"""Tests of tools/lint/check_english_code.py: English code on the changed lines.

Each case runs on a throw-away git repository (the base commit stands for `origin/main`, passed as
`--base HEAD`), so what is "old" and what is "added" is decided by git, not by the test.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LINT = ROOT / "tools" / "lint"
sys.path.insert(0, str(LINT))


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, LINT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = load("check_english_code", "check_english_code.py")
visual = load("check_visual_english", "check_visual_english.py")
import italian_words as shared  # noqa: E402  (the module both checkers import)

OLD_PY = (
    "def old_helper_stato():\n"
    "    # questo valore non viene letto perche' la sessione e' stata chiusa\n"
    "    return 1\n"
)
OLD_TS = "const vecchio_stato = 1;\n// il valore non viene letto perche' la sessione e' chiusa\n"


def run_git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    run_git(tmp_path, "init", "-q")
    run_git(tmp_path, "config", "user.email", "t@example.com")
    run_git(tmp_path, "config", "user.name", "t")
    (tmp_path / "old.py").write_text(OLD_PY, encoding="utf-8")
    (tmp_path / "old.ts").write_text(OLD_TS, encoding="utf-8")
    (tmp_path / "docs.md").write_text("# titolo\n", encoding="utf-8")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def run_check(repo: Path, capsys, *args: str) -> tuple[int, str]:
    code = checker.main(["--root", str(repo), "--base", "HEAD", *args])
    return code, capsys.readouterr().out


def append(repo: Path, name: str, text: str) -> None:
    with (repo / name).open("a", encoding="utf-8") as handle:
        handle.write(text)


def test_added_lines_are_flagged_and_old_lines_are_not(repo, capsys):
    append(repo, "old.py", "def nuova_ricerca():\n    return 2\n")
    append(repo, "old.ts", "const nome_utente = 2;\n// questo valore non viene mai letto perche' manca la sessione\n")
    code, out = run_check(repo, capsys)
    assert code == 0  # severity defaults to warning
    assert "old.py:4: [identifier] `nuova_ricerca`" in out
    assert "old.ts:3: [identifier] `nome_utente`" in out
    assert "old.ts:4: [comment]" in out
    assert "old_helper_stato" not in out and "vecchio_stato" not in out  # old lines, same files
    assert "old.py:2" not in out and "old.ts:2" not in out


def test_whole_files_reads_the_old_lines_too(repo, capsys):
    append(repo, "old.py", "x = 1\n")
    _, out = run_check(repo, capsys, "--whole-files")
    assert "old_helper_stato" in out and "old.py:2: [comment]" in out


def test_strings_and_markdown_and_management_are_not_read(repo, capsys):
    append(repo, "old.py", 'LABEL = "Il titolo della pagina non e\' stato caricato"\nTEXT = f"{LABEL} non trovato"\n')
    (repo / "view.tsx").write_text(
        "export const View = () => (\n"
        "  <p title=\"il nome del valore\">Il titolo della pagina non e' stato caricato {count}</p>\n"
        ");\n"
        "const message = `il valore del nome non e' stato caricato ${count}`;\n",
        encoding="utf-8")
    append(repo, "docs.md", "il nome del valore non e' stato letto perche' manca\n")
    (repo / "management").mkdir()
    (repo / "management" / "stato_task.py").write_text("def verifica_stato():\n    pass\n", encoding="utf-8")
    code, out = run_check(repo, capsys)
    assert code == 0
    assert "0 finding(s)" in out
    assert "management/" in out and ".md" in out  # the exclusions are declared
    assert "view.tsx:" not in out and "docs.md:" not in out and "stato_task" not in out


def test_new_file_name_is_checked_only_for_new_files(repo, capsys):
    (repo / "grafo_extra.py").write_text("x = 1\n", encoding="utf-8")
    _, out = run_check(repo, capsys)
    assert "grafo_extra.py: [file-name]" in out
    run_git(repo, "add", "-A")
    run_git(repo, "commit", "-q", "-m", "add")
    _, out = run_check(repo, capsys)  # now it is old: base HEAD already has it
    assert "grafo_extra" not in out


def test_shared_word_list_single_source():
    assert visual.ITALIAN_WORDS is shared.ITALIAN_WORDS
    assert checker.ITALIAN_WORDS is shared.ITALIAN_WORDS
    assert visual.words is shared.words


def test_severity_from_config(repo, capsys):
    append(repo, "old.py", "def nuova_ricerca():\n    return 2\n")
    config = repo / "factory.config.yaml"
    config.write_text("pattern_version: x\nenglish_code_check:\n  severity: warning\nother: 1\n", encoding="utf-8")
    code, out = run_check(repo, capsys)
    assert code == 0 and "nuova_ricerca" in out and "severity warning" in out
    config.write_text("english_code_check:\n  severity: error\n", encoding="utf-8")
    code, out = run_check(repo, capsys)
    assert code == 1 and "nuova_ricerca" in out
    config.write_text("english_code_check:\n  severity: loud\n", encoding="utf-8")
    assert checker.main(["--root", str(repo), "--base", "HEAD"]) == 2
    assert checker.main(["--root", str(repo), "--base", "HEAD", "--severity", "warning"]) == 0


def test_real_config_declares_a_valid_severity():
    severity, note = checker.read_severity(ROOT)
    assert severity in checker.SEVERITIES and note == ""


def test_paths_with_zero_files_is_red_and_changed_without_code_says_so(repo, capsys, tmp_path_factory):
    empty = tmp_path_factory.mktemp("empty")
    assert checker.main(["--root", str(repo), "--paths", str(empty)]) == 1
    capsys.readouterr()
    (repo / "docs.md").write_text("changed\n", encoding="utf-8")
    code, out = run_check(repo, capsys)
    assert code == 0 and "no changed code file" in out


def test_paths_mode_reads_whole_files_and_all_path_components(repo, capsys):
    (repo / "cartella").mkdir()
    (repo / "cartella" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    code, out = run_check(repo, capsys, "--paths", "cartella", "old.py", "--json")
    assert code == 0
    import json
    data = json.loads(out)
    assert data["files_read"] == 2
    assert data["per_file"]["old.py"] == {"identifier": 1, "comment": 1}
    assert data["per_file"]["cartella/mod.py"] == {"file-name": 1}
    assert data["totals"] == {"identifier": 1, "comment": 1, "file-name": 1}


def test_mutation_identifier_and_comment(repo, capsys):
    path = repo / "mod.py"
    path.write_text("def compute(value):\n    return value\n", encoding="utf-8")
    run_git(repo, "add", "-A")
    run_git(repo, "commit", "-q", "-m", "mod")
    path.write_text("def compute(valore):\n    return valore\n", encoding="utf-8")
    assert "`valore`" in run_check(repo, capsys)[1]
    path.write_text("def compute(value):\n    return value\n", encoding="utf-8")
    assert "0 finding(s)" in run_check(repo, capsys)[1]
    path.write_text("def compute(value):\n    # il valore non viene letto perche' la sessione e' chiusa\n    return value\n",
                    encoding="utf-8")
    assert "[comment]" in run_check(repo, capsys)[1]
    path.write_text("def compute(value):\n    # the value is not read because the session is closed\n    return value\n",
                    encoding="utf-8")
    assert "0 finding(s)" in run_check(repo, capsys)[1]


def test_python_docstring_and_short_comment():
    scan = checker.scan_python(
        '"""Il modulo non legge il file perche\' manca la sessione."""\n'
        "# il titolo\n"
        "def f():\n"
        '    """Reads the file."""\n'
    )
    verdicts = {d[1]: checker.is_italian_prose(d[0]) for d in scan.docstrings}
    assert verdicts == {1: True, 4: False}
    assert scan.comments and not checker.is_italian_prose(scan.comments[0][0])
    assert not checker.is_italian_prose("il titolo")
    assert not checker.is_italian_prose("Hash of the file, used per run")
    assert checker.is_italian_prose("il valore non viene letto perche' manca")


def test_python_fstring_inside_is_not_read():
    scan = checker.scan_python('value = 1\ntext = f"{value} non trovato {value}"\n')
    names = [n for n, _ in scan.identifiers]
    assert "trovato" not in names and names[:2] == ["value", "text"]


def test_js_lexer_reads_code_and_skips_text():
    source = (
        "const re = /nome stato/g;\n"
        "const t = `testo ${stato} fine`;\n"
        "const o = { chiave: 1, 'chiave quotata': 2 };\n"
        "const el = <Box data-stato=\"il valore\" onClick={() => esito()}>Il nome non e' stato letto <b>valore</b>\n"
        "  {/* il commento non viene letto perche' manca */}</Box>;\n"
    )
    scan = checker.scan_js(source, jsx=True)
    names = [n for n, _ in scan.identifiers]
    assert "stato" in names and "chiave" in names and "esito" in names and "data_stato" in names
    assert "nome" not in names and "valore" not in names and "testo" not in names and "quotata" not in names
    assert len(scan.comments) == 1


def test_shell_reads_comments_and_names_not_heredocs():
    scan = checker.scan_shell(
        "#!/bin/sh\n"
        "# il valore non viene letto perche' manca\n"
        "passo() { echo \"nome # non e' un commento\"; }\n"
        "stato=1\n"
        "cat <<EOF\n"
        "nome=1\n"
        "EOF\n"
        "echo $# ${#stato}\n"
    )
    assert [n for n, _ in scan.identifiers] == ["passo", "stato"]
    assert len(scan.comments) == 1
