# Proposal: Slash-variant FreeDict gloss lookup

* **Author:** agent (operator explore 2026-12-13: option A; match_kind `slash_variant`)
* **Date:** 2026-12-13
* **Status:** In Review

## 1. Executive Summary & Problem Statement

About 1071 spine lemmas never become notes because FreeDict has no orth equal to the full headword. CEFR-J/Octanove often store spelling variants as one lemma (`airplane/aeroplane`). Local measurement: 199 missing lemmas contain `/`; 168 have at least one `/`-part that already exists in the pinned FreeDict index. Exact-lemma lookup drops those rows. This change tries `/`-separated parts left to right when the full lemma misses, records `match_kind=slash_variant`, and leaves the spine lemma string unchanged.

## 2. Six-Lens Shootdown Analysis

* **Contrarian / YAGNI:** Stemming or a second dictionary would cover more misses, but most of the cheap, deterministic slice is spelling variants already in the spine string. Splitting `/` reuses the existing index and POS-then-lemma selection.
* **Cost, Quota & Token Economics:** No new pins, downloads, or dependencies. A few extra dict lookups per slash lemma only. Full rebuild stays offline against the current cache.
* **UX & Developer Ergonomics:** Operators re-run `enrich build` then notes → pack → qa. Gloss rows stay keyed by the spine lemma, so downstream identity does not fork.
* **Migration & Backward Compatibility:** `gloss.csv` `match_kind` gains `slash_variant`. Manifest gains a counter, so enrichment schema bumps `enrichment.v1` → `enrichment.v2`. Notes/pack/QA field schemas stay put. Existing enrich dirs are stale until rebuild.
* **Observability & SRE Debuggability:** `slash_variant` is distinct from `pos` and `lemma_fallback` in `gloss.csv` and in a manifest counter, so variant hits are not buried in fallback totals.
* **Long-Term Tech Debt:** Lookup order is fixed (left to right). No stemmer state machine. Sense errors on the 11 lemmas where more than one part hits FreeDict stay visible via `match_kind` and the chosen orth’s gloss.

## 3. Goals vs. Non-Goals

* **In-Scope Goals:**
  - When the full lowercased spine lemma is absent from the FreeDict gloss index and the lemma contains `/`, try each non-empty stripped part left to right and use the first part present in the index.
  - Run the existing POS-alias then first-entry selection on that part’s entries.
  - Write `gloss.csv` with the original spine `lemma` and `pos`, gloss from the chosen part, and `match_kind` `slash_variant`.
  - Count those rows as `gloss_match_slash_variant` and bump the enrichment manifest schema to `enrichment.v2`.
  - Unit tests for hit, no-part-hit, left-to-right choice, and exact-lemma precedence.
* **Out-of-Scope Non-Goals:**
  - Stemming, inflection stripping (`-ly`, `-ed`), hyphen splitting, or a second gloss source.
  - Rewriting the stored lemma to the FreeDict orth.
  - Example or forms lookup against the chosen part (those joins stay on the original spine lemma).
  - Notes, pack, or QA schema changes.
  - Changing which spine rows exist.

## 4. Alternatives Weighed

* **Alternative 1:** Stem or de-inflect missing lemmas. - **Rejected by operator:** explore chose slash-only (option A); stemming was option B.
* **Alternative 2:** Add a second gloss dictionary. - **Rejected by operator:** option C, larger license and scope.
* **Alternative 3:** Record variant hits as `lemma_fallback`. - **Rejected by operator:** chose distinct `slash_variant`.
* **Alternative 4:** Replace the spine lemma with the matched part. - **Rejected by author:** would fork note identity from the spine headword and change CEFR join keys.
* **Alternative 5:** Document the gap without a lookup change. - **Rejected by operator:** chose implementation option A.

## 5. Affected Capabilities & Specifications

* **New Capabilities:**
  - (none)
* **Modified Capabilities:**
  - `enrichment`: Gloss join tries `/` parts when the full lemma misses; new match kind and manifest counter; schema `enrichment.v2`.

## 6. Target Impact & File Boundary

* **Affected Services / Modules:** enrichment gloss selection and manifest counters.
* **Estimated File Scope:** `src/anki_decks/enrichment/ingest.py`, `src/anki_decks/enrichment/model.py` (schema version / result fields if the counter lives there), enrichment tests and fixtures that assert manifest keys or match kinds, living enrichment spec via this delta. No spine, notes, pack, or QA code.
