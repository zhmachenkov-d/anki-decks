# Proposal: Add enrichment pipeline

- **Author:** agent (Phase 2a from ROADMAP.md; explore decisions 2026-12-09)
- **Date:** 2026-12-09
- **Status:** In Review

## 1. Executive Summary & Problem Statement

The spine inventory (`lemma`, `pos`, `cefr`, `provenance`) exists, but day-one card fields still have no open, attributable enrichment path. Without a separable gloss + example layer joined onto the spine, note modeling and `.apkg` packing cannot proceed. This change adds a fixture-sized enrichment pipeline: FreeDict eng-rus for required RU glosses, a bundled EN–RU pairs pilot seed (Tatoeba export column schema; not a live Tatoeba dump), layered artifacts + manifest, a NOTICE draft, and `anki-decks enrich build` — without morphology/forms and without full-corpus polish.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Building a closed dictionary product or kaikki-first morphology in the same PR would stall Phase 2 behind a heavy dump and sense QA. FreeDict + pilot pairs on a fixture-N slice is the minimum that proves join rules, license separability, and CLI shape. Forms remain a follow-up Phase 2b change. Sense-perfect gloss QA and A1-wide/full-spine runs are Phase 6 territory.
- **Cost, Quota & Token Economics:** Pilot is fixture-N only; CI stays offline. FreeDict uses pin + cache + optional HTTPS fetch; example pairs use a package-bundled pilot schema seed (not a live Tatoeba dump fetch in this change). Stdlib preferred; any new dependency must be justified in `design.md`. No LLM stack.
- **UX & Developer Ergonomics:** `anki-decks enrich build` with `--spine`, `--cache-dir`, `--output-dir`, `--offline`, parallel to `spine build`. Errors must name which pin failed (checksum/missing/fetch). Bare CLI / `--help` / `--version` / `spine build` behavior must not regress. README must state that default examples come from the pilot seed, not a full Tatoeba corpus.
- **Migration & Backward Compatibility:** Spine artifacts remain read-only inputs; no rewrite of `spine.v1`. Enrichment outputs are new layered files under a dedicated output dir. No Anki note schema yet (Phase 3). Accepting BY-SA on FreeDict gloss adaptations is an explicit redistribution posture, not a silent license change to the spine CSV.
- **Observability & SRE Debuggability:** Manifest records pin metadata (url, sha256, license, attribution), input spine row count, gloss match counts (`gloss_match_pos` vs `gloss_match_lemma_fallback`), example attach rate, `pairs_source=pilot_schema_seed`, and schema version so coverage gaps are diagnosable without re-running joins by hand.
- **Long-Term Tech Debt:** One `enrichment` package with explicit pins avoids a generic ETL framework. Risks: POS string mismatch with FreeDict (mitigated by alias map + lemma fallback + counters); pilot pairs mistaken for redistributable Tatoeba (mitigated by honest pin/NOTICE/`pairs_source`); collapsing spine+enrichment into one file would break ShareAlike separability — forbidden by product constraints.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Pin FreeDict eng-rus (HTTPS + sha256) for hybrid cache/fetch; ship a bundled EN–RU pairs pilot seed using Tatoeba export column schema (sha256 + license/attribution; no weekly dump download in this change); fixture-tested offline.
  - Read an existing spine CSV; join RU gloss with policy `(lemma, pos)` then fallback `lemma-only`; first gloss wins; rows without gloss are omitted from the enrichment deliverable.
  - Attach at most one EN–RU example per enriched row when filters pass (both sides non-empty; lemma as whole token in EN after `str.lower`; length band 3..120); example miss does not drop the row.
  - Write separable layered artifacts (gloss layer, examples layer, `manifest.json`) plus a NOTICE draft covering enrichment license obligations; copy NOTICE into the enrichment output directory; do not mutate spine outputs.
  - CLI: `anki-decks enrich build` with path/offline flags; golden fixture tests; no network in pytest.
- **Out-of-Scope Non-Goals:**
  - Inflectional forms / kaikki morphology (Phase 2b follow-up).
  - A1-wide or full A1–C2 enrichment runs; sense-perfect gloss QA; LLM rewriting.
  - Live Tatoeba weekly dump fetch/parse; native-speaker attribution filters as a hard gate.
  - EFLLex, LexiCore overlay, OpenRussian-as-primary, LexiDeck/Oxford content.
  - Anki note model, templates, `.apkg` packing, audio.
  - CI workflow expansion beyond local verify; AnkiWeb publish.
  - New runtime dependencies unless `design.md` explicitly justifies one.
  - Extracting a shared spine/enrichment HTTP kit (intentional thin duplication this change).

## 4. Alternatives Weighed

- **Alternative 1:** kaikki-first enrichment (forms + gloss together). - **Rejected by author:** Heavy JSONL dump and POS/sense pipeline inflate the first enrichment PR; forms split to Phase 2b keeps this change reviewable.
- **Alternative 2:** FreeDict + Tatoeba + forms in one change. - **Rejected by author:** ROADMAP allows split; morphology pin/cache/schema is a second blast radius.
- **Alternative 3:** A1-only or full-spine pilot in this change. - **Rejected by author:** Explore chose fixture-N goldens (Phase 1 pattern); band-wide scale is Phase 6.
- **Alternative 4:** Require both gloss and example for every enriched row. - **Rejected by author:** Example coverage will lag; gloss-required / example-optional still yields usable card cores.
- **Alternative 5:** Lemma-only gloss join always (no POS attempt). - **Rejected by author:** Spine identity is lemma×POS; trying POS first then falling back preserves precision when FreeDict aligns, with counters for fallback rate.
- **Alternative 6:** Non-SA gloss strategy (original authored glosses) to avoid ShareAlike on enrichment. - **Rejected by author:** Octanove already BY-SA on the spine stack; FreeDict BY-SA acceptance plus separable artifacts is the honest v1 posture (Tatoeba text is CC BY 2.0 FR, not ShareAlike).
- **Alternative 7:** Single combined enriched CSV only. - **Rejected by author:** Product requires spine vs enrichment separability for redistributable builds; layered files keep attribution and SA boundaries clearer.
- **Alternative 8:** Parse live Tatoeba weekly dumps in this change. - **Rejected by author:** Dump size breaks fixture-N / CI offline economics; schema-stable bundled seed unblocks Phase 3 join tests.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `enrichment`: Deterministic join of pinned FreeDict glosses and pilot EN–RU example pairs (Tatoeba column schema) onto a spine CSV; layered outputs; manifest coverage/match stats; enrichment NOTICE; fixture-N offline tests.
- **Modified Capabilities:**
  - `cli`: Add `enrich build` subcommand while preserving existing help, version, bare-invocation, and `spine build` behavior.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** CLI entrypoint; new enrichment package (pins, models, join/ingest, artifact writers); test fixtures for tiny spine + FreeDict TEI; gitignore for enrichment output; README CLI notes; repo-root NOTICE (copied into enrichment output on success).
- **Estimated File Scope:** `src/anki_decks/cli.py`; new `src/anki_decks/enrichment/` including package-data pins and bundled pairs seed; `tests/` + `tests/fixtures/enrichment/`; `.gitignore` for enrichment output; repo-root `NOTICE`; brief README under existing CLI section. No spine ingest rewrites, no packer/note-model modules, no kaikki forms pipeline, no `openspec/config.yaml` edits in this change.
