# Technical Design: Define Anki note model

- **Status:** In Review
- **Target Release:** ROADMAP Phase 3

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Map spine + enrichment layers into a stable lemma-only Anki note field/template contract and write versioned notes artifacts (no `.apkg`).
2. **How is it done today, and what are the limits of current practice?** Spine and enrichment CSVs exist; nothing joins them into notes. Packer does not exist yet.
3. **What is new in our approach and why do we think it will succeed?** Pure stdlib collapse with explore-locked rules (lemma-only, min CEFR among glossed rows, pedagogy POS order, pos-tagged gloss, first non-empty example); mirror spine/enrich CLI + manifest pattern; fixture goldens.
4. **Who cares? If we are successful, what difference will it make?** Phase 4 can pack without re-litigating card identity or field names; learners get textbook-dense cards.
5. **What are the risks?** Concatenated glosses are sense-noisy (accepted); empty `forms`/`gender` must remain reserved; unglossed POS still listed in `pos` while absent from gloss (accepted asymmetry).
6. **How much will it cost?** Fixture-N CPU only; zero new deps; no network; no LLM tokens.
7. **How long will it take?** One implementation PR after review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** Golden mapping tests for multi-POS/multi-CEFR/partial-gloss; CLI e2e; `ruff` / `ty` / `pytest` green.

### 2. System Architecture & Component Interaction

```text
  data/spine/spine.csv (read-only)
  data/enrich/{gloss,examples}.csv (read-only)
           |
           v
  +---------------------+     collapse rules      +------------------+
  | load layers         | ----------------------> | notes.csv        |
  | group by lemma      |                         | note_type.json   |
  | map_note / templates| ----------------------> | manifest.json    |
  +----------+----------+                         +------------------+
             |
             v
  anki-decks notes build [--spine] [--enrich-dir] [--output-dir]
```

- **Component Responsibilities:**
  - `model.py` — constants, `pos_sort_key`, `min_cefr`, dataclasses, errors.
  - `map.py` — load inputs, collapse to `NoteRow` list, write artifacts, `build_notes`.
  - CLI — `notes` → `build` with `required=True` subparser.
- **Protocol & API Contracts:**
  - Public: `build_notes(*, spine_path: Path, enrich_dir: Path, output_dir: Path) -> NotesBuildResult`.
  - Errors: `NotesError` base; `SchemaError(NotesError)`.
  - CLI maps any `NotesError` to exit `1` and stderr `error: {exc}`.
  - Exact `SchemaError` messages:
    - `spine file not found: {spine_path}`
    - `spine missing required column(s): {comma-separated names in SPINE_REQUIRED_COLUMNS order}`
    - `enrich dir not found: {enrich_dir}`
    - `missing enrichment file: {path}`
    - `gloss missing required column(s): {comma-separated names in GLOSS_REQUIRED_COLUMNS order}`
    - `examples missing required column(s): {comma-separated names in EXAMPLES_REQUIRED_COLUMNS order}`
    - `invalid cefr band: {band}`
    - `output dir collides with inputs: {output_dir}`
  - Output headers exactly: `notes.csv` → `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender`
  - `note_type.json` keys exactly: `name`, `fields`, `front`, `back`.
  - Manifest exact values:
    - `schema_version`: `"notes.v1"`
    - `columns_notes`: `list(NOTE_FIELDS)`
    - `spine_basename`: `Path(spine_path).name`
    - `enrich_basename`: `Path(enrich_dir).name`
    - `spine_row_count`: `len(spine_rows)` after load
    - `gloss_row_count`: `len(gloss_dict)` after load
    - `example_row_count`: `len(examples_dict)` after load
    - `note_count`: `len(notes)`
    - `multi_pos_note_count`: count of notes where distinct spine POS count > 1
    - `dropped_no_gloss_count`: lemmas skipped for no gloss
    - `note_type_name`: `NOTE_TYPE_NAME`

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Lemma-only notes** — explore-locked textbook density; trade-off: multi-sense gloss noise. Contested Stage 1 preference for lemma×POS — declined (author/explore).
- **Decision 2: Min CEFR among glossed rows only** — earlier placement without letting unglossed lower bands pull routing; trade-off: unglossed POS senses do not affect deck band.
- **Decision 3: Full POS + pedagogy order** — explore-locked; trade-off: not spine appearance order. Contested Stage 1 — declined.
- **Decision 4: Pos-tagged gloss concat** — keeps POS disambiguation on back; no escaping (FreeDict noise accepted).
- **Decision 5: First non-empty example in spine order** — deterministic single example.
- **Decision 6: CSV notes + note_type.json + manifest** — packer-ready without genanki; stdlib only. Contested Stage 1 drop of `note_type.json` — declined (freeze packer contract without `.apkg`).
- **Decision 7: Empty forms/gender** — explore/product day-one shape; Contested Stage 1 omit — declined.
- **Decision 8: Thin duplicate loaders in notes** — same posture as enrichment vs spine HTTP helpers; no shared CSV kit this change.
- **Decision 9: Refuse output_dir colliding with enrich_dir or spine parent** — prevent clobbering upstream `manifest.json`.
- **Decision 10: Zero notes is success** — still write header + empty-capable artifacts.
- **Decision 11: No cefr_histogram in manifest** — counters only; avoid spine-rejected bands histogram YAGNI.
- **Decision 12: Pedagogy slot `number` (not `numeral`)** — matches CEFR-J/Octanove spine POS strings.

