# Technical Design: LexiCore-5000 spine overlay

* **Status:** In Review
* **Target Release:** post–forms archive (operator choice 2026-12-12)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Attach LexiCore-5000 selection rank and corpus count onto every CEFR spine row by lemma, with a required pinned CSV, without changing which lemmas are in the spine or what appears on Anki cards.
2. **How is it done today, and what are the limits of current practice?** `spine build` merges CEFR-J + Octanove into `spine.v1` (`lemma,pos,cefr,provenance` only). Product and research already name LexiCore as the A1–C1 overlay, but no pin, join, or coverage counters exist.
3. **What is new in our approach and why do we think it will succeed?** Reuse the existing spine hybrid cache for a third pin (`LexiCore_5000.csv`, CC BY 4.0, commit-pinned on `raw.githubusercontent.com`), left-join after membership merge, bump to `spine.v2` columns, and expose hit/miss in spine manifest + QA `qa.v2`.
4. **Who cares? If we are successful, what difference will it make?** Operators can measure LexiCore coverage and use ranks/frequency on the spine artifact for selection analytics without redistributing Oxford lists or polluting note/card fields.
5. **What are the risks?** Upstream CSV drift (sha256 pin); lemma-only join attaches the same overlay to all POS rows (accepted); LexiCore POS/CEFR must never overwrite spine (explicit ignore); QA/spine fixture churn; NOTICE constant drift vs repo-root `NOTICE`.
6. **How much will it cost?** ~304 KiB pin; O(n) join; stdlib only; no new third-party deps; no LLM tokens.
7. **How long will it take?** One focused apply PR after review (spine pin/join + NOTICE + QA schema bump + fixture/README updates).
8. **What are the mid-term and final "exams" to check for success?** Offline fixtures prove hit/miss/multi-POS/C2-keep; `ruff`, `ty`, `pytest` green; optional operator `spine build` with three cached pins yields `spine.v2` and non-zero `lexicore_hit_row_count`.

### 2. System Architecture & Component Interaction

```text
  pins.json (cefrj + octanove + lexicore)
        |
        v
  ensure_cached × 3  --offline miss--> MissingSourceError
        |
        +--> load_profile CEFR-J / Octanove --> merge_rows (membership)
        |
        +--> load_lexicore_index(word -> rank, total_count)
        |
        v
  attach_lexicore(rows, index)  # left-join; never drop
        |
        v
  spine.csv (spine.v2) + manifest.json (hit/miss counters)
        |
        +--> enrich/notes (ignore overlay columns; still require core four)
        |
        +--> qa report reads lexicore_rank --> qa.v2 coverage counters
```

* **Component Responsibilities:**
  * `spine/pins.json` — add LexiCore pin beside existing OLP pins.
  * `spine/model.py` — `SCHEMA_VERSION=spine.v2`; extend `SpineRow` / `BuildResult`.
  * `spine/ingest.py` — require three pins; load LexiCore index; attach; write six-column CSV + counters.
  * `enrichment/model.py` + repo-root `NOTICE` — document LexiCore CC BY 4.0 on spine layer (bytes must match).
  * `qa/*` — require `lexicore_rank` on spine; emit `spine_lexicore_hit_lemmas` / `spine_lexicore_miss_lemmas`; bump `qa.v2`.
* **Protocol & API Contracts:**
  * Pin id `lexicore`; filename `LexiCore_5000.csv`; host allowlist unchanged (`raw.githubusercontent.com`).
  * `build_spine` pin guard: exactly ids `{cefrj, octanove, lexicore}` (order in JSON may vary; validate by set).
  * Overlay cells are decimal digit strings with no thousands separators; empty string on miss.
  * Errors reuse existing `ChecksumError` / `MissingSourceError` / `FetchError` / `SchemaError` patterns; new SchemaError: `pins must include cefrj, octanove, and lexicore`; LexiCore missing columns: `source LexiCore_5000.csv missing required column(s): ...`.

