# Proposal: Improve FreeDict gloss selection

- **Author:** agent (operator explore 2026-12-14: types 1+2+3; FreeDict layers 0–2)
- **Date:** 2026-12-14
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Learner-facing RU glosses come from pinned FreeDict eng-rus by taking the first RU quote of the first matching entry. That heuristic ships many wrong or unpedagogical glosses: modal auxiliaries miss the POS alias map and fall back to noun/proper-name entries (`can`→бидон, `may`→Майя); within a matched entry the first quote is often a rare, slang, or non-primary sense (`abroad`→везде while за границей exists later; `like` verb→лайкать while нравиться exists later). Operators need deterministic selector fixes on FreeDict now; switching the gloss source to kaikki is deferred.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Hand-editing thousands of gloss rows or jumping straight to kaikki translations would address quality, but inspection of the pinned TEI shows the needed learner gloss is often already present later in the same entry, and modal failures are largely alias gaps. Ranking + aliases + a small override table reuse the existing pin and join.
- **Cost, Quota & Token Economics:** No new network pins or third-party dependencies. Ranker runs in-process over quotes already parsed. Override CSV is a small package-bundled table. Full rebuild remains offline against the current enrichment cache.
- **UX & Developer Ergonomics:** Same CLI (`enrich build` → notes → pack). Operators see improved `gloss.csv` after rebuild. Override rows need a documented `(lemma, pos)` key and tests so edits stay reviewable.
- **Migration & Backward Compatibility:** Gloss strings change for many retained identities after rebuild; note text and `.apkg` content will churn. Enrichment manifest MUST bump `enrichment.v2` → `enrichment.v3` with new `match_kind` `override` and counter `gloss_match_override`. Notes/pack/QA schemas stay put. Stale enrich dirs until rebuild; consumers that hard-code three gloss counters must read `enrichment.v3`.
- **Observability & SRE Debuggability:** Override hits MUST be countable via `match_kind=override` and manifest `gloss_match_override`; FreeDict hits stay in existing kinds so bad glosses remain triageable without diffing FreeDict by hand.
- **Long-Term Tech Debt:** A growing override CSV can become a shadow dictionary. Cap intent to surgical exceptions the ranker cannot fix; do not re-implement kaikki inside FreeDict heuristics. Ranker rules stay pure functions with fixture tests—no LLM post-edit in v1.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Extend FreeDict POS alias coverage so spine `modal auxiliary` maps to FreeDict verb POS `v` instead of falling through to first entry.
  - Replace naïve “first RU quote” selection with a deterministic in-entry ranker that demotes proper names, vulgarisms, and obvious internet-slang glosses and prefers shorter learner-appropriate quotes when present.
  - Add a package-bundled override table keyed by `(lemma, pos)` that wins over FreeDict selection for listed identities; record those hits distinctly (`match_kind` / manifest).
  - Golden/unit tests for alias (`can`/`modal auxiliary`), ranker (`like`, `abroad`), and override (`will`/`modal auxiliary`) behavior.
  - Bump enrichment manifest schema to `enrichment.v3` with `gloss_match_override`.
- **Out-of-Scope Non-Goals:**
  - Switching primary gloss source to kaikki / Wiktionary translations (follow-up change).
  - LLM or network-based gloss rewriting.
  - Manual rewrite of the full gloss inventory.
  - Tatoeba example quality, forms quality, notes/pack/QA schema changes.
  - Changing spine membership or lemma identity rules.

## 4. Alternatives Weighed

- **Alternative 1:** Switch gloss source to kaikki immediately. - **Rejected by operator:** chose FreeDict selector layers 0–2 first; kaikki deferred as Change B.
- **Alternative 2:** Override-only CSV for all bad glosses. - **Rejected by author:** does not scale; FreeDict already contains better quotes for many cases—ranker + aliases cover the bulk.
- **Alternative 3:** Ranker-only without overrides. - **Rejected by author:** some lemmas have no acceptable FreeDict sense for the pedagogical reading (e.g. English future/modal `will`); overrides remain necessary for a thin exception set.
- **Alternative 4:** Document known bad glosses without code change. - **Rejected by operator:** asked to capture an implementation-bound change for types 1+2+3.
- **Alternative 5:** LLM post-processing of every gloss. - **Rejected by author:** non-deterministic, costly, out of project AI/dependency bar for this change.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - (none)
- **Modified Capabilities:**
  - `enrichment`: Gloss selection gains POS alias extensions, in-entry quote ranking, optional override precedence, and related match-kind / manifest accounting (schema bump if manifest keys change).

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** enrichment FreeDict ingest, gloss selection, pins/package data for overrides, enrichment tests/fixtures, enrichment delta spec.
- **Estimated File Scope:** `src/anki_decks/enrichment/ingest.py`, `src/anki_decks/enrichment/model.py`, new override data file under the enrichment package, enrichment unit/build tests and fixtures, `openspec/changes/.../specs/enrichment/spec.md`. No spine, notes, pack, or QA code in this change.