---

## Detailed Implementation Plan

<!-- CRITICAL: Semantic split boundary line. Content below this header is DetailedRange. -->
<!-- ZERO-DECISION RULE: Leave zero choices open to the implementer. -->

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/notes/__init__.py` — export `build_notes`, `NotesError`, `NotesBuildResult`, `NOTE_TYPE_NAME`, `NOTE_FIELDS`, `FRONT_TEMPLATE`, `BACK_TEMPLATE`.
  - `src/anki_decks/notes/model.py` — constants, helpers, dataclasses, errors.
  - `src/anki_decks/notes/map.py` — load, collapse, write, `build_notes`.
  - `tests/fixtures/notes/spine_sample.csv`
  - `tests/fixtures/notes/gloss_sample.csv`
  - `tests/fixtures/notes/examples_sample.csv`
  - `tests/fixtures/notes/expected_notes.csv`
  - `tests/test_notes_map.py`
  - `tests/test_notes_build.py`
- **Existing Files to Modify:**
  - `src/anki_decks/cli.py` — add `notes` → `build`; `required=True` on notes subparsers; keep bare `main([]) == 0`.
  - `tests/test_cli.py` — help mentions `notes`; `main(["notes"])` non-zero.
  - `.gitignore` — append `data/notes/` if absent.
  - `README.md` — notes build bullets under `## CLI`.
- **Explicitly Prohibited Files:**
  - `openspec/config.yaml`; living `openspec/specs/**` (archive-time only).
  - `src/anki_decks/spine/**`, `src/anki_decks/enrichment/**` production logic (do not import loaders; reimplement thin readers).
  - Packer/`.apkg` modules; forms/kaikki; audio; new runtime dependencies.
  - `.env`, `.env.example`.

### 5. Step-by-Step Execution Logic

#### Step 1: Models & constants

`model.py` exact content structure (include `from __future__ import annotations`, `dataclass`, `Path`):

