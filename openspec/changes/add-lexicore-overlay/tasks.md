# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Spine pin + model + LexiCore join

- [x] 1.1 Append LexiCore pin to `src/anki_decks/spine/pins.json` exactly as design Step 0; verify `uv run python -c "from anki_decks.spine.ingest import load_pins; ids={p.id for p in load_pins()}; assert ids=={'cefrj','octanove','lexicore'}"`
- [x] 1.2 Update `spine/model.py` to `spine.v2` and extend `SpineRow` / `BuildResult` per design Step 1; verify `uv run ty check`
- [x] 1.3 Implement `load_lexicore_index`, `attach_lexicore`, three-pin guard, `build_spine` wiring, and six-column `write_artifacts` in `spine/ingest.py` per design Step 2; add fixtures `lexicore_sample.csv`, `expected_merge.csv`, update `cefrj_sample.csv` + `expected_spine.csv`; update `tests/test_spine_build.py` / `tests/test_spine_normalize.py` per Step 3; verify `uv run pytest tests/test_spine_build.py tests/test_spine_normalize.py -q`
- [x] 1.4 Chunk verify: `uv run ruff check src/anki_decks/spine tests/test_spine_build.py tests/test_spine_normalize.py && uv run ruff format --check src/anki_decks/spine tests/test_spine_build.py tests/test_spine_normalize.py && uv run ty check`

## 2. Pipeline + NOTICE

- [x] 2.1 Extend `tests/test_pipeline_build.py` `_spine_pins` per design Step 3; verify `uv run pytest tests/test_pipeline_build.py -q`
- [x] 2.2 Insert LexiCore spine-layer NOTICE text per design Step 4 into repo-root `NOTICE` and `NOTICE_TEXT` in `enrichment/model.py` (identical bytes); verify `uv run python -c "from pathlib import Path; from anki_decks.enrichment.model import NOTICE_TEXT; assert Path('NOTICE').read_text(encoding='utf-8')==NOTICE_TEXT"`
- [x] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_pipeline_build.py -q`

## 3. QA v2 + README

- [x] 3.1 Bump `qa.v2`, implement `_load_spine_for_qa` and LexiCore lemma counters per design Step 5; update QA fixtures + `tests/test_qa_report.py`; verify `uv run pytest tests/test_qa_report.py -q`
- [x] 3.2 Update README per design Step 6 (required LexiCore pin, spine.v2 columns, row vs lemma counters, not card fields); verify `rg -n "LexiCore|lexicore_rank|spine.v2" README.md`
- [x] 3.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_qa_report.py -q`

## 4. Final verification

- [x] 4.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [x] 4.2 Optional operator smoke: with three spine pins cached, `uv run anki-decks spine build` writes `spine.v2` and `lexicore_hit_row_count > 0` — skip with reason if OLP/LexiCore caches cold

## Workflow follow-up

- Land via PR; after merge archive the change to sync spine/qa/enrichment/product deltas into living specs.
- Do not start audio, gender population, oxford_comparison pin, CI workflow expansion, or living-spec edits outside archive.
