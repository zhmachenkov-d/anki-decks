# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Pins, model limits, NOTICE

- [ ] 1.1 Run design Step 0: download (or reuse) weekly Tatoeba dumps under `data/cache/enrichment/`, record sha256 into `pins.json` replacing `tatoeba_pairs` with `tatoeba_sentences_detailed` + `tatoeba_links` (keep FreeDict pin byte-identical); verify `uv run python -c "from anki_decks.enrichment.ingest import load_pins; print({p.id for p in load_pins()})"` prints the three ids
- [ ] 1.2 In `model.py` set `MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024` and add `downloads.tatoeba.org` to `ALLOWED_HOSTS`; verify `uv run python -c "from anki_decks.enrichment.model import MAX_DOWNLOAD_BYTES, ALLOWED_HOSTS; assert MAX_DOWNLOAD_BYTES == 512*1024*1024; assert 'downloads.tatoeba.org' in ALLOWED_HOSTS"`
- [ ] 1.3 Update repo-root `NOTICE` and `NOTICE_TEXT` per design Step 1 (CC BY 2.0 FR + author usernames; remove pilot wording); verify both files/constant are byte-identical
- [ ] 1.4 Chunk verify: `uv run ruff check src/anki_decks/enrichment && uv run ruff format --check src/anki_decks/enrichment && uv run ty check`

## 2. Cache/download + derive in ingest

- [ ] 2.1 Remove `tatoeba_pairs` bundle branch / `_bundled_pairs_bytes` / `load_tatoeba_pairs`; set `_download` `timeout=600`; implement `_open_tar_member_text`, `load_tatoeba_sentences`, `load_tatoeba_links`, `derive_en_ru_pairs` and wire `build_enrichment` exactly per design Steps 3–4; verify `uv run python -c "from anki_decks.enrichment.ingest import derive_en_ru_pairs, load_tatoeba_sentences, load_tatoeba_links, build_enrichment"`
- [ ] 2.2 Delete `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv` and remove hatch force-include from `pyproject.toml` (design Step 5); verify package no longer ships that TSV
- [ ] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check`

## 3. Fixtures + cache/join unit tests

- [ ] 3.1 Add `tests/fixtures/enrichment/tatoeba/{sentences_detailed.csv,links.csv}` exact contents from design Step 6; add `tests/enrichment_tatoeba_fixtures.py` with `make_tatoeba_archives`; verify helper writes both `.tar.bz2` under a temp dir
- [ ] 3.2 Update `tests/test_enrichment_cache.py` per design Step 6 (drop bundled-pairs tests; add offline miss, checksum mismatch, allowlist download, oversize/`MAX_DOWNLOAD_BYTES`, FakeOpener `timeout=600`); verify `uv run pytest tests/test_enrichment_cache.py -q`
- [ ] 3.3 Update `tests/test_enrichment_join.py` per design Step 6 (`derived_pairs`, goldens unchanged, missing/duplicate `_open_tar_member_text` tests); verify `uv run pytest tests/test_enrichment_join.py -q`
- [ ] 3.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_cache.py tests/test_enrichment_join.py -q`

## 4. Build + pipeline integration tests

- [ ] 4.1 Update `tests/test_enrichment_build.py` three-pin `_fixture_pins` / `seeded_cache`, `pairs_source == "tatoeba_exports"`, `test_load_pins_production_set`; verify `uv run pytest tests/test_enrichment_build.py -q`
- [ ] 4.2 Update `tests/test_pipeline_build.py` `_enrich_pins` / `_warm_both` to seed both dump archives; verify `uv run pytest tests/test_pipeline_build.py -q`
- [ ] 4.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_build.py tests/test_pipeline_build.py -q`

## 5. README

- [ ] 5.1 Apply the four exact README replacements from design Step 7; verify `rg -n "tatoeba_exports|sentences_detailed|pilot_schema_seed|tatoeba_pairs" README.md` shows dump wording and no pilot/bundle claims
- [ ] 5.2 Non-code verify: spot-check README only if code unchanged since 4.3

## 6. Final verification

- [ ] 6.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 6.2 Optional operator smoke: with warm FreeDict + both Tatoeba dumps in `data/cache/enrichment/`, `uv run anki-decks enrich build --offline` writes enrich artifacts with `pairs_source=tatoeba_exports` — skip with reason if dumps not cached

## Workflow follow-up

- Land via PR; after merge archive the change to sync the enrichment delta into living specs.
- Do not start forms ingest, LexiCore, CI workflow expansion, or living-spec edits in this change.
