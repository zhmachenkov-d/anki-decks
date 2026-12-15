"""Constants, helpers, and error types for Anki note mapping."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "notes.v2"
NOTE_TYPE_NAME = "anki_decks_en_ru_v3"
NOTE_FIELDS: tuple[str, ...] = (
    "lemma",
    "pos",
    "gloss_ru",
    "example_en",
    "example_ru",
    "forms",
    "cefr",
)
SPINE_REQUIRED_COLUMNS = ("lemma", "pos", "cefr", "provenance")
GLOSS_REQUIRED_COLUMNS = ("lemma", "pos", "gloss_ru", "match_kind")
EXAMPLES_REQUIRED_COLUMNS = (
    "lemma",
    "pos",
    "en_text",
    "ru_text",
    "en_id",
    "ru_id",
    "en_username",
    "ru_username",
)
FORMS_REQUIRED_COLUMNS = ("lemma", "pos", "forms")
CEFR_RANK: dict[str, int] = {
    "A1": 0,
    "A2": 1,
    "B1": 2,
    "B2": 3,
    "C1": 4,
    "C2": 5,
}
POS_PEDAGOGY_ORDER: tuple[str, ...] = (
    "noun",
    "verb",
    "adjective",
    "adverb",
    "pronoun",
    "determiner",
    "preposition",
    "conjunction",
    "number",
    "particle",
    "interjection",
    "prefix",
    "suffix",
)
_POS_RANK = {p: i for i, p in enumerate(POS_PEDAGOGY_ORDER)}

RECOGNITION_TEMPLATE_NAME = "Recognition"
RECOGNITION_FRONT_TEMPLATE = "{{lemma}}"
RECOGNITION_BACK_TEMPLATE = (
    "{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}"
)

PRODUCTION_TEMPLATE_NAME = "Production"
PRODUCTION_FRONT_TEMPLATE = "{{pos}}<br>\n{{gloss_ru}}<br>\n{{type:lemma}}"
PRODUCTION_BACK_TEMPLATE = (
    "{{FrontSide}}\n<hr id=answer>\n{{lemma}}<br>\n{{forms}}<br>\n"
    "{{example_en}}<br>\n{{example_ru}}"
)

CARD_TEMPLATES: tuple[dict[str, str], ...] = (
    {
        "name": RECOGNITION_TEMPLATE_NAME,
        "front": RECOGNITION_FRONT_TEMPLATE,
        "back": RECOGNITION_BACK_TEMPLATE,
    },
    {
        "name": PRODUCTION_TEMPLATE_NAME,
        "front": PRODUCTION_FRONT_TEMPLATE,
        "back": PRODUCTION_BACK_TEMPLATE,
    },
)


def pos_sort_key(pos: str) -> tuple[int, str]:
    return (_POS_RANK.get(pos, len(POS_PEDAGOGY_ORDER)), pos)


def min_cefr(bands: list[str]) -> str:
    for b in bands:
        if b not in CEFR_RANK:
            raise SchemaError(f"invalid cefr band: {b}")
    return min(bands, key=lambda b: CEFR_RANK[b])


@dataclass(frozen=True, slots=True)
class NoteRow:
    lemma: str
    pos: str
    gloss_ru: str
    example_en: str
    example_ru: str
    forms: str
    cefr: str


@dataclass(frozen=True, slots=True)
class NotesBuildResult:
    spine_row_count: int
    gloss_row_count: int
    example_row_count: int
    forms_row_count: int
    note_count: int
    multi_pos_note_count: int
    dropped_no_gloss_count: int
    output_dir: Path


class NotesError(Exception):
    """Base error for notes build failures."""


class SchemaError(NotesError):
    """Input schema or path validation failure."""
