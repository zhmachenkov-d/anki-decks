"""End-to-end tests for notes build API and CLI wiring."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.notes import (
    CARD_TEMPLATES,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
    PRODUCTION_BACK_TEMPLATE,
    PRODUCTION_FRONT_TEMPLATE,
    PRODUCTION_TEMPLATE_NAME,
    RECOGNITION_BACK_TEMPLATE,
    RECOGNITION_FRONT_TEMPLATE,
    RECOGNITION_TEMPLATE_NAME,
    build_notes,
)
from anki_decks.notes.model import SchemaError

FIXTURES = Path(__file__).parent / "fixtures" / "notes"


def test_notes_package_exposes_v3_templates() -> None:
    assert NOTE_TYPE_NAME == "anki_decks_en_ru_v3"
    assert RECOGNITION_TEMPLATE_NAME == "Recognition"
    assert RECOGNITION_FRONT_TEMPLATE == "{{lemma}}"
    assert RECOGNITION_BACK_TEMPLATE == (
        "{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}"
    )
    assert PRODUCTION_TEMPLATE_NAME == "Production"
    assert PRODUCTION_FRONT_TEMPLATE == "{{pos}}<br>\n{{gloss_ru}}<br>\n{{type:lemma}}"
    assert PRODUCTION_BACK_TEMPLATE == (
        "{{FrontSide}}\n<hr id=answer>\n{{lemma}}<br>\n{{forms}}<br>\n"
        "{{example_en}}<br>\n{{example_ru}}"
    )
    assert CARD_TEMPLATES == (
        {
            "name": RECOGNITION_TEMPLATE_NAME,
            "front": RECOGNITION_FRONT_TEMPLATE,
            "back": RECOGNITION_BACK_TEMPLATE,
        },
        {
            "name": PRODUCTION_TEMPLATE_NAME,
            "front": PRODUCTION_FRONT_TEMPLATE,
            "back": PRODUCTION_BACK_TEMPLATE,
        },
    )


def _seed_enrich_dir(tmp_path: Path) -> Path:
    enrich_dir = tmp_path / "enrich"
    enrich_dir.mkdir()
    shutil.copy(FIXTURES / "gloss_sample.csv", enrich_dir / "gloss.csv")
    shutil.copy(FIXTURES / "examples_sample.csv", enrich_dir / "examples.csv")
    shutil.copy(FIXTURES / "forms_sample.csv", enrich_dir / "forms.csv")
    return enrich_dir


def test_build_notes_e2e(tmp_path: Path) -> None:
    enrich_dir = _seed_enrich_dir(tmp_path)
    spine_path = FIXTURES / "spine_sample.csv"
    spine_before = spine_path.read_bytes()
    output_dir = tmp_path / "notes"
    result = build_notes(
        spine_path=spine_path,
        enrich_dir=enrich_dir,
        output_dir=output_dir,
    )
    assert result.spine_row_count == 9
    assert result.gloss_row_count == 7
    assert result.example_row_count == 2
    assert result.forms_row_count == 3
    assert result.note_count == 5
    assert result.multi_pos_note_count == 3
    assert result.dropped_no_gloss_count == 1
    assert spine_path.read_bytes() == spine_before
    assert (output_dir / "notes.csv").read_bytes() == (
        FIXTURES / "expected_notes.csv"
    ).read_bytes()

    note_type = json.loads((output_dir / "note_type.json").read_text(encoding="utf-8"))
    assert set(note_type) == {"name", "fields", "templates"}
    assert note_type["name"] == NOTE_TYPE_NAME
    assert note_type["fields"] == list(NOTE_FIELDS)
    assert note_type["templates"] == [dict(t) for t in CARD_TEMPLATES]
    assert note_type["templates"][0]["name"] == "Recognition"
    assert note_type["templates"][0]["front"] == RECOGNITION_FRONT_TEMPLATE
    assert note_type["templates"][0]["back"] == RECOGNITION_BACK_TEMPLATE
    assert note_type["templates"][1]["name"] == "Production"
    assert note_type["templates"][1]["front"] == PRODUCTION_FRONT_TEMPLATE
    assert note_type["templates"][1]["back"] == PRODUCTION_BACK_TEMPLATE

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "notes.v2"
    assert manifest["columns_notes"] == list(NOTE_FIELDS)
    assert manifest["spine_basename"] == "spine_sample.csv"
    assert manifest["enrich_basename"] == enrich_dir.name
    assert manifest["spine_row_count"] == 9
    assert manifest["gloss_row_count"] == 7
    assert manifest["example_row_count"] == 2
    assert manifest["forms_row_count"] == 3
    assert manifest["note_count"] == 5
    assert manifest["multi_pos_note_count"] == 3
    assert manifest["dropped_no_gloss_count"] == 1
    assert manifest["note_type_name"] == NOTE_TYPE_NAME


def test_colliding_output_enrich_fails(tmp_path: Path) -> None:
    enrich_dir = _seed_enrich_dir(tmp_path)
    with pytest.raises(SchemaError, match="output dir collides with inputs"):
        build_notes(
            spine_path=FIXTURES / "spine_sample.csv",
            enrich_dir=enrich_dir,
            output_dir=enrich_dir,
        )


def test_prior_artifacts_left_on_pre_replace_failure(tmp_path: Path) -> None:
    output_dir = tmp_path / "notes"
    output_dir.mkdir()
    prior_notes = "lemma\nold\n"
    (output_dir / "notes.csv").write_text(prior_notes, encoding="utf-8")
    (output_dir / "note_type.json").write_text("{}\n", encoding="utf-8")
    (output_dir / "manifest.json").write_text("{}\n", encoding="utf-8")
    bad_enrich = tmp_path / "bad-enrich"
    bad_enrich.mkdir()
    with pytest.raises(SchemaError, match="missing enrichment file"):
        build_notes(
            spine_path=FIXTURES / "spine_sample.csv",
            enrich_dir=bad_enrich,
            output_dir=output_dir,
        )
    assert (output_dir / "notes.csv").read_text(encoding="utf-8") == prior_notes
    assert (output_dir / "note_type.json").read_text(encoding="utf-8") == "{}\n"
    assert (output_dir / "manifest.json").read_text(encoding="utf-8") == "{}\n"


def test_cli_notes_build_success(tmp_path: Path) -> None:
    enrich_dir = _seed_enrich_dir(tmp_path)
    output_dir = tmp_path / "notes"
    code = main(
        [
            "notes",
            "build",
            "--spine",
            str(FIXTURES / "spine_sample.csv"),
            "--enrich-dir",
            str(enrich_dir),
            "--output-dir",
            str(output_dir),
        ]
    )
    assert code == 0
    assert (output_dir / "notes.csv").is_file()
    assert (output_dir / "note_type.json").is_file()
    assert (output_dir / "manifest.json").is_file()


def test_missing_forms_csv_fails(tmp_path: Path) -> None:
    enrich_dir = tmp_path / "enrich"
    enrich_dir.mkdir()
    shutil.copy(FIXTURES / "gloss_sample.csv", enrich_dir / "gloss.csv")
    shutil.copy(FIXTURES / "examples_sample.csv", enrich_dir / "examples.csv")
    with pytest.raises(SchemaError, match="missing enrichment file"):
        build_notes(
            spine_path=FIXTURES / "spine_sample.csv",
            enrich_dir=enrich_dir,
            output_dir=tmp_path / "notes",
        )


def test_forms_missing_columns_fails(tmp_path: Path) -> None:
    enrich_dir = _seed_enrich_dir(tmp_path)
    (enrich_dir / "forms.csv").write_text("lemma,pos\ngo,verb\n", encoding="utf-8")
    with pytest.raises(
        SchemaError,
        match=r"forms missing required column\(s\):",
    ):
        build_notes(
            spine_path=FIXTURES / "spine_sample.csv",
            enrich_dir=enrich_dir,
            output_dir=tmp_path / "notes",
        )


def test_cli_notes_build_missing_enrich_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "notes",
            "build",
            "--spine",
            str(FIXTURES / "spine_sample.csv"),
            "--enrich-dir",
            str(tmp_path / "missing-enrich"),
            "--output-dir",
            str(tmp_path / "notes"),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
