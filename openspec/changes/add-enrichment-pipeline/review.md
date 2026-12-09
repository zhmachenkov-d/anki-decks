# Goldfish Review Gauntlet Report

- **Reviewed Package:** `proposal.md`, `specs/**/*.md`, `design.md`
- **Audit Mode:** EGM Multi-Lens Review Gauntlet
- **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 clean rounds)

---

## 1. Reviewer Execution Status

| Stage           | Reviewer Lens            | Persona / Standard       | Execution Status | Findings Count                       |
| :-------------- | :----------------------- | :----------------------- | :--------------- | :----------------------------------- |
| **Stage 1**     | Initial Zoom-Out         | `egm-zoom-out`           | completed        | 1 Blocker, 6 Major, 5 Nit            |
| **Stage 2**     | Comprehension Test       | `egm-comprehension`      | completed        | 0 Blocker, 9 Major, 6 Nit            |
| **Stage 3**     | Design Critique & TRIZ   | `egm-design` / inventive | completed        | 4 Blocker, 10 Major, 7 Nit           |
| **Stage 5**     | Implementation Readiness | zero-decision audit      | completed        | 6 Blocker, 16 Major, 8 Nit           |
| **Stage 4**     | Intermediate Zoom-Out    | anti-defensive bloat     | completed        | 0 Blocker, 4 Major, 8 Nit (post-fix) |
| **Clean A**     | Full convergence         | isolated Task            | completed        | 0 Blocker, 5 Major → fixed           |
| **Clean B**     | Full convergence         | isolated Task            | completed        | 1 Blocker (CSV quoting) → fixed      |
| **Clean A2/B2** | Retries                  | isolated Task            | completed        | proposal casefold Major → fixed      |
| **Clean A3**    | Retry                    | isolated Task            | completed        | hatch replace Blocker → fixed        |
| **Clean B3**    | Retry                    | isolated Task            | completed        | CLEAN                                |
| **Clean A4+B4** | Final consecutive        | isolated Task            | completed        | 0 Blocker, 0 Major                   |

Isolated reviewers: [Stage 1](54a7bbd9-9f5b-4614-aca1-4963aa3b1cd2), [Stage 2](b6b9448f-10eb-4254-8285-e8c7c01b5d8e), [Stage 3](d82b2146-7cfe-46b9-95ce-0e9215d47140), [Stage 5](d1de1234-9800-4ddb-8b47-78d7a3ecf994), [Stage 4](78668755-e5f5-451d-846a-f4aaacb69bc2), [Clean A](bf76482c-ade1-4ceb-88b1-10fde436f199), [Clean B](c92a86b6-8c5d-488a-b086-3f31acd37e5a), [Clean A2](2c6506a9-a47f-4d67-97c7-5000f0cf67be), [Clean B2](afb09260-a490-4b1b-a302-bdbb59c1d714), [Clean A3](d2ac3b92-3a0a-4352-87fe-c7354be637b0), [Clean B3](d8ef2a50-afb9-4773-a1d4-b065e1baba36), [Clean A4](a712ca60-f423-4dcd-bd18-515759a16c2d), [Clean B4](2fd44036-3351-4b40-a131-55ae0e530721).

---

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

Reads an existing spine CSV and builds a separable enrichment layer: required RU glosses from pinned FreeDict eng-rus, optional EN–RU examples from a bundled pilot pairs seed (Tatoeba export column schema, not a live dump), plus `manifest.json` and NOTICE. Rows without gloss are dropped from enrichment; missing examples do not drop gloss rows. CLI: `anki-decks enrich build`.

### How this system works

Two pins: FreeDict HTTPS `src.tar.xz` (cache/fetch with allowlist/checksum) and bundled pairs TSV copied into cache. TEI parse builds lemma→(pos,gloss) index; join uses POS alias map then lemma fallback; examples filter by token + length 3..120. Artifacts written via temps then sequential replace; tests stay offline on fixture-N.

---

## 3. Prioritized Findings Ledger (Blockers -> Major -> Nits)

### Finding 1: Incomplete `select_gloss` control flow - Severity: 🔴 Blocker

- **Reviewer Lens:** Stage 1 / 2 / 3 / 5
- **Affected Document & Scope:** `design.md` select_gloss
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Locked exact Python with POS miss → `lemma_fallback` and unknown POS → `lemma_fallback`.

### Finding 2: “Atomic” three-file write vs sequential replace - Severity: 🔴 Blocker

- **Reviewer Lens:** Stage 2 / 3
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Spec aligned to spine-style temp+replace; crash between replaces may mismatch until next success.

### Finding 3: Tatoeba pin / license honesty - Severity: 🔴 Blocker

- **Reviewer Lens:** Stage 3
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Pilot schema seed wording; `pairs_source=pilot_schema_seed`; honest pin license/attribution; README/NOTICE updated.

### Finding 4: Zero-decision gaps (TEI fixture, write_artifacts, build wiring) - Severity: 🔴 Blocker

- **Reviewer Lens:** Stage 5
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Exact TEI bytes; full `write_artifacts`/`build_enrichment` steps with `by_id` paths; `NOTICE_TEXT` constant; manifest key lock.

### Finding 5: Unquoted commas in `expected_examples.csv` - Severity: 🔴 Blocker

- **Reviewer Lens:** Clean B
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** RFC quoting for `Hello, world!` / `Привет, мир!`.

### Finding 6: Hatch force-include would drop spine pins - Severity: 🔴 Blocker

- **Reviewer Lens:** Clean A3
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Merge/append enrichment keys; keep existing spine entry.

### Finding 7: Shared fetch kit / Pin type duplication - Severity: 🟡 Major

- **Reviewer Lens:** Stage 1 / 3
- **Disposition:** CONTEST
- **Applied Resolution Patch:** Decision 5 — intentional thin duplication; no shared HTTP kit this change.

### Finding 8: Spec↔design gaps (headers, length band, stderr, lower vs casefold) - Severity: 🟡 Major

- **Reviewer Lens:** Clean A / B2
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Spec now locks headers, 3..120 band, CLI stderr `error:`; all paths use `str.lower` like spine.

### Finding 9: NOTICE copy vs embedded constant - Severity: 🟡 Major

- **Reviewer Lens:** Stage 4
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Spec requires identical bytes to repo-root NOTICE; design embeds `NOTICE_TEXT` for output and apply writes the same bytes to repo root.

### Finding 10: Accepted nits / contests

- Full Tatoeba dump parse deferred — CONTEST Stage 3 “operator path” expansion.
- `attribution_filters_applied` stub removed from normative MUST — PROPOSE FIX (anti-bloat).
- Shared spine/enrichment module — CONTEST (YAGNI).

---

## 4. Convergence & Verification Sign-Off

- **Round 1 Status:** Multiple Blockers/Majors across Stages 1–5 (addressed in place); Stage 4 post-fix Majors addressed.
- **Final consecutive clean rounds:** Clean A4 + Clean B4 → 0 Blockers, 0 Majors.
- **Final Verdict:** ✅ **APPROVED FOR TASK GENERATION AND IMPLEMENTATION**
