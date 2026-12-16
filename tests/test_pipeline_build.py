"""End-to-end tests for top-level `anki-decks build`."""

from __future__ import annotations

import hashlib
import io
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from anki_decks.cli import main
from anki_decks.enrichment.model import Pin as EnrichPin
from anki_decks.spine.model import Pin as SpinePin
from enrichment_tatoeba_fixtures import make_tatoeba_archives  # noqa: E402

SPINE_FIX = Path(__file__).parent / "fixtures" / "spine"
ENRICH_FIX = Path(__file__).parent / "fixtures" / "enrichment"
PACK_NOTICE = Path(__file__).parent / "fixtures" / "pack" / "NOTICE"
CEFRJ_NAME = "cefrj-vocabulary-profile-1.5.csv"
OCTANOVE_NAME = "octanove-vocabulary-profile-c1c2-1.0.csv"
LEXICORE_NAME = "LexiCore_5000.csv"
PIN_URL_BASE = (
    "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/"
    "d4e45b75b38f27b30dfc5c44d8c571aec7e7092f"
)
LEXICORE_URL = (
    "https://raw.githubusercontent.com/X-Trivle/LexiCore/"
    "47460d26346380cc2bfcd399699cad6c391d8412/data/LexiCore_5000.csv"
)
PRIOR_APKG = b"PRIOR_APKG"
ALT_NOTICE_BYTES = b"ALT_NOTICE_BYTES\n"
SUCCESS_PATHS = (
    Path("data/spine/spine.csv"),
    Path("data/enrich/gloss.csv"),
    Path("data/notes/notes.csv"),
    Path("data/pack/deck.apkg"),
    Path("data/pack/NOTICE"),
    Path("data/pack/manifest.json"),
)