```python
SCHEMA_VERSION = "notes.v1"
NOTE_TYPE_NAME = "anki_decks_en_ru_v1"
NOTE_FIELDS: tuple[str, ...] = (
    "lemma",
    "pos",
    "gloss_ru",
    "example_en",
    "example_ru",
    "forms",
    "cefr",
    "gender",
)
SPINE_REQUIRED_COLUMNS = ("lemma", "pos", "cefr", "provenance")
GLOSS_REQUIRED_COLUMNS = ("lemma", "pos", "gloss_ru", "match_kind")
EXAMPLES_REQUIRED_COLUMNS = (
    "lemma",
    "pos",
    "en_text",
    "ru_text",
    "en_id",
    "ru_id",
    "en_username",
    "ru_username",
)
CEFR_RANK: dict[str, int] = {
    "A1": 0,
    "A2": 1,
    "B1": 2,
    "B2": 3,
    "C1": 4,
    "C2": 5,
}
POS_PEDAGOGY_ORDER: tuple[str, ...] = (
    "noun",
    "verb",
    "adjective",
    "adverb",
    "pronoun",
    "determiner",
    "preposition",
    "conjunction",
    "number",
    "particle",
    "interjection",
    "prefix",
    "suffix",
)
_POS_RANK = {p: i for i, p in enumerate(POS_PEDAGOGY_ORDER)}

FRONT_TEMPLATE = "{{lemma}}"
BACK_TEMPLATE = (
    "{{pos}}<br>\n"
    "{{gloss_ru}}<br>\n"
    "{{forms}}<br>\n"
    "{{example_en}}<br>\n"
    "{{example_ru}}"
)

def pos_sort_key(pos: str) -> tuple[int, str]:
    return (_POS_RANK.get(pos, len(POS_PEDAGOGY_ORDER)), pos)

def min_cefr(bands: list[str]) -> str:
    for b in bands:
        if b not in CEFR_RANK:
            raise SchemaError(f"invalid cefr band: {b}")
    return min(bands, key=lambda b: CEFR_RANK[b])

@dataclass(frozen=True, slots=True)
class NoteRow:
    lemma: str
    pos: str
    gloss_ru: str
    example_en: str
    example_ru: str
    forms: str
    cefr: str
    gender: str

@dataclass(frozen=True, slots=True)
class NotesBuildResult:
    spine_row_count: int
    gloss_row_count: int
    example_row_count: int
    note_count: int
    multi_pos_note_count: int
    dropped_no_gloss_count: int
    output_dir: Path

class NotesError(Exception): ...
class SchemaError(NotesError): ...
```

#### Step 2: Load + collapse + unit tests

All I/O in `map.py`; open CSV with `encoding="utf-8", newline=""`.

- `load_spine(path) -> list[tuple[str,str,str,str]]`:
  - If `not path.is_file()` → `SchemaError(f"spine file not found: {path}")`.
  - DictReader; `missing = [c for c in SPINE_REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]`; if missing → `SchemaError(f"spine missing required column(s): {', '.join(missing)}")`.
  - For each row: strip `lemma,pos,cefr,provenance`; skip if lemma or pos empty; if `cefr not in CEFR_RANK` → `SchemaError(f"invalid cefr band: {cefr}")`; append `(lemma.lower(), pos, cefr, provenance)`.
- `load_gloss(path) -> dict[tuple[str,str], str]`:
  - Missing columns → `SchemaError(f"gloss missing required column(s): {', '.join(missing)}")` with missing in `GLOSS_REQUIRED_COLUMNS` order.
  - lemma lowercased, pos stripped, gloss stripped; skip if lemma/pos/gloss empty; first key wins.
- `load_examples(path) -> dict[tuple[str,str], tuple[str,str]]`:
  - Missing columns same pattern with `EXAMPLES_REQUIRED_COLUMNS`.
  - For each row: `lemma = (row.get("lemma") or "").strip().lower()`; `pos = (row.get("pos") or "").strip()`; `en = (row.get("en_text") or "").strip()`; `ru = (row.get("ru_text") or "").strip()`; skip if lemma/pos empty or `en`/`ru` empty; if key `(lemma, pos)` absent, store `(en, ru)` (first wins).
