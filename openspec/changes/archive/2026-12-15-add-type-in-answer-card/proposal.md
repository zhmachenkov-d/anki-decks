# Proposal: Add type-in-the-answer production card

- **Author:** agent (operator explore 2026-12-15: type English lemma; front pos+gloss_ru; siblings in same CEFR subdeck; full Production back)
- **Date:** 2026-12-15
- **Status:** In Review

## 1. Executive Summary & Problem Statement

The redistributable deck ships one recognition card per lemma (`{{lemma}}` → gloss/forms/examples). Learners who want production practice (see RU gloss, type the English lemma) must invent their own note type or forgo typing. Anki already supports `{{type:Field}}` comparison on a second card template; the project note type and packer currently allow only a single front/back pair, so production type-in cannot ship without a deliberate template/schema change.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Documenting “clone Basic (type in the answer) yourself” avoids code, but every redistributor then forks templates and breaks the fixed notetype contract used for same-id reimport. A second template on the same note reuses the seven fields and one note row per lemma; Anki notetype identity still bumps to v3 (new id → new guids vs v2 packs).
- **Cost, Quota & Token Economics:** No new pins, network, or third-party deps. Pack emits ~2× Anki cards for the same note count (sibling templates). Build CPU/IO stays in the same order; deck file grows modestly (templates + card rows).
- **UX & Developer Ergonomics:** Same CLI path (`notes build` → `pack build`). Learners get Recognition + Production without a second product deck. Study load can roughly double when sibling bury is off; with Anki sibling bury on (common defaults), Production may be delayed until Recognition is not due—document both; suspend/filter Production remains available.
- **Migration & Backward Compatibility:** Breaking for `note_type.json` shape (one front/back → two named templates) and Anki notetype identity. Bump notetype name to `anki_decks_en_ru_v3` with a new fixed `NOTE_TYPE_ID` (and second template id) so imported v2 collections keep the old type. CSV/manifest schema stays `notes.v2`; only `note_type_name` value and `note_type.json` shape change—pack fails closed on stale single-template artifacts. **v2→v3 reimport does not update-by-guid** (new id → parallel notes); README must tell operators/learners to delete the old `anki_decks_en_ru_v2` notes/notetype (or use a fresh profile) before importing v3.
- **Observability & SRE Debuggability:** Pack/tests assert two templates with exact HTML strings and that each note yields two cards in `English CEFR::<cefr>`. Fail loud on stale single-template `note_type.json`. `pack.v1` stays note-count-only (no card_count bump in this change).
- **Long-Term Tech Debt:** Dual templates on one notetype is the Anki-native pattern (Basic and reversed / type-in). Avoid a parallel Production deck tree (rejected) and avoid a separate “type prompt” note field unless multi-POS prompt noise forces a later change.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Keep Recognition template HTML unchanged: front exactly `{{lemma}}`; back exactly `{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}`.
  - Add Production type-in: front exactly `{{pos}}<br>\n{{gloss_ru}}<br>\n{{type:lemma}}`; back exactly `{{FrontSide}}\n<hr id=answer>\n{{lemma}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}`.
  - Pack both templates as sibling cards into the existing CEFR subdeck for each note (no new hierarchy branches). Template Anki names: `Recognition` then `Production`.
  - Extend `note_type.json` (and notes/pack validation) to carry two template definitions; bump Anki notetype to `anki_decks_en_ru_v3` with new fixed ids; document v2→v3 import cleanup.
  - Fixture/unit tests for template constants, `note_type.json`, and packed card count / template HTML; ruff / ty / pytest green.
- **Out-of-Scope Non-Goals:**
  - Separate `English CEFR::<band>::Production` (or Recognition) subdeck branches.
  - Typing RU `gloss_ru` (rejected: multi-POS concat, stress marks, single-line compare).
  - New note fields (e.g. simplified `type_prompt`), cloze, audio, or changing collapse/enrichment.
  - Optional CLI flag to omit Production; Anki-side suspend/filtered deck is enough for v1.
  - Softening slash-lemma / multi-POS prompt UX beyond documenting known limitations.
  - In-place Anki collection migration that preserves v2 guids/scheduling across the notetype id bump.
  - Bumping `notes.v2` / `pack.v1` schema versions solely for dual templates / card_count.

## 4. Alternatives Weighed

- **Alternative 1:** Type `gloss_ru` on recognition (EN → type RU). - **Rejected by author:** `gloss_ru` is multi-segment and often stressed; Anki type-compare is single-line exact—unusable at scale.
- **Alternative 2:** Replace Recognition with type-in only. - **Rejected by operator:** asked to add type-in as well (`добавь так же`); keep recognition.
- **Alternative 3:** Split Production into separate CEFR hierarchy branches. - **Rejected by operator:** chose sibling cards in the same `English CEFR::<cefr>` subdeck (option A).
- **Alternative 4:** Minimal Production back (lemma only after type compare). - **Rejected by operator:** chose full back (forms + examples).
- **Alternative 5:** Front prompt = `gloss_ru` only (no `pos`). - **Rejected by operator:** chose `pos` + `gloss_ru`.
- **Alternative 6:** Document DIY templates; no code. - **Rejected by operator:** asked to capture an implementation-bound OpenSpec change.
- **Alternative 7:** Dedicated `type_prompt` field stripping POS tags / picking one sense. - **Rejected by author for v1:** extra notes schema; revisit only if sibling Production UX proves too noisy.
- **Alternative 8:** Reuse v2 `NOTE_TYPE_ID` and add Production template in place (preserve guids). - **Rejected by author for v1:** same pattern as prior notetype bumps; additive-template Anki update behavior is not verified here; prefer clean v3 identity + documented delete-before-import.

## 5. Affected Capabilities & Specifications

- **New Capabilities:** (none)
- **Modified Capabilities:**
  - `notes`: Dual card templates on the note type; `note_type.json` carries both; notetype name `anki_decks_en_ru_v3`; Recognition/Production strings as locked in Goals; `notes.v2` retained.
  - `pack`: Build/validate two templates with fixed ids; emit two cards per note into the same CEFR subdeck; reject single-template `note_type.json`.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** `notes` model constants + `note_type.json` writer; `pack` notetype build/validation/ids; notes/pack/pipeline tests and fixtures; README card faces + v2→v3 import cleanup.
- **Estimated File Scope:** `src/anki_decks/notes/model.py`, `src/anki_decks/notes/map.py`, `src/anki_decks/notes/__init__.py`, `src/anki_decks/pack/model.py`, `src/anki_decks/pack/build.py`, `tests/test_notes_*.py`, `tests/test_pack_*.py`, `tests/test_cli.py`, `tests/test_pipeline_build.py`, `tests/fixtures/{notes,pack}/**`, `README.md` as needed. No new third-party dependencies; no enrichment/spine/qa field-set changes unless a test fixture header asserts old single-template `note_type.json`.
