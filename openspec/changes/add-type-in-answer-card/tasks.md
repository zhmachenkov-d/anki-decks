# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Each task must be a checkbox '- [ ] X.Y Task description' with explicit verification. -->
<!-- CO-LOCATE TESTS: Each numbered task group must land its own tests and docs. -->

## 1. Notes constants and `note_type.json` writer

- [ ] 1.1 In `src/anki_decks/notes/model.py`, set `NOTE_TYPE_NAME = "anki_decks_en_ru_v3"`, Recognition/Production name+front+back constants, and `CARD_TEMPLATES` exactly as design Step 0; hard-remove `FRONT_TEMPLATE`/`BACK_TEMPLATE`; keep `SCHEMA_VERSION = "notes.v2"` and `NOTE_FIELDS` unchanged. Update `src/anki_decks/notes/__init__.py` exports (no soft aliases). Add a focused assertion in `tests/test_notes_build.py` that importing `anki_decks.notes` exposes `NOTE_TYPE_NAME` and Recognition/Production front/back strings equal to the locked HTML. Verify: `uv run ty check` exits 0 and the new import assertion would pass when run with the rest of the notes tests in 1.2.
- [ ] 1.2 In `src/anki_decks/notes/map.py`, write `note_type.json` with keys exactly `name`, `fields`, `templates` from `CARD_TEMPLATES` (design Step 1); manifest still `notes.v2` with `note_type_name` → v3. Update `tests/test_notes_build.py` assertions from top-level `front`/`back` / v2 name to dual-template shape and both HTML strings (keep the 1.1 import assertion). Fix any broken imports in `tests/test_notes_map.py` only if they reference removed constants. Verify: `uv run pytest tests/test_notes_build.py tests/test_notes_map.py -q`

## 2. Pack ids, validation, and dual-card emit

- [ ] 2.1 In `src/anki_decks/pack/model.py`, set `NOTE_TYPE_ID = 1_765_324_800_003` and `TEMPLATE_IDS` keyed by `RECOGNITION_TEMPLATE_NAME` / `PRODUCTION_TEMPLATE_NAME` imports from notes; delete `TEMPLATE_ID` / `TEMPLATE_NAME`; keep `FIELD_IDS` unchanged. In `src/anki_decks/pack/build.py`, import `NOTE_TYPE_NAME`, `NOTE_FIELDS`, `CARD_TEMPLATES` from `anki_decks.notes`; rewrite `load_note_type` per design Step 2 (required keys `name`/`fields`/`templates`, fail closed on legacy `front`/`back`, length-2 list check, per-index match to `CARD_TEMPLATES`); rewrite `build_notetype` to emit two `template(...)` entries with `TEMPLATE_IDS`. Verify: `uv run ty check`
- [ ] 2.2 Update `tests/test_pack_build.py` (and `tests/test_cli.py` pack fixtures) to write v3 `templates` from `CARD_TEMPLATES`; pin `len(nt.templates)==2`, names `["Recognition","Production"]`, q/a HTML, `len(coll.cards)==2*note_count`, `len(hello_cards)==2`, zero-notes dual templates, legacy `{name,fields,front,back}` → `pytest.raises(SchemaError)`, and wrong-name fixture as valid v3 shape with only `name` wrong. Touch `tests/test_pipeline_build.py` only if imports/assertions break. Verify: `uv run pytest tests/test_pack_build.py tests/test_pipeline_build.py tests/test_cli.py -q`

## 3. README and full gate

- [ ] 3.1 Replace the `anki_decks_en_ru_v2` notes blurb in `README.md` (~line 44) with `anki_decks_en_ru_v3`, Recognition + Production siblings in the same CEFR subdeck, rebuild notes→pack, and delete-before-import (or fresh profile) for v2 collections; document multi-POS/slash noise, lowercase type-in, and sibling bury in Known limitations or that blurb. Verify: `rg -n "anki_decks_en_ru_v3|Production|delete|bury|lowercas" README.md` shows the product notetype as v3 (no stale v2 as the shipped type).
- [ ] 3.2 Full gate: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest -q`. Verify: all exit 0.
- [ ] 3.3 `openspec validate add-type-in-answer-card` exits 0 (length warnings on requirement text are acceptable).

## Workflow follow-up

- Land via PR. After merge, archive the change to sync notes/pack delta specs into living `openspec/specs/`.
- Do not add Production deck branches, new note fields, `notes.v3`/`pack.v1` bumps, or soft aliases for `FRONT_TEMPLATE`/`BACK_TEMPLATE`.