- `collapse_notes(spine_rows, gloss, examples) -> tuple[list[NoteRow], int, int]`:
  1. `lemma_order: list[str] = []`; `by_lemma: dict[str, list[tuple[str,str]]] = {}`.
  2. For `(lemma, pos, cefr, _)` in spine_rows: if lemma not in by_lemma: append to lemma_order; append `(pos, cefr)` to `by_lemma[lemma]`.
  3. `dropped = 0`; `notes: list[NoteRow] = []`; `multi = 0`.
  4. For each lemma in lemma_order:
     - `rows = by_lemma[lemma]`
     - `all_pos = sorted({p for p, _ in rows}, key=pos_sort_key)`
     - `glossed_bands = [c for p, c in rows if (lemma, p) in gloss]`
     - `gloss_segments = [f"{p}: {gloss[(lemma, p)]}" for p in all_pos if (lemma, p) in gloss]`
     - If not gloss_segments: `dropped += 1`; continue
     - `cefr = min_cefr(glossed_bands)`
     - `example_en = example_ru = ""`
     - For `(p, _)` in `rows`: if `(lemma, p) in examples`: unpack; break
     - If `len(all_pos) > 1`: `multi += 1`
     - Append `NoteRow(..., pos=", ".join(all_pos), gloss_ru="; ".join(gloss_segments), forms="", gender="")`
  5. Return `notes, dropped, multi`.

- `write_artifacts(*, notes: list[NoteRow], output_dir: Path, spine_path: Path, enrich_dir: Path, spine_row_count: int, gloss_row_count: int, example_row_count: int, multi_pos_note_count: int, dropped_no_gloss_count: int) -> None`:
  - Temps: `notes.csv.tmp`, `note_type.json.tmp`, `manifest.json.tmp` under `output_dir`.
  - Write notes CSV: `open(..., "w", encoding="utf-8", newline="")`, `csv.writer(..., lineterminator="\n")`, header `list(NOTE_FIELDS)`, one row per note in field order, file ends with `\n`.
  - `note_type` dict: `{"name": NOTE_TYPE_NAME, "fields": list(NOTE_FIELDS), "front": FRONT_TEMPLATE, "back": BACK_TEMPLATE}`; `json.dump(..., indent=2, sort_keys=True)` + `\n`.
  - Manifest dict exact keys/values from Protocol (no `cefr_histogram`); `json.dump(..., indent=2, sort_keys=True)` + `\n`.
  - `os.replace` order: notes.csv → note_type.json → manifest.json.

- `build_notes(...)`:
  1. If `not enrich_dir.is_dir()` → `SchemaError(f"enrich dir not found: {enrich_dir}")`.
  2. If `not spine_path.is_file()` — still deferred to `load_spine` (message `spine file not found`).
  3. `out_res = output_dir.resolve()`; if `out_res == enrich_dir.resolve()` or (`spine_path.is_file()` and `out_res == spine_path.resolve().parent`) → `SchemaError(f"output dir collides with inputs: {output_dir}")`.
  4. `gloss_path = enrich_dir / "gloss.csv"`; `examples_path = enrich_dir / "examples.csv"`.
  5. If not gloss_path.is_file() → `SchemaError(f"missing enrichment file: {gloss_path}")`.
  6. If not examples_path.is_file() → `SchemaError(f"missing enrichment file: {examples_path}")`.
  7. `spine_rows = load_spine(spine_path)`; `gloss = load_gloss(gloss_path)`; `examples = load_examples(examples_path)`.
  8. `notes, dropped, multi = collapse_notes(spine_rows, gloss, examples)`.
  9. `output_dir.mkdir(parents=True, exist_ok=True)`.
  10. `write_artifacts(notes=notes, output_dir=output_dir, spine_path=spine_path, enrich_dir=enrich_dir, spine_row_count=len(spine_rows), gloss_row_count=len(gloss), example_row_count=len(examples), multi_pos_note_count=multi, dropped_no_gloss_count=dropped)`.
  11. Return `NotesBuildResult(spine_row_count=len(spine_rows), gloss_row_count=len(gloss), example_row_count=len(examples), note_count=len(notes), multi_pos_note_count=multi, dropped_no_gloss_count=dropped, output_dir=output_dir)`.

Exact fixtures:

