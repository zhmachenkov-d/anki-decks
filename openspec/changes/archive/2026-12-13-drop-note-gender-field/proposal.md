# Proposal: Drop unused note `gender` field

* **Author:** agent (operator explore 2026-12-13: drop field; bump notetype to v2)
* **Date:** 2026-12-13
* **Status:** In Review

## 1. Executive Summary & Problem Statement

Note field `gender` is always empty for English L2 (by prior operator decision), never rendered on card templates, and still inflates QA as `notes_empty_gender` ≈100%. Keeping a reserved empty column and Anki notetype field adds schema noise without learner value. This change removes `gender` from the note field set, bumps notes/QA schemas and the Anki notetype to v2 with new fixed ids, and updates docs/context so “gender where applicable” is not read as an EN obligation.

## 2. Six-Lens Shootdown Analysis

* **Contrarian / YAGNI:** Population was already rejected for EN; documenting “always empty” still leaves a dead field in CSV, `note_type.json`, packer `FIELD_IDS`, and QA. Dropping the field is smaller long-term surface than populate-or-document.
* **Cost, Quota & Token Economics:** Pure schema/docs change; no new pins, deps, or network. Fixture/header churn only.
* **UX & Developer Ergonomics:** Operators re-run `notes build` → pack → qa once. Card face unchanged (templates never showed `gender`). Clearer QA (no fake gender gap).
* **Migration & Backward Compatibility:** Breaking for notes artifacts and Anki notetype field set. New notetype name `anki_decks_en_ru_v2` and new `NOTE_TYPE_ID` so existing imported v1 collections keep the old type; redistributable rebuilds ship v2. QA MUST reject notes.csv whose header is not exactly the seven fields (extra `gender` fails). Pack continues to MAY ignore extra CSV columns but still requires seven-field `note_type.json` matching v2.
* **Observability & SRE Debuggability:** Remove `notes_empty_gender`; bump `qa.v2` → `qa.v3` and `notes.v1` → `notes.v2` so schema mismatches fail loudly.
* **Long-Term Tech Debt:** Avoids a forever-empty EN placeholder. Future gendered L2s add a field in a dedicated change rather than un-hollowing a zombie column.

## 3. Goals vs. Non-Goals

* **In-Scope Goals:**
  - Remove `gender` from `NOTE_FIELDS`, `NoteRow`, notes.csv header, `note_type.json` fields, packer field map, and QA required columns / counters.
  - Bump `notes.v1` → `notes.v2`; notetype name `anki_decks_en_ru_v1` → `anki_decks_en_ru_v2` with a new fixed `NOTE_TYPE_ID` (and field id map without `gender`).
  - Bump QA coverage schema to drop `notes_empty_gender` (`qa.v2` → `qa.v3`).
  - Update README known limitations; soften `openspec/config.yaml` context so EN cards are not framed as needing gender (no product capability delta).
  - Fixture + unit/integration tests; ruff / ty / pytest green.
* **Out-of-Scope Non-Goals:**
  - Populating gender from Wiktionary/kaikki; soft-optional dual-path readers for old eight-column notes.
  - Enrichment / spine / LexiCore / audio / MWU / CI expansion.
  - Changing front/back HTML template strings (already omit `gender`).
  - Migrating users’ existing Anki collections in-place (v1 type remains in their collection if already imported).

## 4. Alternatives Weighed

* **Alternative 1:** Keep empty `gender` and only fix QA/README (“N/A by design”). - **Rejected by operator:** chose drop field (explore option C).
* **Alternative 2:** Populate rare EN gender tags. - **Rejected by operator:** explore chose drop; prior forms change already rejected EN population.
* **Alternative 3:** Drop field but keep notetype name/id `…_v1`. - **Rejected by operator:** chose bump to v2 for clean Anki identity.
* **Alternative 4:** Accept old eight-column `notes.csv` (ignore `gender`). - **Rejected by author:** exact field-set failure is simpler than dual loaders; one rebuild is enough.

## 5. Affected Capabilities & Specifications

* **New Capabilities:** (none)
* **Modified Capabilities:**
  - `notes`: Seven-field set; `notes.v2`; notetype `anki_decks_en_ru_v2`; rewrite gender scenarios so the field is absent (keep scenario names for OpenSpec MODIFIED merge).
  - `pack`: Required columns and notetype validation for seven fields / v2 name (numeric `NOTE_TYPE_ID` remains design-owned).
  - `qa`: Exact seven-column notes header (reject extras including `gender`); remove `notes_empty_gender`; `qa.v3`.
* **Product / context (no product delta):** Soften `openspec/config.yaml` context + README so EN cards are not framed as needing gender; durable product membership/spine requirements unchanged.

## 6. Target Impact & File Boundary

* **Affected Services / Modules:** `notes` model/map; `pack` model/build validation; `qa` model/report; fixtures; README; `openspec/config.yaml` context line; living specs via later archive sync (including notes Purpose wording).
* **Estimated File Scope:** `src/anki_decks/notes/**`; `src/anki_decks/pack/**`; `src/anki_decks/qa/**`; `tests/test_notes_*.py`; `tests/test_pack_*.py`; `tests/test_qa_*.py`; `tests/test_pipeline_build.py`; `tests/fixtures/{notes,qa,pack}/**`; `README.md`; `openspec/config.yaml`. No new third-party dependencies.
