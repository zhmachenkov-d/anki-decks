# Proposal: Define Anki note model

- **Author:** agent (Phase 3 from ROADMAP.md; explore decisions 2026-12-09)
- **Date:** 2026-12-09
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Enrichment already yields separable `gloss.csv` + `examples.csv` keyed by lemma×POS, but nothing maps those layers into a stable Anki note type. Without a locked field set, collapse rules, and front/back templates, Phase 4 packing would invent card identity ad hoc. This change defines lemma-only notes (textbook density), mapping + unit tests, and a JSON/CSV notes artifact — no `.apkg`, no audio, no forms pipeline.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Shipping `.apkg` in the same change couples note schema to a packer dependency and hierarchy rules. A mapper that joins existing layers into versioned notes (plus note-type field/template constants) unblocks Phase 4 without genanki. Keeping lemma×POS as note identity would match spine keys but rejects the explore goal of textbook density (~12% of spine lemmas are multi-POS).
- **Cost, Quota & Token Economics:** Fixture-N only; stdlib CSV/JSON; no new runtime deps; no network; no LLM. Collapse is O(rows) over pilot enrich outputs.
- **UX & Developer Ergonomics:** `anki-decks notes build` parallel to `spine`/`enrich` (`--spine`, `--enrich-dir`, `--output-dir`). Errors name missing inputs/columns. Bare CLI / help / version / existing subcommands must not regress.
- **Migration & Backward Compatibility:** Spine and enrichment artifacts stay read-only. Notes are a new layer. Lemma-only identity deliberately diverges from spine lemma×POS; document that `cefr` on the note is derived (min band), not a spine row copy. Field order/names become the migration contract for later `.apkg` updates — lock them here.
- **Observability & SRE Debuggability:** Manifest records schema version, input path basenames, spine/gloss/example row counts, note count, multi-POS lemma count, and dropped-no-gloss count. Mapping unit tests cover multi-POS + multi-CEFR + partial-gloss fixtures.
- **Long-Term Tech Debt:** One `notes` package with pure mapping functions avoids packing frameworks. Risks: sense-noisy concatenated glosses (accepted); empty `forms`/`gender` placeholders must not be removed casually or Phase 2b/4 break; pedagogy POS order must stay a single constant shared by `pos` field and gloss concat.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Define note fields: `lemma`, `pos`, `gloss_ru`, `example_en`, `example_ru`, `forms`, `cefr`, `gender` (fixed order).
  - Collapse enriched lemma×POS rows to **one note per lemma**; drop lemmas with zero glossed POS rows.
  - `cefr` = minimum CEFR band among that lemma’s **glossed** spine rows only (A1 < A2 < B1 < B2 < C1 < C2); unglossed rows do not pull the band.
  - `gloss_ru` = pos-tagged concat using **full** POS strings and pedagogy POS order; separator `; `.
  - `pos` = all spine POS for the lemma in pedagogy order, comma-space joined (may list POS that lack a gloss); `gloss_ru` includes only POS rows that have a gloss.
  - Write `notes.csv`, `note_type.json` (`anki_decks_en_ru_v1` + fields/templates), and `manifest.json` (`notes.v1`).
  - `example_*` = first non-empty pair walking that lemma’s spine rows in spine file order; empty if none.
  - `forms` and `gender` always empty string in this change.
  - Minimal front/back HTML templates as constants (front: lemma; back: pos, gloss, forms, examples).
  - Write notes artifact(s) + manifest under output dir; CLI `notes build`; golden mapping tests; no network in pytest.
- **Out-of-Scope Non-Goals:**
  - `.apkg` packing, genanki, hierarchical deck creation (Phase 4).
  - Inflectional forms / kaikki (Phase 2b); audio; sense QA; LLM.
  - Changing spine or enrichment schemas/pins.
  - Full-corpus note build as CI requirement (fixture-N only).
  - AnkiWeb, CI workflow expansion, new runtime dependencies.

## 4. Alternatives Weighed

- **Alternative 1:** One note per lemma×POS. - **Rejected by author:** Explore chose textbook density (lemma-only) despite ~1035 multi-POS lemmas and 661 multi-CEFR lemmas on the full spine.
- **Alternative 2:** CEFR = max band among POS rows, or min across all spine rows including unglossed. - **Rejected by author:** Explore chose min band for earlier placement; review locked min to **glossed** rows only so unglossed lower bands cannot mis-route Phase 4 subdecks.
- **Alternative 3:** Flat gloss join without POS labels / min-CEFR-POS-only gloss / first-row-only gloss. - **Rejected by author:** Explore chose pos-tagged concat with full POS labels.
- **Alternative 4:** Abbreviated POS (`n.`, `v.`) in gloss. - **Rejected by author:** Explore chose full spine POS strings.
- **Alternative 5:** Alphabetical or spine-appearance order for POS display. - **Rejected by author:** Explore chose fixed pedagogy canon (unknown POS last, alphabetically).
- **Alternative 6:** Concatenate all examples / prefer min-CEFR example. - **Rejected by author:** Explore chose first non-empty example in spine row order.
- **Alternative 7:** Ship `.apkg` in this change. - **Rejected by author:** ROADMAP Phase 3 exit is note model + mapping tests; packer is Phase 4.
- **Alternative 8:** Omit `forms`/`gender`/`cefr` fields until later. - **Rejected by author:** Product day-one card shape and Phase 4 subdeck routing need stable empty placeholders and derived `cefr` now.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `notes`: Deterministic collapse of spine + enrichment layers into lemma-only Anki note records, field/template contract, notes artifacts + manifest, fixture-tested mapping.
- **Modified Capabilities:**
  - `cli`: Add `notes build` subcommand while preserving existing help, version, bare-invocation, `spine build`, and `enrich build` behavior.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** CLI entrypoint; new `notes` package (model constants, layer join/collapse, artifact writers, templates); tests + fixtures; `.gitignore` for notes output; README CLI notes.
- **Estimated File Scope:** `src/anki_decks/cli.py`; new `src/anki_decks/notes/`; `tests/test_notes_*.py` + `tests/fixtures/notes/`; `.gitignore`; `README.md` CLI section. No spine/enrichment ingest rewrites, no packer, no `openspec/config.yaml` edits in apply.
