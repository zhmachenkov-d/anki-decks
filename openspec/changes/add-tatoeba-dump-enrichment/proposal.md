# Proposal: Add Tatoeba dump enrichment

- **Author:** agent (operator choice 2026-12-12: official Tatoeba dumps over pilot / pre-derived TSV / hybrid)
- **Date:** 2026-12-12
- **Status:** Draft

## 1. Executive Summary & Problem Statement

Enrichment examples still come from a bundled pilot TSV (`pairs_source=pilot_schema_seed`) that must not be redistributed as Tatoeba. Operators cannot ship attributed EN–RU examples at full-corpus scale. This change replaces the pilot pin with pinned weekly Tatoeba exports (`sentences_detailed` + `links` from `downloads.tatoeba.org`), derives EN–RU pairs at `enrich build` time with language/length/lemma filters already used for selection, updates NOTICE/README, and keeps CI offline via fixture dump shards—not network.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Pre-derived TSV would be smaller runtime, but the operator chose official dumps for provenance. Keep FreeDict and existing `select_example` filters; only replace pair acquisition.
- **Cost, Quota & Token Economics:** Dumps are large (~150–350 MiB compressed each). Raise shared `MAX_DOWNLOAD_BYTES` to 512 MiB and `_download` timeout to 600s for **all** enrichment pins (FreeDict included; no host-specific branching). CI uses tiny fixture archives. Full derive is operator-local CPU/IO; no new third-party deps; no LLM.
- **UX & Developer Ergonomics:** Same `enrich build` / `build --offline` surface. Offline requires warm FreeDict + both Tatoeba dump caches. Errors stay one `error:` stderr line. Manifest `pairs_source` becomes `tatoeba_exports`.
- **Migration & Backward Compatibility:** Remove package-bundled pilot TSV and hatch force-include. Existing warm `tatoeba-en-ru-pairs.tsv` cache files are ignored. Weekly dump bytes rotate—pins record sha256 of a locked snapshot; re-pin when refreshing.
- **Observability:** Manifest lists both dump pins + `pairs_source=tatoeba_exports` + `example_row_count`. NOTICE states CC BY 2.0 FR + author usernames on example rows.
- **Long-Term Tech Debt:** No parallel example pipeline; derive into the existing pairs column schema. Do not add forms/LexiCore/CI Actions here.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Pin `sentences_detailed.tar.bz2` and `links.tar.bz2` (HTTPS `downloads.tatoeba.org`) with sha256/license/attribution; allowlist host; raise max download size to 512 MiB and shared `_download` socket timeout to 600s for all enrichment pins (including FreeDict).
  - At enrich time: download-or-cache dumps → derive EN–RU pairs (eng/rus only, usernames from detailed sentences) → existing gloss join + `select_example` (lemma token + EN length 3…120).
  - Replace `pairs_source` with `tatoeba_exports`; update NOTICE + README (remove pilot redistrib warning; document dump offline requirements).
  - Remove bundled pilot TSV from the package; fixture-N dump shards for offline tests.
  - Verify with ruff / ty / pytest (no live Tatoeba network in CI).
- **Out-of-Scope Non-Goals:**
  - Forms/gender; LexiCore; gloss quality LLM; AnkiWeb; CI workflow expansion.
  - Audio; tags/lists filtering; CC0-only subset; HuggingFace rewrap mirrors.
  - Changing spine/notes/pack/qa schemas beyond enrichment pairs provenance.
  - On-demand Tatoeba “sentence pairs” web tool (non-pinable).

## 4. Alternatives Weighed

- **Alternative 1:** Pre-derived attributed pairs TSV only. - **Rejected by operator:** chose official dumps.
- **Alternative 2:** Hybrid dumps online + keep package pilot for CI. - **Rejected by operator:** chose dumps; CI uses fixtures, not redistributable pilot content.
- **Alternative 3:** `sentences.tar.bz2` without usernames. - **Rejected by author:** examples.csv requires usernames for CC BY attribution.
- **Alternative 4:** Always hit Tatoeba CDN in CI. - **Rejected by author:** offline fixture policy.

## 5. Affected Capabilities & Specifications

- **New Capabilities:** (none)
- **Modified Capabilities:**
  - `enrichment`: Replace pilot pairs pin with Tatoeba dump pins + derive path; manifest/NOTICE/pairs_source.
  - `cli`: **No delta** unless help text must mention dump offline needs (prefer README only).
  - `product`: **No delta**.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** enrichment pins, ingest/cache/derive, model constants/NOTICE_TEXT; tests; README; repo-root NOTICE; pyproject force-include cleanup.
- **Estimated File Scope:** `src/anki_decks/enrichment/**`; `tests/test_enrichment_*.py`; `tests/test_pipeline_build.py` pin helpers; `tests/fixtures/enrichment/tatoeba/`; `README.md`; `NOTICE`; `pyproject.toml`. No new third-party dependencies.