### 3. Decisions & Trade-offs Weighed

* **Decision 1: Columns on spine.csv (not a sidecar)** — operator 1B; enrich/notes already tolerate extra columns via required-subset checks.
* **Decision 2: Required pin** — operator choice; fail offline miss like OLP pins.
* **Decision 3: Lemma-only join** — LexiCore is one row per headword; ignore LexiCore POS/CEFR for overlay and membership.
* **Decision 4: Columns `lexicore_rank` + `lexicore_total_count` only** — map from `rank_global` + `total_count`; defer oxford_comparison_sets and ppm.
* **Decision 5: Schema bumps `spine.v2` and `qa.v2`** — explicit artifact contract change vs silent header drift.
* **Decision 6: QA lemma-level hit/miss** — distinct lemmas with any non-empty rank vs all-empty; aligns with LexiCore’s lemma identity.
* **Decision 7: Stdlib only** — no new dependencies.
* **Decision 8: Commit-pin LexiCore at `47460d26346380cc2bfcd399699cad6c391d8412` with upstream SHA256SUMS digest `49ae7a92ef5a9301286a6607f2f2e1e4b8a0f381784ad65996c36af187854de4`.**

Pin research record (authoritative for this change):

| Field | Value |
| --- | --- |
| Upstream | https://github.com/X-Trivle/LexiCore |
| Canonical CSV | `data/LexiCore_5000.csv` |
| License | CC BY 4.0 (do not redistribute Oxford comparison sets as project data) |
| Commit | `47460d26346380cc2bfcd399699cad6c391d8412` |
| URL | `https://raw.githubusercontent.com/X-Trivle/LexiCore/47460d26346380cc2bfcd399699cad6c391d8412/data/LexiCore_5000.csv` |
| sha256 | `49ae7a92ef5a9301286a6607f2f2e1e4b8a0f381784ad65996c36af187854de4` |
| Required CSV columns | `rank_global,word,total_count` (other columns ignored) |

---

## Detailed Implementation Plan

<!-- CRITICAL: Semantic split boundary line. Content below this header is DetailedRange. -->
<!-- ZERO-DECISION RULE: Leave zero choices open to the implementer. -->

### 4. Target Scope & File Boundary Allowlist

* **New Files to Create:**
  * `tests/fixtures/spine/lexicore_sample.csv` — exact bytes in Step 3.
* **Existing Files to Modify:**
  * `src/anki_decks/spine/pins.json`
  * `src/anki_decks/spine/model.py`
  * `src/anki_decks/spine/ingest.py`
  * `tests/fixtures/spine/cefrj_sample.csv` — add multi-POS `access` rows (Step 3)
  * `tests/fixtures/spine/expected_merge.csv` — four-column membership golden for normalize tests (Step 3)
  * `tests/fixtures/spine/expected_spine.csv` — six-column full build golden after attach
  * `tests/test_spine_build.py` — three pins, `spine.v2`, overlay assertions; update `test_failed_build_leaves_prior_artifacts` prior strings (Step 3)
  * `tests/test_spine_normalize.py` — `SpineRow` empty-overlay construction in `load_profile` call sites; compare merge output to `expected_merge.csv`; partial-row test
  * `tests/test_pipeline_build.py` — extend `_spine_pins` (Step 3)
  * `NOTICE` and `src/anki_decks/enrichment/model.py` (`NOTICE_TEXT`) — exact bytes in Step 4
  * `src/anki_decks/qa/model.py`, `src/anki_decks/qa/report.py`
  * `tests/fixtures/qa/spine.csv`, `tests/fixtures/qa/expected_coverage.json`
  * `tests/test_qa_report.py` — invalid-cefr spine snippet (Step 5)
  * `README.md` — Step 6 bullets
