# Technical Design: Drop unused note `gender` field

* **Status:** In Review
* **Target Release:** next PR after LexiCore archive

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Remove the always-empty `gender` column from English notes, Anki notetype, and QA, and ship a new notetype identity so imported decks do not fight field-set changes.
2. **How is it done today, and what are the limits of current practice?** `NOTE_FIELDS` ends with `gender`; `map.py` hard-codes `gender=""`; packer maps field id 8; QA counts `notes_empty_gender` (~100%); templates never render it; `notes.v1` / `anki_decks_en_ru_v1` / `qa.v2`.
3. **What is new in our approach and why do we think it will succeed?** Surgical schema shrink + notetype bump (`…_v2`, new `NOTE_TYPE_ID`) — same pattern as prior notes/QA version bumps; no enrichment or template HTML change.
4. **Who cares? If we are successful, what difference will it make?** Cleaner artifacts and QA; no fake gender gap; English product context matches reality.
5. **What are the risks?** Operators with stale eight-column notes fail until rebuild; Anki users who already imported v1 keep the old notetype (accepted).
6. **How much will it cost?** Negligible CPU; fixture edits only; no new deps or pins.
7. **How long will it take?** One small PR (notes + pack + qa + fixtures + README + context).
8. **What are the mid-term and final "exams" to check for success?** `uv run ruff check/format --check`, `uv run ty check`, `uv run pytest`; notes header has seven columns; pack notetype name `anki_decks_en_ru_v2`; coverage.json is `qa.v3` without `notes_empty_gender`.

### 2. System Architecture & Component Interaction

```text
  enrich (unchanged)
       |
       v
  notes build  -- drops gender; notes.v2; note_type name v2
       |
       +--> notes.csv (7 cols)
       +--> note_type.json (anki_decks_en_ru_v2)
       +--> manifest.json (notes.v2)
       |
       v
  pack build   -- NOTE_TYPE_ID=...002; FIELD_IDS without gender
       |
       v
  qa report    -- qa.v3; no notes_empty_gender
```

* **Component Responsibilities:** Notes owns field set + notetype name constants. Pack owns Anki numeric ids and validates `note_type.json` against notes constants. QA loads notes only when `csv.DictReader.fieldnames` equals `list(NOTE_FIELDS)` exactly (order-sensitive) and drops the gender counter.
* **Protocol & API Contracts:** Exact seven-column header for QA; pack MAY still ignore extra CSV columns; schemas `notes.v2` / `qa.v3`; notetype name string equality; pack `SchemaError` messages use `NOTE_TYPE_NAME`.

### 3. Decisions & Trade-offs Weighed

* **Decision 1: Drop field (not populate / not keep-empty)**
  - **Rationale:** Operator explore choice C; EN gender N/A; field unused on cards.
  - **Trade-off:** Breaking notes schema; requires rebuild.
  - **Alternatives Considered:** Keep empty + QA doc; populate Wiktionary tags.

* **Decision 2: Bump notetype to v2 with new NOTE_TYPE_ID**
  - **Rationale:** Operator choice; avoids in-place Anki field deletion on fixed id.
  - **Trade-off:** New notetype in redistributable packages; old collections retain v1 if already imported.
  - **Alternatives Considered:** Keep `…_v1` and same numeric id.

* **Decision 3: Exact seven-column notes header for QA (reject extras)**
  - **Rationale:** Today's QA only checks missing columns; after dropping `gender` from `NOTE_FIELDS`, a stale eight-column CSV would otherwise pass. Tighten to `fieldnames == list(NOTE_FIELDS)` so rebuild is forced. Pack keeps MAY-ignore-extras (unchanged).
  - **Trade-off:** Stricter than pack; intentional asymmetry.
  - **Alternatives Considered:** Ignore extra `gender` column (rejected — false rebuild confidence).

