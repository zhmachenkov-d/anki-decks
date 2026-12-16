"""Unit tests for enrichment cache and download gates (no live network)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from anki_decks.enrichment import ingest
from anki_decks.enrichment.ingest import (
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
from enrichment_tatoeba_fixtures import make_tatoeba_archives  # noqa: E402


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


def _tatoeba_sentences_pin(**overrides: object) -> Pin:
    base = {
        "id": "tatoeba_sentences_detailed",
        "filename": "sentences_detailed.tar.bz2",
        "url": "https://downloads.tatoeba.org/exports/sentences_detailed.tar.bz2",
        "sha256": "deadbeef",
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


def test_tatoeba_dump_offline_miss(tmp_path: Path) -> None:
    pin = _tatoeba_sentences_pin()
    with pytest.raises(
        MissingSourceError,
        match="missing cached source for pin tatoeba_sentences_detailed",
    ):
        ensure_cached(pin, tmp_path, offline=True)


def test_tatoeba_dump_checksum_mismatch_offline(tmp_path: Path) -> None:
    pin = _tatoeba_sentences_pin(sha256="0" * 64)
    (tmp_path / pin.filename).write_bytes(b"wrong")
    with pytest.raises(
        ChecksumError,
        match="checksum mismatch for pin tatoeba_sentences_detailed",
    ):
        ensure_cached(pin, tmp_path, offline=True)


def test_tatoeba_allowlisted_host_reaches_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pin = _tatoeba_sentences_pin(sha256=hashlib.sha256(b"ok").hexdigest())
    monkeypatch.setattr(ingest, "_download", lambda p: b"ok")
    target = ensure_cached(pin, tmp_path, offline=False)
    assert target.read_bytes() == b"ok"


def test_unsafe_filename(tmp_path: Path) -> None:
    pin = _freedict_pin(filename="../x.tar.xz")
    with pytest.raises(SchemaError, match="unsafe pin filename: ../x.tar.xz"):
        ensure_cached(pin, tmp_path, offline=True)


def test_non_allowlisted_url() -> None:
    pin = _freedict_pin(url="https://example.com/file.tar.xz")
    with pytest.raises(FetchError, match="url not allowlisted"):
        _download(pin)


def test_empty_url_missing_bundle_fails(tmp_path: Path) -> None:
    pin = _freedict_pin(url="", filename="not-bundled-pin.bin")
    with pytest.raises(SchemaError, match="bundled pin missing: not-bundled-pin.bin"):
        ensure_cached(pin, tmp_path, offline=False)


def test_offline_morph_cache_miss_copies_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    morph_path = (
        Path(__file__).parent
        / "fixtures"
        / "enrichment"
        / "morph"
        / "morph-en-forms.csv"
    )
    morph_bytes = morph_path.read_bytes()
    pin = Pin(
        id="morph_forms",
        filename="morph-en-forms.csv",
        url="",
        sha256=hashlib.sha256(morph_bytes).hexdigest(),
        license="test",
        attribution="test",
    )

    class _Bundled:
        def is_file(self) -> bool:
            return True

        def read_bytes(self) -> bytes:
            return morph_bytes

    class _Traversible:
        def joinpath(self, name: str) -> _Bundled:
            assert name == pin.filename
            return _Bundled()

    monkeypatch.setattr(
        ingest.resources,
        "files",
        lambda package: _Traversible() if package == "anki_decks.enrichment" else None,
    )
    target = ensure_cached(pin, tmp_path, offline=True)
    assert target.read_bytes() == morph_bytes
    assert hashlib.sha256(target.read_bytes()).hexdigest() == pin.sha256


def test_offline_kaikki_gloss_cache_miss_copies_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kaikki_path = (
        Path(__file__).parent / "fixtures" / "enrichment" / "kaikki-en-ru-gloss.csv"
    )
    kaikki_bytes = kaikki_path.read_bytes()
    pin = Pin(
        id="kaikki_gloss",
        filename="kaikki-en-ru-gloss.csv",
        url="",
        sha256=hashlib.sha256(kaikki_bytes).hexdigest(),
        license="test",
        attribution="test",
    )

    class _Bundled:
        def is_file(self) -> bool:
            return True

        def read_bytes(self) -> bytes:
            return kaikki_bytes

    class _Traversible:
        def joinpath(self, name: str) -> _Bundled:
            assert name == pin.filename
            return _Bundled()

    monkeypatch.setattr(
        ingest.resources,
        "files",
        lambda package: _Traversible() if package == "anki_decks.enrichment" else None,
    )
    target = ensure_cached(pin, tmp_path, offline=True)
    assert target.read_bytes() == kaikki_bytes
    assert hashlib.sha256(target.read_bytes()).hexdigest() == pin.sha256


def test_redirect_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _freedict_pin()

    class FakeOpener:
        def open(self, request, timeout=600):  # noqa: ANN001
            raise FetchError(
                f"failed to download pin {pin.id} from {pin.url}: redirect not allowed"
            )

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="redirect not allowed"):
        _download(pin)


def test_oversize_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _freedict_pin()
    assert MAX_DOWNLOAD_BYTES == 512 * 1024 * 1024
    # Keep the fake stream tiny: _download still enforces ingest.MAX_DOWNLOAD_BYTES.
    limit = 1024
    monkeypatch.setattr(ingest, "MAX_DOWNLOAD_BYTES", limit)

    class FakeResponse:
        def __init__(self) -> None:
            self._remaining = limit + 1

        def read(self, n: int = -1) -> bytes:
            if self._remaining <= 0:
                return b""
            size = self._remaining if n < 0 else min(n, self._remaining)
            self._remaining -= size
            return b"x" * size

        def __enter__(self) -> FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    class FakeOpener:
        def open(self, request, timeout=600):  # noqa: ANN001
            return FakeResponse()

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match=f"response exceeds {limit} bytes"):
        _download(pin)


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


def test_make_tatoeba_archives_helper(tmp_path: Path) -> None:
    s_path, l_path = make_tatoeba_archives(tmp_path)
    assert s_path.is_file()
    assert l_path.is_file()
    assert s_path.name == "sentences_detailed.tar.bz2"
    assert l_path.name == "links.tar.bz2"
