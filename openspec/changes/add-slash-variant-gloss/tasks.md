# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Gloss lookup

- [x] 1.1 Set `SCHEMA_VERSION = "enrichment.v2"` and add `EnrichBuildResult.gloss_match_slash_variant` plus the `GlossRow` kind comment in `src/anki_decks/enrichment/model.py` per design Step 0
- [x] 1.2 Add `_select_indexed` and rewrite `select_gloss` per design Step 1 in `src/anki_decks/enrichment/ingest.py`; add `test_slash_variant_first_part`, `test_slash_left_to_right`, `test_exact_lemma_precedes_slash`, `test_slash_miss_returns_none`, and `test_slash_skips_empty_and_earlier_misses` in `tests/test_enrichment_join.py`; verify `uv run pytest tests/test_enrichment_join.py -q -k "slash or exact_lemma"`

## 2. Counters and manifest

- [x] 2.1 Update `join_enrichment`, `write_artifacts`, and `build_enrichment` per design Step 2 (three kind branches, `SchemaError` on unknown kind, manifest key `gloss_match_slash_variant`); unpack the fifth counter as `0` in the golden join test
- [x] 2.2 Add `test_join_counts_slash_not_as_fallback` and `test_manifest_records_slash_variant`; update `tests/test_enrichment_build.py` e2e asserts to `enrichment.v2` and `gloss_match_slash_variant == 0`; verify `uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q`

## 3. Final verification

- [x] 3.1 Full gate: `uv run ruff check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py && uv run ruff format --check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py && uv run ty check && uv run pytest`
- [x] 3.2 `openspec validate add-slash-variant-gloss` exits 0

## Workflow follow-up

- Land via PR. After merge, archive the change to sync the enrichment delta.
- Do not change example or forms lookup keys, notes, pack, QA, spine membership, or pins in this change.
