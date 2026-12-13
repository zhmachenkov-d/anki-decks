# Proposal: LexiCore-5000 spine overlay

* **Author:** agent (operator choice 2026-12-12: 1B spine rank/frequency columns; pin research; pin required)
* **Date:** 2026-12-12
* **Status:** Draft

## 1. Executive Summary & Problem Statement

Product already permits LexiCore-5000 as an optional A1–C1 left-join for rank / frequency / coverage evidence, but spine ingest still emits only `lemma,pos,cefr,provenance`. Operators cannot measure Oxford-shaped core coverage or sort by LexiCore selection rank without a second ad-hoc join. This change pins LexiCore_5000.csv (CC BY 4.0), requires it for `spine build`, and left-joins lemma-keyed overlay columns onto every retained spine row—without filtering membership or shipping LexiCore POS onto cards.

## 2. Six-Lens Shootdown Analysis

* **Contrarian / YAGNI:** A separate QA-only hit counter would skip rank/frequency columns the operator already chose (1B). Reusing CEFR-J alone for “core-ness” does not give LexiCore’s 5k quota ranking or corpus counts. Shipping LexiCore as membership would violate product and C2 coverage.
* **Cost, Quota & Token Economics:** One extra ~300 KiB CSV pin + O(n) lemma map join; no new third-party Python deps; same hybrid cache path as CEFR-J/Octanove.
* **UX & Developer Ergonomics:** Third pin in `pins.json`; offline miss fails like other spine pins. Downstream enrich/notes already require a column *subset*, so extra spine columns pass through without card-field expansion.
* **Migration & Backward Compatibility:** `spine.csv` header and `spine.v1` → `spine.v2` with two new columns; operators must rebuild spine. Notes field set and `.apkg` templates unchanged. Empty overlay cells when lemma absent from LexiCore (including all C2-only rows).
* **Observability & SRE Debuggability:** Manifest records LexiCore pin metadata plus overlay hit/miss counters; QA gains spine↔LexiCore coverage stats so misses are measurable.
* **Long-Term Tech Debt:** Lemma-only join (LexiCore is one row per headword) avoids baking unreliable LexiCore POS into identity. Defer oxford_comparison_sets.csv and card-facing rank fields.

## 3. Goals vs. Non-Goals

* **In-Scope Goals:**
  - Pin LexiCore-5000 CSV (commit-pinned `raw.githubusercontent.com`, sha256, CC BY 4.0, attribution) as a required spine pin.
  - Left-join on lowercased lemma: copy `rank_global` and `total_count` into spine columns `lexicore_rank` and `lexicore_total_count` (empty string on miss); never drop rows; never copy LexiCore `pos` / `cefr_level` onto spine POS/CEFR or notes.
  - Bump spine artifact schema to `spine.v2` with updated `columns` and overlay counters in `manifest.json`.
  - Extend NOTICE with LexiCore CC BY 4.0 attribution; extend QA coverage metrics for LexiCore hit/miss on spine lemmas.
  - Fixture tests offline; README documents the required pin and empty overlay cells.
* **Out-of-Scope Non-Goals:**
  - Using LexiCore as membership filter or sole spine; filling missing spine POS from LexiCore.
  - Card/note fields for rank/frequency; packer/template changes; AnkiWeb.
  - Second pin for `oxford_comparison_sets.csv`; LexiDeck content; audio; EFLLex; CI workflow expansion; gender population.

## 4. Alternatives Weighed

* **Alternative 1:** QA/coverage stats only (no spine columns). - **Rejected by author:** operator chose 1B (rank/frequency columns on spine, not cards).
* **Alternative 2:** Soft-optional LexiCore (succeed with empty columns when pin missing). - **Rejected by author:** pin is required; offline/cache miss fails the build.
* **Alternative 3:** Join on lemma×POS using LexiCore POS. - **Rejected by author:** LexiCore POS is documented unreliable; product forbids LexiCore POS as card metadata and prefers lemma join for overlay.
* **Alternative 4:** Separate `lexicore_overlay.csv` artifact instead of spine columns. - **Rejected by author:** 1B preference is columns on spine; enrich/notes tolerate extra required-subset columns.
* **Alternative 5:** Also pin Oxford comparison CSV for likeness flags. - **Rejected by author:** YAGNI for v1 overlay; rank + total_count suffice; Oxford list itself must not be redistributed.

## 5. Affected Capabilities & Specifications

* **New Capabilities:**
  - (none)
* **Modified Capabilities:**
  - `spine`: required LexiCore pin; left-join overlay columns; `spine.v2` artifacts/manifest.
  - `qa`: coverage metrics for LexiCore overlay hits/misses on spine lemmas.
  - `enrichment`: NOTICE / `NOTICE_TEXT` gains LexiCore CC BY 4.0 spine-layer attribution (byte-identical).
  - `product`: LexiCore overlay ships as required spine pin for rank/frequency/coverage; still non-membership; lemma join key.

## 6. Target Impact & File Boundary

* **Affected Services / Modules:** `anki_decks.spine` (pins, model, ingest, tests/fixtures); repo-root `NOTICE` and enrichment `NOTICE_TEXT` (byte-identical); `anki_decks.qa`; README; spine and pipeline tests that assert spine header / `spine.v1` → `spine.v2`.
* **Estimated File Scope:** `src/anki_decks/spine/**`, `tests/test_spine_build.py`, `tests/test_spine_normalize.py`, `tests/fixtures/spine/**`, `tests/test_pipeline_build.py`, `src/anki_decks/qa/**`, `tests/test_qa_report.py`, `tests/fixtures/qa/**`, `NOTICE`, `src/anki_decks/enrichment/model.py`, README—not notes field set, packer templates, or enrichment join logic beyond accepting wider spine CSV.
