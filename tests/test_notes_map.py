"""Unit tests for notes loaders and collapse mapping."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from anki_decks.notes.map import (
    collapse_notes,
    load_examples,
    load_forms,
    load_gloss,
    load_spine,
)
from anki_decks.notes.model import NOTE_FIELDS, SchemaError, pos_sort_key

FIXTURES = Path(__file__).parent / "fixtures" / "notes"


def _notes_csv_bytes(notes: list) -> bytes:
    from io import StringIO

    buf = StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(list(NOTE_FIELDS))
    for note in notes:
        writer.writerow(
            [
                note.lemma,
                note.pos,
                note.gloss_ru,
                note.example_en,
                note.example_ru,
                note.forms,
                note.cefr,
                note.gender,
            ]
        )
    return buf.getvalue().encode("utf-8")


def test_golden_notes_bytes() -> None:
    spine = load_spine(FIXTURES / "spine_sample.csv")
    gloss = load_gloss(FIXTURES / "gloss_sample.csv")
    examples = load_examples(FIXTURES / "examples_sample.csv")
    forms = load_forms(FIXTURES / "forms_sample.csv")
    notes, dropped, multi = collapse_notes(spine, gloss, examples, forms)
    assert len(notes) == 5
    assert multi == 3
    assert dropped == 1
    expected = (FIXTURES / "expected_notes.csv").read_bytes()
    assert _notes_csv_bytes(notes) == expected


def test_pedagogy_order() -> None:
    ordered = sorted(
        ["verb", "noun", "prefix", "zzz", "aaa", "number"],
        key=pos_sort_key,
    )
    assert ordered == ["noun", "verb", "number", "prefix", "aaa", "zzz"]


def test_partial_gloss_book() -> None:
    spine = load_spine(FIXTURES / "spine_sample.csv")
    gloss = load_gloss(FIXTURES / "gloss_sample.csv")
    examples = load_examples(FIXTURES / "examples_sample.csv")
    forms = load_forms(FIXTURES / "forms_sample.csv")
    notes, _, _ = collapse_notes(spine, gloss, examples, forms)
    book = next(n for n in notes if n.lemma == "book")
    assert book.pos == "noun, verb"
    assert book.cefr == "A2"
    assert book.gloss_ru == "noun: книга"
    assert book.forms == ""
    assert book.gender == ""
    assert "zeitgeist" not in {n.lemma for n in notes}


def test_forms_concat_access_and_go() -> None:
    spine = load_spine(FIXTURES / "spine_sample.csv")
    gloss = load_gloss(FIXTURES / "gloss_sample.csv")
    examples = load_examples(FIXTURES / "examples_sample.csv")
    forms = load_forms(FIXTURES / "forms_sample.csv")
    notes, _, _ = collapse_notes(spine, gloss, examples, forms)
    access = next(n for n in notes if n.lemma == "access")
    assert access.forms == "noun: accesses; verb: accessed, accessing"
    assert forms[("go", "verb")] == "goes, went, gone"


def test_invalid_cefr_raises(tmp_path: Path) -> None:
    path = tmp_path / "bad_spine.csv"
    path.write_text(
        "lemma,pos,cefr,provenance\nhello,noun,Z9,cefrj\n",
        encoding="utf-8",
    )
    with pytest.raises(SchemaError, match="invalid cefr band: Z9"):
        load_spine(path)


def test_empty_examples_header_only(tmp_path: Path) -> None:
    path = tmp_path / "examples.csv"
    path.write_text(
        "lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username\n",
        encoding="utf-8",
    )
    assert load_examples(path) == {}
