# Proposal: Add forms enrichment (kaikki-derived morph extract)

- **Author:** agent (operator choice 2026-12-12: forms/gender next; approved defaults — forms only, filtered morph extract pin)
- **Date:** 2026-12-12
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Note fields `forms` and `gender` are still always empty after the full pipeline, so day-one card content promised in product context (inflectional forms) is unmet. Full kaikki English dumps are multi-GB and were explicitly banned as enrichment sources. This change adds a **package-bundled, filtered morphology extract** (lemma×POS → forms string) derived from Wiktionary/kaikki, joins it during `enrich build` into a separable `forms.csv` layer, and maps non-empty forms into notes—while leaving `gender` empty (English has almost no grammatical gender).

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Do not ingest the 2.9 GB+ raw kaikki dump in CI or the default operator path. A spine-relevant filtered comma-CSV extract (`morph-en-forms.csv`) is enough to fill the existing `forms` field. Skip gender population entirely for EN L2. Do not replace FreeDict glosses with Wiktionary senses.
- **Cost, Quota & Token Economics:** Filtered extract is MB-scale for CEFR spine coverage and ships inside the package (no HTTPS morph download). CI uses tiny fixtures. No new third-party deps; no LLM. Operator-side one-shot extract from a local kaikki dump regenerates the bundle; not a runtime dependency of every `enrich build`.
- **UX & Developer Ergonomics:** Same `enrich build` / `notes build` / `build --offline` surface. Morph resolves via cache hit or package-bundle copy (empty URL). Offline FreeDict/Tatoeba still need warm dump caches. README + NOTICE document Wiktionary/kaikki CC BY-SA provenance.
- **Migration & Backward Compatibility:** Additive `forms.csv` layer + manifest keys; gloss/examples unchanged. **Breaking for notes:** `notes build` requires `forms.csv` (header-only allowed)—operators must re-run `enrich build` once. Notes fill `forms` from the layer (empty on miss); `gender` remains empty. Living enrichment ban on raw kaikki dumps stays; filtered extract pin is allowed.
- **Observability:** Manifest records morph pin metadata, `forms_row_count`, `forms_match_pos`, and `forms_match_lemma_fallback`. QA `notes_empty_forms` becomes a real gap metric (expect drop from ~100%). `notes_empty_gender` stays ~100% by design. Living QA wording that forms are “empty by design” is superseded by this change’s qa delta (synced on archive).
- **Long-Term Tech Debt:** One morph join path into the existing enrich→notes pipeline; no parallel dictionary stack. Defer sense-perfect form selection, irregular-only flags, and gender for future L2s. Re-pin when refreshing the extract snapshot.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Package-bundled filtered morph extract pin (`morph_forms`, empty URL, sha256) derived from kaikki/Wiktionary English entries; license CC BY-SA (+ GFDL upstream note in NOTICE).
  - On `enrich build`: resolve morph pin → join forms onto gloss-retained `(lemma, pos)` identities → always write `forms.csv` (header-only if zero matches) + update manifest.
  - On `notes build`: require and read `forms.csv`; populate note `forms` (lemma-level collapse); keep `gender` empty.
  - Update NOTICE/README known limitations; fixture-based offline tests including bundle-copy path; ruff / ty / pytest green.
- **Out-of-Scope Non-Goals:**
  - Populating `gender` for English; full raw kaikki dump as runtime pin; HTTPS-hosted morph pin; replacing FreeDict with Wiktionary glosses.
  - LexiCore; audio; MWU/phrasals; CI workflow expansion; AnkiWeb.
  - Sense-disambiguated forms; tagged form labels on cards beyond a simple forms string; new third-party deps.

## 4. Alternatives Weighed

- **Alternative 1:** Pin full kaikki English/raw JSONL (~3–25 GB) like Tatoeba dumps. - **Rejected by operator:** approved filtered extract for CI/offline.
- **Alternative 2:** Populate `gender` when Wiktionary provides it. - **Rejected by operator:** approved forms-only; EN gender almost never applicable.
- **Alternative 3:** Generate forms via a morphology library (e.g. pattern/spaCy) instead of Wiktionary. - **Rejected by author:** license/attribution path for Wiktionary is already accepted in research; rule-based libs add deps and weaker irregular coverage.
- **Alternative 4:** HTTPS-hosted morph extract only (no package bundle). - **Rejected by author:** bundle+empty-URL matches offline-first posture and avoids new allowlisted hosts.
- **Alternative 5:** Soft-migrate notes (missing `forms.csv` → empty forms). - **Rejected by author:** one required re-enrich is simpler than dual-path loaders.

## 5. Affected Capabilities & Specifications

- **New Capabilities:** (none)
- **Modified Capabilities:**
  - `enrichment`: Add morph extract pin; write `forms.csv`; update manifest/NOTICE; lift kaikki **dump** ban for filtered extract only.
  - `notes`: Stop requiring empty `forms`; require `forms.csv`; map from forms layer; `gender` stays empty.
  - `qa`: Clarify empty-forms/gender counter semantics (forms no longer “always empty by design”).
  - `cli` / `product` / `pack` / `spine`: **No delta** (README outside specs).

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** enrichment pins/ingest/model/NOTICE_TEXT/morph_extract; notes mapper; enrichment/notes/pipeline tests + fixtures; README; repo-root NOTICE; `pyproject.toml` force-include.
- **Estimated File Scope:** `src/anki_decks/enrichment/**`; `src/anki_decks/notes/map.py` (+ model); `tests/test_enrichment_*.py`; `tests/test_notes_*.py`; `tests/test_pipeline_build.py`; `tests/fixtures/enrichment/morph/`; `README.md`; `NOTICE`; `pyproject.toml`. No new third-party dependencies.
