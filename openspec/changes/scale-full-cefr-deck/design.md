# Technical Design: Scale full CEFR deck (coverage + docs)

- **Status:** In Review
- **Target Release:** ROADMAP Phase 6 (coverage + docs only)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Publish deterministic coverage stats over full A1–C2 spine+notes artifacts and document known limitations—without changing enrichment sources.
2. **How is it done today?** Partial counters in stage manifests; no joined spine↔notes gap JSON; README mentions pilot/forms briefly.
3. **What is new?** Read-only `qa.build_report` → `coverage.json` (`qa.v1`); CLI `qa report`; README known-limitations. Reuse `notes.map.load_spine`, `notes.model` column/CEFR constants, and `pipeline` path defaults.
4. **Who cares?** Operators/redistributors can quote gap rates; fixture CI locks the schema.
5. **Risks?** Lemma case-folding (use notes lowercase convention); concurrent rebuild during report unsupported (same as stages).
6. **Cost?** No new third-party deps; fixture CPU; operator-local full-corpus IO.
7. **Timeline?** One implementation PR after review unlocks tasks.
8. **Exams?** Help lists `qa` / `report` / path flags; fixture byte-match `coverage.json`; missing inputs → exit 1 + `error:`; bare skips report; README documents report + limitations; ruff/ty/pytest green.

### 2. System Architecture & Component Interaction

```text
  anki-decks qa report [--spine] [--notes-dir] [--output-dir]
           |
           v
  build_report → coverage.json (qa.v1)
```

- **API:**

```python
class QaError(Exception): ...
def build_report(*, spine_path: Path, notes_dir: Path, output_dir: Path) -> None: ...
```

Defaults for CLI argparse: `pipeline.SPINE_CSV`, `pipeline.NOTES_OUTPUT_DIR`, `Path("data/qa")` as `DEFAULT_OUTPUT_DIR` in `qa.model`.

### 3. Decisions & Trade-offs Weighed

1. Nested `qa report` (match stage groups); not hooked into `build`.
2. Inputs = spine + notes only; lemma-level join (not POS-level gloss gaps).
3. Reuse `load_spine` + notes constants; wrap `SchemaError` → `QaError`.
4. Keep `notes_empty_forms` / `notes_empty_gender` as explicit v1 limitation metrics.
5. Atomic write via `coverage.json.tmp` + `os.replace` (match notes/pack style).
6. No NOTICE edits; no stdout summary; no new deps.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New:** `src/anki_decks/qa/__init__.py`; `src/anki_decks/qa/model.py`; `src/anki_decks/qa/report.py`; `tests/test_qa_report.py`; `tests/fixtures/qa/spine.csv`; `tests/fixtures/qa/notes.csv`; `tests/fixtures/qa/expected_coverage.json`
- **Modify:** `src/anki_decks/cli.py`; `tests/test_cli.py`; `README.md`
- **Prohibited:** enrichment/spine/notes/pack mappers; pins; NOTICE; `pipeline.py` (import only); `openspec/config.yaml`; living `openspec/specs/**`; Tatoeba/forms/LexiCore; dependency/CI workflows; wiring into `run_pipeline`

### 5. Step-by-Step Execution Logic

#### Step 1: `src/anki_decks/qa/model.py`

Exact file:

```python
"""Constants and errors for coverage reporting."""

from __future__ import annotations

from pathlib import Path

SCHEMA_VERSION = "qa.v1"
DEFAULT_OUTPUT_DIR = Path("data/qa")


class QaError(Exception):
    """Coverage report failure."""
```

#### Step 2: `src/anki_decks/qa/report.py`

Exact file:

```python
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
```

Note: `load_spine` already lowercases lemmas and raises `SchemaError` for missing file/columns/invalid CEFR.

#### Step 3: `src/anki_decks/qa/__init__.py`

```python
"""Coverage reporting for spine + notes artifacts."""

from anki_decks.qa.model import DEFAULT_OUTPUT_DIR, QaError
from anki_decks.qa.report import build_report

__all__ = ["DEFAULT_OUTPUT_DIR", "QaError", "build_report"]
```

