# Goldfish Review Gauntlet Report

- **Reviewed Package:** `proposal.md`, `specs/**/*.md`, `design.md`
- **Audit Mode:** EGM Multi-Lens Review Gauntlet
- **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 clean rounds)

---

## 1. Reviewer Execution Status

| Stage       | Reviewer Lens                   | Persona / Standard       | Execution Status | Findings Count                       |
| :---------- | :------------------------------ | :----------------------- | :--------------- | :----------------------------------- |
| **Stage 1** | Initial Zoom-Out                | `egm-zoom-out`           | completed        | 3 Major, 1 Nit (Round 1)             |
| **Stage 2** | Comprehension Test              | `egm-comprehension`      | completed        | 4 Major, 5 Nit (Round 1)             |
| **Stage 3** | Design Critique & TRIZ Catalyst | `egm-design` / inventive | completed        | 2 Blocker, 7 Major, 3 Nit (Round 1)  |
| **Stage 4** | Intermediate Zoom-Out           | anti-defensive bloat     | completed        | 1 Blocker, 4 Major, 3 Nit (post-fix) |
| **Stage 5** | Implementation Readiness        | zero-decision audit      | completed        | 2 Blocker, 5 Major, 2 Nit (Round 1)  |
| **Clean A** | Full convergence                | isolated Task            | completed        | 0 Blocker, 0 Major                   |
| **Clean B** | Full convergence                | isolated Task            | completed        | 0 Blocker, 0 Major                   |

---

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

Docs-only Phase 0 lock of product constraints: CEFR-J (A1–B2) + Octanove (C1–C2) as primary spine, LexiCore-5000 as optional overlay (not sole spine / not membership filter), one hierarchical A1…C2 Anki deck, non-commercial intent declared in a co-shipped `NOTICE`, and license/NOTICE as first-class deliverables—written into OpenSpec context, a living `product` spec, and README.

### How this system works

Apply rewrites `openspec/config.yaml` `context:` (exact 2-space YAML body), installs living `openspec/specs/product/spec.md` from the change delta (`ADDED`→`Requirements`), replaces the README product blurb with fixed text (no “Planned spine”), then runs §6 content locks plus a git scope guard that allowlists those paths including `openspec/specs/product/`.

---

## 3. Prioritized Findings Ledger (Blockers -> Major -> Nits)

### Finding 1: LexiCore overlay could filter A1–C1 membership - Severity: 🔴 Blocker

- **Reviewer Lens:** `egm-design`
- **Affected Document & Scope:** `specs/product/spec.md` (overlay requirement)
- **Discrepancy Description:** Only C2 drop was forbidden; A1–C1 could be reduced to LexiCore intersection.
- **Rationale & Recommendation:** Add MUST NOT membership filter for any band + A1–C1 scenario.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Overlay requirement now forbids LexiCore presence/absence as membership filter for A1–C2; added scenario “Overlay does not filter A1–C1 membership”.

### Finding 2: Vague “equivalent merge” reopens spine identity - Severity: 🔴 Blocker

- **Reviewer Lens:** `egm-design`
- **Affected Document & Scope:** `specs/product/spec.md` spine requirement; `design.md` context paragraph
- **Discrepancy Description:** “Equivalent pinned merge” allowed Phase 1 to rename any list as spine.
- **Rationale & Recommendation:** Name CEFR-J + Octanove only; pin must be provenance-traceable to those sources.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Removed “equivalent”; pinned merge MUST trace only to CEFR-J and Octanove.

### Finding 3: YAML context paste missing indent - Severity: 🔴 Blocker

- **Reviewer Lens:** `egm-implementation-readiness`
- **Affected Document & Scope:** `design.md` Step 1 fence
- **Discrepancy Description:** Exact lines were flush-left while live YAML content uses 2-space indent.
- **Rationale & Recommendation:** Show required two leading spaces on every context content line.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Context fence now includes two-space indentation explicitly.

