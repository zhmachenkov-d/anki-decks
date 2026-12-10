"""Unit and e2e tests for pack build."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from genanki2 import Genanki2Warning, Package

from anki_decks.notes import (
    BACK_TEMPLATE,
    FRONT_TEMPLATE,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
)
from anki_decks.pack import APKG_BASENAME, ROOT_DECK_NAME, SCHEMA_VERSION, build_pack
from anki_decks.pack.model import CEFR_BANDS, SchemaError

FIXTURES = Path(__file__).parent / "fixtures"
NOTES_CSV = FIXTURES / "notes" / "expected_notes.csv"
NOTICE_FIXTURE = FIXTURES / "pack" / "NOTICE"


def _write_notes_dir(tmp: Path, *, notes_csv: Path | None = None) -> Path:
    notes_dir = tmp / "notes"
    notes_dir.mkdir(parents=True)
    shutil.copy(notes_csv or NOTES_CSV, notes_dir / "notes.csv")
    note_type = {
        "name": NOTE_TYPE_NAME,
        "fields": list(NOTE_FIELDS),
        "front": FRONT_TEMPLATE,
        "back": BACK_TEMPLATE,
    }
    with (notes_dir / "note_type.json").open("w", encoding="utf-8", newline="") as fh:
        json.dump(note_type, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return notes_dir


def test_successful_pack_round_trip(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    output_dir = tmp_path / "pack"
    notes_csv_before = (notes_dir / "notes.csv").read_bytes()
    note_type_before = (notes_dir / "note_type.json").read_bytes()

    with pytest.warns(Genanki2Warning):
        result = build_pack(
            notes_dir=notes_dir,
            output_dir=output_dir,
            notice_path=NOTICE_FIXTURE,
        )

    assert result.note_count == 5
    assert result.notes_by_cefr == {
        "A1": 1,
        "A2": 1,
        "B1": 2,
        "B2": 0,
        "C1": 1,
        "C2": 0,
    }
    assert (notes_dir / "notes.csv").read_bytes() == notes_csv_before
    assert (notes_dir / "note_type.json").read_bytes() == note_type_before
    assert (output_dir / "NOTICE").read_bytes() == NOTICE_FIXTURE.read_bytes()

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest == {
        "schema_version": SCHEMA_VERSION,
        "notes_basename": notes_dir.name,
        "apkg_basename": APKG_BASENAME,
        "root_deck_name": ROOT_DECK_NAME,
        "note_type_name": NOTE_TYPE_NAME,
        "note_count": 5,
        "notes_by_cefr": {
            "A1": 1,
            "A2": 1,
            "B1": 2,
            "B2": 0,
            "C1": 1,
            "C2": 0,
        },
    }

    pkg = Package.read_apkg(output_dir / "deck.apkg")
    coll = pkg.collection
    coll.collect_references()
    expected_decks = {ROOT_DECK_NAME} | {f"{ROOT_DECK_NAME}::{b}" for b in CEFR_BANDS}
    assert {d.name for d in coll.decks} == expected_decks

    nt = next(n for n in coll.notetypes if n.name == NOTE_TYPE_NAME)
    assert [f.name for f in nt.fields] == list(NOTE_FIELDS)
    assert nt.templates[0].config.q_format == FRONT_TEMPLATE
    assert nt.templates[0].config.a_format == BACK_TEMPLATE

    for card in coll.cards:
        assert card.deck.name == f"{ROOT_DECK_NAME}::{card.note['cefr']}"

    hello_cards = [c for c in coll.cards if c.note["lemma"] == "hello"]
    assert len(hello_cards) == 1
    assert hello_cards[0].deck.name == "English CEFR::A1"
    hello_guid = hello_cards[0].note.guid

    output_dir2 = tmp_path / "pack2"
    with pytest.warns(Genanki2Warning):
        build_pack(
            notes_dir=notes_dir,
            output_dir=output_dir2,
            notice_path=NOTICE_FIXTURE,
        )
    pkg2 = Package.read_apkg(output_dir2 / "deck.apkg")
    coll2 = pkg2.collection
    coll2.collect_references()
    hello2 = next(c for c in coll2.cards if c.note["lemma"] == "hello")
    assert hello2.note.guid == hello_guid


def test_zero_notes_pack_includes_notetype(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    header = ",".join(NOTE_FIELDS) + "\n"
    (notes_dir / "notes.csv").write_text(header, encoding="utf-8")
    output_dir = tmp_path / "pack"

    with pytest.warns(Genanki2Warning):
        result = build_pack(
            notes_dir=notes_dir,
            output_dir=output_dir,
            notice_path=NOTICE_FIXTURE,
        )

    assert result.note_count == 0
    pkg = Package.read_apkg(output_dir / "deck.apkg")
    coll = pkg.collection
    coll.collect_references()
    expected_decks = {ROOT_DECK_NAME} | {f"{ROOT_DECK_NAME}::{b}" for b in CEFR_BANDS}
    assert {d.name for d in coll.decks} == expected_decks
    assert any(n.name == NOTE_TYPE_NAME for n in coll.notetypes)


def test_missing_notes_csv(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    (notes_dir / "notes.csv").unlink()
    with pytest.raises(SchemaError, match="missing notes file:"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )


def test_missing_note_type(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    (notes_dir / "note_type.json").unlink()
    with pytest.raises(SchemaError, match="missing note type file:"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )


def test_invalid_cefr(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    (notes_dir / "notes.csv").write_text(
        "lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender\n"
        "hello,noun,привет,,,,Z9,\n",
        encoding="utf-8",
    )
    with pytest.raises(SchemaError, match="invalid cefr band: Z9"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )


def test_duplicate_lemma(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    (notes_dir / "notes.csv").write_text(
        "lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender\n"
        "Hello,noun,привет,,,,A1,\n"
        "hello,noun,привет,,,,A2,\n",
        encoding="utf-8",
    )
    with pytest.raises(SchemaError, match="duplicate lemma: hello"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )


def test_output_collides_with_notes_dir(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    with pytest.raises(SchemaError, match="output dir collides with notes dir:"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=notes_dir,
            notice_path=NOTICE_FIXTURE,
        )


def test_missing_notice(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    with pytest.raises(SchemaError, match="notice file not found:"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=tmp_path / "missing-NOTICE",
        )


def test_wrong_note_type_name(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    bad = {
        "name": "wrong",
        "fields": list(NOTE_FIELDS),
        "front": FRONT_TEMPLATE,
        "back": BACK_TEMPLATE,
    }
    with (notes_dir / "note_type.json").open("w", encoding="utf-8") as fh:
        json.dump(bad, fh)
    with pytest.raises(
        SchemaError, match="invalid note_type.json: name must be anki_decks_en_ru_v1"
    ):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )


def test_invalid_note_type_json(tmp_path: Path) -> None:
    notes_dir = _write_notes_dir(tmp_path)
    (notes_dir / "note_type.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(SchemaError, match="invalid note_type.json: not valid JSON"):
        build_pack(
            notes_dir=notes_dir,
            output_dir=tmp_path / "pack",
            notice_path=NOTICE_FIXTURE,
        )
