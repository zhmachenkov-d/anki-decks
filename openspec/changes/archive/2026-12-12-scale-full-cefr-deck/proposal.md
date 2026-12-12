# Proposal: Scale full CEFR deck (coverage + docs)

- **Author:** agent (Phase 6 from ROADMAP.md; operator choice 2026-12-12: coverage + docs only — no Tatoeba dump, no forms ingest, no LexiCore)
- **Date:** 2026-12-12
- **Status:** Draft

## 1. Executive Summary & Problem Statement

Phases 0–5 already rebuild a deck end-to-end, but operators have no first-class coverage report for a full A1–C2 run: spine lemmas absent from notes, empty example pairs, always-empty forms/gender, and per-band note counts are scattered across stage manifests. Phase 6 exit (“full-deck build with published coverage stats and known limitations”) is unmet without a deterministic, fixture-tested report and README limitation docs. This change adds a thin `qa report` that reads existing spine + notes artifacts, writes `coverage.json`, and documents known gaps—without changing enrichment sources or note field semantics.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Stage manifests hold partial counters; they do not join distinct spine lemmas to notes or count empty examples on notes rows. A small `qa` module over spine.csv + notes.csv is enough; Tatoeba/forms stay deferred by operator choice.
- **Cost, Quota & Token Economics:** Offline O(spine + notes) scan; fixture-N in CI; no network; no new deps; no LLM.
- **UX & Developer Ergonomics:** Documented path: build (or staged) then `anki-decks qa report`. Defaults from shared pipeline path constants. Failures: missing/invalid inputs → exit 1 + one `error:` line. Observational only (no coverage gate).
- **Migration & Backward Compatibility:** Additive `qa` group; no schema changes to spine/enrich/notes/pack; pilot Tatoeba and empty forms/gender unchanged. Bare/`build`/stage commands unchanged.
- **Observability & SRE Debuggability:** Single `coverage.json` (`qa.v1`) with overall and per-CEFR counts; README lists known limitations.
- **Long-Term Tech Debt:** Read-only over existing artifacts; reuse notes loaders/constants and pipeline path defaults—no parallel CEFR tables. No thresholds, no CI workflow expansion, no LexiCore.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Add `anki-decks qa report` reading spine CSV + notes directory, writing `data/qa/coverage.json` (defaults cwd-relative).
  - Report: `spine_row_count`, `spine_lemma_count`, `note_count`, `lemmas_missing_notes`, `notes_missing_examples`, `notes_empty_forms`, `notes_empty_gender`, `notes_by_cefr` (A1…C2). Lemma join is case-insensitive; forms/gender emptiness is intentional v1 signal (expect ≈100% empty).
  - Document operator flow + known limitations in README (pilot pairs, empty forms/gender, run report after build). Do not edit NOTICE (already truthful on pilot pairs).
  - Fixture tests + CLI help/failure; verify with ruff / ty / pytest.
- **Out-of-Scope Non-Goals:**
  - Real Tatoeba dump, filters, or replacing `pilot_schema_seed`.
  - Forms/gender ingest; LexiCore; EFLLex; POS-level gap tables; gloss text QA.
  - Changing spine/enrich/notes/pack mapping or apkg hierarchy.
  - Coverage quality gates; wiring report into `anki-decks build`; stdout summary channel; CI Actions expansion; AnkiWeb; audio; MWU.

## 4. Alternatives Weighed

- **Alternative 1:** Docs-only over stage manifests. - **Rejected by author:** Phase 6 exit needs published joined coverage stats.
- **Alternative 2:** Embed only into notes/pack manifests. - **Rejected by author:** Operators need post-hoc report without re-packing.
- **Alternative 3:** Real Tatoeba + filters. - **Rejected by operator (2026-12-12):** coverage + docs only.
- **Alternative 4:** Forms ingest. - **Rejected by operator:** same choice.
- **Alternative 5:** LexiCore overlay. - **Rejected by author:** optional; not required for v1.
- **Alternative 6:** Fail build on low coverage. - **Rejected by author:** report is informational.
- **Alternative 7:** Flat `anki-decks report` without `qa` group. - **Rejected by author:** keep stage-group CLI pattern (`spine`/`enrich`/`notes`/`pack`/`qa`).

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `qa`: Read-only coverage report over spine + notes (`qa.v1` JSON, metrics, failures).
- **Modified Capabilities:**
  - `cli`: Expose `qa report` with path flags; update bare-invocation wording so `qa report` does not alter bare success.
  - `product`: **No delta**.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** `qa` package; CLI; tests; README.
- **Estimated File Scope:** `src/anki_decks/qa/` (new); `src/anki_decks/cli.py`; `tests/test_qa_report.py`; `tests/test_cli.py`; `tests/fixtures/qa/`; `README.md`. No pin/mapper rewrites; no new third-party dependencies; no NOTICE edits.