* **Explicitly Prohibited Files:**
  * `tests/test_spine_cache.py` — no `build_spine` calls; leave unchanged.
  * `src/anki_decks/notes/**` field set / templates (must not add rank to notes). Notes/enrich spine *fixtures* may stay four-column (required-subset loaders).
  * `src/anki_decks/pack/**`, `.github/**`, living `openspec/specs/**` (archive sync later).
  * LexiDeck assets; Oxford list redistribution; new third-party deps; `oxford_comparison_sets.csv` pin.

### 5. Step-by-Step Execution Logic

#### Step 0: Exact LexiCore pin object

Append to `pins.json` `pins` array (keep existing cefrj/octanove objects unchanged):

```json
{
  "id": "lexicore",
  "filename": "LexiCore_5000.csv",
  "url": "https://raw.githubusercontent.com/X-Trivle/LexiCore/47460d26346380cc2bfcd399699cad6c391d8412/data/LexiCore_5000.csv",
  "sha256": "49ae7a92ef5a9301286a6607f2f2e1e4b8a0f381784ad65996c36af187854de4",
  "license": "CC BY 4.0",
  "attribution": "LexiCore-5000 (X-Trivle/LexiCore) @47460d26346380cc2bfcd399699cad6c391d8412; CC BY 4.0"
}
```

#### Step 1: Model updates (`spine/model.py` only)

* Set `SCHEMA_VERSION = "spine.v2"`.
* Extend `SpineRow` with `lexicore_rank: str` and `lexicore_total_count: str`.
* Extend `BuildResult` with `lexicore_hit_row_count: int` and `lexicore_miss_row_count: int`.

#### Step 2: Ingest (`spine/ingest.py`)

* In `load_profile`, construct `SpineRow(..., lexicore_rank="", lexicore_total_count="")`.
* Implement `load_lexicore_index` and `attach_lexicore` in this module (not `model.py`).
* `attach_lexicore` MUST return new `SpineRow` instances (frozen dataclass) with overlay filled or left empty.

* Pin guard:
  `if {p.id for p in pin_list} != {"cefrj", "octanove", "lexicore"} or len(pin_list) != 3: raise SchemaError("pins must include cefrj, octanove, and lexicore")`.
* After merge, `ensure_cached(by_id["lexicore"], ...)`, then load index + attach before `write_artifacts`.

```python
def _is_digit_string(value: str) -> bool:
    return bool(value) and all(ch in "0123456789" for ch in value)

def load_lexicore_index(path: Path) -> dict[str, tuple[str, str]]:
    # DictReader
    # missing = [c for c in ("rank_global", "word", "total_count") if c not in fieldnames]
    # if missing: raise SchemaError(
    #   f"source {path.name} missing required column(s): {', '.join(missing)}"
    # )
    # For each data row:
    #   word = strip+lower; if word empty: skip row
    #   rank = strip(rank_global); count = strip(total_count)
    #   if not _is_digit_string(rank) or not _is_digit_string(count):
    #       raise SchemaError(
    #         f"source {path.name} has invalid lexicore rank/total_count for word {word}"
    #       )
    #   if word already in index: keep first (continue)
    #   index[word] = (rank, count)
```

```python
def attach_lexicore(rows: list[SpineRow], index: dict[str, tuple[str, str]]) -> tuple[list[SpineRow], int, int]:
    # for each row: lookup row.lemma; on hit copy; on miss ""
    # hit_row_count / miss_row_count counted per spine row
```

* `write_artifacts` signature gains `lexicore_hit_row_count` / `lexicore_miss_row_count` kwargs.
* CSV header exactly `lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count`.
* Manifest: `schema_version` `spine.v2`; `columns` that six-list; three pins; row-level hit/miss counters.
* Observability note (README + comments only): manifest counters are **row-level**; QA counters are **lemma-level** — do not expect equality.
* Exact `build_spine` control flow after the existing CEFR-J/Octanove merge and C2 check:

