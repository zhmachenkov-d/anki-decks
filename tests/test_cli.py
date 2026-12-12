"""Smoke tests for the anki-decks CLI scaffold."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.notes import (
    BACK_TEMPLATE,
    FRONT_TEMPLATE,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
)

FIXTURES = Path(__file__).parent / "fixtures"
NOTES_CSV = FIXTURES / "notes" / "expected_notes.csv"
NOTICE_FIXTURE = FIXTURES / "pack" / "NOTICE"


def test_help_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "usage:" in captured.out
    assert "anki-decks" in captured.out


def test_bare_invocation_exits_zero() -> None:
    assert main([]) == 0


def test_version_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    from anki_decks import __version__

    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"anki-decks {__version__}"


def test_help_mentions_spine(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "spine" in capsys.readouterr().out


def test_spine_help_mentions_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["spine", "--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_help_mentions_enrich(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "enrich" in capsys.readouterr().out


def test_enrich_help_mentions_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["enrich", "--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_enrich_without_subcommand_is_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["enrich"])
    assert exc_info.value.code != 0


def test_help_mentions_notes(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "notes" in capsys.readouterr().out


def test_notes_help_mentions_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["notes", "--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_notes_without_subcommand_is_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["notes"])
    assert exc_info.value.code != 0


def test_help_mentions_pack(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "pack" in capsys.readouterr().out


def test_pack_help_mentions_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["pack", "--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_pack_without_subcommand_is_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["pack"])
    assert exc_info.value.code != 0


def test_pack_build_cli_success(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    shutil.copy(NOTES_CSV, notes_dir / "notes.csv")
    note_type = {
        "name": NOTE_TYPE_NAME,
        "fields": list(NOTE_FIELDS),
        "front": FRONT_TEMPLATE,
        "back": BACK_TEMPLATE,
    }
    with (notes_dir / "note_type.json").open("w", encoding="utf-8", newline="") as fh:
        json.dump(note_type, fh, indent=2, sort_keys=True)
        fh.write("\n")
    output_dir = tmp_path / "pack"

    assert (
        main(
            [
                "pack",
                "build",
                "--notes-dir",
                str(notes_dir),
                "--output-dir",
                str(output_dir),
                "--notice",
                str(NOTICE_FIXTURE),
            ]
        )
        == 0
    )
    assert (output_dir / "deck.apkg").is_file()
    assert (output_dir / "NOTICE").is_file()
    assert (output_dir / "manifest.json").is_file()


def test_pack_build_cli_failure_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        [
            "pack",
            "build",
            "--notes-dir",
            str(tmp_path / "missing-notes"),
            "--output-dir",
            str(tmp_path / "pack"),
            "--notice",
            str(NOTICE_FIXTURE),
        ]
    )
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")


def test_root_help_lists_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_build_help_mentions_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["build", "--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "--offline" in out
    assert "--notice" in out
    assert "--cache-dir" not in out
    assert "--spine" not in out
    assert "--enrich-dir" not in out
    assert "--notes-dir" not in out


def test_bare_invocation_skips_pipeline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert not (tmp_path / "data" / "spine" / "spine.csv").exists()
    assert not (tmp_path / "data" / "pack" / "deck.apkg").exists()


def test_help_mentions_qa(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "qa" in capsys.readouterr().out


def test_qa_help_mentions_report(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["qa", "--help"])
    assert exc_info.value.code == 0
    assert "report" in capsys.readouterr().out


def test_qa_report_help_mentions_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["qa", "report", "--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "--spine" in out
    assert "--notes-dir" in out
    assert "--output-dir" in out


def test_qa_without_subcommand_is_nonzero() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["qa"])
    assert exc_info.value.code != 0


def test_bare_invocation_skips_qa_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert not (tmp_path / "data" / "qa" / "coverage.json").exists()
