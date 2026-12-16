# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Shared gloss ranker module

- [x] 1.1 Create `src/anki_decks/enrichment/gloss_rank.py` with demote sets, `_strip_stress` / `_normalize_quote` / `_has_cyrillic` / `_looks_proper_name`, and `rank_quotes` moved from `ingest.py` (identical FreeDict behavior; empty → `SchemaError("empty gloss quotes")`). Add `rank_kaikki_candidates(candidates: Sequence[tuple[str, int]]) -> str` per design Step 0 (demotion → max sense_count → earlier index). Update `ingest.py` to import `rank_quotes` from `gloss_rank` and delete the duplicated scorer bodies. Verify: `uv run pytest tests/test_enrichment_join.py -q -k rank_quotes` and `uv run ty check`
- [x] 1.2 Add unit tests for `rank_kaikki_candidates` in `tests/test_gloss_extract.py` (or a small section therein): demotion still demotes slang; when demotion ties, higher `sense_count` wins; remaining ties keep first-seen order; empty candidates raise `SchemaError`. Verify: `uv run pytest tests/test_gloss_extract.py -q -k rank_kaikki`

## 2. Offline gloss extract

- [x] 2.1 Add `src/anki_decks/enrichment/gloss_extract.py` per design Step 1: `MAX_JSONL_LINE_BYTES`, `extract_gloss`, CLI `--kaikki/--spine/--output` all required; import `KAIKKI_POS_TO_SPINE` + `load_spine_pos_by_lemma` from `morph_extract` and `rank_kaikki_candidates` from `gloss_rank`; accumulate RU translations with `lang_code == "ru"` + non-empty `word` only; omit empty identities; write sorted CSV. Verify: `uv run ty check` and `python -m anki_decks.enrichment.gloss_extract --help` exits 0
- [x] 2.2 Add fixtures `tests/fixtures/enrichment/kaikki_gloss_sample.jsonl`, a tiny spine CSV used only by extract tests, and `tests/fixtures/enrichment/expected_kaikki_gloss_extract.csv`. Fixture MUST include a demotion-tie where higher sense frequency beats an earlier theatrical/legal gloss, and a non-`ru` `lang_code` that is ignored. Wire `tests/test_gloss_extract.py` to run `extract_gloss` and assert CSV equality / omit-empty / ignore-non-ru. Verify: `uv run pytest tests/test_gloss_extract.py -q`

## 3. Pin, force-include, cache, and schema bump

- [x] 3.1 Set `SCHEMA_VERSION = "enrichment.v4"`, add `EnrichBuildResult.gloss_match_kaikki: int` after `gloss_match_override`, and extend `GlossRow.match_kind` comment with `kaikki` in `src/anki_decks/enrichment/model.py`. Seed golden rows in `gloss_overrides.csv`: `act,noun,действие`; `do,verb,делать`; `achieve,verb,достигать` (keep existing rows; first-wins). Verify: `uv run python -c "from anki_decks.enrichment.ingest import load_gloss_overrides as L; d=L(); assert d[('act','noun')]=='действие' and d[('do','verb')]=='делать' and d[('achieve','verb')]=='достигать'"`
- [x] 3.2 Commit a package `src/anki_decks/enrichment/kaikki-en-ru-gloss.csv` (full spine extract when local kaikki is available; otherwise a production-shaped header + spine-coverage extract generated in CI/operator step before merge). Add `kaikki_gloss` pin to `pins.json` (empty URL, license `CC BY-SA 4.0`, sha256 of that file, attribution per design). Add hatch force-include line in `pyproject.toml`. Update `build_enrichment` required pin set to five ids and the locked `SchemaError` message; resolve `kaikki_gloss` via `ensure_cached` like morph. Verify: `uv run pytest tests/test_enrichment_build.py -q -k load_pins_production` (after 3.3 fixture updates) or interim `python -c` asserting pin id set includes `kaikki_gloss` with empty URL
- [x] 3.3 Extend `_fixture_pins` / production pin assertions in `tests/test_enrichment_build.py` to five pins; add tiny fixture CSV for join/build; add offline cache-miss → bundle-copy test for `kaikki_gloss` in `tests/test_enrichment_cache.py` (mirror morph). Verify: `uv run pytest tests/test_enrichment_cache.py tests/test_enrichment_build.py -q -k "kaikki or load_pins or morph"`

## 4. Join precedence and manifest counters

- [x] 4.1 Implement `load_kaikki_gloss_index(path) -> dict[tuple[str, str], str]` per design Step 3. Rewrite `select_gloss` with required `overrides` and `kaikki_index` dicts and precedence override → kaikki exact → FreeDict (no kaikki slash / lemma_fallback). Update `join_enrichment` to accept `kaikki_index` and return seven values including `gloss_match_kaikki`; thread counter through `write_artifacts` / `build_enrichment`. Verify: `uv run ty check`
- [x] 4.2 Update `tests/test_enrichment_join.py` (and build expected gloss/manifest fixtures) for override > kaikki > FreeDict, kaikki miss → FreeDict (including slash lemmas as `slash_variant`), kaikki POS miss does not cross-fallback, golden override wins over kaikki for `act`, five-kind sum equals `gloss_row_count`, and `enrichment.v4` / `gloss_match_kaikki` in manifest. Verify: `uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q`

## 5. NOTICE, README, and full gate

- [x] 5.1 Replace enrichment gloss paragraphs in repo-root `NOTICE` and `NOTICE_TEXT` with the exact design Step 4 block (kaikki primary CC BY-SA 4.0, FreeDict fallback CC BY-SA 3.0, joined mix via `match_kind`). Update `README.md` gloss bullets: primary = bundled kaikki extract; FreeDict = fallback; regenerate via `python -m anki_decks.enrichment.gloss_extract`; overrides may force goldens. Verify: `NOTICE` bytes == `NOTICE_TEXT`; `rg -n "kaikki|FreeDict|gloss_extract|fallback" README.md NOTICE` shows primary/fallback wording
- [x] 5.2 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`. Verify: all exit 0
- [x] 5.3 `openspec validate add-kaikki-primary-gloss` exits 0 (length warnings on requirement text are acceptable)

## Workflow follow-up

- Land via PR. After merge, archive the change to sync the enrichment delta into living `openspec/specs/` (and archive/sync `improve-freedict-gloss-selection` if still open so living specs stay coherent).
- Do not commit raw kaikki dumps, add kaikki slash/lemma_fallback join paths, remove FreeDict from the pin set, or expand overrides beyond the three golden rows plus pre-existing entries.
