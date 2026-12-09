# Proposal: Align OpenSpec spine and packaging context

- **Author:** agent (Phase 0 from ROADMAP.md)
- **Date:** 2026-12-09
- **Status:** In Review

## 1. Executive Summary & Problem Statement

OpenSpec project context still names LexiCore-5000 as the intended primary source, while completed wordlist research and `ROADMAP.md` Phase 0 already chose CEFR-J + Octanove as the A1–C2 spine and LexiCore as an optional overlay. If that mismatch stays, later spine/enrich/pack changes will re-argue settled product decisions. This change locks spine, packaging, non-commercial intent, and license/NOTICE obligations into OpenSpec context, a living `product` spec under `openspec/specs/`, and README—docs only, no code.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Skipping the lock leaves agents and PRs free to re-introduce LexiCore-as-sole-spine or per-band decks. The cost of a small docs/spec change is lower than re-litigating C2 coverage mid-pipeline. No library replaces writing the constraints down.
- **Cost, Quota & Token Economics:** Zero runtime cost. Token cost is one short context rewrite plus a thin product capability; cheaper than repeated research re-reads in every Phase 1+ change.
- **UX & Developer Ergonomics:** Contributors currently see LexiCore-primary in `openspec/config.yaml` and CEFR-J+Octanove-primary in `ROADMAP.md` / research. Aligning those surfaces removes contradictory guidance before ingest work starts.
- **Migration & Backward Compatibility:** No shipped spine artifacts or `.apkg` yet; only planning text and CLI scaffold exist. Updating context/spec does not break clients or data formats.
- **Observability & SRE Debuggability:** N/A for production ops. Success is observable by reading context + product spec against research recommendations (A1–C2 spine, hierarchical deck, NOTICE deliverable).
- **Long-Term Tech Debt:** Encoding decisions only in ROADMAP (outside OpenSpec apply/archive) invites drift. A product capability archived into `openspec/specs/` keeps the lock in the same system later phases implement against. Risk: over-specifying enrichment license strategy before Phase 2—mitigated by stating NOTICE as required deliverable without freezing ShareAlike policy for gloss layers.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Replace LexiCore-as-primary wording in OpenSpec `context` with CEFR-J (A1–B2) + Octanove (C1–C2) as primary spine and LexiCore-5000 as optional A1–C1 left-join overlay (rank / Oxford-likeness / frequency evidence / coverage), not a sole spine and not a membership filter for any band.
  - Record packaging: one hierarchical Anki deck (root → CEFR subdecks A1…C2) as the v1 redistributable shape.
  - Record non-commercial redistribution intent (declared in the co-shipped `NOTICE` file) and that license composition (BY / BY-SA layers, citation for CEFR-J, co-shipped NOTICE) is a first-class deliverable of the deck pipeline.
  - Install a durable living `product` capability at `openspec/specs/product/spec.md` during apply (from the change delta).
  - Reflect the same spine/packaging lock in README (no soft “planned” wording).
- **Out-of-Scope Non-Goals:**
  - Any Python/CLI/pipeline code, dependency adds, or spine ingest.
  - Pinning exact spine download URL / checksums (Phase 1).
  - Choosing lemma×POS vs lemma-only note identity.
  - Resolving ShareAlike strategy for enrichment glosses vs accepting SA on the published enrichment layer (Phase 2+; only require that composition stay separable and documented).
  - Requiring LexiCore overlay for v1 (remains optional).
  - Audio, MWU, AnkiWeb, CI, commercial redistribution.

## 4. Alternatives Weighed

- **Alternative 1:** Keep LexiCore as sole spine and drop C2. - **Rejected by author:** Project and research require A1–C2; LexiCore stops at C1.
- **Alternative 2:** Separate Anki decks per CEFR band. - **Rejected by author:** Research and ROADMAP already chose one hierarchical deck; split products add packaging and learner UX complexity without unblocking C2.
- **Alternative 3:** Update ROADMAP only; leave OpenSpec context stale. - **Rejected by author:** Agents and OpenSpec workflows read `config.yaml` context first; ROADMAP alone does not stop re-litigation.
- **Alternative 4:** Full license NOTICE file and enrichment SA policy in this change. - **Rejected by author:** Phase 0 only locks that NOTICE/composition is mandatory; drafting the full NOTICE and SA policy needs enrichment source choices from Phase 2.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `product`: Durable product constraints for vocabulary spine selection, deck packaging shape, commercial intent, and license/NOTICE deliverables that later pipeline phases MUST respect.
- **Modified Capabilities:**
  - (none — `cli` scaffold behavior unchanged)

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** OpenSpec project context; living product specification; short README product wording.
- **Estimated File Scope:** `openspec/config.yaml` (context block only); `openspec/specs/product/spec.md` (created at apply from change delta); `README.md` (brief product paragraph); no `src/` or `tests/` changes.