def _spine_pins(cache_dir: Path) -> list[SpinePin]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / CEFRJ_NAME).write_bytes((SPINE_FIX / "cefrj_sample.csv").read_bytes())
    (cache_dir / OCTANOVE_NAME).write_bytes(
        (SPINE_FIX / "octanove_sample.csv").read_bytes()
    )
    (cache_dir / LEXICORE_NAME).write_bytes(
        (SPINE_FIX / "lexicore_sample.csv").read_bytes()
    )
    return [
        SpinePin(
            id="cefrj",
            filename=CEFRJ_NAME,
            url=f"{PIN_URL_BASE}/{CEFRJ_NAME}",
            sha256=hashlib.sha256((cache_dir / CEFRJ_NAME).read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        SpinePin(
            id="octanove",
            filename=OCTANOVE_NAME,
            url=f"{PIN_URL_BASE}/{OCTANOVE_NAME}",
            sha256=hashlib.sha256((cache_dir / OCTANOVE_NAME).read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        SpinePin(
            id="lexicore",
            filename=LEXICORE_NAME,
            url=LEXICORE_URL,
            sha256=hashlib.sha256((cache_dir / LEXICORE_NAME).read_bytes()).hexdigest(),
            license="CC BY 4.0",
            attribution="fixture",
        ),
    ]


def _make_freedict_archive(tei_bytes: bytes, dest: Path) -> bytes:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(dest, mode="w:xz") as tar:
        info = tarfile.TarInfo(name="eng-rus/eng-rus.tei")
        info.size = len(tei_bytes)
        tar.addfile(info, io.BytesIO(tei_bytes))
    return dest.read_bytes()


def _enrich_pins(cache_dir: Path, freedict_bytes: bytes) -> list[EnrichPin]:
    s_path, l_path = make_tatoeba_archives(cache_dir)
    morph_bytes = (ENRICH_FIX / "morph" / "morph-en-forms.csv").read_bytes()
    (cache_dir / "morph-en-forms.csv").write_bytes(morph_bytes)
    kaikki_bytes = (ENRICH_FIX / "kaikki-en-ru-gloss.csv").read_bytes()
    (cache_dir / "kaikki-en-ru-gloss.csv").write_bytes(kaikki_bytes)
    return [
        EnrichPin(
            id="freedict",
            filename="freedict-sample.src.tar.xz",
            url="",
            sha256=hashlib.sha256(freedict_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        EnrichPin(
            id="tatoeba_sentences_detailed",
            filename="sentences_detailed.tar.bz2",
            url="",
            sha256=hashlib.sha256(s_path.read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        EnrichPin(
            id="tatoeba_links",
            filename="links.tar.bz2",
            url="",
            sha256=hashlib.sha256(l_path.read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        EnrichPin(
            id="morph_forms",
            filename="morph-en-forms.csv",
            url="",
            sha256=hashlib.sha256(morph_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        EnrichPin(
            id="kaikki_gloss",
            filename="kaikki-en-ru-gloss.csv",
            url="",
            sha256=hashlib.sha256(kaikki_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
    ]


def _seed_prior_apkg(root: Path) -> Path:
    pack = root / "data" / "pack"
    pack.mkdir(parents=True, exist_ok=True)
    apkg = pack / "deck.apkg"
    apkg.write_bytes(PRIOR_APKG)
    return apkg


def _write_notice(root: Path, name: str = "NOTICE", data: bytes | None = None) -> Path:
    path = root / name
    path.write_bytes(PACK_NOTICE.read_bytes() if data is None else data)
    return path


def _warm_both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    spine_pins = _spine_pins(tmp_path / "data" / "cache" / "spine")
    enrich_cache_dir = tmp_path / "data" / "cache" / "enrichment"
    archive = enrich_cache_dir / "freedict-sample.src.tar.xz"
    archive_bytes = _make_freedict_archive(
        (ENRICH_FIX / "freedict_sample.tei").read_bytes(),
        archive,
    )
    enrich_pins = _enrich_pins(enrich_cache_dir, archive_bytes)
    monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: spine_pins)
    monkeypatch.setattr("anki_decks.enrichment.ingest.load_pins", lambda: enrich_pins)
    _write_notice(tmp_path)


def _assert_one_error_line(capsys: pytest.CaptureFixture[str]) -> None:
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_pipeline_offline_empty_spine_cache_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "cache" / "spine").mkdir(parents=True)
    _write_notice(tmp_path)
    apkg = _seed_prior_apkg(tmp_path)
    assert main(["build", "--offline"]) == 1
    _assert_one_error_line(capsys)
    assert apkg.read_bytes() == PRIOR_APKG


def test_pipeline_offline_empty_freedict_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    spine_pins = _spine_pins(tmp_path / "data" / "cache" / "spine")
    monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: spine_pins)
    enrich_cache = tmp_path / "data" / "cache" / "enrichment"
    enrich_cache.mkdir(parents=True)
    enrich_pins = _enrich_pins(enrich_cache, b"missing-body")
    monkeypatch.setattr("anki_decks.enrichment.ingest.load_pins", lambda: enrich_pins)
    _write_notice(tmp_path)
    apkg = _seed_prior_apkg(tmp_path)
    assert main(["build", "--offline"]) == 1
    _assert_one_error_line(capsys)
    assert apkg.read_bytes() == PRIOR_APKG
    assert not (tmp_path / "data" / "notes" / "notes.csv").exists()
    assert not (tmp_path / "data" / "pack" / "NOTICE").exists()


def test_pipeline_missing_notice_fails_before_spine(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["build", "--offline", "--notice", "missing-notice.txt"]) == 1
    _assert_one_error_line(capsys)
    assert not (tmp_path / "data" / "spine" / "spine.csv").exists()


def test_pipeline_offline_warm_caches_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _warm_both(tmp_path, monkeypatch)
    assert main(["build", "--offline"]) == 0
    for p in SUCCESS_PATHS:
        assert (tmp_path / p).is_file()


def test_pipeline_notice_flag(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _warm_both(tmp_path, monkeypatch)
    (tmp_path / "ALT_NOTICE").write_bytes(ALT_NOTICE_BYTES)
    assert main(["build", "--offline", "--notice", "ALT_NOTICE"]) == 0
    assert (tmp_path / "data" / "pack" / "NOTICE").read_bytes() == ALT_NOTICE_BYTES
