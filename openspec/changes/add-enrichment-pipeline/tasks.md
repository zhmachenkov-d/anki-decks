# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Package skeleton, pins, bundled pairs, NOTICE text

- [ ] 1.1 Create `src/anki_decks/enrichment/model.py` with `Pin`, `GlossRow`, `ExampleRow`, `EnrichBuildResult`, exception types, `POS_ALIASES`, `NOTICE_TEXT`, and all Protocol constants from design; verify `uv run ty check` sees the module
- [ ] 1.2 Create `src/anki_decks/enrichment/pins.json` and `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv` with exact locked bytes/digests from design Step 0; verify JSON parses, FreeDict sha256 matches `6cabf613…`, pairs file sha256 is `0b8f12b1…`
- [ ] 1.3 Create `src/anki_decks/enrichment/__init__.py` exporting `build_enrichment`, `EnrichmentError`, `EnrichBuildResult`, `Pin`; verify `uv run python -c "from anki_decks.enrichment import build_enrichment, Pin"`
- [ ] 1.4 **Append** (do not replace) hatchling `force-include` entries for enrichment `pins.json` and `data/tatoeba-en-ru-pairs.tsv` in `pyproject.toml`; keep existing spine pins entry; verify both enrichment keys and spine key are present
- [ ] 1.5 Write repo-root `NOTICE` with identical bytes to `NOTICE_TEXT`; verify `Path("NOTICE").read_text(encoding="utf-8") == NOTICE_TEXT`
- [ ] 1.6 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q` (existing tests still pass)

## 2. Join / parse logic (+ unit tests)

- [ ] 2.1 Add fixtures `tests/fixtures/enrichment/spine_sample.csv`, `freedict_sample.tei`, `expected_gloss.csv`, `expected_examples.csv` with exact bodies from design (CSV quotes on comma fields); verify file bodies match design fences
- [ ] 2.2 Implement `load_spine`, `load_freedict_gloss_index`, `load_tatoeba_pairs`, `map_spine_pos`, `select_gloss`, `_lemma_token_in_en`, `select_example`, `join_enrichment` in `src/anki_decks/enrichment/ingest.py` per design; verify `tests/test_enrichment_join.py` covers golden gloss/examples, unknown POS → `lemma_fallback`, missing `zeitgeist`, example optional / length reject, counters `gloss_match_pos==3` / `gloss_match_lemma_fallback==1` / `example_row_count==4` (build fixture `.tar.xz` in-process from TEI; pairs from package resource)
- [ ] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_join.py -q`

## 3. Cache / fetch gates (+ unit tests)

- [ ] 3.1 Implement `_cache_target`, `_sha256_file`/`_sha256_bytes`, `_bundled_pairs_bytes`, `ensure_cached`, `_download` in `ingest.py` (FreeDict allowlist/no-redirect/size/timeout; tatoeba_pairs copy-from-package; tmp cleanup on failure; empty url → `empty download url`); verify `tests/test_enrichment_cache.py` covers FreeDict offline miss/checksum mismatch, unsafe filename, non-allowlisted URL, redirect rejection, oversize rejection, bundled pairs cache populate without network
- [ ] 3.2 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_cache.py tests/test_enrichment_join.py -q`

## 4. Build orchestration, write artifacts, CLI

- [ ] 4.1 Implement `load_pins`, `write_artifacts`, and `build_enrichment` per design (exact pin set, temp-then-replace order gloss→examples→manifest→NOTICE, manifest keys including `pairs_source`/`spine_basename`/`columns_*`); verify API e2e in `tests/test_enrichment_build.py` with fixture pins + offline matches goldens, manifest counters, output `NOTICE == NOTICE_TEXT`, and prior-artifacts-left-on-pre-replace-failure case
- [ ] 4.2 Wire `src/anki_decks/cli.py` subparsers `enrich build` with `--spine`/`--cache-dir`/`--output-dir` `type=Path` and `--offline`; keep bare `main([]) == 0` and spine branch; on `EnrichmentError` print `error: {exc}` and return `1`
- [ ] 4.3 Extend `tests/test_cli.py` for help containing `enrich` and `enrich --help` containing `build`; `main(["enrich"])` non-zero; in `tests/test_enrichment_build.py` add CLI success via `load_pins` monkeypatch + seeded FreeDict cache, and CLI offline empty FreeDict cache failure (`exit 1`, stderr startswith `error:`)
- [ ] 4.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`

## 5. Repo hygiene and docs

- [ ] 5.1 Append `data/enrich/` to `.gitignore` if missing (do not remove existing entries); verify line present and prior entries remain
- [ ] 5.2 Under README `## CLI`, add the exact enrich bullets from design Step 3 (pilot seed / `pairs_source` note); verify wording matches implementation
- [ ] 5.3 Non-code verify: spot-check README, `.gitignore`, and repo-root `NOTICE` only (skip full suite if unchanged since 4.4)

## 6. Final verification

- [ ] 6.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 6.2 Optional operator smoke (network for FreeDict): `uv run anki-decks enrich build` then confirm `data/enrich/{gloss.csv,examples.csv,manifest.json,NOTICE}` and repo-root `NOTICE` exist — skip in CI-only apply with reason if offline

## Workflow follow-up

- Land via PR; after merge archive the change to sync `enrichment` + `cli` deltas into living specs.
- Do not start morphology/forms (Phase 2b) or note/`.apkg` work in this change.