* **Decision 4: Numeric ids**
  - **Rationale:** `NOTE_TYPE_ID = 1_765_324_800_002` (increment prior); keep field ids 1–7 for remaining names; delete `gender: 8`; `TEMPLATE_ID` stays `1`.
  - **Trade-off:** Guid derivation uses new notetype id → new guids vs v1 packs (accepted for redistributable rebuild).
  - **Alternatives Considered:** Reuse old notetype id (rejected with Decision 2).

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

* **New Files to Create:** (none)
* **Existing Files to Modify:**
  - `src/anki_decks/notes/model.py` — `SCHEMA_VERSION`, `NOTE_TYPE_NAME`, `NOTE_FIELDS`, `NoteRow` (drop `gender`)
  - `src/anki_decks/notes/map.py` — stop writing `gender=""`; ensure CSV/note_type/manifest use updated constants
  - `src/anki_decks/pack/model.py` — `NOTE_TYPE_ID`, `FIELD_IDS` (no `gender`)
  - `src/anki_decks/pack/build.py` — validation error string for notetype name `anki_decks_en_ru_v2`
  - `src/anki_decks/qa/model.py` — `SCHEMA_VERSION = "qa.v3"`
  - `src/anki_decks/qa/report.py` — exact header equality vs `NOTE_FIELDS`; drop gender load/count/`notes_empty_gender`; rewrite module docstring from `qa.v2` to `qa.v3`
  - `tests/test_notes_map.py`, `tests/test_notes_build.py`, `tests/test_pack_build.py`, `tests/test_qa_report.py`, `tests/test_cli.py`, `tests/test_pipeline_build.py` — field/schema/name assertions; add QA test for extra `gender` column failure
  - `tests/fixtures/notes/expected_notes.csv`, `tests/fixtures/qa/notes.csv`, `tests/fixtures/qa/expected_coverage.json`, and any pack fixture notes headers that include `gender`
  - `README.md` — remove “gender still empty” limitations; document seven fields / v2 notetype
  - `openspec/config.yaml` — soften context line from `gender/POS where applicable` to POS/forms (no EN gender obligation)
* **Explicitly Prohibited Files:**
  - `src/anki_decks/spine/**`, `src/anki_decks/enrichment/**`
  - `NOTICE` / `NOTICE_TEXT` (no license change)
  - `openspec/specs/**` living specs (sync only on archive — rewrite notes Purpose to drop “gender placeholders” then)
  - CI workflows, audio, MWU, LexiCore further changes

### 5. Step-by-Step Execution Logic

#### Step 0: Constants (notes + pack)

In `notes/model.py` set exactly:

```python
SCHEMA_VERSION = "notes.v2"
NOTE_TYPE_NAME = "anki_decks_en_ru_v2"
NOTE_FIELDS: tuple[str, ...] = (
    "lemma",
    "pos",
    "gloss_ru",
    "example_en",
    "example_ru",
    "forms",
    "cefr",
)
```

Remove `gender: str` from `NoteRow`. Keep `FRONT_TEMPLATE` / `BACK_TEMPLATE` strings unchanged.

In `pack/model.py` set exactly:

```python
NOTE_TYPE_ID = 1_765_324_800_002
FIELD_IDS: dict[str, int] = {
    "lemma": 1,
    "pos": 2,
    "gloss_ru": 3,
    "example_en": 4,
    "example_ru": 5,
    "forms": 6,
    "cefr": 7,
}
```

#### Step 1: Notes mapper

In `notes/map.py` `NoteRow(...)` construction: omit `gender` argument. CSV writer continues `writer.writerow(list(NOTE_FIELDS))` and row tuples without a gender cell. `note_type.json` / manifest continue using `NOTE_TYPE_NAME` / `SCHEMA_VERSION` / `NOTE_FIELDS` (no separate hard-coded eight-field lists).

#### Step 2: Pack validation

In `pack/build.py`, change the notetype name check message to require `anki_decks_en_ru_v2` (match `NOTE_TYPE_NAME`). `build_notetype` already iterates `NOTE_FIELDS` + `FIELD_IDS[name]` — after Step 0 it builds seven fields. Guid calls keep `guid_for(NOTE_TYPE_ID, lemma)` (new id → new guids).

#### Step 3: QA

