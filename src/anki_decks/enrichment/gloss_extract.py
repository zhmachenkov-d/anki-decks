"""Offline regenerator: local kaikki JSONL → filtered EN→RU gloss CSV.

Not called by enrich build.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from anki_decks.enrichment.gloss_rank import rank_kaikki_candidates
from anki_decks.enrichment.morph_extract import (
    KAIKKI_POS_TO_SPINE,
    load_spine_pos_by_lemma,
)

MAX_JSONL_LINE_BYTES = 8 * 1024 * 1024


def extract_gloss(
    kaikki_path: Path,
    spine_path: Path,
    output_path: Path,
) -> int:
    spine_pos_by_lemma = load_spine_pos_by_lemma(spine_path)
    spine_lemmas = set(spine_pos_by_lemma)
    # identity → {gloss: sense_count} with insertion order of first-seen glosses
    candidates: dict[tuple[str, str], dict[str, int]] = {}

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
            key = (lemma, mapped)
            # Raw wiktextract/kaikki puts translations at object top-level;
            # sense-nested lists are also accepted (fixtures / alternate dumps).
            translation_lists: list[list[object]] = []
            top = obj.get("translations")
            if isinstance(top, list):
                translation_lists.append(top)
            senses = obj.get("senses")
            if isinstance(senses, list):
                for sense in senses:
                    if not isinstance(sense, dict):
                        continue
                    nested = sense.get("translations")
                    if isinstance(nested, list):
                        translation_lists.append(nested)
            for translations in translation_lists:
                for el in translations:
                    if not isinstance(el, dict):
                        continue
                    if el.get("lang_code") != "ru":
                        continue
                    gloss = str(el.get("word") or "").strip()
                    if not gloss:
                        continue
                    bucket = candidates.setdefault(key, {})
                    bucket[gloss] = bucket.get(gloss, 0) + 1

    rows: dict[tuple[str, str], str] = {}
    for key, gloss_counts in candidates.items():
        if not gloss_counts:
            continue
        ranked = rank_kaikki_candidates(list(gloss_counts.items()))
        rows[key] = ranked

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["lemma", "pos", "gloss_ru"])
        for lemma, pos in sorted(rows):
            writer.writerow([lemma, pos, rows[(lemma, pos)]])
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Filter local kaikki JSONL into kaikki-en-ru-gloss.csv"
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
        n = extract_gloss(args.kaikki, args.spine, args.output)
        print(f"wrote {n} gloss rows to {args.output}", file=sys.stderr)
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
