"""Enrichment ingest package."""

from anki_decks.enrichment.ingest import build_enrichment
from anki_decks.enrichment.model import EnrichBuildResult, EnrichmentError, Pin

__all__ = ["build_enrichment", "EnrichmentError", "EnrichBuildResult", "Pin"]