In `qa/model.py` set `SCHEMA_VERSION = "qa.v3"` (report already imports this constant).

In `qa/report.py`, change the module docstring to name `qa.v3` (not `qa.v2`).

In `qa/report.py` `_load_notes`:

```python
names = list(reader.fieldnames or [])
if names != list(NOTE_FIELDS):
    raise QaError(
        "notes columns must equal exactly "
        f"{','.join(NOTE_FIELDS)}; got {','.join(names) or '(none)'}"
    )
```

Stop reading/storing `gender`. Remove `empty_gender` / `notes_empty_gender` from the coverage dict. Keep LexiCore and other counters unchanged.

#### Step 4: Fixtures and tests

- Strip trailing `,gender` / empty gender cells from fixture CSV headers and rows (`tests/fixtures/notes/expected_notes.csv`, `tests/fixtures/qa/notes.csv`, and any pack/test inline headers).
- `tests/fixtures/qa/expected_coverage.json`: set `"schema_version": "qa.v3"`; delete the `notes_empty_gender` key; keep other counters consistent with the fixture notes/spine.
- Update assertions: `notes.v2`, `anki_decks_en_ru_v2`, no `.gender`; pack invalid-name test must match `anki_decks_en_ru_v2` (prefer message built from `NOTE_TYPE_NAME`).
- In `tests/test_qa_report.py` add `test_extra_gender_column_fails`: write `notes.csv` whose header is `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender` with one data row; call `build_report`; expect `QaError` (or CLI exit non-zero with stderr starting `error:`).
- In `tests/test_qa_report.py` add `test_wrong_notes_column_order_fails`: header permutes the seven fields (e.g. swap `lemma` and `cefr`); expect the same failure shape.

#### Step 5: README + OpenSpec context

Exact string replacements:

1. `README.md` bullet currently ending `; `gender` still empty` → replace that full bullet with:
   `- One note per lemma; CEFR is min band among glossed POS rows; no network; `forms` from enrichment morph layer when present; note type `anki_decks_en_ru_v2` (`notes.v2`, seven fields, no `gender`); rebuild notes after upgrade`

2. Delete README known-limitations bullet:
   `- Note field `gender` remains empty for English cards; `forms` may still be empty when morph misses a lemma (`notes_empty_forms` in QA).`
   and insert:
   `- `forms` may still be empty when morph misses a lemma (`notes_empty_forms` in QA).`

3. In README qa gap bullet, replace `empty forms/gender` with `empty forms`.

4. In `openspec/config.yaml` context, replace:
   `Card content from day one: L2 lemma with gender/POS where applicable, inflectional`
   `forms, example sentence(s), and RU translation — not bare lemma↔gloss only.`
   with:
   `Card content from day one: L2 lemma with POS where applicable, inflectional`
   `forms, example sentence(s), and RU translation — not bare lemma↔gloss only.`
   `English notes omit grammatical gender; a future non-English L2 may add gender via a superseding change.`

#### Step 6: Chunk verifies

After notes+pack edits: notes/pack tests. After QA: qa tests. Final full gate.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest tests/test_notes_map.py tests/test_notes_build.py tests/test_pack_build.py tests/test_qa_report.py tests/test_cli.py tests/test_pipeline_build.py -q
uv run pytest
rg -n "en_ru_v1|notes\\.v1|qa\\.v2|800_001|notes_empty_gender|gender=\"\"" src/anki_decks/notes src/anki_decks/pack src/anki_decks/qa
# Expect: no matches (no leftover v1 schema/ids, empty-gender counter, or gender=\"\" assignments)
rg -n "gender still empty|empty forms/gender|Note field \`gender\`" README.md
# Expect: no matches (Step 5 removals landed; README may still say \"no \`gender\`\" affirmatively)
openspec validate drop-note-gender-field
```

Success criteria: all commands green; `NOTE_FIELDS` length 7; pack fixtures show notetype `anki_decks_en_ru_v2`; coverage fixture is `qa.v3` without `notes_empty_gender`; QA rejects eight-column notes header and wrong column order.
