# Technical Design: Add apkg packer

- **Status:** In Review
- **Target Release:** ROADMAP Phase 4

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Pack existing notes artifacts into an importable hierarchical CEFR `.apkg` with a NOTICE sidecar.
2. **How is it done today, and what are the limits of current practice?** `notes build` writes `notes.csv` + `note_type.json`; no packer; zero runtime deps; product already requires root→A1…C2 + NOTICE co-ship.
3. **What is new in our approach and why do we think it will succeed?** Thin `pack` package over **genanki2** (schema v18), consuming the frozen notes contract; stable notetype id + lemma guids; always emit all CEFR deck rows in the package file for deterministic fixture asserts.
4. **Who cares? If we are successful, what difference will it make?** Operators get a fixture-valid `.apkg` + NOTICE directory; Phase 5 can wire an e2e CLI without re-litigating hierarchy/ids.
5. **What are the risks?** Anki **import drops empty decks**; fixture packs may show fewer subdecks in the UI until bands fill — accepted for Phase 4 (package-file contract). Reimport updates note fields by guid but does **not** move cards across CEFR decks when `cefr` changes — documented non-goal. genanki2 is young (0.1.0) — pin exactly. Field/template ids must be fixed or rebuilds fork notetypes.
6. **How much will it cost?** First runtime dependency tree (`genanki2` + pydantic/protobuf/zstandard/frozendict/typing-extensions); fixture-N CPU; no network in tests. Cost matrix: hand-roll = fragile schema ownership; classic genanki = v11/unmaintained; genanki2 = v18 + guid helpers (chosen).
7. **How long will it take?** One implementation PR after review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** Round-trip `Package.read_apkg` + `collection.collect_references()`: all seven deck names present; note counts by CEFR; stable guids across two packs; CLI e2e; `ruff` / `ty` / `pytest` green.

### 2. System Architecture & Component Interaction

```text
  data/notes/notes.csv          NOTICE (cwd path)
  data/notes/note_type.json            |
           |                           |
           v                           v
  +---------------------+     +------------------+
  | load + validate     |     | read notice bytes|
  | build notetype/decks|     +--------+---------+
  | add_notes by cefr   |              |
  | write_apkg         |              |
  +----------+----------+              |
             |                         |
             v                         v
      data/pack/deck.apkg      data/pack/NOTICE
      data/pack/manifest.json
             |
             v
  anki-decks pack build [--notes-dir] [--output-dir] [--notice]
```

- **Component Responsibilities:**
  - `model.py` — constants (deck names, ids, schema), dataclasses, errors.
  - `build.py` — load notes + note_type + notice, construct genanki2 objects, write artifacts, `build_pack`.
  - CLI — `pack` → `build` with `required=True` subparser.
- **Protocol & API Contracts:**
  - Public: `build_pack(*, notes_dir: Path, output_dir: Path, notice_path: Path) -> PackBuildResult`.
  - Errors: `PackError` base; `SchemaError(PackError)`.
  - CLI maps any `PackError` (including wrapped genanki2 failures) to exit `1` and stderr `error: {exc}`.
  - Exact `SchemaError` messages:
    - `notes dir not found: {notes_dir}`
    - `missing notes file: {path}` (for missing `notes.csv` only)
    - `missing note type file: {path}` (for missing `note_type.json`)
    - `notes missing required column(s): {comma-separated names in NOTE_FIELDS order}`
    - `invalid note_type.json: {reason}` where reason is one of:
      - `not valid JSON`
      - `must be a JSON object`
      - `extra key(s): {comma-separated sorted extras}`
      - `missing key(s): {comma-separated among name,fields,front,back in that order}`
      - `name must be anki_decks_en_ru_v1`
      - `fields must match NOTE_FIELDS`
      - `front/back must be strings matching note templates`
    - `invalid cefr band: {band}`
    - `duplicate lemma: {lemma}`
    - `notice file not found: {notice_path}`
    - `output dir collides with notes dir: {output_dir}`
  - Output files: `deck.apkg`, `NOTICE`, `manifest.json`.
  - Manifest exact values:
    - `schema_version`: `"pack.v1"`
    - `notes_basename`: `Path(notes_dir).name` (directory name, not `notes.csv`)
    - `apkg_basename`: `"deck.apkg"`
    - `root_deck_name`: `"English CEFR"`
    - `note_type_name`: from note_type.json `name`
    - `note_count`: number of notes packed
    - `notes_by_cefr`: `{"A1": int, "A2": int, "B1": int, "B2": int, "C1": int, "C2": int}`

