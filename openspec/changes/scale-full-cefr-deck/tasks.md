# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. QA module

- [ ] 1.1 Create `src/anki_decks/qa/model.py`, `report.py`, and `__init__.py` exactly per design Steps 1–3 (reuse `load_spine` / notes constants; wrap `SchemaError` → `QaError`; write `coverage.json` via tmp+`os.replace`); verify `uv run python -c "from anki_decks.qa import build_report, QaError, DEFAULT_OUTPUT_DIR"`
- [ ] 1.2 Chunk verify: `uv run ruff check src/anki_decks/qa && uv run ruff format --check src/anki_decks/qa && uv run ty check`

## 2. CLI wiring + help/bare tests

- [ ] 2.1 Update `src/anki_decks/cli.py` per design Step 4: register `qa report` with `--spine`/`--notes-dir`/`--output-dir` defaults from `SPINE_CSV`/`NOTES_OUTPUT_DIR`/`DEFAULT_OUTPUT_DIR`; dispatch catching `QaError`; verify `uv run anki-decks qa report --help` prints those three flags
- [ ] 2.2 Extend `tests/test_cli.py` with help/report-flags/`qa` without subcommand/`test_bare_invocation_skips_qa_report` exactly per design Step 7; verify `uv run pytest tests/test_cli.py -q`
- [ ] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_cli.py -q`

## 3. Fixtures + qa report tests

- [ ] 3.1 Add `tests/fixtures/qa/{spine.csv,notes.csv,expected_coverage.json}` exact bytes from design Step 5; create `tests/test_qa_report.py` with all tests from design Step 6; verify `uv run pytest tests/test_qa_report.py -q`
- [ ] 3.2 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_qa_report.py tests/test_cli.py -q`

## 4. README

- [ ] 4.1 Apply exact README edits from design Step 8 (qa bullets after pack; `## Known limitations` before Checks); verify `rg -n "qa report|Known limitations|forms and \`gender\`" README.md` shows the new sections
- [ ] 4.2 Non-code verify: spot-check README only (skip full suite if unchanged since 3.2)

## 5. Final verification

- [ ] 5.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 5.2 Optional operator smoke: after `anki-decks build --offline` (warm caches), `uv run anki-decks qa report` writes `data/qa/coverage.json` with `schema_version` `qa.v1` — skip with reason if caches absent

## Workflow follow-up

- Land via PR; after merge archive the change to sync `qa` + `cli` deltas into living specs.
- Do not start Tatoeba dump, forms ingest, LexiCore, coverage gates, or CI workflow expansion in this change.
