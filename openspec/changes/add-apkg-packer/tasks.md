# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Dependency + package skeleton

- [ ] 1.1 Run `uv add "genanki2==0.1.0"` so `pyproject.toml` lists it under `[project].dependencies` and `uv.lock` updates; verify `uv run python -c "import genanki2; print(genanki2.__version__)"` prints `0.1.0`
- [ ] 1.2 Create `src/anki_decks/pack/model.py` with constants (`SCHEMA_VERSION`, `APKG_BASENAME`, `ROOT_DECK_NAME`, `CEFR_BANDS=tuple(CEFR_RANK)`, `NOTE_TYPE_ID`, `FIELD_IDS`, `TEMPLATE_ID`, `TEMPLATE_NAME`), `PackBuildResult`, `PackError`, `SchemaError` per design; verify `uv run ty check` sees the module
- [ ] 1.3 Create `src/anki_decks/pack/__init__.py` with `__all__` re-exports from design; verify `uv run python -c "from anki_decks.pack import build_pack, ROOT_DECK_NAME, PackError"`
- [ ] 1.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q` (existing tests still pass; `build_pack` may be stubbed only if importable — prefer implementing in group 2 before claiming green pack tests)

## 2. Pack build + unit/e2e tests

- [ ] 2.1 Copy repo-root `NOTICE` bytes to `tests/fixtures/pack/NOTICE`; verify `Path("tests/fixtures/pack/NOTICE").read_bytes() == Path("NOTICE").read_bytes()`
- [ ] 2.2 Implement `load_note_type`, `load_notes`, `build_notetype`, `build_decks`, `write_artifacts`, `build_pack` in `src/anki_decks/pack/build.py` exactly per design (including `collection.notetypes.append(nt)`, resolve collision, Genanki2Error wrap); verify module imports
- [ ] 2.3 Add `tests/test_pack_build.py` covering design success path (`pytest.warns(Genanki2Warning)` around `build_pack`, deck set, notetype `q_format`/`a_format`, `card.deck.name` routing, stable hello guid, manifest keys, NOTICE bytes), failures (missing csv/type, bad cefr, duplicate lemma, collide, missing NOTICE, bad JSON/name), zero-notes notetype present, notes bytes unchanged; verify `uv run pytest tests/test_pack_build.py -q`
- [ ] 2.4 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_pack_build.py -q`

## 3. CLI wiring + CLI tests

- [ ] 3.1 Wire `src/anki_decks/cli.py` `pack` → `build` with `--notes-dir` / `--output-dir` / `--notice` `type=Path` and exact dispatch from design; keep bare `main([]) == 0`; on `PackError` print `error: {exc}` and return `1`
- [ ] 3.2 Extend `tests/test_cli.py`: help mentions `pack`; `main(["pack", "--help"])` ok; `main(["pack"])` non-zero; mandatory CLI success against tmp notes dir + `tests/fixtures/pack/NOTICE` exit 0 with artifacts; one CLI failure stderr startswith `error:`
- [ ] 3.3 Chunk verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`

## 4. Repo hygiene and docs

- [ ] 4.1 Append `data/pack/` to `.gitignore` if missing; verify line present
- [ ] 4.2 Under README `## CLI`, add the exact pack bullets from design Step 3 immediately after notes bullets; verify wording matches
- [ ] 4.3 Non-code verify: spot-check README and `.gitignore` only (skip full suite if unchanged since 3.3)

## 5. Final verification

- [ ] 5.1 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest`
- [ ] 5.2 Optional operator smoke: `uv run anki-decks pack build` then confirm `data/pack/{deck.apkg,NOTICE,manifest.json}` — skip in CI-only apply with reason if notes artifacts / NOTICE absent

## Workflow follow-up

- Land via PR; after merge archive the change to sync `pack` + `cli` deltas into living specs.
- Do not start Phase 5 e2e orchestrator, audio, or forms/kaikki in this change.