### 3. Decisions & Trade-offs Weighed

- **Decision 1: genanki2==0.1.0** — explore-locked over classic genanki (v11/unmaintained) and hand-roll (fragile). Trade-off: first runtime dep tree; young API — pin exact version. Minimum consumer Anki: versions that import schema v18 packages (current desktop Anki); older “Support older Anki versions” exports are out of scope.
- **Decision 2: Stable guid + fixed notetype/field/template ids** — explore-locked. Guids update note **fields** on reimport. **Non-goal:** moving cards across CEFR subdecks when `cefr` changes. Deck identity is by **name** only (no fixed deck-id constants).
- **Decision 3: NOTICE sidecar only** — explore-locked; redistribute `output-dir` (`deck.apkg` + `NOTICE`), not apkg alone.
- **Decision 4: Always create all CEFR deck rows in the package file** — explore-locked for deterministic Phase 4 asserts. Trade-off: Anki import drops empty decks; product “importable A1–C2 hierarchy” for empty bands is deferred to full-corpus packs (Phase 6) when every band has notes. Package-file presence is the Phase 4 automated contract.
- **Decision 5: CLI `pack build` + root name `English CEFR`** — explore-locked.
- **Decision 6: `--notice` flag (default `NOTICE`, cwd-relative)** — testable path flag; not repo-root discovery.
- **Decision 7: Single template named `Card`** — one card per note; `card_count` omitted from manifest (YAGNI).
- **Decision 8: Import note field/template constants from `anki_decks.notes`; import `CEFR_RANK` from `anki_decks.notes.model`** — `CEFR_BANDS = tuple(CEFR_RANK)`.
- **Decision 9: Genanki2Warning for empty decks** — do not fail the build; success pack tests MUST use `pytest.warns(Genanki2Warning)`.
- **Decision 10: Refuse when `output_dir.resolve() == notes_dir.resolve()`** (match pack spec).
- **Decision 11: Zero notes is success** — hierarchy-only `.apkg` + NOTICE + manifest (tooling/debug; not a redistributable product ship claim).
- **Decision 12: No media / audio / forms / Phase 5 orchestrator**.
- **Decision 13: Skip empty lemma; fail duplicate lowercased lemma; lowercase lemma field** — align with notes identity; wrap unexpected `Genanki2Error` as `PackError(f"genanki2: {exc}")`.
- **Decision 14: Crash-between-replaces MAY leave mismatched set** — same posture as notes (no staging-dir complexity).
- **Decision 15: Reuse notes golden CSV path in tests; write `note_type.json` from notes constants in test setup; NOTICE fixture = exact repo-root `NOTICE` bytes copied into `tests/fixtures/pack/NOTICE`**.
- **Decision 16: CLI tests live in existing `tests/test_cli.py` only** (no `tests/test_pack_cli.py`).
- **Decision 17: Per-run temp names use fixed basenames under output_dir** (`deck.apkg.tmp`, `NOTICE.tmp`, `manifest.json.tmp`) — document non-reentrant concurrent writes to the same output dir as unsupported.

---

## Detailed Implementation Plan

<!-- CRITICAL: Semantic split boundary line. Content below this header is DetailedRange. -->
<!-- ZERO-DECISION RULE: Leave zero choices open to the implementer. -->

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/pack/__init__.py` — re-export via `__all__ = ["build_pack", "PackError", "PackBuildResult", "ROOT_DECK_NAME", "APKG_BASENAME", "SCHEMA_VERSION"]` from `.build` / `.model`.
  - `src/anki_decks/pack/model.py` — constants, dataclasses, errors.
  - `src/anki_decks/pack/build.py` — load, pack, write, `build_pack`.
  - `tests/fixtures/pack/NOTICE` — exact byte copy of repo-root `NOTICE`.
  - `tests/test_pack_build.py` — pack unit/e2e + round-trip assertions.
- **Existing Files to Modify:**
  - `pyproject.toml` — add `genanki2==0.1.0` under `[project].dependencies`.
  - `uv.lock` — via `uv add "genanki2==0.1.0"`.
  - `src/anki_decks/cli.py` — add `pack` → `build`.
  - `tests/test_cli.py` — help mentions `pack`; `main(["pack"])` non-zero; CLI success against fixtures.
  - `.gitignore` — append `data/pack/` if absent.
  - `README.md` — pack bullets under `## CLI` immediately after notes bullets.
