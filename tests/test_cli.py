"""Smoke tests for the anki-decks CLI scaffold."""

from __future__ import annotations

import pytest

from anki_decks.cli import main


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
