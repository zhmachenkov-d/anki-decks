# Technical Design: Slash-variant FreeDict gloss lookup

* **Status:** In Review
* **Target Release:** next enrichment PR

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Recover glosses for spine lemmas that are `/`-joined spelling variants when the full string is absent from FreeDict but a part is present.
2. **How is it done today, and what are the limits of current practice?** `select_gloss` looks up the full lowercased lemma only. A miss drops the spine row, so the lemma never reaches notes. Local full build: 1071 missing lemmas, 199 with `/`, 168 with a FreeDict part hit.
3. **What is new in our approach and why do we think it will succeed?** After an exact miss, split on `/` and reuse the existing POS-then-first-entry selection on the first part that exists. Record `slash_variant` so those hits stay visible. No new dictionary.
4. **Who cares? If we are successful, what difference will it make?** More lemmas get a RU gloss and can become notes after rebuild. Example and forms joins stay on the original lemma, so many recovered rows will still lack examples.
5. **What are the risks?** Eleven lemmas have more than one FreeDict part (`center/centre`, `draft/draught`). Left-to-right can pick a weaker gloss. Accepted.
6. **How much will it cost?** A few extra dict probes per slash lemma. No new deps, pins, or network.
7. **How long will it take?** One small PR in enrichment plus tests.
8. **What are the mid-term and final "exams" to check for success?** `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run pytest`. `select_gloss` returns `slash_variant` for `airplane/aeroplane` against a tiny index. Manifest `schema_version` is `enrichment.v2` and includes `gloss_match_slash_variant`.

### 2. System Architecture & Component Interaction

```text
  spine lemma
       |
       +-- exact FreeDict orth --> match_kind pos | lemma_fallback
       |
       +-- miss and lemma contains "/"
              parts left to right
              first orth in index --> same POS/first-entry gloss
              match_kind slash_variant
              written lemma = original spine lemma
       |
       +-- still miss --> drop row (no gloss, no example)
```

* **Component Responsibilities:** `select_gloss` owns lookup order and match kind. `join_enrichment` counts the three kinds. `write_artifacts` emits `gloss_match_slash_variant`. `SCHEMA_VERSION` becomes `enrichment.v2`. Example selection and forms attach keep using the original lemma.
* **Protocol & API Contracts:** `select_gloss` still returns `tuple[str, str] | None`. `join_enrichment` returns a 5-tuple: gloss rows, example rows, pos count, lemma-fallback count, slash-variant count.

### 3. Decisions & Trade-offs Weighed

* **Decision 1: Lookup-only slash split**
  - **Rationale:** Operator option A. Parts are already in the headword.
  - **Trade-off:** Leaves non-slash misses untouched.
  - **Alternatives Considered:** Stemming; second gloss source.

* **Decision 2: Keep the spine lemma string**
  - **Rationale:** Note identity stays the spine headword.
  - **Trade-off:** Example token match still uses `airplane/aeroplane` and usually fails.
  - **Alternatives Considered:** Rewrite lemma to the matched orth.

* **Decision 3: Distinct match kind `slash_variant`**
  - **Rationale:** Operator choice. Do not fold into `lemma_fallback`.
  - **Trade-off:** Manifest schema bump.
  - **Alternatives Considered:** Reuse `lemma_fallback`.

* **Decision 4: Left-to-right first part in the index**
  - **Rationale:** Deterministic. Skip empty parts after strip. Do not try slash when the full lemma is in the index.
  - **Trade-off:** Multi-hit variants prefer the left orth even if the right gloss is better.
  - **Alternatives Considered:** Prefer POS match across all parts; pick the shortest gloss.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

* **New Files to Create:** (none)
* **Existing Files to Modify:**
  - `src/anki_decks/enrichment/model.py` — `SCHEMA_VERSION`, `GlossRow` comment, `EnrichBuildResult.gloss_match_slash_variant`
  - `src/anki_decks/enrichment/ingest.py` — `select_gloss`, `join_enrichment`, `write_artifacts`, `build_enrichment`
  - `tests/test_enrichment_join.py` — unpack the new counter; add slash unit tests
  - `tests/test_enrichment_build.py` — `enrichment.v2` and `gloss_match_slash_variant == 0` on the existing fixture
* **Explicitly Prohibited Files:**
  - `src/anki_decks/notes/**`, `src/anki_decks/pack/**`, `src/anki_decks/qa/**`, `src/anki_decks/spine/**`
  - `NOTICE` / pins
  - `openspec/specs/**` (sync on archive)
  - Example and forms selection logic beyond threading the new counter

### 5. Step-by-Step Execution Logic

#### Step 0: Schema and result field

In `model.py` set `SCHEMA_VERSION = "enrichment.v2"`.

Change the `GlossRow.match_kind` comment to `# "pos" | "lemma_fallback" | "slash_variant"`.

Add `gloss_match_slash_variant: int` to `EnrichBuildResult` immediately after `gloss_match_lemma_fallback`.

#### Step 1: `select_gloss`

Keep `map_spine_pos` unchanged.

Add a module-private function in `ingest.py` (not exported from the package):

```python
def _select_indexed(
    entries: list[tuple[str, str]], spine_pos: str
) -> tuple[str, str]:
```

