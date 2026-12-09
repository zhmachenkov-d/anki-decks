# Goldfish Review Gauntlet Report

* **Reviewed Package:** `proposal.md`, `specs/**/*.md`, `design.md`
* **Audit Mode:** EGM Multi-Lens Review Gauntlet
* **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 clean rounds)

---

## 1. Reviewer Execution Status

| Stage | Reviewer Lens | Persona / Standard | Execution Status | Findings Count |
| :--- | :--- | :--- | :--- | :--- |
| **Stage 1** | Initial Zoom-Out | `egm-zoom-out` | completed | 1 Blocker, 4 Major, 3 Nit (Round 1) |
| **Stage 2** | Comprehension Test | `egm-comprehension` | completed | 2 Blocker, 7 Major, 4 Nit (Round 1) |
| **Stage 3** | Design Critique & TRIZ | `egm-design` / inventive | completed | 2 Blocker, 9 Major, 3 Nit (Round 1) |
| **Stage 4** | Intermediate Zoom-Out | anti-defensive bloat | completed | 1 Blocker, 4 Major, 6 Nit (post-fix) |
| **Stage 5** | Implementation Readiness | zero-decision audit | completed | 4 Blocker, 7 Major, 3 Nit (on pre-rewrite design) |
| **Clean A** | Full convergence | isolated Task | completed | 0 Blocker, 0 Major |
| **Clean B** | Full convergence | isolated Task | completed | 0 Blocker, 0 Major |

Isolated reviewers: [Stage 1](9e8a5ca3-e31f-4cc4-bf00-6cdc5b81d6a1), [Stage 2](68658baa-4e29-47e7-8c42-258e175fcd6b), [Stage 3](123ab55d-ee5f-4b00-80a0-1912253b7f14), [Stage 5](404fc774-02ad-473e-a63e-87a3662b0143), [Stage 4](c3e8601d-293b-4592-a81d-6bfa7590079b), [Clean A+B](12c54a18-b88b-4e10-8163-4c09184f3cdf).

---

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

Adds Phase 1 ingest that turns two pinned OLP vocabulary CSVs (CEFR-J A1–B2, Octanove C1/C2) into a deterministic local inventory (`lemma`, `pos`, `cefr`, `provenance`) via `anki-decks spine build`, writing `spine.csv` + `manifest.json`. Enrichment, Anki packaging, LexiCore, and HF merges are out of scope. Tests stay offline on tiny fixtures.

### How this system works

Package `pins.json` holds commit-pinned HTTPS URLs, sha256, license, and attribution. Build resolves cache (hit / offline miss fail / online miss or mismatch re-fetch with no redirects, host allowlist, size cap, basename filenames). Rows load through one `load_profile`, merge with CEFR-J-first / in-file first-wins, require a C2 octanove row, then atomically-ish write temps and replace. CLI keeps bare exit 0 and exposes `spine build` with path/`--offline` flags.

---

## 3. Prioritized Findings Ledger (Blockers -> Major -> Nits)

### Finding 1: Checksum hard-fail vs re-download - Severity: 🔴 Blocker

* **Reviewer Lens:** Stage 1 / 2 / 3
* **Affected Document & Scope:** proposal, spine spec, design cache algorithm
* **Discrepancy Description:** Specs said any mismatch fails; design re-fetched when online.
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** Unified on offline-mismatch fail; online mismatch re-fetch once then fail if still wrong; scenarios updated.

### Finding 2: SSRF / redirects / path escape - Severity: 🔴 Blocker

* **Reviewer Lens:** Stage 3
* **Affected Document & Scope:** `design.md` download path
* **Discrepancy Description:** Unchecked `urlopen` + redirects; `filename` join escape.
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** HTTPS + `raw.githubusercontent.com` allowlist; redirects refused; basename-only filenames; max download bytes.

### Finding 3: Placeholder sha256 / zero-decision gaps - Severity: 🔴 Blocker

* **Reviewer Lens:** Stage 5
* **Affected Document & Scope:** `design.md` pins
* **Discrepancy Description:** FILL tokens and open ORs blocked apply.
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** Locked digests for OLP commit `d4e45b75…`; exact fixtures; `BuildResult`/`write_artifacts`/`load_profile` fully specified.

### Finding 4: `.gitignore` “exactly two lines” - Severity: 🔴 Blocker

* **Reviewer Lens:** Stage 4
* **Affected Document & Scope:** `design.md` Step 3
* **Discrepancy Description:** Would wipe existing ignore rules.
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** Append-only `data/cache/` and `data/spine/`.

### Finding 5: Module / loader YAGNI - Severity: 🟡 Major

* **Reviewer Lens:** Stage 1
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** Collapsed to `model.py` + `ingest.py`; single `load_profile`.

### Finding 6: CLI offline success impossible without pins path - Severity: 🟡 Major / Blocker (late Clean A)

* **Reviewer Lens:** early Clean A
* **Disposition (Resolution Triage):** PROPOSE FIX
* **Applied Resolution Patch:** API tests use `pins=`; CLI success may monkeypatch `load_pins` only; cache seeded with fixture filenames.

### Finding 7: Band ownership / C2 gate / CEFR-J-wins tension - Severity: 🟡 Major

* **Reviewer Lens:** Stage 3
* **Disposition (Resolution Triage):** PROPOSE FIX + document exception
* **Applied Resolution Patch:** Per-source band allowlists; require C2 octanove row; Decision 5 records overlap exception (CEFR-J wins).

### Finding 8: License fields without full NOTICE - Severity: 🟡 Major

* **Reviewer Lens:** Stage 3 / 4
* **Disposition (Resolution Triage):** PROPOSE FIX (partial) / CONTEST full NOTICE
* **Applied Resolution Patch:** license + attribution on pins/manifest; full NOTICE remains Phase 2+ / redistributable deck.

### Finding 9: Accepted nits / contests

* Nested `spine build` kept (ROADMAP naming) — CONTEST Stage 1 flat command.
* Hybrid fetch kept (explore) — CONTEST full CSV vendoring.
* Exception subclasses kept for message contracts — CONTEST Stage 4 single-error nit.
* Online re-fetch kept — CONTEST Stage 1 hard-fail-only.
* `bands` histogram dropped (YAGNI).
* README stays under `## CLI`.

---

## 4. Convergence & Verification Sign-Off

* **Round 1 Status:** Multiple Blockers/Majors across Stages 1–5 (addressed in place).
* **Round 2 (Clean Pass A+B):** 0 Blockers, 0 Majors ([convergence](12c54a18-b88b-4e10-8163-4c09184f3cdf)).
* **Final Verdict:** ✅ **APPROVED FOR TASK GENERATION AND IMPLEMENTATION**
