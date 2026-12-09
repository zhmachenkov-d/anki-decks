"""Unit tests for enrichment cache and download gates (no live network)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from anki_decks.enrichment import ingest
from anki_decks.enrichment.ingest import (
    _bundled_pairs_bytes,
    _download,
    ensure_cached,
)
from anki_decks.enrichment.model import (
    MAX_DOWNLOAD_BYTES,
    ChecksumError,
    FetchError,
    MissingSourceError,
    Pin,
    SchemaError,
)


def _freedict_pin(**overrides: object) -> Pin:
    base = {
        "id": "freedict",
        "filename": "freedict-eng-rus-2026.12.07.src.tar.xz",
        "url": (
            "https://download.freedict.org/dictionaries/eng-rus/2026.12.07/"
            "freedict-eng-rus-2026.12.07.src.tar.xz"
        ),
        "sha256": "deadbeef",
        "license": "test",
        "attribution": "test",
    }
    base.update(overrides)
    return Pin(**base)  # type: ignore[arg-type]


def _pairs_pin(**overrides: object) -> Pin:
    data = _bundled_pairs_bytes()
    base = {
        "id": "tatoeba_pairs",
        "filename": "tatoeba-en-ru-pairs.tsv",
        "url": "",
        "sha256": hashlib.sha256(data).hexdigest(),
        "license": "test",
        "attribution": "test",
    }
    base.update(overrides)
    return Pin(**base)  # type: ignore[arg-type]


def test_freedict_offline_miss(tmp_path: Path) -> None:
    pin = _freedict_pin()
    with pytest.raises(
        MissingSourceError,
        match="missing cached source for pin freedict",
    ):
        ensure_cached(pin, tmp_path, offline=True)


def test_freedict_checksum_mismatch_offline(tmp_path: Path) -> None:
    pin = _freedict_pin(sha256="0" * 64)
    (tmp_path / pin.filename).write_bytes(b"wrong")
    with pytest.raises(ChecksumError, match="checksum mismatch for pin freedict"):
        ensure_cached(pin, tmp_path, offline=True)


def test_unsafe_filename(tmp_path: Path) -> None:
    pin = _freedict_pin(filename="../x.tar.xz")
    with pytest.raises(SchemaError, match="unsafe pin filename: ../x.tar.xz"):
        ensure_cached(pin, tmp_path, offline=True)


def test_non_allowlisted_url() -> None:
    pin = _freedict_pin(url="https://example.com/file.tar.xz")
    with pytest.raises(FetchError, match="url not allowlisted"):
        _download(pin)


def test_empty_download_url(tmp_path: Path) -> None:
    pin = _freedict_pin(url="")
    with pytest.raises(FetchError, match="empty download url"):
        ensure_cached(pin, tmp_path, offline=False)


def test_redirect_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _freedict_pin()

    class FakeOpener:
        def open(self, request, timeout=60):  # noqa: ANN001
            raise FetchError(
                f"failed to download pin {pin.id} from {pin.url}: redirect not allowed"
            )

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="redirect not allowed"):
        _download(pin)


def test_oversize_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _freedict_pin()

    class FakeResponse:
        def read(self, n: int = -1) -> bytes:
            return b"x" * (MAX_DOWNLOAD_BYTES + 1)

        def __enter__(self) -> FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    class FakeOpener:
        def open(self, request, timeout=60):  # noqa: ANN001
            return FakeResponse()

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="response exceeds 33554432 bytes"):
        _download(pin)


def test_bundled_pairs_cache_without_network(tmp_path: Path) -> None:
    pin = _pairs_pin()
    target = ensure_cached(pin, tmp_path, offline=True)
    assert target.read_bytes() == _bundled_pairs_bytes()
    assert hashlib.sha256(target.read_bytes()).hexdigest() == pin.sha256


def test_bundled_pairs_repairs_stale_cache(tmp_path: Path) -> None:
    pin = _pairs_pin()
    stale = tmp_path / pin.filename
    stale.write_bytes(b"stale")
    target = ensure_cached(pin, tmp_path, offline=True)
    assert target.read_bytes() == _bundled_pairs_bytes()


def test_download_tmp_cleanup_on_write_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    good = b"fresh-bytes"
    pin = _freedict_pin(sha256=hashlib.sha256(good).hexdigest())
    monkeypatch.setattr(ingest, "_download", lambda p: good)

    real_replace = ingest.os.replace

    def boom(src: Path, dst: Path) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(ingest.os, "replace", boom)
    with pytest.raises(OSError, match="replace failed"):
        ensure_cached(pin, tmp_path, offline=False)
    assert not (tmp_path / f"{pin.filename}.tmp").exists()
    monkeypatch.setattr(ingest.os, "replace", real_replace)