```python
path_lexicore = ensure_cached(by_id["lexicore"], cache_dir, offline=offline)
index = load_lexicore_index(path_lexicore)
rows, hit_n, miss_n = attach_lexicore(rows, index)
output_dir.mkdir(parents=True, exist_ok=True)
write_artifacts(
    rows,
    pin_list,
    output_dir,
    collisions_in_file=c_in,
    collisions_cross_source=c_cross,
    lexicore_hit_row_count=hit_n,
    lexicore_miss_row_count=miss_n,
)
return BuildResult(
    row_count=len(rows),
    collisions_in_file=c_in,
    collisions_cross_source=c_cross,
    output_dir=output_dir,
    lexicore_hit_row_count=hit_n,
    lexicore_miss_row_count=miss_n,
)
```

#### Step 3: Spine fixtures (exact)

Append to `tests/fixtures/spine/cefrj_sample.csv` (after existing rows):

```text
access,noun,B1,,,
access,verb,B2,,,
```

`tests/fixtures/spine/lexicore_sample.csv` (LF; minimal required columns only):

```text
rank_global,word,total_count
10,hello,1000
20,anchor,2000
30,abandon,3000
40,cast,4000
50,access,5000
```

`tests/fixtures/spine/expected_merge.csv` (membership-only; used by `test_spine_normalize.py`):

```text
lemma,pos,cefr,provenance
hello,noun,A1,cefrj
anchor,noun,B2,cefrj
abandon,verb,B1,cefrj
access,noun,B1,cefrj
access,verb,B2,cefrj
cast,verb,C1,octanove
zeitgeist,noun,C2,octanove
```

`tests/fixtures/spine/expected_spine.csv` (full `build_spine` output after attach):

```text
lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count
hello,noun,A1,cefrj,10,1000
anchor,noun,B2,cefrj,20,2000
abandon,verb,B1,cefrj,30,3000
access,noun,B1,cefrj,50,5000
access,verb,B2,cefrj,50,5000
cast,verb,C1,octanove,40,4000
zeitgeist,noun,C2,octanove,,
```

`test_spine_normalize.py`:
* Point `test_golden_merge_counters_and_rows` at `expected_merge.csv` (four columns); assert `len(rows) == 7` (was 5 before `access`).
* Update every direct `SpineRow(...)` construction/equality (including `test_lowercasing_and_provenance`) to include `lexicore_rank=""` and `lexicore_total_count=""` unless the test is specifically about attach.

`test_spine_build.py`:
* Extend `_fixture_pins(cache_dir)` (same helper used by success/C2-miss/prior-artifact/CLI tests) to also copy `lexicore_sample.csv` → `cache_dir / "LexiCore_5000.csv"` and append `Pin(id="lexicore", filename="LexiCore_5000.csv", url="https://raw.githubusercontent.com/X-Trivle/LexiCore/47460d26346380cc2bfcd399699cad6c391d8412/data/LexiCore_5000.csv", sha256=<sha256 of those bytes>, license="CC BY 4.0", attribution="fixture")`.
* Successful fixture build assertions:
  * `result.row_count == 7`
  * `result.lexicore_hit_row_count == 6`
  * `result.lexicore_miss_row_count == 1`
  * `manifest["schema_version"] == "spine.v2"`
  * `manifest["columns"]` six-list; pin ids `{cefrj, octanove, lexicore}`
  * multi-POS `access` rows share `50`/`5000`; `zeitgeist` overlay empty
  * CSV bytes equal `expected_spine.csv`

In `tests/test_pipeline_build.py` function `_spine_pins(cache_dir: Path)`: after writing OLP fixture copies, also copy `tests/fixtures/spine/lexicore_sample.csv` to `cache_dir / "LexiCore_5000.csv"`, compute `sha256` of those bytes, and append one `SpinePin` / `Pin` with `id="lexicore"`, `filename="LexiCore_5000.csv"`, `url="https://raw.githubusercontent.com/X-Trivle/LexiCore/47460d26346380cc2bfcd399699cad6c391d8412/data/LexiCore_5000.csv"`, that sha256, `license="CC BY 4.0"`, `attribution="fixture"`.

