# Proposal: Add CEFR spine ingest

- **Author:** agent (Phase 1 from ROADMAP.md; explore decisions 2026-12-09)
- **Date:** 2026-12-09
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Product constraints lock CEFR-J + Octanove as the A1–C2 vocabulary spine, but the CLI still has no ingest path and no local inventory artifact. Without a pinned, checksummed, testable spine table, enrichment and Anki packaging cannot proceed deterministically. This change adds hybrid fetch/cache, normalize/merge of the two raw OLP CSVs, and a `spine build` CLI that writes `spine.csv` + `manifest.json`.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Skipping a dedicated spine stage and enriching ad hoc against live CSVs would couple network, licenses, and card fields. A thin ingest that only emits lemma/POS/CEFR/provenance is the minimum that unblocks Phase 2 while staying stdlib-only. Hugging Face merge or LexiCore overlay are deferred—they add policy and license surface without enabling the Phase 1 exit.
- **Cost, Quota & Token Economics:** Two small CSVs (~10k rows combined); stdlib CSV/hash/HTTP only. No LLM or third-party runtime deps. CI stays offline via tiny fixtures, so no network quota in tests.
- **UX & Developer Ergonomics:** Operators get `anki-decks spine build` with optional download into a local cache. On checksum mismatch: re-fetch when online, then fail if the digest still mismatches or if `--offline`; errors must name which pin failed and expected vs actual digest. Bare `anki-decks` / `--help` remain non-failing.
- **Migration & Backward Compatibility:** No prior spine artifact exists. Adding argparse subcommands must keep current help and no-arg exit 0 behavior. Output schema is new; document columns in the co-shipped build manifest.
- **Observability & SRE Debuggability:** Manifest records pin URLs, sha256, schema version, row counts, and collision-drop counters so a bad cache or upstream drift is diagnosable without re-reading source CSVs.
- **Long-Term Tech Debt:** A single `spine` module with explicit pin manifest avoids a generic “data pipeline” framework. Risk is over-normalizing POS tags or baking LexiCore in early—mitigated by keeping POS as-is from sources and excluding LexiCore from this change.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Pin raw Open Language Profiles CSVs: CEFR-J Vocabulary Profile 1.5 (A1–B2) and Octanove Vocabulary Profile C1/C2 1.0, each with commit-pinned URL + sha256 + license/attribution in package `pins.json`.
  - Hybrid source path: tiny golden fixtures in git for tests; runtime cache under a project data/cache path; optional download when cache miss; never require network in pytest.
  - Normalize to internal rows: lemma, POS, CEFR band, provenance (`cefrj` | `octanove`); identity = lowercase lemma × POS as-is.
  - Collision policy: cross-source → CEFR-J wins; within a file → first row wins (drop later duplicates; Octanove `notes` not stored).
  - Write versioned artifacts: `spine.csv` + `manifest.json` via `anki-decks spine build`.
  - Automated tests: fixture golden output, schema/column checks, checksum verification behavior (without live network).
- **Out-of-Scope Non-Goals:**
  - LexiCore-5000 overlay (rank/coverage)—later change.
  - Hugging Face merged wordlist as a pin.
  - Enrichment (forms, RU gloss, examples), Anki note model, `.apkg` packing, NOTICE file drafting.
  - POS tag ontology normalization beyond preserving source strings.
  - CI workflows, AnkiWeb, audio, MWU module.
  - New third-party runtime dependencies (stdlib only unless design later justifies otherwise).

## 4. Alternatives Weighed

- **Alternative 1:** Pin Hugging Face `w3nabil/english-cefr-wordlist` merge only. - **Rejected by author:** Opaque “highest CEFR wins” dedup and weaker direct provenance; explore chose raw OLP for control and NOTICE clarity.
- **Alternative 2:** Include LexiCore left-join in the same change. - **Rejected by author:** Phase 1 exit does not need ranks; overlay adds pins, license surface, and tests without unblocking enrichment.
- **Alternative 3:** Vendor full source CSVs in git and skip download/cache. - **Rejected by author:** Works offline but bloated vs hybrid; fixtures already cover CI. Explore chose hybrid (fixtures + cache + optional fetch).
- **Alternative 4:** JSONL-only spine output. - **Rejected by author:** Explore chose CSV + manifest for inspectability and simple golden diffs.
- **Alternative 5:** Prefer higher CEFR or fail-on-collision for duplicates. - **Rejected by author:** Higher CEFR overstates difficulty (HF pitfall); fail-on-collision is brittle given known in-file and B2/C1 overlaps. Explore chose CEFR-J wins / first-wins in-file.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `spine`: Deterministic CEFR spine ingest—pinning, normalize/merge, collision rules, and versioned `spine.csv` + `manifest.json` output.
- **Modified Capabilities:**
  - `cli`: Add `spine build` subcommand while preserving existing help and no-argument success exit behavior.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** CLI entrypoint; new spine ingest package code; test fixtures; pin/manifest configuration; local cache directory (gitignored build outputs).
- **Estimated File Scope:** `src/anki_decks/cli.py`; new `src/anki_decks/spine/` modules including package-data `pins.json`; `tests/` for spine + CLI; fixture CSVs under `tests/fixtures/spine/`; hatchling force-include for `pins.json` in `pyproject.toml`; `.gitignore` for cache outputs; brief README command note. No enrichment, packer, or NOTICE content files in this change.