- **Explicitly Prohibited Files:**
  - `openspec/config.yaml`; living `openspec/specs/**` (archive-time only).
  - Rewrites of `src/anki_decks/spine/**`, `src/anki_decks/enrichment/**`, `src/anki_decks/notes/map.py` (import notes constants only; do not add `CEFR_BANDS` export to notes unless already present — pack uses `tuple(CEFR_RANK)`).
  - `tests/fixtures/pack/notes.csv` / `note_type.json` as committed duplicates — build them in tests from `tests/fixtures/notes/expected_notes.csv` + notes constants.
  - Phase 5 orchestrator; audio; forms; classic genanki; hand-rolled apkg; `.env*`.

### 5. Step-by-Step Execution Logic

#### Step 1: Dependency + model constants

1. Run `uv add "genanki2==0.1.0"`.
2. `model.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from anki_decks.notes.model import CEFR_RANK

SCHEMA_VERSION = "pack.v1"
APKG_BASENAME = "deck.apkg"
ROOT_DECK_NAME = "English CEFR"
CEFR_BANDS: tuple[str, ...] = tuple(CEFR_RANK)
NOTE_TYPE_ID = 1_765_324_800_001
FIELD_IDS: dict[str, int] = {
    "lemma": 1,
    "pos": 2,
    "gloss_ru": 3,
    "example_en": 4,
    "example_ru": 5,
    "forms": 6,
    "cefr": 7,
    "gender": 8,
}
TEMPLATE_ID = 1
TEMPLATE_NAME = "Card"

@dataclass(frozen=True, slots=True)
class PackBuildResult:
    note_count: int
    notes_by_cefr: dict[str, int]
    output_dir: Path

class PackError(Exception):
    """Base error for pack build failures."""

class SchemaError(PackError):
    """Input schema or path validation failure."""
```

3. Verify with: `uv run ty check`.

#### Step 2: Core pack + tests

Imports in `build.py`:

```python
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from genanki2 import (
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
    BACK_TEMPLATE,
    FRONT_TEMPLATE,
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
    TEMPLATE_ID,
    TEMPLATE_NAME,
    PackBuildResult,
    PackError,
    SchemaError,
)
```

- `load_note_type(path: Path) -> dict`:
  - If `not path.is_file()` → `SchemaError(f"missing note type file: {path}")`.
  - `text = path.read_text(encoding="utf-8")`; try `obj = json.loads(text)` except `JSONDecodeError` → `SchemaError("invalid note_type.json: not valid JSON")`.
  - If not `isinstance(obj, dict)` → `SchemaError("invalid note_type.json: must be a JSON object")`.
  - `required = ("name", "fields", "front", "back")`; `extras = sorted(k for k in obj if k not in required)`; if extras → `SchemaError(f"invalid note_type.json: extra key(s): {', '.join(extras)}")`.
  - `missing = [k for k in required if k not in obj]`; if missing → `SchemaError(f"invalid note_type.json: missing key(s): {', '.join(missing)}")`.
  - If `obj["name"] != NOTE_TYPE_NAME` → `SchemaError("invalid note_type.json: name must be anki_decks_en_ru_v1")`.
  - If `obj["fields"] != list(NOTE_FIELDS)` → `SchemaError("invalid note_type.json: fields must match NOTE_FIELDS")`.
  - If `obj["front"] != FRONT_TEMPLATE` or `obj["back"] != BACK_TEMPLATE` → `SchemaError("invalid note_type.json: front/back must be strings matching note templates")`.
  - Return `obj`.

