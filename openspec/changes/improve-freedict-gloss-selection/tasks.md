# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Schema, aliases, and quote ranking

- [x] 1.1 Set `SCHEMA_VERSION = "enrichment.v3"`, add `POS_ALIASES["modal auxiliary"] = "v"`, `EnrichBuildResult.gloss_match_override`, and update `GlossRow.match_kind` comment in `src/anki_decks/enrichment/model.py` per design Step 0; verify `uv run ty check` sees the new field
- [x] 1.2 Implement `_strip_stress`, `_normalize_quote`, `_has_cyrillic`, `_looks_proper_name`, demote constants, and `rank_quotes` in `src/anki_decks/enrichment/ingest.py` per design Step 1; add `test_rank_quotes_prefers_nravitsya_over_like_slang`, `test_rank_quotes_demotes_vezde`, and `test_rank_quotes_demotes_stressed_like_slang` in `tests/test_enrichment_join.py`; verify `uv run pytest tests/test_enrichment_join.py -q -k rank_quotes`

## 2. Overrides, index, and selection

- [x] 2.1 Create `src/anki_decks/enrichment/gloss_overrides.csv` with the exact Step 3 rows; add the hatch `force-include` line in `pyproject.toml` per Step 1b; implement `load_gloss_overrides` per Step 3; verify `uv run python -c "from anki_decks.enrichment.ingest import load_gloss_overrides; d=load_gloss_overrides(); assert d[('will','modal auxiliary')]=='будет'"`
- [x] 2.2 Change `load_freedict_gloss_index` to store full quote lists; update `_select_indexed` to call `rank_quotes`; rewrite `select_gloss` per Step 4 (override key norm, slash discards inner kind); add `test_modal_auxiliary_aliases_to_verb`, `test_override_precedes_freedict`, `test_override_without_freedict`; update hand-built indexes to quote lists; verify `uv run pytest tests/test_enrichment_join.py -q -k "modal_auxiliary or override or slash or exact_lemma or rank_quotes"`

## 3. Join, manifest, and build wiring

- [x] 3.1 Update `join_enrichment` signature/return to six values with four kind branches; thread `overrides` and `gloss_match_override` through `write_artifacts` and `build_enrichment` per Step 5; unpack the sixth counter in every caller; add `test_join_counts_override`; verify `uv run pytest tests/test_enrichment_join.py -q`
- [x] 3.2 Update `tests/test_enrichment_build.py` to `enrichment.v3`, assert `gloss_match_override`, four-way sum, and `write_artifacts(..., gloss_match_override=0)` in `test_manifest_records_slash_variant`; verify `uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q`

## 4. Final verification

- [x] 4.1 Full gate: `uv run ruff check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py && uv run ruff format --check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py && uv run ty check && uv run pytest`
- [x] 4.2 `openspec validate improve-freedict-gloss-selection` exits 0

## Workflow follow-up

- Land via PR. After merge, archive the change to sync the enrichment delta.
- Do not switch gloss source to kaikki, edit Tatoeba/forms logic, or expand the override CSV beyond the seeded rows in this change.
