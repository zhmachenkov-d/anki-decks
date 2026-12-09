"""Command-line entrypoint for anki-decks."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from anki_decks import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="anki-decks",
        description="Export dictionaries into Anki decks.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(list(argv) if argv is not None else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
