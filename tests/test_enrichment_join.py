"""Unit tests for enrichment gloss/example join logic."""

from __future__ import annotations

import csv
import hashlib
import io
import tarfile
from pathlib import Path

import pytest

from anki_decks.enrichment.ingest import (
    _bundled_pairs_bytes,
    join_enrichment,
    load_freedict_gloss_index,
    load_spine,
    load_tatoeba_pairs,
    select_example,
    select_gloss,
)
from anki_decks.enrichment.model import SchemaError

FIXTURES = Path(__file__).parent / "fixtures" / "enrichment"


def _make_freedict_archive(tei_bytes: bytes, dest: Path) -> Path:
    with tarfile.open(dest, mode="w:xz") as tar:
        info = tarfile.TarInfo(name="eng-rus/eng-rus.tei")
        info.size = len(tei_bytes)
        tar.addfile(info, io.BytesIO(tei_bytes))
    return dest


@pytest.fixture
def freedict_archive(tmp_path: Path) -> Path:
    tei = (FIXTURES / "freedict_sample.tei").read_bytes()
    return _make_freedict_archive(tei, tmp_path / "freedict-sample.src.tar.xz")


@pytest.fixture
def pairs_path(tmp_path: Path) -> Path:
    path = tmp_path / "tatoeba-en-ru-pairs.tsv"
    path.write_bytes(_bundled_pairs_bytes())
    return path


def test_golden_join(freedict_archive: Path, pairs_path: Path) -> None:
    spine_rows = load_spine(FIXTURES / "spine_sample.csv")
    gloss_index = load_freedict_gloss_index(freedict_archive)
    pairs = load_tatoeba_pairs(pairs_path)
    gloss_rows, example_rows, g_pos, g_fb = join_enrichment(
        spine_rows, gloss_index, pairs
    )

    assert g_pos == 3
    assert g_fb == 1
    assert len(example_rows) == 4
    assert "zeitgeist" not in {r.lemma for r in gloss_rows}

    gloss_buf = io.StringIO()
    writer = csv.writer(gloss_buf, lineterminator="\n")
    writer.writerow(["lemma", "pos", "gloss_ru", "match_kind"])
    for row in gloss_rows:
        writer.writerow([row.lemma, row.pos, row.gloss_ru, row.match_kind])
    assert gloss_buf.getvalue() == (FIXTURES / "expected_gloss.csv").read_text(
        encoding="utf-8"
    )

    examples_buf = io.StringIO()
    writer = csv.writer(examples_buf, lineterminator="\n")
    writer.writerow(
        [
            "lemma",
            "pos",
            "en_text",
            "ru_text",
            "en_id",
            "ru_id",
            "en_username",
            "ru_username",
        ]
    )
    for row in example_rows:
        writer.writerow(
            [
                row.lemma,
                row.pos,
                row.en_text,
                row.ru_text,
                row.en_id,
                row.ru_id,
                row.en_username,
                row.ru_username,
            ]
        )
    assert examples_buf.getvalue() == (FIXTURES / "expected_examples.csv").read_text(
        encoding="utf-8"
    )


def test_unknown_pos_lemma_fallback(freedict_archive: Path) -> None:
    gloss_index = load_freedict_gloss_index(freedict_archive)
    result = select_gloss(gloss_index, "abandon", "foobar")
    assert result == ("бесшабашность", "lemma_fallback")


def test_example_optional_and_length_reject(pairs_path: Path) -> None:
    pairs = load_tatoeba_pairs(pairs_path)
    assert select_example(pairs, "zeitgeist") is None
    hello = select_example(pairs, "hello")
    assert hello is not None
    assert hello["en_id"] == "1"
    assert len(hello["en_text"]) <= 120


def test_spine_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SchemaError, match="spine file not found"):
        load_spine(tmp_path / "missing.csv")


def test_spine_missing_column(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("lemma,pos,cefr\nx,noun,A1\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="spine missing required column"):
        load_spine(path)


def test_bundled_pairs_digest() -> None:
    assert (
        hashlib.sha256(_bundled_pairs_bytes()).hexdigest()
        == "0b8f12b1cead4d51f2362e69f5af921b83dbed902d5a3c6aa5abd86c919740f2"
    )
