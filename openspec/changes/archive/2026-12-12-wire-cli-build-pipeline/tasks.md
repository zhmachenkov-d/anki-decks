# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Pipeline module

- [x] 1.1 Create `src/anki_decks/pipeline.py` exactly per design Step 1 (path constants, `PipelineError`, `run_pipeline` with NOTICE `is_file()` preflight then spine→enrich→notes→pack); verify `uv run python -c "from anki_decks.pipeline import run_pipeline, PipelineError, SPINE_CACHE_DIR, DEFAULT_NOTICE"`
- [x] 1.2 Chunk verify: `uv run ruff check src/anki_decks/pipeline.py && uv run ruff format --check src/anki_decks/pipeline.py && uv run ty check`

## 2. CLI wiring + help/bare tests

- [x] 2.1 Update `src/anki_decks/cli.py` per design Step 2: import pipeline constants + `run_pipeline`/`PipelineError`; register top-level `build` immediately after `subparsers = …` with `--offline` / `--notice`; replace all stage path argparse defaults with the constant table; dispatch `build` immediately after bare return catching `(PipelineError, SpineError, EnrichmentError, NotesError, PackError)`; verify `uv run anki-decks build --help` prints `--offline` and `--notice` and does not print `--cache-dir`
- [x] 2.2 Extend `tests/test_cli.py` with `test_root_help_lists_build`, `test_build_help_mentions_flags` (including absent stage path flags), and `test_bare_invocation_skips_pipeline` exactly per design; verify `uv run pytest tests/test_cli.py -q`
- [x] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_cli.py -q`

## 3. Pipeline e2e tests

- [x] 3.1 Create `tests/test_pipeline_build.py` with helpers and five tests from design Step 3 (`empty_spine`, `empty_freedict`, `missing_notice`, `warm_caches_success`, `notice_flag`) including `_assert_one_error_line` and enrich-fail downstream asserts; verify `uv run pytest tests/test_pipeline_build.py -q`
- [x] 3.2 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_pipeline_build.py tests/test_cli.py -q`

## 4. README

- [x] 4.1 Apply exact README edits from design Step 4 (intro rewrite, one-shot pipeline block before spine bullets, remove scaffold/export-not-implemented claim); verify `rg -n "anki-decks build --offline|scaffold|not implemented" README.md` shows the offline one-shot and no remaining scaffold/export-not-implemented claim
- [x] 4.2 Non-code verify: spot-check README only (skip full suite if unchanged since 3.2)

## 5. Final verification

- [x] 5.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [x] 5.2 Optional operator smoke: from a tree with warm caches + `NOTICE`, `uv run anki-decks build --offline` then confirm `data/pack/{deck.apkg,NOTICE,manifest.json}` — skip in CI-only apply with reason if caches absent

## Workflow follow-up

- Land via PR; after merge archive the change to sync `cli` delta into living specs.
- Do not start Phase 6 scale/QA, audio, forms, or CI workflow expansion in this change.