- `load_notes(path: Path) -> list[dict[str, str]]`:
  - If missing → `SchemaError(f"missing notes file: {path}")`.
  - `open(path, encoding="utf-8", newline="")` + `csv.DictReader`.
  - `missing = [c for c in NOTE_FIELDS if c not in (reader.fieldnames or [])]`; if missing → `SchemaError(f"notes missing required column(s): {', '.join(missing)}")`.
  - `seen: set[str] = set()`; `rows: list[dict[str, str]] = []`.
  - For each row: strip all NOTE_FIELDS into locals; if lemma empty after strip: continue; `lemma = lemma.lower()`; if `lemma in seen` → `SchemaError(f"duplicate lemma: {lemma}")`; `seen.add(lemma)`; if cefr not in CEFR_BANDS → `SchemaError(f"invalid cefr band: {cefr}")`; append dict with lowercased lemma and stripped fields.
  - Return `rows`.

- `build_notetype(note_type: dict)`:

```python
fields = [field(name, id=FIELD_IDS[name]) for name in NOTE_FIELDS]
tmpl = template(TEMPLATE_NAME, note_type["front"], note_type["back"], id=TEMPLATE_ID)
return notetype(
    note_type["name"],
    fields,
    [tmpl],
    id=NOTE_TYPE_ID,
    sort_field="lemma",
)
```

- `build_decks() -> tuple[object, dict[str, object]]` (genanki2 `Deck` values):
  - `root = deck(ROOT_DECK_NAME)`
  - `decks_by_cefr = {band: deck(f"{ROOT_DECK_NAME}::{band}") for band in CEFR_BANDS}`
  - Return `(root, decks_by_cefr)`.

- `write_artifacts(*, pkg, notice_bytes: bytes, output_dir: Path, manifest: dict) -> None`:
  - `output_dir.mkdir(parents=True, exist_ok=True)`.
  - `apkg_tmp = output_dir / "deck.apkg.tmp"`; `notice_tmp = output_dir / "NOTICE.tmp"`; `manifest_tmp = output_dir / "manifest.json.tmp"`.
  - `pkg.write_apkg(apkg_tmp)`; `(output_dir / "NOTICE.tmp").write_bytes(notice_bytes)`; write manifest with `open(manifest_tmp, "w", encoding="utf-8", newline="")`, `json.dump(..., indent=2, sort_keys=True)`, write `\n`.
  - `os.replace` order: `deck.apkg.tmp`→`deck.apkg`, `NOTICE.tmp`→`NOTICE`, `manifest.json.tmp`→`manifest.json`.

- `build_pack(*, notes_dir: Path, output_dir: Path, notice_path: Path) -> PackBuildResult`:
  1. If `not notes_dir.is_dir()` → `SchemaError(f"notes dir not found: {notes_dir}")`.
  2. If `output_dir.resolve() == notes_dir.resolve()` → `SchemaError(f"output dir collides with notes dir: {output_dir}")`.
  3. If `not notice_path.is_file()` → `SchemaError(f"notice file not found: {notice_path}")`.
  4. `notice_bytes = notice_path.read_bytes()`.
  5. `note_type = load_note_type(notes_dir / "note_type.json")`; `rows = load_notes(notes_dir / "notes.csv")`.
  6. `pkg, collection = package()`; `nt = build_notetype(note_type)`; `root, decks_by_cefr = build_decks()`; `collection.notetypes.append(nt)`; `collection.decks.extend([root, *decks_by_cefr.values()])`.
  7. `try:` for each `band` in `CEFR_BANDS`: build `band_notes = [note(nt, [row[f] for f in NOTE_FIELDS], guid=guid_for(NOTE_TYPE_ID, row["lemma"])) for row in rows if row["cefr"] == band]`; if `band_notes`: `collection.add_notes(band_notes, decks_by_cefr[band])`. Then `notes_by_cefr = {b: sum(1 for row in rows if row["cefr"] == b) for b in CEFR_BANDS}`; `manifest = {"schema_version": SCHEMA_VERSION, "notes_basename": notes_dir.name, "apkg_basename": APKG_BASENAME, "root_deck_name": ROOT_DECK_NAME, "note_type_name": note_type["name"], "note_count": len(rows), "notes_by_cefr": notes_by_cefr}`; `write_artifacts(pkg=pkg, notice_bytes=notice_bytes, output_dir=output_dir, manifest=manifest)`. `except Genanki2Error as exc:` raise `PackError(f"genanki2: {exc}")` from `exc`.
  8. Return `PackBuildResult(note_count=len(rows), notes_by_cefr=notes_by_cefr, output_dir=output_dir)`.

