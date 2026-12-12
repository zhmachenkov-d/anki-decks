"""Unit tests for spine load_profile and merge_rows."""

from __future__ import annotations

from pathlib import Path

import pytest

from anki_decks.spine.ingest import load_lexicore_index, load_profile, merge_rows
from anki_decks.spine.model import SchemaError, SpineRow

FIXTURES = Path(__file__).parent / "fixtures" / "spine"


def test_golden_merge_counters_and_rows() -> None:
    cefrj = load_profile(
        FIXTURES / "cefrj_sample.csv",
        provenance="cefrj",
        source_filename="cefrj_sample.csv",
    )
    octanove = load_profile(
        FIXTURES / "octanove_sample.csv",
        provenance="octanove",
        source_filename="octanove_sample.csv",
    )
    rows, collisions_in_file, collisions_cross_source = merge_rows(cefrj, octanove)

    assert len(rows) == 7
    assert collisions_in_file == 2
    assert collisions_cross_source == 1

    expected_text = (FIXTURES / "expected_merge.csv").read_text(encoding="utf-8")
    expected_lines = [line for line in expected_text.strip().splitlines()[1:]]
    actual_lines = [f"{r.lemma},{r.pos},{r.cefr},{r.provenance}" for r in rows]
    assert actual_lines == expected_lines


def test_lowercasing_and_provenance() -> None:
    rows = load_profile(
        FIXTURES / "cefrj_sample.csv",
        provenance="cefrj",
        source_filename="cefrj_sample.csv",
    )
    abandon = next(r for r in rows if r.lemma == "abandon")
    assert abandon == SpineRow(
        lemma="abandon",
        pos="verb",
        cefr="B1",
        provenance="cefrj",
        lexicore_rank="",
        lexicore_total_count="",
    )


def test_empty_cefr_skipped(tmp_path: Path) -> None:
    path = tmp_path / "empty_cefr.csv"
    path.write_text(
        "headword,pos,CEFR\nhello,noun,A1\nskipme,verb,\n",
        encoding="utf-8",
    )
    rows = load_profile(path, provenance="cefrj", source_filename="empty_cefr.csv")
    assert [r.lemma for r in rows] == ["hello"]


def test_missing_columns_raises(tmp_path: Path) -> None:
    path = tmp_path / "missing.csv"
    path.write_text("headword,CEFR\nhello,A1\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="missing required column\\(s\\): pos"):
        load_profile(path, provenance="cefrj", source_filename="missing.csv")


def test_disallowed_band_cefrj(tmp_path: Path) -> None:
    path = tmp_path / "bad_band.csv"
    path.write_text("headword,pos,CEFR\nhello,noun,C1\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="disallowed CEFR C1 for provenance cefrj"):
        load_profile(path, provenance="cefrj", source_filename="bad_band.csv")


def test_disallowed_band_octanove(tmp_path: Path) -> None:
    path = tmp_path / "bad_band.csv"
    path.write_text("headword,pos,CEFR\nhello,noun,B2\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="disallowed CEFR B2 for provenance octanove"):
        load_profile(path, provenance="octanove", source_filename="bad_band.csv")


def test_cefrj_in_file_collision() -> None:
    rows = load_profile(
        FIXTURES / "cefrj_sample.csv",
        provenance="cefrj",
        source_filename="cefrj_sample.csv",
    )
    merged, collisions_in_file, collisions_cross_source = merge_rows(rows, [])
    assert collisions_in_file == 1
    assert collisions_cross_source == 0
    assert sum(1 for r in merged if r.lemma == "anchor") == 1


def test_octanove_in_file_collision() -> None:
    rows = load_profile(
        FIXTURES / "octanove_sample.csv",
        provenance="octanove",
        source_filename="octanove_sample.csv",
    )
    merged, collisions_in_file, collisions_cross_source = merge_rows([], rows)
    assert collisions_in_file == 1
    assert collisions_cross_source == 0
    cast = next(r for r in merged if r.lemma == "cast")
    assert cast.cefr == "C1"


def test_cross_source_collision_prefers_cefrj() -> None:
    cefrj = load_profile(
        FIXTURES / "cefrj_sample.csv",
        provenance="cefrj",
        source_filename="cefrj_sample.csv",
    )
    octanove = load_profile(
        FIXTURES / "octanove_sample.csv",
        provenance="octanove",
        source_filename="octanove_sample.csv",
    )
    rows, _, collisions_cross_source = merge_rows(cefrj, octanove)
    assert collisions_cross_source == 1
    anchor = next(r for r in rows if r.lemma == "anchor")
    assert anchor.cefr == "B2"
    assert anchor.provenance == "cefrj"


def test_lexicore_partial_row_fails(tmp_path: Path) -> None:
    path = tmp_path / "LexiCore_5000.csv"
    path.write_text(
        "rank_global,word,total_count\n1,broken,\n",
        encoding="utf-8",
    )
    with pytest.raises(SchemaError, match="invalid lexicore rank/total_count"):
        load_lexicore_index(path)
