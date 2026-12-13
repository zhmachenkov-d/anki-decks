"""Tests for anki-decks qa report."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.qa import build_report
from anki_decks.qa.model import QaError

FIX = Path(__file__).parent / "fixtures" / "qa"


def _seed(tmp_path: Path) -> tuple[Path, Path, Path]:
    spine = tmp_path / "spine.csv"
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    out = tmp_path / "qa"
    shutil.copy(FIX / "spine.csv", spine)
    shutil.copy(FIX / "notes.csv", notes_dir / "notes.csv")
    return spine, notes_dir, out


def test_build_report_matches_fixture(tmp_path: Path) -> None:
    spine, notes_dir, out = _seed(tmp_path)
    build_report(spine_path=spine, notes_dir=notes_dir, output_dir=out)
    assert (out / "coverage.json").read_bytes() == (
        FIX / "expected_coverage.json"
    ).read_bytes()
    assert spine.read_bytes() == (FIX / "spine.csv").read_bytes()
    assert (notes_dir / "notes.csv").read_bytes() == (FIX / "notes.csv").read_bytes()


def test_cli_qa_report_success(tmp_path: Path) -> None:
    spine, notes_dir, out = _seed(tmp_path)
    assert (
        main(
            [
                "qa",
                "report",
                "--spine",
                str(spine),
                "--notes-dir",
                str(notes_dir),
                "--output-dir",
                str(out),
            ]
        )
        == 0
    )
    assert (out / "coverage.json").is_file()


def test_cli_qa_report_missing_notes_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spine = tmp_path / "spine.csv"
    shutil.copy(FIX / "spine.csv", spine)
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    code = main(
        [
            "qa",
            "report",
            "--spine",
            str(spine),
            "--notes-dir",
            str(notes_dir),
            "--output-dir",
            str(tmp_path / "qa"),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_cli_qa_report_invalid_note_cefr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spine, notes_dir, out = _seed(tmp_path)
    bad = notes_dir / "notes.csv"
    bad.write_text(
        "lemma,pos,gloss_ru,example_en,example_ru,forms,cefr\nalpha,noun,x,,,,Z9\n",
        encoding="utf-8",
    )
    code = main(
        [
            "qa",
            "report",
            "--spine",
            str(spine),
            "--notes-dir",
            str(notes_dir),
            "--output-dir",
            str(out),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_cli_qa_report_invalid_spine_cefr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spine = tmp_path / "spine.csv"
    spine.write_text(
        "lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count\n"
        "alpha,noun,Z9,test,,\n",
        encoding="utf-8",
    )
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    shutil.copy(FIX / "notes.csv", notes_dir / "notes.csv")
    code = main(
        [
            "qa",
            "report",
            "--spine",
            str(spine),
            "--notes-dir",
            str(notes_dir),
            "--output-dir",
            str(tmp_path / "qa"),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_cli_qa_report_missing_spine_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    shutil.copy(FIX / "notes.csv", notes_dir / "notes.csv")
    code = main(
        [
            "qa",
            "report",
            "--spine",
            str(tmp_path / "missing-spine.csv"),
            "--notes-dir",
            str(notes_dir),
            "--output-dir",
            str(tmp_path / "qa"),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_cli_qa_report_missing_columns_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spine = tmp_path / "spine.csv"
    spine.write_text("lemma,pos,cefr\nalpha,noun,A1\n", encoding="utf-8")
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    shutil.copy(FIX / "notes.csv", notes_dir / "notes.csv")
    code = main(
        [
            "qa",
            "report",
            "--spine",
            str(spine),
            "--notes-dir",
            str(notes_dir),
            "--output-dir",
            str(tmp_path / "qa"),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1


def test_extra_gender_column_fails(tmp_path: Path) -> None:
    spine, notes_dir, out = _seed(tmp_path)
    (notes_dir / "notes.csv").write_text(
        "lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender\n"
        "alpha,noun,x,,,,A1,\n",
        encoding="utf-8",
    )
    with pytest.raises(QaError, match="notes columns must equal exactly"):
        build_report(spine_path=spine, notes_dir=notes_dir, output_dir=out)


def test_wrong_notes_column_order_fails(tmp_path: Path) -> None:
    spine, notes_dir, out = _seed(tmp_path)
    (notes_dir / "notes.csv").write_text(
        "cefr,pos,gloss_ru,example_en,example_ru,forms,lemma\nA1,noun,x,,,,alpha\n",
        encoding="utf-8",
    )
    with pytest.raises(QaError, match="notes columns must equal exactly"):
        build_report(spine_path=spine, notes_dir=notes_dir, output_dir=out)


def test_cli_qa_report_path_flags_override(tmp_path: Path) -> None:
    spine = tmp_path / "custom-spine.csv"
    notes_dir = tmp_path / "custom-notes"
    notes_dir.mkdir()
    out = tmp_path / "custom-qa"
    shutil.copy(FIX / "spine.csv", spine)
    shutil.copy(FIX / "notes.csv", notes_dir / "notes.csv")
    assert (
        main(
            [
                "qa",
                "report",
                "--spine",
                str(spine),
                "--notes-dir",
                str(notes_dir),
                "--output-dir",
                str(out),
            ]
        )
        == 0
    )
    assert (out / "coverage.json").read_bytes() == (
        FIX / "expected_coverage.json"
    ).read_bytes()
