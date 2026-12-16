# Proposal: Add kaikki as primary RU gloss source

- **Author:** agent (operator explore 2026-12-16: gloss quality → Change B; fallback A; sense ranker 2)
- **Date:** 2026-12-16
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Learner-facing RU glosses still come primarily from FreeDict eng-rus. Even after POS aliases, in-entry quote ranking, and a thin override table, high-frequency senses remain wrong or unpedagogical (`act` noun → акт while действие/поступок exist; `do` verb → ведь; `achieve` → выполнять instead of достигать). FreeDict’s quote order and inventory are the ceiling. Operators chose the deferred Change B: make Wiktionary/kaikki RU translations the primary gloss source, keep FreeDict as fallback, pick among kaikki translations with a light deterministic ranker (shared demotion junk filter + cross-sense frequency tie-break), and keep thin overrides for pedagogical goldens.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Growing the override CSV or further FreeDict demote lists would patch symptoms but not scale across ~9k gloss rows. Morph already proves the kaikki → filtered package-bundled CSV pin pattern; gloss should reuse that shape rather than invent a runtime dump join (raw kaikki dumps remain forbidden enrichment sources).
- **Cost, Quota & Token Economics:** No LLM. Offline extract over local kaikki JSONL (operator/CI), then offline enrich against a pinned CSV. Bundle size grows similarly to `morph-en-forms.csv`. No new third-party Python deps.
- **UX & Developer Ergonomics:** Same `enrich build` CLI; operators re-extract then rebuild enrich→notes→pack. New match kinds make triage explicit (`kaikki` vs FreeDict kinds vs `override`).
- **Migration & Backward Compatibility:** Breaking for gloss strings and enrichment manifest counters/schema. Many card backs will churn after rebuild. Notes/pack schemas unchanged. Stale enrich dirs until rebuild. Living `openspec/specs/enrichment` may still lag the completed-but-unarchived FreeDict selector change—this change’s delta must describe the full end-state gloss contract (override + ranked FreeDict fallback + kaikki primary) so sync is coherent.
- **Observability & SRE Debuggability:** Manifest MUST count kaikki hits separately from FreeDict and override hits so coverage and fallback rate are visible without diffing dumps.
- **Long-Term Tech Debt:** Dual gloss sources add join complexity; cap FreeDict to fallback-only and keep override thin. Do not re-introduce raw kaikki into `enrich build`. Ranker rules stay pure/fixture-tested.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Add a package-bundled kaikki-derived RU gloss extract pin (empty URL, sha256, CC BY-SA), regenerated offline like morph.
  - Gloss precedence: package override → kaikki exact `(lemma,pos)` → existing FreeDict selector (ranked quotes / POS / slash / lemma fallback) → drop. No kaikki slash walker; no kaikki lemma_fallback.
  - Deterministic light ranker at extract time: shared FreeDict demotion junk filter; demotion ties broken by cross-sense frequency then first-seen order.
  - Packaged golden overrides for `act`/`do`/`achieve` so named pedagogical wins are not left to inventory luck.
  - New `match_kind=kaikki`; enrichment manifest schema bump with `gloss_match_kaikki`; FreeDict kinds and override retained.
  - Tests/fixtures covering primary hit, FreeDict fallback, override precedence, frequency tie-break, and ranker behavior.
  - README/NOTICE updates for gloss provenance (kaikki primary, FreeDict fallback; joined mix via `match_kind`).
- **Out-of-Scope Non-Goals:**
  - Removing FreeDict from the enrichment pin set in this change.
  - LLM or network gloss rewriting.
  - Changing Tatoeba examples, morph forms extract logic (beyond shared POS-map reuse if needed), spine membership, notes/pack/QA schemas.
  - Multi-sense gloss strings on cards (one gloss string per identity).
  - Shipping raw kaikki dumps in redistributable artifacts.

## 4. Alternatives Weighed

- **Alternative 1:** Expand FreeDict overrides/demotes only. - **Rejected by operator:** chose source switch (explore option 3).
- **Alternative 2:** Kaikki only (drop FreeDict gloss path). - **Rejected by operator:** chose fallback A for coverage.
- **Alternative 3:** Kaikki only + overrides. - **Rejected by operator:** same session; FreeDict fallback preferred.
- **Alternative 4:** First Wiktionary RU translation without ranking. - **Rejected by operator:** chose light ranker (explore option 2).
- **Alternative 5:** Multiple glosses joined on the card. - **Rejected by operator:** explore option 3 for sense pick was ranker, not multi-gloss.
- **Alternative 6:** Runtime join against raw kaikki JSONL in `enrich build`. - **Rejected by author:** violates existing “no raw kaikki enrichment source” contract; morph pattern is the proven offline extract → bundle pin path.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - (none)
- **Modified Capabilities:**
  - `enrichment`: Primary gloss source becomes kaikki-derived extract; FreeDict becomes fallback; override remains top precedence; pins/manifest/match_kind/NOTICE/README contracts update accordingly.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** enrichment pins, gloss selection/join, new offline gloss extract module (morph_extract analogue), package-bundled gloss CSV, enrichment tests/fixtures, README/NOTICE as needed.
- **Estimated File Scope:** `src/anki_decks/enrichment/` (model, ingest, pins.json, new extract + bundled CSV), enrichment tests/fixtures, `README.md` / `NOTICE` if provenance text must change, OpenSpec enrichment delta only (no notes/pack/spine/qa code).
