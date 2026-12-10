"""Command-line entrypoint for anki-decks."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from anki_decks import __version__
from anki_decks.enrichment import EnrichmentError, build_enrichment
from anki_decks.notes import NotesError, build_notes
from anki_decks.pack import PackError, build_pack
from anki_decks.spine import SpineError, build_spine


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
    subparsers = parser.add_subparsers(dest="command")

    spine_parser = subparsers.add_parser("spine")
    spine_sub = spine_parser.add_subparsers(dest="spine_command", required=True)
    spine_build = spine_sub.add_parser("build")
    spine_build.add_argument(
        "--cache-dir",
        type=Path,
        default=Path("data/cache/spine"),
    )
    spine_build.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/spine"),
    )
    spine_build.add_argument(
        "--offline",
        action="store_true",
        default=False,
    )

    enrich_parser = subparsers.add_parser("enrich")
    enrich_sub = enrich_parser.add_subparsers(dest="enrich_command", required=True)
    enrich_build = enrich_sub.add_parser("build")
    enrich_build.add_argument(
        "--spine",
        type=Path,
        default=Path("data/spine/spine.csv"),
    )
    enrich_build.add_argument(
        "--cache-dir",
        type=Path,
        default=Path("data/cache/enrichment"),
    )
    enrich_build.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/enrich"),
    )
    enrich_build.add_argument(
        "--offline",
        action="store_true",
        default=False,
    )

    notes_parser = subparsers.add_parser("notes")
    notes_sub = notes_parser.add_subparsers(dest="notes_command", required=True)
    notes_build = notes_sub.add_parser("build")
    notes_build.add_argument(
        "--spine",
        type=Path,
        default=Path("data/spine/spine.csv"),
    )
    notes_build.add_argument(
        "--enrich-dir",
        type=Path,
        default=Path("data/enrich"),
    )
    notes_build.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/notes"),
    )

    pack_parser = subparsers.add_parser("pack")
    pack_sub = pack_parser.add_subparsers(dest="pack_command", required=True)
    pack_build = pack_sub.add_parser("build")
    pack_build.add_argument(
        "--notes-dir",
        type=Path,
        default=Path("data/notes"),
    )
    pack_build.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/pack"),
    )
    pack_build.add_argument(
        "--notice",
        type=Path,
        default=Path("NOTICE"),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command is None:
        return 0
    if args.command == "spine" and args.spine_command == "build":
        try:
            build_spine(
                cache_dir=args.cache_dir,
                output_dir=args.output_dir,
                offline=args.offline,
            )
        except SpineError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "enrich" and args.enrich_command == "build":
        try:
            build_enrichment(
                spine_path=args.spine,
                cache_dir=args.cache_dir,
                output_dir=args.output_dir,
                offline=args.offline,
            )
        except EnrichmentError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "notes" and args.notes_command == "build":
        try:
            build_notes(
                spine_path=args.spine,
                enrich_dir=args.enrich_dir,
                output_dir=args.output_dir,
            )
        except NotesError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "pack" and args.pack_command == "build":
        try:
            build_pack(
                notes_dir=args.notes_dir,
                output_dir=args.output_dir,
                notice_path=args.notice,
            )
        except PackError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
