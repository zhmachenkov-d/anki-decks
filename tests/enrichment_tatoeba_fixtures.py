"""Helpers to build tiny Tatoeba dump archives for offline enrichment tests."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

FIX = Path(__file__).parent / "fixtures" / "enrichment" / "tatoeba"


def make_tatoeba_archives(dest_dir: Path) -> tuple[Path, Path]:
    """Write sentences_detailed.tar.bz2 and links.tar.bz2 under dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    sentences_archive = dest_dir / "sentences_detailed.tar.bz2"
    links_archive = dest_dir / "links.tar.bz2"

    sentences_bytes = (FIX / "sentences_detailed.csv").read_bytes()
    with tarfile.open(sentences_archive, mode="w:bz2") as tar:
        info = tarfile.TarInfo(name="sentences_detailed.csv")
        info.size = len(sentences_bytes)
        tar.addfile(info, fileobj=io.BytesIO(sentences_bytes))

    links_bytes = (FIX / "links.csv").read_bytes()
    with tarfile.open(links_archive, mode="w:bz2") as tar:
        info = tarfile.TarInfo(name="links.csv")
        info.size = len(links_bytes)
        tar.addfile(info, fileobj=io.BytesIO(links_bytes))

    return sentences_archive, links_archive
