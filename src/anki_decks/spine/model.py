"""Dataclasses and error types for CEFR spine ingest."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "spine.v2"
ALLOWED_HOSTS = frozenset({"raw.githubusercontent.com"})
MAX_DOWNLOAD_BYTES = 32 * 1024 * 1024
CEFRJ_BANDS = frozenset({"A1", "A2", "B1", "B2"})
OCTANOVE_BANDS = frozenset({"C1", "C2"})
REQUIRED_COLUMNS = ("headword", "pos", "CEFR")


@dataclass(frozen=True, slots=True)
class Pin:
    id: str
    filename: str
    url: str
    sha256: str
    license: str
    attribution: str


@dataclass(frozen=True, slots=True)
class SpineRow:
    lemma: str
    pos: str
    cefr: str
    provenance: str
    lexicore_rank: str
    lexicore_total_count: str


@dataclass(frozen=True, slots=True)
class BuildResult:
    row_count: int
    collisions_in_file: int
    collisions_cross_source: int
    output_dir: Path
    lexicore_hit_row_count: int
    lexicore_miss_row_count: int


class SpineError(Exception):
    """Base error for spine ingest failures."""


class ChecksumError(SpineError):
    """Cached or downloaded bytes do not match the pin digest."""


class MissingSourceError(SpineError):
    """Required pin file is missing from the cache while offline."""


class FetchError(SpineError):
    """Download failed or was rejected by fetch gates."""


class SchemaError(SpineError):
    """Source schema, pin set, or filename validation failed."""
