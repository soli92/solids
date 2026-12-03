"""La ricerca del tutor non scrive l'indice, nemmeno quando e' stantio."""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import pytest

_TOOLS = Path(__file__).resolve().parents[2]
for p in (_TOOLS / "tutor", _TOOLS / "wiki-search"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import fts_index  # noqa: E402
import retrieval_tool  # noqa: E402

pytestmark = pytest.mark.skipif(not fts_index.fts5_available(), reason="SQLite senza FTS5")

CONFIG = ("capability_formativa:\n  enabled: true\n  wiki_search_integration: true\n"
          "wiki_search:\n  enabled: true\n")


def _digest(db: Path) -> str:
    return hashlib.sha256(db.read_bytes()).hexdigest()


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "factory.config.yaml").write_text(CONFIG, encoding="utf-8")
    wiki = tmp_path / "wiki"
    wiki.mkdir()
    (wiki / "a.md").write_text("# A\n\n## Sezione\nParola zanzibar nel testo.\n", encoding="utf-8")
    fts_index.build(tmp_path, full=True)
    return tmp_path


def _rendi_stantio(root: Path) -> None:
    time.sleep(1.1)
    (root / "wiki" / "b.md").write_text("# B\n\n## Altro\nTesto nuovo zanzibar.\n", encoding="utf-8")


def test_la_query_del_tutor_non_scrive_il_db_con_indice_stantio(root: Path):
    db = fts_index.db_path_for(root)
    _rendi_stantio(root)
    assert fts_index.is_stale(root, db)
    prima = _digest(db)
    risultati = retrieval_tool.search_wiki("zanzibar", str(root))
    assert risultati
    assert _digest(db) == prima, "la query del tutor ha riscritto l'indice (R.WS3)"
    assert fts_index.is_stale(root, db)


def test_la_ricerca_non_tutor_mantiene_il_refresh(root: Path):
    db = fts_index.db_path_for(root)
    _rendi_stantio(root)
    out = fts_index.search(root, "zanzibar")
    assert out["built"] is not None
    assert not fts_index.is_stale(root, db)


def test_read_only_non_costruisce_nemmeno_l_indice_assente(tmp_path: Path):
    (tmp_path / "wiki").mkdir()
    (tmp_path / "wiki" / "a.md").write_text("## S\nzanzibar\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        fts_index.search(tmp_path, "zanzibar", read_only=True)
    assert not fts_index.db_path_for(tmp_path).exists()
