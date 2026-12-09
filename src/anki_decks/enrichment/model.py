"""Dataclasses and error types for enrichment ingest."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "enrichment.v1"
ALLOWED_HOSTS = frozenset({"download.freedict.org"})
MAX_DOWNLOAD_BYTES = 32 * 1024 * 1024
MAX_TEI_ENTRIES = 200_000
TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}
EXAMPLE_EN_MIN_LEN = 3
EXAMPLE_EN_MAX_LEN = 120
SPINE_REQUIRED_COLUMNS = ("lemma", "pos", "cefr", "provenance")
PAIRS_REQUIRED_COLUMNS = (
    "en_id",
    "ru_id",
    "en_text",
    "ru_text",
    "en_username",
    "ru_username",
)
PAIRS_SOURCE = "pilot_schema_seed"

POS_ALIASES: dict[str, str] = {
    "noun": "n",
    "verb": "v",
    "adjective": "adj",
    "adverb": "adv",
    "pronoun": "pronoun",
    "preposition": "preposition",
    "conjunction": "conjunction",
    "interjection": "interjection",
    "determiner": "determiner",
    "numeral": "numeral",
    "particle": "particle",
    "prefix": "prefix",
    "suffix": "suffix",
}

NOTICE_TEXT = """\
NOTICE

Non-commercial redistribution intent (v1)
-----------------------------------------
This project's redistributable vocabulary/enrichment outputs are intended for
non-commercial use in v1.

Spine layer (separable)
-----------------------
CEFR-J Vocabulary Profile — cite TUFS / CEFR-J as required by upstream terms.
Octanove Vocabulary Profile C1/C2 — CC BY-SA 4.0.

Enrichment layer (separable)
----------------------------
FreeDict eng-rus — CC BY-SA 3.0 (WikDict/Wiktionary-derived); attribution required;
ShareAlike obligations may apply to adapted enrichment gloss data.
Example pairs in this change are a project pilot schema seed (Tatoeba export
column layout), not a redistributed Tatoeba dump. Replace with attributed
Tatoeba exports before redistributing example text (CC BY 2.0 FR).

Do not redistribute Oxford wordlists or LexiDeck paid content as project data.
"""


@dataclass(frozen=True, slots=True)
class Pin:
    id: str
    filename: str
    url: str
    sha256: str
    license: str
    attribution: str


@dataclass(frozen=True, slots=True)
class GlossRow:
    lemma: str
    pos: str
    gloss_ru: str
    match_kind: str  # "pos" | "lemma_fallback"


@dataclass(frozen=True, slots=True)
class ExampleRow:
    lemma: str
    pos: str
    en_text: str
    ru_text: str
    en_id: str
    ru_id: str
    en_username: str
    ru_username: str


@dataclass(frozen=True, slots=True)
class EnrichBuildResult:
    spine_row_count: int
    gloss_row_count: int
    gloss_match_pos: int
    gloss_match_lemma_fallback: int
    example_row_count: int
    output_dir: Path


class EnrichmentError(Exception):
    """Base error for enrichment ingest failures."""


class ChecksumError(EnrichmentError):
    """Cached or downloaded bytes do not match the pin digest."""


class MissingSourceError(EnrichmentError):
    """Required pin file is missing from the cache while offline."""


class FetchError(EnrichmentError):
    """Download failed or was rejected by fetch gates."""


class SchemaError(EnrichmentError):
    """Source schema, pin set, or filename validation failed."""
