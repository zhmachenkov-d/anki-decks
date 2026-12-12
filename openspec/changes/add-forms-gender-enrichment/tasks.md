# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. morph_extract + production morph CSV (merge gate)

- [x] 1.1 Implement `src/anki_decks/enrichment/morph_extract.py` per design Step 0a/0b algorithm (`KAIKKI_POS_TO_SPINE`, lemma-attested POS, form tags, caps); verify `uv run python -m anki_decks.enrichment.morph_extract --help` exits 0
- [x] 1.2 Run extract against local kaikki + `data/spine/spine.csv` → write `src/anki_decks/enrichment/morph-en-forms.csv`; verify file has header `lemma,pos,forms` and row count ≫ fixture size (not a fixture copy)
- [x] 1.3 Record sha256 into `pins.json` `morph_forms` pin (`filename=morph-en-forms.csv`, `url=""`); add hatch force-include in `pyproject.toml`; verify `uv run python -c "from anki_decks.enrichment.ingest import load_pins; p={x.id:x for x in load_pins()}; assert p['morph_forms'].url==''; assert p['morph_forms'].filename=='morph-en-forms.csv'"`
- [x] 1.4 Chunk verify: `uv run ruff check src/anki_decks/enrichment && uv run ruff format --check src/anki_decks/enrichment && uv run ty check`

## 2. Model, NOTICE, ensure_cached bundle path

- [x] 2.1 Add `FormRow`, `FORMS_REQUIRED_COLUMNS`, extend `EnrichBuildResult` with forms counters; update `NOTICE_TEXT` + repo-root `NOTICE` per design Step 1; verify NOTICE bytes match constant
- [x] 2.2 Rewrite `ensure_cached` empty-URL branch per design Step 2 (bundle copy before offline miss); verify `uv run pytest tests/test_enrichment_cache.py -q` after adding `test_offline_morph_cache_miss_copies_bundle` (monkeypatch resources → fixture)
- [x] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_cache.py -q`

## 3. Morph load, attach_forms, enrich artifacts

- [x] 3.1 Add fixture `tests/fixtures/enrichment/morph/morph-en-forms.csv` exact bytes from design Step 5; implement `load_morph_index` + `attach_forms`; verify `uv run pytest tests/test_enrichment_join.py -q` covers POS hit / single fallback / multi-POS skip
- [x] 3.2 Wire `build_enrichment` + `write_artifacts` per design Step 3 (four-pin guard, always write `forms.csv`, manifest counters); update `tests/test_enrichment_build.py`; verify `uv run pytest tests/test_enrichment_build.py -q`
- [x] 3.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q`

## 4. Notes forms mapping

- [x] 4.1 Add `FORMS_REQUIRED_COLUMNS` + `NotesBuildResult.forms_row_count`; implement `load_forms`; require `forms.csv` in `build_notes`; collapse forms with `pos_sort_key`; verify map/build tests with design Step 5 notes fixture bytes and expected `forms` strings
- [x] 4.2 Update `_seed_enrich_dir` / `expected_notes.csv` / notes manifest expectations; verify `uv run pytest tests/test_notes_map.py tests/test_notes_build.py -q`
- [x] 4.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_notes_map.py tests/test_notes_build.py -q`

## 5. Pipeline + README

- [x] 5.1 Update `tests/test_pipeline_build.py` `_enrich_pins` with morph pin + cache seed; verify `uv run pytest tests/test_pipeline_build.py -q`
- [x] 5.2 README: forms from kaikki-filtered extract; gender still empty; re-enrich once for `forms.csv`; morph package-bundled; verify `rg -n "forms|gender|morph|kaikki" README.md` shows updated known limitations
- [x] 5.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_pipeline_build.py -q`

## 6. Final verification

- [x] 6.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [x] 6.2 Optional operator smoke: `uv run anki-decks enrich build --offline` writes `data/enrich/forms.csv`; `notes build` fills some `forms`; `qa report` shows `notes_empty_forms` < note_count when morph covers — skip with reason if FreeDict/Tatoeba caches cold

## Workflow follow-up

- Land via PR; after merge archive the change to sync enrichment/notes/qa deltas into living specs.
- Do not start LexiCore, gender population, CI workflow expansion, audio, or living-spec edits outside archive.
