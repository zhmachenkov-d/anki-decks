"""Build qa.v1 coverage.json from spine + notes artifacts."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from anki_decks.notes.map import load_spine
from anki_decks.notes.model import CEFR_RANK, NOTE_FIELDS, SchemaError
from anki_decks.qa.model import SCHEMA_VERSION, QaError

CEFR_BANDS: tuple[str, ...] = tuple(CEFR_RANK.keys())


def _load_notes(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise QaError(f"notes file not found: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in NOTE_FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise QaError(f"notes missing required column(s): {', '.join(missing)}")
        notes: list[dict[str, str]] = []
        for row in reader:
            lemma = (row.get("lemma") or "").strip()
            if not lemma:
                continue
            cefr = (row.get("cefr") or "").strip()
            if cefr not in CEFR_RANK:
                raise QaError(f"invalid note cefr band: {cefr}")
            notes.append(
                {
                    "lemma": lemma.lower(),
                    "example_en": (row.get("example_en") or "").strip(),
                    "example_ru": (row.get("example_ru") or "").strip(),
                    "forms": (row.get("forms") or "").strip(),
                    "gender": (row.get("gender") or "").strip(),
                    "cefr": cefr,
                }
            )
        return notes


def build_report(*, spine_path: Path, notes_dir: Path, output_dir: Path) -> None:
    try:
        spine_rows = load_spine(spine_path)
    except SchemaError as exc:
        raise QaError(str(exc)) from exc
    spine_lemmas = {lemma for lemma, _pos, _cefr, _prov in spine_rows}
    notes = _load_notes(notes_dir / "notes.csv")
    note_lemmas = {n["lemma"] for n in notes}
    notes_by_cefr = {b: 0 for b in CEFR_BANDS}
    missing_examples = 0
    empty_forms = 0
    empty_gender = 0
    for n in notes:
        notes_by_cefr[n["cefr"]] += 1
        if not n["example_en"] and not n["example_ru"]:
            missing_examples += 1
        if not n["forms"]:
            empty_forms += 1
        if not n["gender"]:
            empty_gender += 1
    payload = {
        "schema_version": SCHEMA_VERSION,
        "spine_row_count": len(spine_rows),
        "spine_lemma_count": len(spine_lemmas),
        "note_count": len(notes),
        "lemmas_missing_notes": len(spine_lemmas - note_lemmas),
        "notes_missing_examples": missing_examples,
        "notes_empty_forms": empty_forms,
        "notes_empty_gender": empty_gender,
        "notes_by_cefr": notes_by_cefr,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    dest = output_dir / "coverage.json"
    tmp = output_dir / "coverage.json.tmp"
    try:
        with tmp.open("w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