Body is today’s POS-alias then first-entry logic: if `map_spine_pos(spine_pos)` equals an entry POS, return `(gloss, "pos")`; otherwise return `(entries[0][1], "lemma_fallback")`. Callers only use it when `entries` is non-empty.

`select_gloss` becomes:

1. `entries = index.get(lemma, [])`. If non-empty, return `_select_indexed(entries, spine_pos)`.
2. If `"/"` is not in `lemma`, return `None`.
3. For each `raw` in `lemma.split("/")`: `part = raw.strip().lower()`. If `part` is empty or `part` not in `index`, continue. `gloss, _kind = _select_indexed(index[part], spine_pos)`. Return `(gloss, "slash_variant")` immediately. Discard `_kind`.
4. If no part hits, return `None`.

`select_example` stays called with the original spine lemma.

#### Step 2: Counters and manifest

`join_enrichment` return type becomes `tuple[list[GlossRow], list[ExampleRow], int, int, int]`.

Add `gloss_match_slash_variant = 0`. Count with three explicit branches and no catch-all:

- `kind == "pos"` → `gloss_match_pos`
- `kind == "lemma_fallback"` → `gloss_match_lemma_fallback`
- `kind == "slash_variant"` → `gloss_match_slash_variant`
- any other kind → `raise SchemaError(f"invalid gloss match kind: {kind}")`

Return those three ints after the example rows.

`write_artifacts` gains keyword-only `gloss_match_slash_variant: int` after `gloss_match_lemma_fallback`. Manifest dict gains `"gloss_match_slash_variant": gloss_match_slash_variant` next to the other gloss counters. `schema_version` continues to use `SCHEMA_VERSION`.

`build_enrichment` unpacks `g_pos, g_fb, g_slash`, passes `gloss_match_slash_variant=g_slash` into `write_artifacts`, and sets the same field on `EnrichBuildResult`.

#### Step 3: Tests

In `tests/test_enrichment_join.py`:

- Golden join unpacks the fifth value and asserts it is `0`. Expected gloss/examples bytes stay as they are.
- Add `test_slash_variant_first_part`: index `{"airplane": [("n", "самолёт")]}`, `select_gloss(..., "airplane/aeroplane", "noun") == ("самолёт", "slash_variant")`.
- Add `test_slash_left_to_right`: index with both `center` → `центр` and `centre` → `Центр`; `select_gloss(..., "center/centre", "noun") == ("центр", "slash_variant")`.
- Add `test_exact_lemma_precedes_slash`: index contains key `"a/b"` mapped to `[("n", "exact")]` and `"a"` mapped to `[("n", "part")]`; `select_gloss(..., "a/b", "noun") == ("exact", "pos")`.
- Add `test_slash_miss_returns_none`: `select_gloss({"airplane": [("n", "самолёт")]}, "nope/nada", "noun") is None`.
- Add `test_slash_skips_empty_and_earlier_misses`: `select_gloss({"airplane": [("n", "самолёт")], "check-in": [("n", "регистрация")]}, "airplane/", "noun") == ("самолёт", "slash_variant")` and `select_gloss` on lemma `check-in counter/check-in` with pos `noun` returns `("регистрация", "slash_variant")`.
- Add `test_join_counts_slash_not_as_fallback`: call `join_enrichment` with pairs `[]` and spine rows `("airplane/aeroplane", "noun", "A2", "cefrj")`, `("center/centre", "noun", "B1", "cefrj")`, `("nope/nada", "noun", "A1", "cefrj")` against index `{"airplane": [("n", "самолёт")], "center": [("n", "центр")], "centre": [("n", "Центр")]}`. Assert the three counters are `0, 0, 2`, their sum equals `len(gloss_rows)`, lemmas stay `airplane/aeroplane` and `center/centre`, both match kinds are `slash_variant`, and `example_rows` is empty.
- Add `test_manifest_records_slash_variant` in `tests/test_enrichment_build.py`: call `write_artifacts` with `gloss_rows=[GlossRow("airplane/aeroplane", "noun", "самолёт", "slash_variant")]`, `example_rows=[]`, `form_rows=[]`, `forms_match_pos=0`, `forms_match_lemma_fallback=0`, `pins=load_pins()`, `output_dir=tmp_path / "enrich"`, `spine_path=tmp_path / "spine.csv"`, `spine_row_count=1`, `gloss_match_pos=0`, `gloss_match_lemma_fallback=0`, `gloss_match_slash_variant=1`. Create `output_dir` before the call (`tmp_path / "enrich"`). Do not hit the network; `write_artifacts` only copies pin metadata. Assert manifest `schema_version` is `enrichment.v2`, `gloss_match_slash_variant` is `1`, `gloss_row_count` is `1`, and `gloss_match_pos + gloss_match_lemma_fallback + gloss_match_slash_variant == gloss_row_count`.

In the existing e2e build test, change the schema assertion to `enrichment.v2` and assert `manifest["gloss_match_slash_variant"] == 0` and `result.gloss_match_slash_variant == 0`. Do not add slash rows to the golden spine fixture. Golden join unpacks the fifth counter and asserts `0`.

#### Step 4: Verify

```bash
uv run ruff check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py
uv run ruff format --check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py
uv run ty check
uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q
uv run pytest
```

Success: those commands pass; no new dependency; `select_example` and `attach_forms` still key off the original lemma.