`tests/fixtures/notes/spine_sample.csv`:

```csv
lemma,pos,cefr,provenance
access,noun,B1,cefrj
access,verb,B2,cefrj
aboard,adverb,B1,cefrj
aboard,preposition,C1,octanove
hello,noun,A1,cefrj
zeitgeist,noun,C2,octanove
cast,verb,C1,octanove
book,noun,A2,cefrj
book,verb,A1,cefrj
```

`tests/fixtures/notes/gloss_sample.csv`:

```csv
lemma,pos,gloss_ru,match_kind
access,noun,доступ,pos
access,verb,получать доступ,pos
aboard,adverb,на борту,lemma_fallback
aboard,preposition,на,pos
hello,noun,привет,lemma_fallback
cast,verb,бросать,pos
book,noun,книга,pos
```

`tests/fixtures/notes/examples_sample.csv`:

```csv
lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username
access,verb,They access the file.,Они получают доступ к файлу.,1,2,a,b
hello,noun,"Hello, world!","Привет, мир!",3,4,c,d
```

`tests/fixtures/notes/expected_notes.csv` (QUOTE_MINIMAL / default csv.writer):

```csv
lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender
access,"noun, verb",noun: доступ; verb: получать доступ,They access the file.,Они получают доступ к файлу.,,B1,
aboard,"adverb, preposition",adverb: на борту; preposition: на,,,,B1,
hello,noun,noun: привет,"Hello, world!","Привет, мир!",,A1,
cast,verb,verb: бросать,,,,C1,
book,"noun, verb",noun: книга,,,,A2,
```

Locked counters for this fixture set:

- `spine_row_count=9`, `gloss_row_count=7`, `example_row_count=2`
- `note_count=5`, `multi_pos_note_count=3` (`access`, `aboard`, `book`), `dropped_no_gloss_count=1`

Tests in `test_notes_map.py`: golden equality via writing notes with the same writer settings then comparing bytes to `expected_notes.csv`; pedagogy order unit; unknown POS after canon alphabetically; invalid CEFR raises; partial-gloss `book` asserts; empty examples header-only file yields empty examples dict.

Verify Step 2: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_notes_map.py -q`.

#### Step 3: CLI + docs + build tests

- `cli.py`:
  - `notes_parser = subparsers.add_parser("notes")`
  - `notes_sub = notes_parser.add_subparsers(dest="notes_command", required=True)`
  - `notes_build = notes_sub.add_parser("build")` with `--spine` default `Path("data/spine/spine.csv")`, `--enrich-dir` default `Path("data/enrich")`, `--output-dir` default `Path("data/notes")`
  - Dispatch `build_notes(...)`; `NotesError` → stderr `error: {exc}` return `1`.
- `tests/test_cli.py`: help lists `notes`; `main(["notes", "--help"])` ok; `main(["notes"])` non-zero.
- `tests/test_notes_build.py`: e2e against fixtures (tmp enrich dir with gloss+examples copies); assert `note_type.json` `name==anki_decks_en_ru_v1`, `fields==list(NOTE_FIELDS)`, templates equal constants; manifest counters exact as locked above; CLI success; CLI fail colliding output/enrich stderr startswith `error:`; spine bytes unchanged; prior artifacts left when fail before replace (seed output then point at missing gloss via bad enrich dir).
- `.gitignore`: append `data/notes/` if missing.
- README under `## CLI` after enrich notes add exactly:

```markdown
- `uv run anki-decks notes build` — collapse spine + enrichment layers into lemma-only notes → `data/notes/`
- Flags: `--spine`, `--enrich-dir` (default `data/enrich`), `--output-dir` (default `data/notes`)
- One note per lemma; CEFR is min band among glossed POS rows; no network; forms/gender empty until later phases
```

- Verify §6.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```

Optional operator smoke (requires prior spine+enrich artifacts):

```bash
uv run anki-decks notes build
test -f data/notes/notes.csv && test -f data/notes/note_type.json && test -f data/notes/manifest.json
```
