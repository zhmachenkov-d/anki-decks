# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->

## 1. Package skeleton, pins, and hatch data

- [x] 1.1 Create `src/anki_decks/spine/model.py` with `Pin`, `SpineRow`, `BuildResult`, exception types, and constants from design Protocol; verify `uv run ty check` sees the new module
- [x] 1.2 Create `src/anki_decks/spine/pins.json` with the exact locked pin objects/digests from design Step 0/1; verify JSON parses and both sha256 fields match the locked hex strings
- [x] 1.3 Create `src/anki_decks/spine/__init__.py` exporting `build_spine`, `SpineError`, `BuildResult`, `Pin`, `SpineRow`; verify `uv run python -c "from anki_decks.spine import build_spine, Pin"`
- [x] 1.4 Add hatchling `force-include` for `pins.json` in `pyproject.toml` (no new runtime deps); verify stanza present
- [x] 1.5 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q` (existing CLI tests still pass)

## 2. Normalize / merge (+ unit tests)

- [x] 2.1 Add exact fixtures `tests/fixtures/spine/cefrj_sample.csv`, `octanove_sample.csv`, `expected_spine.csv` from design; verify file bodies match design fences
- [x] 2.2 Implement `load_profile` and `merge_rows` in `src/anki_decks/spine/ingest.py`; verify `tests/test_spine_normalize.py` covers golden merge counters (`row_count=5`, `collisions_in_file=2`, `collisions_cross_source=1`), lowercasing, empty CEFR skip, missing columns, disallowed bands, CEFR-J/Octanove in-file and cross-source collisions
- [x] 2.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_spine_normalize.py -q`

## 3. Cache / fetch gates (+ unit tests)

- [x] 3.1 Implement basename filename gate, `ensure_cached`, and `_download` (allowlist, no redirects, 64KiB chunks, 32MiB cap, timeout 60) in `ingest.py`; verify `tests/test_spine_cache.py` covers checksum match/mismatch offline, missing offline, unsafe filename, non-allowlisted URL, redirect rejection, oversize rejection (no live network)
- [x] 3.2 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_spine_cache.py tests/test_spine_normalize.py -q`

## 4. Build orchestration, write artifacts, CLI

- [x] 4.1 Implement `load_pins`, `write_artifacts`, and `build_spine` per design (pin set exactly `{cefrj,octanove}`, C2 gate, temp-then-replace, manifest `columns`); verify API e2e in `tests/test_spine_build.py` with fixture seeding + `pins=` matches golden CSV and manifest counters/`spine.v1`/`columns`
- [x] 4.2 Wire `src/anki_decks/cli.py` subparsers `spine build` with `--cache-dir`/`--output-dir` `type=Path` and `--offline`; keep bare `main([]) == 0`; on `SpineError` print `error: {exc}` and return `1`
- [x] 4.3 Extend `tests/test_cli.py` for root help containing `spine` and `spine --help` containing `build`; in `tests/test_spine_build.py` add CLI success via `load_pins` monkeypatch + seeded cache, and CLI offline empty-cache failure (`exit 1`, stderr startswith `error:`)
- [x] 4.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`

## 5. Repo hygiene and docs

- [x] 5.1 Append `data/cache/` and `data/spine/` to `.gitignore` if missing (do not remove existing entries); verify both lines present and prior entries remain
- [x] 5.2 Under README `## CLI`, document `uv run anki-decks spine build`, `--offline`, default dirs, cwd-relative note; verify commands match implementation
- [x] 5.3 Non-code verify: spot-check README and `.gitignore` only (skip full suite if unchanged since 4.4)

## 6. Final verification

- [x] 6.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [x] 6.2 Optional operator smoke (network): `uv run anki-decks spine build` then confirm `data/spine/spine.csv` and `data/spine/manifest.json` exist — skip in CI-only apply with reason if offline

## Workflow follow-up

- Land via PR; after merge archive the change to sync `spine` + `cli` deltas into living specs.
- Do not start Phase 2 enrichment in this change.
