"""Unit tests for kaikki gloss extract ranking and offline extract."""

from __future__ import annotations

from pathlib import Path

import pytest

from anki_decks.enrichment.gloss_extract import extract_gloss
from anki_decks.enrichment.gloss_rank import rank_kaikki_candidates
from anki_decks.enrichment.model import SchemaError

FIXTURES = Path(__file__).parent / "fixtures" / "enrichment"


def test_rank_kaikki_demotes_slang() -> None:
    assert rank_kaikki_candidates([("лайкать", 5), ("нравиться", 1)]) == "нравиться"


def test_rank_kaikki_higher_sense_count_breaks_demotion_tie() -> None:
    assert rank_kaikki_candidates([("акт", 1), ("действие", 3)]) == "действие"


def test_rank_kaikki_first_seen_breaks_remaining_ties() -> None:
    assert rank_kaikki_candidates([("дом", 2), ("жилище", 2)]) == "дом"


def test_rank_kaikki_empty_raises() -> None:
    with pytest.raises(SchemaError, match="empty gloss quotes"):
        rank_kaikki_candidates([])


def test_extract_gloss_matches_expected_csv(tmp_path: Path) -> None:
    out = tmp_path / "gloss.csv"
    n = extract_gloss(
        FIXTURES / "kaikki_gloss_sample.jsonl",
        FIXTURES / "kaikki_gloss_spine.csv",
        out,
    )
    expected = (FIXTURES / "expected_kaikki_gloss_extract.csv").read_text(
        encoding="utf-8"
    )
    assert out.read_text(encoding="utf-8") == expected
    assert n == 2
    assert "orphan" not in out.read_text(encoding="utf-8")
