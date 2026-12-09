"""Unit tests for spine cache and download gates (no live network)."""

from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
from urllib.error import URLError

import pytest

from anki_decks.spine import ingest
from anki_decks.spine.ingest import _download, ensure_cached
from anki_decks.spine.model import (
    MAX_DOWNLOAD_BYTES,
    ChecksumError,
    FetchError,
    MissingSourceError,
    Pin,
    SchemaError,
)


def _pin(**overrides: object) -> Pin:
    base = {
        "id": "cefrj",
        "filename": "cefrj-vocabulary-profile-1.5.csv",
        "url": (
            "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/"
            "d4e45b75b38f27b30dfc5c44d8c571aec7e7092f/"
            "cefrj-vocabulary-profile-1.5.csv"
        ),
        "sha256": "deadbeef",
        "license": "test",
        "attribution": "test",
    }
    base.update(overrides)
    return Pin(**base)  # type: ignore[arg-type]


def test_checksum_match_offline(tmp_path: Path) -> None:
    data = b"hello-cache"
    pin = _pin(sha256=hashlib.sha256(data).hexdigest())
    target = tmp_path / pin.filename
    target.write_bytes(data)
    assert ensure_cached(pin, tmp_path, offline=True) == target


def test_checksum_mismatch_offline(tmp_path: Path) -> None:
    pin = _pin(sha256="0" * 64)
    (tmp_path / pin.filename).write_bytes(b"wrong")
    with pytest.raises(ChecksumError, match="checksum mismatch for pin cefrj"):
        ensure_cached(pin, tmp_path, offline=True)


def test_online_mismatch_refetch_then_verify(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    good = b"fresh-bytes"
    pin = _pin(sha256=hashlib.sha256(good).hexdigest())
    target = tmp_path / pin.filename
    target.write_bytes(b"stale-bytes")
    calls = {"n": 0}

    def fake_download(p: Pin) -> bytes:
        calls["n"] += 1
        assert p is pin
        return good

    monkeypatch.setattr(ingest, "_download", fake_download)
    assert ensure_cached(pin, tmp_path, offline=False) == target
    assert calls["n"] == 1
    assert target.read_bytes() == good


def test_online_mismatch_refetch_still_wrong(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pin = _pin(sha256="a" * 64)
    (tmp_path / pin.filename).write_bytes(b"stale")
    monkeypatch.setattr(ingest, "_download", lambda p: b"still-wrong")
    with pytest.raises(ChecksumError, match="checksum mismatch for pin cefrj"):
        ensure_cached(pin, tmp_path, offline=False)
    assert (tmp_path / pin.filename).read_bytes() == b"stale"


def test_missing_offline(tmp_path: Path) -> None:
    pin = _pin()
    with pytest.raises(MissingSourceError, match="missing cached source for pin cefrj"):
        ensure_cached(pin, tmp_path, offline=True)


def test_unsafe_filename(tmp_path: Path) -> None:
    pin = _pin(filename="../x.csv")
    with pytest.raises(SchemaError, match="unsafe pin filename: ../x.csv"):
        ensure_cached(pin, tmp_path, offline=True)


def test_non_allowlisted_url() -> None:
    pin = _pin(url="https://example.com/file.csv")
    with pytest.raises(FetchError, match="url not allowlisted"):
        _download(pin)


def test_redirect_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _pin()

    class FakeOpener:
        def open(self, request, timeout=60):  # noqa: ANN001
            raise FetchError(
                f"failed to download pin {pin.id} from {pin.url}: redirect not allowed"
            )

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="redirect not allowed"):
        _download(pin)


def test_oversize_rejection(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _pin()

    class FakeResponse:
        def __init__(self) -> None:
            self._stream = BytesIO(b"x" * (MAX_DOWNLOAD_BYTES + 1))

        def read(self, size: int = -1) -> bytes:
            return self._stream.read(size)

        def __enter__(self) -> FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    class FakeOpener:
        def open(self, request, timeout=60):  # noqa: ANN001
            return FakeResponse()

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="response exceeds"):
        _download(pin)


def test_url_error_maps_to_fetch_error(monkeypatch: pytest.MonkeyPatch) -> None:
    pin = _pin()

    class FakeOpener:
        def open(self, request, timeout=60):  # noqa: ANN001
            raise URLError("simulated network failure")

    monkeypatch.setattr(ingest, "build_opener", lambda *args, **kwargs: FakeOpener())
    with pytest.raises(FetchError, match="failed to download pin cefrj"):
        _download(pin)
