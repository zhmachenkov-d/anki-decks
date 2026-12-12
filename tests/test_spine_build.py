"""End-to-end and CLI tests for spine build."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.spine.ingest import build_spine
from anki_decks.spine.model import MissingSourceError, Pin, SchemaError

FIXTURES = Path(__file__).parent / "fixtures" / "spine"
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
SPINE_COLUMNS = [
    "lemma",
    "pos",
    "cefr",
    "provenance",
    "lexicore_rank",
    "lexicore_total_count",
]


def _fixture_pins(cache_dir: Path) -> list[Pin]:
    cefrj_src = FIXTURES / "cefrj_sample.csv"
    oct_src = FIXTURES / "octanove_sample.csv"
    lex_src = FIXTURES / "lexicore_sample.csv"
    shutil.copy(cefrj_src, cache_dir / CEFRJ_NAME)
    shutil.copy(oct_src, cache_dir / OCTANOVE_NAME)
    shutil.copy(lex_src, cache_dir / LEXICORE_NAME)
    cefrj_bytes = (cache_dir / CEFRJ_NAME).read_bytes()
    oct_bytes = (cache_dir / OCTANOVE_NAME).read_bytes()
    lex_bytes = (cache_dir / LEXICORE_NAME).read_bytes()
    return [
        Pin(
            id="cefrj",
            filename=CEFRJ_NAME,
            url=f"{PIN_URL_BASE}/{CEFRJ_NAME}",
            sha256=hashlib.sha256(cefrj_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="octanove",
            filename=OCTANOVE_NAME,
            url=f"{PIN_URL_BASE}/{OCTANOVE_NAME}",
            sha256=hashlib.sha256(oct_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        Pin(
            id="lexicore",
            filename=LEXICORE_NAME,
            url=LEXICORE_URL,
            sha256=hashlib.sha256(lex_bytes).hexdigest(),
            license="CC BY 4.0",
            attribution="fixture",
        ),
    ]


def test_build_spine_api_e2e(tmp_path: Path) -> None:
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "out"
    cache_dir.mkdir()
    pins = _fixture_pins(cache_dir)

    result = build_spine(
        cache_dir=cache_dir,
        output_dir=output_dir,
        offline=True,
        pins=pins,
    )

    assert result.row_count == 7
    assert result.collisions_in_file == 2
    assert result.collisions_cross_source == 1
    assert result.lexicore_hit_row_count == 6
    assert result.lexicore_miss_row_count == 1
    assert result.output_dir == output_dir

    spine_csv = (output_dir / "spine.csv").read_text(encoding="utf-8")
    expected = (FIXTURES / "expected_spine.csv").read_text(encoding="utf-8")
    assert spine_csv == expected

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "spine.v2"
    assert manifest["columns"] == SPINE_COLUMNS
    assert manifest["row_count"] == 7
    assert manifest["collisions_in_file"] == 2
    assert manifest["collisions_cross_source"] == 1
    assert manifest["lexicore_hit_row_count"] == 6
    assert manifest["lexicore_miss_row_count"] == 1
    assert {p["id"] for p in manifest["pins"]} == {"cefrj", "octanove", "lexicore"}
    by_id = {p["id"]: p for p in manifest["pins"]}
    assert by_id["cefrj"]["license"] == "test"
    assert by_id["cefrj"]["attribution"] == "test"
    assert by_id["octanove"]["license"] == "test"
    assert by_id["octanove"]["attribution"] == "test"
    assert by_id["lexicore"]["license"] == "CC BY 4.0"
    assert by_id["lexicore"]["attribution"] == "fixture"

    access_rows = [
        line
        for line in spine_csv.strip().splitlines()[1:]
        if line.startswith("access,")
    ]
    assert len(access_rows) == 2
    assert all(row.endswith(",50,5000") for row in access_rows)
    assert "zeitgeist,noun,C2,octanove,," in spine_csv


def test_missing_c2_octanove_fails(tmp_path: Path) -> None:
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "out"
    cache_dir.mkdir()
    pins = _fixture_pins(cache_dir)
    oct_path = cache_dir / OCTANOVE_NAME
    oct_path.write_text(
        "headword,pos,CEFR,notes\ncast,verb,C1,only\n",
        encoding="utf-8",
    )
    pins[1] = Pin(
        id="octanove",
        filename=OCTANOVE_NAME,
        url=f"{PIN_URL_BASE}/{OCTANOVE_NAME}",
        sha256=hashlib.sha256(oct_path.read_bytes()).hexdigest(),
        license="test",
        attribution="test",
    )
    with pytest.raises(
        SchemaError,
        match="spine requires at least one C2 row from octanove",
    ):
        build_spine(
            cache_dir=cache_dir,
            output_dir=output_dir,
            offline=True,
            pins=pins,
        )
    assert not (output_dir / "spine.csv").exists()
    assert not (output_dir / "manifest.json").exists()


def test_failed_build_leaves_prior_artifacts(tmp_path: Path) -> None:
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "out"
    cache_dir.mkdir()
    output_dir.mkdir()
    prior_csv = (
        "lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count\n"
        "old,noun,A1,cefrj,,\n"
    )
    prior_manifest = '{"schema_version":"spine.v2","row_count":1}\n'
    (output_dir / "spine.csv").write_text(prior_csv, encoding="utf-8")
    (output_dir / "manifest.json").write_text(prior_manifest, encoding="utf-8")

    pins = _fixture_pins(cache_dir)
    (cache_dir / CEFRJ_NAME).unlink()

    with pytest.raises(MissingSourceError):
        build_spine(
            cache_dir=cache_dir,
            output_dir=output_dir,
            offline=True,
            pins=pins,
        )

    assert (output_dir / "spine.csv").read_text(encoding="utf-8") == prior_csv
    assert (output_dir / "manifest.json").read_text(encoding="utf-8") == prior_manifest


def test_cli_spine_build_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "out"
    cache_dir.mkdir()
    pins = _fixture_pins(cache_dir)
    monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: pins)

    code = main(
        [
            "spine",
            "build",
            "--cache-dir",
            str(cache_dir),
            "--output-dir",
            str(output_dir),
            "--offline",
        ]
    )
    assert code == 0
    assert (output_dir / "spine.csv").is_file()
    assert (output_dir / "manifest.json").is_file()


def test_cli_offline_empty_cache_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "out"
    cache_dir.mkdir()

    code = main(
        [
            "spine",
            "build",
            "--cache-dir",
            str(cache_dir),
            "--output-dir",
            str(output_dir),
            "--offline",
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
