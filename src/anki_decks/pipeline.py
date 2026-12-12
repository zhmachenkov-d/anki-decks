"""Top-level spine → enrich → notes → pack orchestration."""

from __future__ import annotations

from pathlib import Path

from anki_decks.enrichment import build_enrichment
from anki_decks.notes import build_notes
from anki_decks.pack import build_pack
from anki_decks.spine import build_spine

SPINE_CACHE_DIR = Path("data/cache/spine")
SPINE_OUTPUT_DIR = Path("data/spine")
SPINE_CSV = Path("data/spine/spine.csv")
ENRICH_CACHE_DIR = Path("data/cache/enrichment")
ENRICH_OUTPUT_DIR = Path("data/enrich")
NOTES_OUTPUT_DIR = Path("data/notes")
PACK_OUTPUT_DIR = Path("data/pack")
DEFAULT_NOTICE = Path("NOTICE")


class PipelineError(Exception):
    """Orchestrator-level failure (missing NOTICE before stages)."""


def run_pipeline(*, offline: bool = False, notice_path: Path = DEFAULT_NOTICE) -> None:
    if not notice_path.is_file():
        raise PipelineError(f"missing NOTICE file: {notice_path}")
    build_spine(
        cache_dir=SPINE_CACHE_DIR,
        output_dir=SPINE_OUTPUT_DIR,
        offline=offline,
    )
    build_enrichment(
        spine_path=SPINE_CSV,
        cache_dir=ENRICH_CACHE_DIR,
        output_dir=ENRICH_OUTPUT_DIR,
        offline=offline,
    )
    build_notes(
        spine_path=SPINE_CSV,
        enrich_dir=ENRICH_OUTPUT_DIR,
        output_dir=NOTES_OUTPUT_DIR,
    )
    build_pack(
        notes_dir=NOTES_OUTPUT_DIR,
        output_dir=PACK_OUTPUT_DIR,
        notice_path=notice_path,
    )
