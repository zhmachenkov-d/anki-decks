"""End-to-end tests for enrichment build API and CLI wiring."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from anki_decks.cli import main
from anki_decks.enrichment import ingest
from anki_decks.enrichment.ingest import (
    build_enrichment,
    load_pins,
    write_artifacts,
)
from anki_decks.enrichment.model import NOTICE_TEXT, GlossRow, Pin, SchemaError
from enrichment_tatoeba_fixtures import make_tatoeba_archives  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures" / "enrichment"


def _make_freedict_archive(tei_bytes: bytes, dest: Path) -> bytes:
    with tarfile.open(dest, mode="w:xz") as tar:
        info = tarfile.TarInfo(name="eng-rus/eng-rus.tei")
        info.size = len(tei_bytes)
        tar.addfile(info, io.BytesIO(tei_bytes))
    return dest.read_bytes()


def _fixture_pins(cache_dir: Path, freedict_bytes: bytes) -> list[Pin]:
    s_path, l_path = make_tatoeba_archives(cache_dir)
    morph_bytes = (FIXTURES / "morph" / "morph-en-forms.csv").read_bytes()
    (cache_dir / "morph-en-forms.csv").write_bytes(morph_bytes)
    kaikki_bytes = (FIXTURES / "kaikki-en-ru-gloss.csv").read_bytes()
    (cache_dir / "kaikki-en-ru-gloss.csv").write_bytes(kaikki_bytes)
    return [
        Pin(
            id="freedict",
            filename="freedict-sample.src.tar.xz",
            url="",
            sha256=hashlib.sha256(freedict_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="tatoeba_sentences_detailed",
            filename="sentences_detailed.tar.bz2",
            url="",
            sha256=hashlib.sha256(s_path.read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="tatoeba_links",
            filename="links.tar.bz2",
            url="",
            sha256=hashlib.sha256(l_path.read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="morph_forms",
            filename="morph-en-forms.csv",
            url="",
            sha256=hashlib.sha256(morph_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="kaikki_gloss",
            filename="kaikki-en-ru-gloss.csv",
            url="",
            sha256=hashlib.sha256(kaikki_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
    ]


@pytest.fixture
def seeded_cache(tmp_path: Path) -> tuple[Path, Path, list[Pin]]:
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    archive_path = cache_dir / "freedict-sample.src.tar.xz"
    archive_bytes = _make_freedict_archive(
        (FIXTURES / "freedict_sample.tei").read_bytes(),
        archive_path,
    )
    pins = _fixture_pins(cache_dir, archive_bytes)
    return cache_dir, archive_path, pins


def test_build_enrichment_offline_goldens(
    tmp_path: Path,
    seeded_cache: tuple[Path, Path, list[Pin]],
) -> None:
    cache_dir, _, pins = seeded_cache
    output_dir = tmp_path / "out"
    spine_path = FIXTURES / "spine_sample.csv"
    result = build_enrichment(
        spine_path=spine_path,
        cache_dir=cache_dir,
        output_dir=output_dir,
        offline=True,
        pins=pins,
    )
    assert result.spine_row_count == 5
    assert result.gloss_row_count == 4
    assert result.gloss_match_pos == 3
    assert result.gloss_match_lemma_fallback == 1
    assert result.gloss_match_slash_variant == 0
    assert result.gloss_match_override == 0
    assert result.gloss_match_kaikki == 0
    assert result.example_row_count == 4
    assert result.forms_row_count == 0
    assert result.forms_match_pos == 0
    assert result.forms_match_lemma_fallback == 0
    assert (
        result.gloss_match_pos
        + result.gloss_match_lemma_fallback
        + result.gloss_match_slash_variant
        + result.gloss_match_override
        + result.gloss_match_kaikki
        == result.gloss_row_count
    )
    assert (output_dir / "gloss.csv").read_text(encoding="utf-8") == (
        FIXTURES / "expected_gloss.csv"
    ).read_text(encoding="utf-8")
    assert (output_dir / "examples.csv").read_text(encoding="utf-8") == (
        FIXTURES / "expected_examples.csv"
    ).read_text(encoding="utf-8")
    assert (output_dir / "forms.csv").read_text(encoding="utf-8") == "lemma,pos,forms\n"
    assert (output_dir / "NOTICE").read_text(encoding="utf-8") == NOTICE_TEXT
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["pairs_source"] == "tatoeba_exports"
    assert manifest["spine_basename"] == "spine_sample.csv"
    assert manifest["gloss_match_pos"] == 3
    assert manifest["gloss_match_lemma_fallback"] == 1
    assert manifest["gloss_match_slash_variant"] == 0
    assert manifest["gloss_match_override"] == 0
    assert manifest["gloss_match_kaikki"] == 0
    assert manifest["example_row_count"] == 4
    assert manifest["forms_row_count"] == 0
    assert manifest["forms_match_pos"] == 0
    assert manifest["forms_match_lemma_fallback"] == 0
    assert manifest["spine_row_count"] == 5
    assert manifest["columns_gloss"] == ["lemma", "pos", "gloss_ru", "match_kind"]
    assert manifest["columns_forms"] == ["lemma", "pos", "forms"]
    assert manifest["schema_version"] == "enrichment.v4"
    assert (
        manifest["gloss_match_pos"]
        + manifest["gloss_match_lemma_fallback"]
        + manifest["gloss_match_slash_variant"]
        + manifest["gloss_match_override"]
        + manifest["gloss_match_kaikki"]
        == manifest["gloss_row_count"]
    )


def test_manifest_records_slash_variant(tmp_path: Path) -> None:
    output_dir = tmp_path / "enrich"
    output_dir.mkdir()
    write_artifacts(
        gloss_rows=[GlossRow("airplane/aeroplane", "noun", "самолёт", "slash_variant")],
        example_rows=[],
        form_rows=[],
        forms_match_pos=0,
        forms_match_lemma_fallback=0,
        pins=load_pins(),
        output_dir=output_dir,
        spine_path=tmp_path / "spine.csv",
        spine_row_count=1,
        gloss_match_pos=0,
        gloss_match_lemma_fallback=0,
        gloss_match_slash_variant=1,
        gloss_match_override=0,
        gloss_match_kaikki=0,
    )
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "enrichment.v4"
    assert manifest["gloss_match_slash_variant"] == 1
    assert manifest["gloss_match_override"] == 0
    assert manifest["gloss_match_kaikki"] == 0
    assert manifest["gloss_row_count"] == 1
    assert (
        manifest["gloss_match_pos"]
        + manifest["gloss_match_lemma_fallback"]
        + manifest["gloss_match_slash_variant"]
        + manifest["gloss_match_override"]
        + manifest["gloss_match_kaikki"]
        == manifest["gloss_row_count"]
    )


def test_prior_artifacts_left_on_pre_replace_failure(
    tmp_path: Path,
    seeded_cache: tuple[Path, Path, list[Pin]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache_dir, _, pins = seeded_cache
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    prior_gloss = "lemma,pos,gloss_ru,match_kind\nold,noun,старый,pos\n"
    (output_dir / "gloss.csv").write_text(prior_gloss, encoding="utf-8")
    (output_dir / "examples.csv").write_text("prior\n", encoding="utf-8")
    (output_dir / "manifest.json").write_text("{}\n", encoding="utf-8")
    (output_dir / "NOTICE").write_text("prior notice\n", encoding="utf-8")

    def boom(*args: object, **kwargs: object) -> None:
        raise SchemaError("pins must include freedict and tatoeba_pairs")

    monkeypatch.setattr(ingest, "join_enrichment", boom)
    with pytest.raises(SchemaError, match="pins must include"):
        build_enrichment(
            spine_path=FIXTURES / "spine_sample.csv",
            cache_dir=cache_dir,
            output_dir=output_dir,
            offline=True,
            pins=pins,
        )
    assert (output_dir / "gloss.csv").read_text(encoding="utf-8") == prior_gloss
    assert (output_dir / "examples.csv").read_text(encoding="utf-8") == "prior\n"
    assert (output_dir / "manifest.json").read_text(encoding="utf-8") == "{}\n"
    assert (output_dir / "NOTICE").read_text(encoding="utf-8") == "prior notice\n"


def test_cli_enrich_build_success(
    tmp_path: Path,
    seeded_cache: tuple[Path, Path, list[Pin]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache_dir, _, pins = seeded_cache
    output_dir = tmp_path / "out"
    monkeypatch.setattr(ingest, "load_pins", lambda: pins)
    code = main(
        [
            "enrich",
            "build",
            "--spine",
            str(FIXTURES / "spine_sample.csv"),
            "--cache-dir",
            str(cache_dir),
            "--output-dir",
            str(output_dir),
            "--offline",
        ]
    )
    assert code == 0
    assert (output_dir / "gloss.csv").is_file()
    assert (output_dir / "NOTICE").read_text(encoding="utf-8") == NOTICE_TEXT


def test_cli_enrich_build_offline_empty_cache_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "enrich",
            "build",
            "--spine",
            str(FIXTURES / "spine_sample.csv"),
            "--cache-dir",
            str(tmp_path / "empty-cache"),
            "--output-dir",
            str(tmp_path / "out"),
            "--offline",
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")


def test_load_pins_production_set() -> None:
    pins = load_pins()
    assert {p.id for p in pins} == {
        "freedict",
        "tatoeba_sentences_detailed",
        "tatoeba_links",
        "morph_forms",
        "kaikki_gloss",
    }
    by_id = {p.id: p for p in pins}
    assert by_id["morph_forms"].url == ""
    assert by_id["morph_forms"].filename == "morph-en-forms.csv"
    assert by_id["kaikki_gloss"].url == ""
    assert by_id["kaikki_gloss"].filename == "kaikki-en-ru-gloss.csv"
    assert by_id["kaikki_gloss"].license == "CC BY-SA 4.0"
    package_csv = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "anki_decks"
        / "enrichment"
        / "kaikki-en-ru-gloss.csv"
    )
    package_bytes = package_csv.read_bytes()
    assert package_bytes.count(b"\n") > 1000
    assert by_id["kaikki_gloss"].sha256 == hashlib.sha256(package_bytes).hexdigest()


def test_pin_guard_requires_kaikki_gloss(
    tmp_path: Path,
    seeded_cache: tuple[Path, Path, list[Pin]],
) -> None:
    cache_dir, _, pins = seeded_cache
    four = [p for p in pins if p.id != "kaikki_gloss"]
    with pytest.raises(
        SchemaError,
        match=(
            "pins must include freedict, tatoeba_sentences_detailed, "
            "tatoeba_links, morph_forms, and kaikki_gloss"
        ),
    ):
        build_enrichment(
            spine_path=FIXTURES / "spine_sample.csv",
            cache_dir=cache_dir,
            output_dir=tmp_path / "out",
            offline=True,
            pins=four,
        )
