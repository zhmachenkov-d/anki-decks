"""Dataclasses and error types for enrichment ingest."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "enrichment.v4"
ALLOWED_HOSTS = frozenset({"download.freedict.org", "downloads.tatoeba.org"})
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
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
PAIRS_SOURCE = "tatoeba_exports"
TATOEBA_SENTENCE_COLUMNS = (
    "id",
    "lang",
    "text",
    "username",
    "date_added",
    "date_last_modified",
)  # documentation only; parser uses index positions 0..3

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
    "modal auxiliary": "v",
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
LexiCore-5000 — CC BY 4.0 (X-Trivle/LexiCore); attribution required. Overlay
rank/frequency only — not a membership source. Do not redistribute Oxford
comparison sets or LexiDeck paid content via this pin.

Enrichment layer (separable)
----------------------------
FreeDict eng-rus — CC BY-SA 3.0 (WikDict/Wiktionary-derived); attribution required;
ShareAlike obligations may apply to adapted enrichment gloss data. FreeDict is the
fallback gloss source when the kaikki-derived gloss extract misses an identity.
Primary learner RU glosses come from a filtered EN→RU extract of Wiktionary data via
kaikki.org / wiktextract (CC BY-SA 4.0; GFDL also applies upstream). Attribute
Wiktionary/kaikki when redistributing those gloss strings. The joined gloss.csv may
mix kaikki-primary and FreeDict-fallback rows; match_kind records which source won.
Example sentences come from pinned Tatoeba weekly exports
(sentences_detailed + links) under CC BY 2.0 FR; attribute Tatoeba and the
per-sentence author usernames carried on example rows. Do not omit attribution
when redistributing example text.

Inflectional forms come from a filtered extract of Wiktionary data via
kaikki.org / wiktextract (CC BY-SA; GFDL also applies upstream). Attribute
Wiktionary/kaikki when redistributing forms text.

Do not redistribute Oxford wordlists or LexiDeck paid content as project data.
"""

FORMS_REQUIRED_COLUMNS = ("lemma", "pos", "forms")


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
    # "pos" | "lemma_fallback" | "slash_variant" | "override" | "kaikki"
    match_kind: str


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
class FormRow:
    lemma: str
    pos: str
    forms: str
    match_kind: str  # "pos" | "lemma_fallback"


@dataclass(frozen=True, slots=True)
class EnrichBuildResult:
    spine_row_count: int
    gloss_row_count: int
    gloss_match_pos: int
    gloss_match_lemma_fallback: int
    gloss_match_slash_variant: int
    gloss_match_override: int
    gloss_match_kaikki: int
    example_row_count: int
    forms_row_count: int
    forms_match_pos: int
    forms_match_lemma_fallback: int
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
