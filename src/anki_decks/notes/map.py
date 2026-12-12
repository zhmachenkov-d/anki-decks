"""Load spine/enrich layers and collapse into lemma-only notes."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from anki_decks.notes.model import (
    BACK_TEMPLATE,
    CEFR_RANK,
    EXAMPLES_REQUIRED_COLUMNS,
    FORMS_REQUIRED_COLUMNS,
    FRONT_TEMPLATE,
    GLOSS_REQUIRED_COLUMNS,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
    SCHEMA_VERSION,
    SPINE_REQUIRED_COLUMNS,
    NoteRow,
    NotesBuildResult,
    SchemaError,
    min_cefr,
    pos_sort_key,
)


def load_spine(path: Path) -> list[tuple[str, str, str, str]]:
    if not path.is_file():
        raise SchemaError(f"spine file not found: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        missing = [c for c in SPINE_REQUIRED_COLUMNS if c not in fields]
        if missing:
            raise SchemaError(f"spine missing required column(s): {', '.join(missing)}")
        rows: list[tuple[str, str, str, str]] = []
        for row in reader:
            lemma = (row.get("lemma") or "").strip()
            pos = (row.get("pos") or "").strip()
            cefr = (row.get("cefr") or "").strip()
            provenance = (row.get("provenance") or "").strip()
            if not lemma or not pos:
                continue
            if cefr not in CEFR_RANK:
                raise SchemaError(f"invalid cefr band: {cefr}")
            rows.append((lemma.lower(), pos, cefr, provenance))
        return rows


def load_gloss(path: Path) -> dict[tuple[str, str], str]:
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        missing = [c for c in GLOSS_REQUIRED_COLUMNS if c not in fields]
        if missing:
            raise SchemaError(f"gloss missing required column(s): {', '.join(missing)}")
        gloss: dict[tuple[str, str], str] = {}
        for row in reader:
            lemma = (row.get("lemma") or "").strip().lower()
            pos = (row.get("pos") or "").strip()
            gloss_ru = (row.get("gloss_ru") or "").strip()
            if not lemma or not pos or not gloss_ru:
                continue
            key = (lemma, pos)
            if key not in gloss:
                gloss[key] = gloss_ru
        return gloss


def load_examples(path: Path) -> dict[tuple[str, str], tuple[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [
            c for c in EXAMPLES_REQUIRED_COLUMNS if c not in (reader.fieldnames or [])
        ]
        if missing:
            raise SchemaError(
                f"examples missing required column(s): {', '.join(missing)}"
            )
        examples: dict[tuple[str, str], tuple[str, str]] = {}
        for row in reader:
            lemma = (row.get("lemma") or "").strip().lower()
            pos = (row.get("pos") or "").strip()
            en = (row.get("en_text") or "").strip()
            ru = (row.get("ru_text") or "").strip()
            if not lemma or not pos or not en or not ru:
                continue
            key = (lemma, pos)
            if key not in examples:
                examples[key] = (en, ru)
        return examples


def load_forms(path: Path) -> dict[tuple[str, str], str]:
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        missing = [c for c in FORMS_REQUIRED_COLUMNS if c not in fields]
        if missing:
            raise SchemaError(f"forms missing required column(s): {', '.join(missing)}")
        forms: dict[tuple[str, str], str] = {}
        for row in reader:
            lemma = (row.get("lemma") or "").strip().lower()
            pos = (row.get("pos") or "").strip()
            forms_cell = (row.get("forms") or "").strip()
            if not lemma or not pos or not forms_cell:
                continue
            key = (lemma, pos)
            if key not in forms:
                forms[key] = forms_cell
        return forms


def collapse_notes(
    spine_rows: list[tuple[str, str, str, str]],
    gloss: dict[tuple[str, str], str],
    examples: dict[tuple[str, str], tuple[str, str]],
    forms: dict[tuple[str, str], str],
) -> tuple[list[NoteRow], int, int]:
    lemma_order: list[str] = []
    by_lemma: dict[str, list[tuple[str, str]]] = {}
    for lemma, pos, cefr, _ in spine_rows:
        if lemma not in by_lemma:
            lemma_order.append(lemma)
            by_lemma[lemma] = []
        by_lemma[lemma].append((pos, cefr))

    dropped = 0
    notes: list[NoteRow] = []
    multi = 0
    for lemma in lemma_order:
        rows = by_lemma[lemma]
        all_pos = sorted({p for p, _ in rows}, key=pos_sort_key)
        glossed_bands = [c for p, c in rows if (lemma, p) in gloss]
        gloss_segments = [
            f"{p}: {gloss[(lemma, p)]}" for p in all_pos if (lemma, p) in gloss
        ]
        if not gloss_segments:
            dropped += 1
            continue
        cefr = min_cefr(glossed_bands)
        example_en = example_ru = ""
        for p, _ in rows:
            if (lemma, p) in examples:
                example_en, example_ru = examples[(lemma, p)]
                break
        form_segments = [
            f"{p}: {forms[(lemma, p)]}" for p in all_pos if (lemma, p) in forms
        ]
        forms_field = "; ".join(form_segments)
        if len(all_pos) > 1:
            multi += 1
        notes.append(
            NoteRow(
                lemma=lemma,
                pos=", ".join(all_pos),
                gloss_ru="; ".join(gloss_segments),
                example_en=example_en,
                example_ru=example_ru,
                forms=forms_field,
                cefr=cefr,
                gender="",
            )
        )
    return notes, dropped, multi


def write_artifacts(
    *,
    notes: list[NoteRow],
    output_dir: Path,
    spine_path: Path,
    enrich_dir: Path,
    spine_row_count: int,
    gloss_row_count: int,
    example_row_count: int,
    forms_row_count: int,
    multi_pos_note_count: int,
    dropped_no_gloss_count: int,
) -> None:
    notes_tmp = output_dir / "notes.csv.tmp"
    note_type_tmp = output_dir / "note_type.json.tmp"
    manifest_tmp = output_dir / "manifest.json.tmp"

    with notes_tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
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

    note_type = {
        "name": NOTE_TYPE_NAME,
        "fields": list(NOTE_FIELDS),
        "front": FRONT_TEMPLATE,
        "back": BACK_TEMPLATE,
    }
    with note_type_tmp.open("w", encoding="utf-8", newline="") as fh:
        json.dump(note_type, fh, indent=2, sort_keys=True)
        fh.write("\n")

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "columns_notes": list(NOTE_FIELDS),
        "spine_basename": Path(spine_path).name,
        "enrich_basename": Path(enrich_dir).name,
        "spine_row_count": spine_row_count,
        "gloss_row_count": gloss_row_count,
        "example_row_count": example_row_count,
        "forms_row_count": forms_row_count,
        "note_count": len(notes),
        "multi_pos_note_count": multi_pos_note_count,
        "dropped_no_gloss_count": dropped_no_gloss_count,
        "note_type_name": NOTE_TYPE_NAME,
    }
    with manifest_tmp.open("w", encoding="utf-8", newline="") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
        fh.write("\n")

    os.replace(notes_tmp, output_dir / "notes.csv")
    os.replace(note_type_tmp, output_dir / "note_type.json")
    os.replace(manifest_tmp, output_dir / "manifest.json")


def build_notes(
    *,
    spine_path: Path,
    enrich_dir: Path,
    output_dir: Path,
) -> NotesBuildResult:
    if not enrich_dir.is_dir():
        raise SchemaError(f"enrich dir not found: {enrich_dir}")
    out_res = output_dir.resolve()
    if out_res == enrich_dir.resolve() or (
        spine_path.is_file() and out_res == spine_path.resolve().parent
    ):
        raise SchemaError(f"output dir collides with inputs: {output_dir}")

    gloss_path = enrich_dir / "gloss.csv"
    examples_path = enrich_dir / "examples.csv"
    forms_path = enrich_dir / "forms.csv"
    if not gloss_path.is_file():
        raise SchemaError(f"missing enrichment file: {gloss_path}")
    if not examples_path.is_file():
        raise SchemaError(f"missing enrichment file: {examples_path}")
    if not forms_path.is_file():
        raise SchemaError(f"missing enrichment file: {forms_path}")

    spine_rows = load_spine(spine_path)
    gloss = load_gloss(gloss_path)
    examples = load_examples(examples_path)
    forms = load_forms(forms_path)
    notes, dropped, multi = collapse_notes(spine_rows, gloss, examples, forms)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_artifacts(
        notes=notes,
        output_dir=output_dir,
        spine_path=spine_path,
        enrich_dir=enrich_dir,
        spine_row_count=len(spine_rows),
        gloss_row_count=len(gloss),
        example_row_count=len(examples),
        forms_row_count=len(forms),
        multi_pos_note_count=multi,
        dropped_no_gloss_count=dropped,
    )
    return NotesBuildResult(
        spine_row_count=len(spine_rows),
        gloss_row_count=len(gloss),
        example_row_count=len(examples),
        forms_row_count=len(forms),
        note_count=len(notes),
        multi_pos_note_count=multi,
        dropped_no_gloss_count=dropped,
        output_dir=output_dir,
    )