Tests in `tests/test_pack_build.py` (also `from genanki2 import Genanki2Warning, Package`):

- Helper writes tmp notes dir: copy `tests/fixtures/notes/expected_notes.csv` → `notes.csv`; write `note_type.json` via `json.dump` of `{name, fields, front, back}` from notes constants with `indent=2, sort_keys=True` + `\n`.
- Success: under `pytest.warns(Genanki2Warning):` call `build_pack(...)` (warning emitted on write, not on read). Then `pkg = Package.read_apkg(...); coll = pkg.collection; coll.collect_references()`; assert deck name set equals `{ROOT_DECK_NAME} | {f"{ROOT_DECK_NAME}::{b}" for b in CEFR_BANDS}`; locate notetype `nt = next(n for n in coll.notetypes if n.name == "anki_decks_en_ru_v1")`; assert `[f.name for f in nt.fields] == list(NOTE_FIELDS)`; assert `nt.templates[0].config.q_format == FRONT_TEMPLATE` and `nt.templates[0].config.a_format == BACK_TEMPLATE`; `note_count==5`; `notes_by_cefr == {"A1":1,"A2":1,"B1":2,"B2":0,"C1":1,"C2":0}`; for each `card` in `coll.cards`, assert `card.deck.name == f"{ROOT_DECK_NAME}::{card.note['cefr']}"` (genanki2: cards live on `collection.cards`, not `Note.cards`; CSV histogram alone is insufficient); specifically the note with `lemma=="hello"` has a card whose `card.deck.name == "English CEFR::A1"`; locate note with `lemma=="hello"` and assert guid identical across two packs; NOTICE bytes equal fixture; assert full manifest dict equality for locked keys.
- Failures: missing notes.csv; missing note_type.json; bad cefr; duplicate lemma; colliding dirs; missing NOTICE; wrong note_type name; invalid JSON; notes bytes unchanged on success.
- Zero-notes: header-only notes.csv → under `pytest.warns(Genanki2Warning): build_pack(...)`; then read-back asserts note_count 0, all seven decks present, and notetype `anki_decks_en_ru_v1` still present.

Verify Step 2: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_pack_build.py -q`.

#### Step 3: CLI + docs

- `cli.py`:
  - `pack_parser = subparsers.add_parser("pack")`
  - `pack_sub = pack_parser.add_subparsers(dest="pack_command", required=True)`
  - `pack_build = pack_sub.add_parser("build")`
  - `pack_build.add_argument("--notes-dir", type=Path, default=Path("data/notes"))`
  - `pack_build.add_argument("--output-dir", type=Path, default=Path("data/pack"))`
  - `pack_build.add_argument("--notice", type=Path, default=Path("NOTICE"))`
  - In `main`, after notes dispatch, add:
    ```python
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
    ```
  - Import `PackError`, `build_pack` from `anki_decks.pack`.
- `tests/test_cli.py`: help lists `pack`; `main(["pack", "--help"])` ok; `main(["pack"])` non-zero; **mandatory** CLI success: tmp notes dir + `tests/fixtures/pack/NOTICE` → exit 0 and artifacts exist.
- `.gitignore`: append `data/pack/` if missing.
- README under `## CLI` after notes bullets:

```markdown
- `uv run anki-decks pack build` — pack notes artifacts into hierarchical `.apkg` → `data/pack/`
- Flags: `--notes-dir` (default `data/notes`), `--output-dir` (default `data/pack`), `--notice` (default `NOTICE`)
- Output: `deck.apkg` + `NOTICE` sidecar + `manifest.json`; root deck `English CEFR` with subdecks A1…C2; no network
- Optional manual check: import `data/pack/deck.apkg` into Anki (empty CEFR bands may be omitted by Anki on import); redistribute the whole output directory, not the `.apkg` alone
```

- Verify with §6 commands.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```

Optional operator smoke (requires prior notes artifacts + repo NOTICE):

```bash
uv run anki-decks pack build
test -f data/pack/deck.apkg && test -f data/pack/NOTICE && test -f data/pack/manifest.json
```