#### Step 4: Wire `src/anki_decks/cli.py`

1. Add imports (keep existing stage imports):

```python
from anki_decks.pipeline import (
    # existing imports unchanged...
    NOTES_OUTPUT_DIR,
    SPINE_CSV,
    # ...
)
from anki_decks.qa import DEFAULT_OUTPUT_DIR, QaError, build_report
```

`NOTES_OUTPUT_DIR` and `SPINE_CSV` are already imported from pipeline in current `cli.py` — reuse them; only add `qa` imports.

2. After the pack parser block, before `return parser`:

```python
qa_parser = subparsers.add_parser("qa")
qa_sub = qa_parser.add_subparsers(dest="qa_command", required=True)
qa_report = qa_sub.add_parser("report")
qa_report.add_argument("--spine", type=Path, default=SPINE_CSV)
qa_report.add_argument("--notes-dir", type=Path, default=NOTES_OUTPUT_DIR)
qa_report.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
```

3. In `main`, after the pack branch and before final `return 0`:

```python
if args.command == "qa" and args.qa_command == "report":
    try:
        build_report(
            spine_path=args.spine,
            notes_dir=args.notes_dir,
            output_dir=args.output_dir,
        )
    except QaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
```

Do not catch `OSError` (same pattern as notes/pack domain-only catches).

#### Step 5: Fixtures

`tests/fixtures/qa/spine.csv` exact:

```csv
lemma,pos,cefr,provenance
alpha,noun,A1,test
alpha,verb,A2,test
beta,noun,B1,test
gamma,adjective,C1,test
```

`tests/fixtures/qa/notes.csv` exact:

```csv
lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender
alpha,"noun, verb",noun: а; verb: б,Alpha runs.,Альфа бежит.,,A1,
beta,noun,noun: бета,,,,B1,
```

`tests/fixtures/qa/expected_coverage.json` exact bytes (including trailing newline):

```json
{
  "lemmas_missing_notes": 1,
  "note_count": 2,
  "notes_by_cefr": {
    "A1": 1,
    "A2": 0,
    "B1": 1,
    "B2": 0,
    "C1": 0,
    "C2": 0
  },
  "notes_empty_forms": 2,
  "notes_empty_gender": 2,
  "notes_missing_examples": 1,
  "schema_version": "qa.v1",
  "spine_lemma_count": 3,
  "spine_row_count": 4
}
```

#### Step 6: `tests/test_qa_report.py`

Exact helpers and tests:

```python
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.qa import build_report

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
    assert (out / "coverage.json").read_bytes() == (FIX / "expected_coverage.json").read_bytes()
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
        "lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender\n"
        "alpha,noun,x,,, ,Z9,\n",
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
        "lemma,pos,cefr,provenance\nalpha,noun,Z9,test\n",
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
```

#### Step 7: Append to `tests/test_cli.py`

```python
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
```

#### Step 8: README exact edits

1. After the pack bullet block (the lines starting with `- \`uv run anki-decks pack build\`` through the optional manual Anki import bullet), insert these exact lines:

```markdown
- `uv run anki-decks qa report` — coverage stats over `data/spine/spine.csv` + `data/notes/` → `data/qa/coverage.json`
- Flags: `--spine` (default `data/spine/spine.csv`), `--notes-dir` (default `data/notes`), `--output-dir` (default `data/qa`)
- Read-only and offline; not invoked by `anki-decks build`
```

2. Immediately before `## Checks`, insert this exact section:

```markdown
## Known limitations

- Example pairs remain the pilot schema seed (`pairs_source=pilot_schema_seed`), not a full Tatoeba dump — do not redistribute example text as Tatoeba.
- Note fields `forms` and `gender` are empty in v1.
- After a full offline build, run `uv run anki-decks qa report` to publish gap counts (`lemmas_missing_notes`, `notes_missing_examples`, empty forms/gender, `notes_by_cefr`).
```

Do not edit NOTICE.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```
