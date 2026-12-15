"""Build hierarchical CEFR Anki packages from notes artifacts."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from genanki2 import (
    Deck,
    Genanki2Error,
    deck,
    field,
    guid_for,
    note,
    notetype,
    package,
    template,
)

from anki_decks.notes import (
    CARD_TEMPLATES,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
)
from anki_decks.pack.model import (
    APKG_BASENAME,
    CEFR_BANDS,
    FIELD_IDS,
    NOTE_TYPE_ID,
    ROOT_DECK_NAME,
    SCHEMA_VERSION,
    TEMPLATE_IDS,
    PackBuildResult,
    PackError,
    SchemaError,
)


def load_note_type(path: Path) -> dict:
    if not path.is_file():
        raise SchemaError(f"missing note type file: {path}")
    text = path.read_text(encoding="utf-8")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SchemaError("invalid note_type.json: not valid JSON") from exc
    if not isinstance(obj, dict):
        raise SchemaError("invalid note_type.json: must be a JSON object")
    required = ("name", "fields", "templates")
    extras = sorted(k for k in obj if k not in required)
    if extras:
        raise SchemaError(f"invalid note_type.json: extra key(s): {', '.join(extras)}")
    missing = [k for k in required if k not in obj]
    if missing:
        raise SchemaError(
            f"invalid note_type.json: missing key(s): {', '.join(missing)}"
        )
    if obj["name"] != NOTE_TYPE_NAME:
        raise SchemaError(f"invalid note_type.json: name must be {NOTE_TYPE_NAME}")
    if obj["fields"] != list(NOTE_FIELDS):
        raise SchemaError("invalid note_type.json: fields must match NOTE_FIELDS")
    templates = obj["templates"]
    if not isinstance(templates, list) or len(templates) != 2:
        raise SchemaError(
            "invalid note_type.json: templates must be a list of length 2"
        )
    for i, expected in enumerate(CARD_TEMPLATES):
        item = templates[i]
        if not isinstance(item, dict) or item != expected:
            raise SchemaError(
                "invalid note_type.json: templates must match CARD_TEMPLATES"
            )
    return obj


def load_notes(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise SchemaError(f"missing notes file: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in NOTE_FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise SchemaError(f"notes missing required column(s): {', '.join(missing)}")
        seen: set[str] = set()
        rows: list[dict[str, str]] = []
        for raw in reader:
            values = {name: (raw.get(name) or "").strip() for name in NOTE_FIELDS}
            lemma = values["lemma"]
            if not lemma:
                continue
            lemma = lemma.lower()
            if lemma in seen:
                raise SchemaError(f"duplicate lemma: {lemma}")
            seen.add(lemma)
            cefr = values["cefr"]
            if cefr not in CEFR_BANDS:
                raise SchemaError(f"invalid cefr band: {cefr}")
            values["lemma"] = lemma
            rows.append(values)
    return rows


def build_notetype(note_type: dict):
    fields = [field(name, id=FIELD_IDS[name]) for name in NOTE_FIELDS]
    tmpls = [
        template(
            t["name"],
            t["front"],
            t["back"],
            id=TEMPLATE_IDS[t["name"]],
        )
        for t in note_type["templates"]
    ]
    return notetype(
        note_type["name"],
        fields,
        tmpls,
        id=NOTE_TYPE_ID,
        sort_field="lemma",
    )


def build_decks() -> tuple[Deck, dict[str, Deck]]:
    root = deck(ROOT_DECK_NAME)
    decks_by_cefr = {band: deck(f"{ROOT_DECK_NAME}::{band}") for band in CEFR_BANDS}
    return root, decks_by_cefr


def write_artifacts(
    *,
    pkg,
    notice_bytes: bytes,
    output_dir: Path,
    manifest: dict,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    apkg_tmp = output_dir / "deck.apkg.tmp"
    notice_tmp = output_dir / "NOTICE.tmp"
    manifest_tmp = output_dir / "manifest.json.tmp"
    pkg.write_apkg(apkg_tmp)
    notice_tmp.write_bytes(notice_bytes)
    with manifest_tmp.open("w", encoding="utf-8", newline="") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(apkg_tmp, output_dir / "deck.apkg")
    os.replace(notice_tmp, output_dir / "NOTICE")
    os.replace(manifest_tmp, output_dir / "manifest.json")


def build_pack(
    *,
    notes_dir: Path,
    output_dir: Path,
    notice_path: Path,
) -> PackBuildResult:
    if not notes_dir.is_dir():
        raise SchemaError(f"notes dir not found: {notes_dir}")
    if output_dir.resolve() == notes_dir.resolve():
        raise SchemaError(f"output dir collides with notes dir: {output_dir}")
    if not notice_path.is_file():
        raise SchemaError(f"notice file not found: {notice_path}")
    notice_bytes = notice_path.read_bytes()
    note_type = load_note_type(notes_dir / "note_type.json")
    rows = load_notes(notes_dir / "notes.csv")
    pkg, collection = package()
    nt = build_notetype(note_type)
    root, decks_by_cefr = build_decks()
    collection.notetypes.append(nt)
    collection.decks.extend([root, *decks_by_cefr.values()])
    try:
        for band in CEFR_BANDS:
            band_notes = [
                note(
                    nt,
                    [row[f] for f in NOTE_FIELDS],
                    guid=guid_for(NOTE_TYPE_ID, row["lemma"]),
                )
                for row in rows
                if row["cefr"] == band
            ]
            if band_notes:
                collection.add_notes(band_notes, decks_by_cefr[band])
        notes_by_cefr = {
            b: sum(1 for row in rows if row["cefr"] == b) for b in CEFR_BANDS
        }
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "notes_basename": notes_dir.name,
            "apkg_basename": APKG_BASENAME,
            "root_deck_name": ROOT_DECK_NAME,
            "note_type_name": note_type["name"],
            "note_count": len(rows),
            "notes_by_cefr": notes_by_cefr,
        }
        write_artifacts(
            pkg=pkg,
            notice_bytes=notice_bytes,
            output_dir=output_dir,
            manifest=manifest,
        )
    except Genanki2Error as exc:
        raise PackError(f"genanki2: {exc}") from exc
    return PackBuildResult(
        note_count=len(rows),
        notes_by_cefr=notes_by_cefr,
        output_dir=output_dir,
    )
