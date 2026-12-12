"""Constants and errors for coverage reporting."""

from __future__ import annotations

from pathlib import Path

SCHEMA_VERSION = "qa.v1"
DEFAULT_OUTPUT_DIR = Path("data/qa")


class QaError(Exception):
    """Coverage report failure."""