### Finding 4: Scope guard failed on untracked product directory - Severity: 🔴 Blocker

- **Reviewer Lens:** `egm-implementation-readiness` / Round 2
- **Affected Document & Scope:** `design.md` §6 awk guard
- **Discrepancy Description:** `git status --porcelain` reports `?? openspec/specs/product/` which missed exact-file allowlist.
- **Rationale & Recommendation:** Allow `openspec/specs/product` prefix paths.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Scope guard accepts product dir prefix and change-dir paths; path-filtered allowlist fixed.

### Finding 5: NOTICE “file OR metadata” contradiction - Severity: 🔴 Blocker

- **Reviewer Lens:** Stage 4 anti-bloat
- **Affected Document & Scope:** `specs/product/spec.md` NC vs NOTICE requirements
- **Discrepancy Description:** NC allowed NOTICE or license metadata; NOTICE requirement mandated a file.
- **Rationale & Recommendation:** Single rule: co-shipped `NOTICE` file; NC declared inside it.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Unified on co-shipped `NOTICE` file only; removed soft metadata OR and fused SA escape hatch.

### Finding 6: Living product not installed at apply - Severity: 🟡 Major

- **Reviewer Lens:** `egm-comprehension` / `egm-design`
- **Affected Document & Scope:** `proposal.md` goals vs `design.md` allowlist
- **Discrepancy Description:** Durable product claimed but apply only touched context + README.
- **Rationale & Recommendation:** Create `openspec/specs/product/spec.md` during apply from delta.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** Allowlist + Step 2 install living product; §6 locks all five requirements.

### Finding 7: README soft “Planned spine” - Severity: 🟡 Major

- **Reviewer Lens:** `egm-comprehension` / `egm-design`
- **Affected Document & Scope:** `design.md` README replacement text
- **Discrepancy Description:** Soft wording undercut normative SHALL.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** README text uses `Spine:` without “Planned”.

### Finding 8: Context-only / drop product+README as YAGNI - Severity: 🟡 Major

- **Reviewer Lens:** Stage 1 zoom-out / Stage 4
- **Affected Document & Scope:** `proposal.md` multi-surface goals
- **Discrepancy Description:** Reviewers argued context rewrite alone meets ROADMAP exit.
- **Rationale & Recommendation:** Context alone is soft and drifts; EGM requires specs; ROADMAP exit says Context/docs.
- **Disposition (Resolution Triage):** CONTEST
- **Applied Resolution Patch:** No removal. Kept context + living product + README; recorded Decision 2/3/4 in design.

### Finding 9: Incomplete §6 README / product locks - Severity: 🟡 Major

- **Reviewer Lens:** Round 2
- **Affected Document & Scope:** `design.md` §6
- **Discrepancy Description:** Missing hierarchical README lock and underspecified living-product checks.
- **Disposition (Resolution Triage):** PROPOSE FIX
- **Applied Resolution Patch:** §6 is sole canonical verify; locks all five product requirements + README hierarchical string; Steps defer to §6.

### Finding 10: Accepted nits (not blocking)

- Status Draft vs In Review — fixed to In Review on proposal.
- Overlay purpose list sync — closed list in spec + context.
- Card-field SHALLs remain in context only (Decision 7) — CONTEST as intentional Phase 0 boundary vs note-model Phase 3.
- Optional toolchain verify commented as optional — DECLINE requiring pytest for docs-only.

---

## 4. Convergence & Verification Sign-Off

- **Round 1 Status:** 2 Blockers (+ Stage 5 blockers), multiple Majors, Nits
- **Post-fix / Stage 4:** Additional Blocker (NOTICE OR) + Majors; fixed
- **Round 2 Status:** 1 Blocker (scope guard dir) + 2 Majors; fixed
- **Clean Pass A:** 0 Blockers, 0 Majors
- **Clean Pass B:** 0 Blockers, 0 Majors
- **Final Verdict:** ✅ **APPROVED FOR TASK GENERATION AND IMPLEMENTATION**