In `tests/test_spine_build.py::test_failed_build_leaves_prior_artifacts`, set:

```python
prior_csv = "lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count\nold,noun,A1,cefrj,,\n"
prior_manifest = '{"schema_version":"spine.v2","row_count":1}\n'
```

(unchanged assertion that failed build leaves those exact prior bytes).

Add `tests/test_spine_normalize.py::test_lexicore_partial_row_fails` that writes temp CSV bytes exactly:

```text
rank_global,word,total_count
1,broken,
```

calls `load_lexicore_index(tmp_path / "LexiCore_5000.csv")`, and asserts `SchemaError` matching `invalid lexicore rank/total_count`.
#### Step 4: NOTICE (exact insert)

In repo-root `NOTICE`, after the Octanove line under `Spine layer (separable)`, insert exactly:

```text
LexiCore-5000 — CC BY 4.0 (X-Trivle/LexiCore); attribution required. Overlay
rank/frequency only — not a membership source. Do not redistribute Oxford
comparison sets or LexiDeck paid content via this pin.
```

Update `NOTICE_TEXT` in `enrichment/model.py` to the full NOTICE file bytes (must match `NOTICE` exactly). Keep the existing final Oxford/LexiDeck prohibition line.

#### Step 5: QA (exact)

* `SCHEMA_VERSION = "qa.v2"`.
* Remove `from anki_decks.notes.map import load_spine` from `qa/report.py`.
* Add `_load_spine_for_qa(path: Path) -> list[tuple[str, str, str, str, str]]` returning `(lemma, pos, cefr, provenance, lexicore_rank)` for retained rows.
* If `path` is not a file: `raise QaError(f"spine file not found: {path}")`.
* Required columns constant:
  `("lemma", "pos", "cefr", "provenance", "lexicore_rank", "lexicore_total_count")`.
* Missing column: `raise QaError(f"spine missing required column(s): {', '.join(missing)}")`.
* Retention: skip empty lemma or empty pos after strip; `cefr` must be in `CEFR_RANK` else `raise QaError(f"invalid spine cefr band: {cefr}")` (do not wrap `SchemaError`).
* Lemma stored lowercased. Empty `lexicore_rank` after strip means miss for that row. Do not re-validate digit shape in QA.
* `build_report` catches only `QaError` from this loader (no `SchemaError` import from notes for spine).

Exact `tests/fixtures/qa/spine.csv`:

```text
lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count
alpha,noun,A1,test,1,100
alpha,verb,A2,test,1,100
beta,noun,B1,test,2,200
gamma,adjective,C1,test,,
```

Exact `tests/fixtures/qa/expected_coverage.json`:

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
  "schema_version": "qa.v2",
  "spine_lemma_count": 3,
  "spine_lexicore_hit_lemmas": 2,
  "spine_lexicore_miss_lemmas": 1,
  "spine_row_count": 4
}
```

In `tests/test_qa_report.py`, replace any invalid-cefr spine `write_text` payload with exactly:

```text
lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count
alpha,noun,Z9,test,,
```

#### Step 6: README

Add under spine/enrich known limitations:

* `spine build` requires pinned `LexiCore_5000.csv` (CC BY 4.0) in the spine cache (same hybrid fetch as OLP pins).
* `spine.csv` is `spine.v2` with `lexicore_rank` and `lexicore_total_count` (empty when lemma absent from LexiCore, including many C2 rows).
* Overlay columns are operator/analytics fields — not note/card fields.
* Manifest `lexicore_*_row_count` is per spine row; `qa report` `spine_lexicore_*_lemmas` is per distinct lemma.
* Rebuild spine after upgrading before relying on QA LexiCore counters.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest tests/test_spine_build.py tests/test_spine_normalize.py tests/test_spine_cache.py tests/test_pipeline_build.py tests/test_qa_report.py -q
uv run pytest
# optional: uv run anki-decks spine build with three pins cached → spine.v2 and lexicore_hit_row_count > 0
```
