# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Package skeleton and constants

- [ ] 1.1 Create `src/anki_decks/notes/model.py` with `NOTE_FIELDS`, `NOTE_TYPE_NAME`, `POS_PEDAGOGY_ORDER` (including `number`), `CEFR_RANK`, templates, `pos_sort_key`, `min_cefr`, `NoteRow`, `NotesBuildResult`, `NotesError`, `SchemaError`, and required-column tuples from design; verify `uv run ty check` sees the module
- [ ] 1.2 Create `src/anki_decks/notes/__init__.py` exporting `build_notes`, `NotesError`, `NotesBuildResult`, `NOTE_TYPE_NAME`, `NOTE_FIELDS`, `FRONT_TEMPLATE`, `BACK_TEMPLATE`; verify `uv run python -c "from anki_decks.notes import build_notes, NOTE_TYPE_NAME"`
- [ ] 1.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q` (existing tests still pass)

## 2. Collapse mapping (+ unit tests)

- [ ] 2.1 Add fixtures `tests/fixtures/notes/{spine,gloss,examples,expected_notes}_sample.csv` / `expected_notes.csv` with exact bodies from design (QUOTE_MINIMAL); verify file bodies match design fences
- [ ] 2.2 Implement `load_spine`, `load_gloss`, `load_examples`, `collapse_notes` in `src/anki_decks/notes/map.py` per design; verify `tests/test_notes_map.py` covers golden notes bytes, pedagogy order, partial-gloss `book` (pos lists verb, cefr=A2), drop `zeitgeist`, invalid CEFR, counters `note_count==5` / `multi_pos_note_count==3` / `dropped_no_gloss_count==1`
- [ ] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_notes_map.py -q`

## 3. Build orchestration, artifacts, CLI

- [ ] 3.1 Implement `write_artifacts` and `build_notes` per design (collision check, temp-then-replace notes→note_type→manifest, locked manifest keys); verify API e2e in `tests/test_notes_build.py` against fixtures (tmp enrich dir), `note_type.json` name/fields/templates, counters `9/7/2/5/3/1`, spine bytes unchanged, colliding output/enrich fails
- [ ] 3.2 Wire `src/anki_decks/cli.py` subparsers `notes build` with `--spine`/`--enrich-dir`/`--output-dir` `type=Path` and `required=True` on notes subparsers; keep bare `main([]) == 0`; on `NotesError` print `error: {exc}` and return `1`
- [ ] 3.3 Extend `tests/test_cli.py` for help containing `notes` and `notes --help` containing `build`; `main(["notes"])` non-zero; in `tests/test_notes_build.py` add CLI success and CLI fail (missing enrich) with stderr startswith `error:`
- [ ] 3.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`

## 4. Repo hygiene and docs

- [ ] 4.1 Append `data/notes/` to `.gitignore` if missing; verify line present and prior entries remain
- [ ] 4.2 Under README `## CLI`, add the exact notes bullets from design Step 3; verify wording matches implementation
- [ ] 4.3 Non-code verify: spot-check README and `.gitignore` only (skip full suite if unchanged since 3.4)

## 5. Final verification

- [ ] 5.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 5.2 Optional operator smoke: `uv run anki-decks notes build` then confirm `data/notes/{notes.csv,note_type.json,manifest.json}` — skip in CI-only apply with reason if spine/enrich artifacts absent

## Workflow follow-up

- Land via PR; after merge archive the change to sync `notes` + `cli` deltas into living specs.
- Do not start `.apkg` packing (Phase 4) or forms/kaikki (Phase 2b) in this change.
