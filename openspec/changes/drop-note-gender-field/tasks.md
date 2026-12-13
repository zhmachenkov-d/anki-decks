# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Notes constants + mapper

- [ ] 1.1 Apply design Step 0 notes constants and drop `gender` from `NoteRow` in `src/anki_decks/notes/model.py`; verify `uv run python -c "from anki_decks.notes.model import NOTE_FIELDS, NOTE_TYPE_NAME, SCHEMA_VERSION, NoteRow; assert SCHEMA_VERSION=='notes.v2' and NOTE_TYPE_NAME=='anki_decks_en_ru_v2' and NOTE_FIELDS==('lemma','pos','gloss_ru','example_en','example_ru','forms','cefr') and 'gender' not in NoteRow.__annotations__"`
- [ ] 1.2 Update `src/anki_decks/notes/map.py` per design Step 1 (no `gender=""`); update `tests/test_notes_map.py`, `tests/test_notes_build.py`, `tests/fixtures/notes/expected_notes.csv`; verify `uv run pytest tests/test_notes_map.py tests/test_notes_build.py -q`
- [ ] 1.3 Chunk verify: `uv run ruff check src/anki_decks/notes tests/test_notes_map.py tests/test_notes_build.py && uv run ruff format --check src/anki_decks/notes tests/test_notes_map.py tests/test_notes_build.py && uv run ty check`

## 2. Pack ids + validation

- [ ] 2.1 Apply design Step 0 pack `NOTE_TYPE_ID` / `FIELD_IDS` and Step 2 validation message in `src/anki_decks/pack/model.py` + `build.py`; update `tests/test_pack_build.py` (+ any inline eight-column headers); verify `uv run pytest tests/test_pack_build.py -q`
- [ ] 2.2 Chunk verify: `uv run ruff check src/anki_decks/pack tests/test_pack_build.py && uv run ruff format --check src/anki_decks/pack tests/test_pack_build.py && uv run ty check`

## 3. QA exact header + qa.v3

- [ ] 3.1 Set `SCHEMA_VERSION = "qa.v3"` in `src/anki_decks/qa/model.py`; implement exact header equality, drop gender counter, docstring `qa.v3` in `report.py` per design Step 3; update fixtures + add `test_extra_gender_column_fails` and `test_wrong_notes_column_order_fails` per Step 4; verify `uv run pytest tests/test_qa_report.py -q`
- [ ] 3.2 Chunk verify: `uv run ruff check src/anki_decks/qa tests/test_qa_report.py && uv run ruff format --check src/anki_decks/qa tests/test_qa_report.py && uv run ty check`

## 4. CLI/pipeline + docs

- [ ] 4.1 Update `tests/test_cli.py` / `tests/test_pipeline_build.py` for seven fields / v2 names as needed; verify `uv run pytest tests/test_cli.py tests/test_pipeline_build.py -q`
- [ ] 4.2 Apply design Step 5 exact README + `openspec/config.yaml` replacements; verify `rg -n "gender still empty|empty forms/gender|Note field \`gender\`" README.md` has no matches and `rg -n "gender/POS where applicable" openspec/config.yaml` has no matches
- [ ] 4.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check`

## 5. Final verification

- [ ] 5.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 5.2 Leftover literals: `rg -n "en_ru_v1|notes\\.v1|qa\\.v2|800_001|notes_empty_gender|gender=\"\"" src/anki_decks/notes src/anki_decks/pack src/anki_decks/qa` has no matches; `openspec validate drop-note-gender-field` exits 0

## Workflow follow-up

- Land via PR; after merge archive the change to sync notes/pack/qa deltas (and rewrite living notes Purpose to drop gender placeholders).
- Do not start audio, MWU, CI expansion, gender population for other L2s, or living-spec edits outside archive.
