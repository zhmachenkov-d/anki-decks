"""Constants, dataclasses, and errors for Anki pack builds."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from anki_decks.notes.model import (
    CEFR_RANK,
    PRODUCTION_TEMPLATE_NAME,
    RECOGNITION_TEMPLATE_NAME,
)

SCHEMA_VERSION = "pack.v1"
APKG_BASENAME = "deck.apkg"
ROOT_DECK_NAME = "English CEFR"
CEFR_BANDS: tuple[str, ...] = tuple(CEFR_RANK)
NOTE_TYPE_ID = 1_765_324_800_003
FIELD_IDS: dict[str, int] = {
    "lemma": 1,
    "pos": 2,
    "gloss_ru": 3,
    "example_en": 4,
    "example_ru": 5,
    "forms": 6,
    "cefr": 7,
}
TEMPLATE_IDS: dict[str, int] = {
    RECOGNITION_TEMPLATE_NAME: 1,
    PRODUCTION_TEMPLATE_NAME: 2,
}


@dataclass(frozen=True, slots=True)
class PackBuildResult:
    note_count: int
    notes_by_cefr: dict[str, int]
    output_dir: Path


class PackError(Exception):
    """Base error for pack build failures."""


class SchemaError(PackError):
    """Input schema or path validation failure."""
