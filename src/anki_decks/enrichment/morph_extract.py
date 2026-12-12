"""Offline regenerator: local kaikki JSONL → filtered morph CSV.

Not called by enrich build.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

MAX_JSONL_LINE_BYTES = 8 * 1024 * 1024
MAX_FORMS_PER_ROW = 12
SKIP_FORM_TAGS = frozenset({"table-tags", "inflection-template", "class"})

KAIKKI_POS_TO_SPINE: dict[str, str] = {
    "noun": "noun",
    "verb": "verb",
    "adj": "adjective",
    "adjective": "adjective",
    "adv": "adverb",
    "adverb": "adverb",
    "pron": "pronoun",
    "pronoun": "pronoun",
    "prep": "preposition",
    "preposition": "preposition",
    "conj": "conjunction",
    "conjunction": "conjunction",
    "det": "determiner",
    "determiner": "determiner",
    "num": "number",
    "numeral": "number",
    "number": "number",
    "particle": "particle",
    "interjection": "interjection",
    "prefix": "prefix",
    "suffix": "suffix",
}


def load_spine_pos_by_lemma(spine_path: Path) -> dict[str, set[str]]:
    spine_pos_by_lemma: dict[str, set[str]] = {}
    with spine_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            lemma = (row.get("lemma") or "").strip().lower()
            pos = (row.get("pos") or "").strip()
            if not lemma or not pos:
                continue
            spine_pos_by_lemma.setdefault(lemma, set()).add(pos)
    return spine_pos_by_lemma


def _forms_from_obj(obj: dict, lemma: str) -> str:
    raw_forms = obj.get("forms")
    if not isinstance(raw_forms, list):
        return ""
    seen: set[str] = set()
    out: list[str] = []
    for el in raw_forms:
        if not isinstance(el, dict):
            continue
        form = str(el.get("form") or "").strip()
        if not form or form == "-" or form.lower() == lemma:
            continue
        tags = el.get("tags")
        if not isinstance(tags, list):
            tags = []
        if SKIP_FORM_TAGS.intersection(tags):
            continue
        if form in seen:
            continue
        seen.add(form)
        out.append(form)
        if len(out) >= MAX_FORMS_PER_ROW:
            break
    return ", ".join(out)


def extract_morph(
    kaikki_path: Path,
    spine_path: Path,
    output_path: Path,
) -> int:
    spine_pos_by_lemma = load_spine_pos_by_lemma(spine_path)
    spine_lemmas = set(spine_pos_by_lemma)
    # first-wins on (lemma, pos)
    rows: dict[tuple[str, str], str] = {}

    with kaikki_path.open("rb") as fh:
        for raw_line in fh:
            if len(raw_line) > MAX_JSONL_LINE_BYTES:
                raise SystemExit("error: kaikki line exceeds max bytes")
            line = raw_line.decode("utf-8").strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("lang_code") != "en":
                continue
            lemma = str(obj.get("word") or "").strip().lower()
            if lemma not in spine_lemmas:
                continue
            raw_pos = str(obj.get("pos") or "").strip()
            mapped = KAIKKI_POS_TO_SPINE.get(raw_pos)
            if mapped is None or mapped not in spine_pos_by_lemma[lemma]:
                continue
            forms = _forms_from_obj(obj, lemma)
            if not forms:
                continue
            key = (lemma, mapped)
            if key not in rows:
                rows[key] = forms

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["lemma", "pos", "forms"])
        for lemma, pos in sorted(rows):
            writer.writerow([lemma, pos, rows[(lemma, pos)]])
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Filter local kaikki JSONL into morph-en-forms.csv"
    )
    parser.add_argument("--kaikki", type=Path, required=True)
    parser.add_argument("--spine", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if not args.kaikki.is_file():
            raise SystemExit(f"error: kaikki file not found: {args.kaikki}")
        if not args.spine.is_file():
            raise SystemExit(f"error: spine file not found: {args.spine}")
        n = extract_morph(args.kaikki, args.spine, args.output)
        print(f"wrote {n} morph rows to {args.output}", file=sys.stderr)
        return 0
    except SystemExit as exc:
        msg = str(exc)
        if msg.startswith("error:"):
            print(msg, file=sys.stderr)
            return 1
        raise
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
