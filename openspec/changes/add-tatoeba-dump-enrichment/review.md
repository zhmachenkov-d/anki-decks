# Goldfish Review Gauntlet Report

- **Change:** `add-tatoeba-dump-enrichment`
- **Schema:** egm
- **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 consecutive clean rounds Q1+Q2)

## 1. Stage Execution Summary

| Stage         | Reviewer Lens             | Execution Status | Findings Count                                     |
| ------------- | ------------------------- | ---------------- | -------------------------------------------------- |
| **Stage 1–5** | Zoom / Comp / Design / IR | completed (iter) | Multiple Blocker/Major rounds (I→P) fixed in-place |
| **Clean Q1**  | Final consecutive #1      | completed        | 0 Blocker, 0 Major                                 |
| **Clean Q2**  | Final consecutive #2      | completed        | 0 Blocker, 0 Major                                 |

Isolated clean-round reviewers (final): [Q1+Q2](be29c6c9-879c-4ca6-bb3e-69e391587363). Earlier fix rounds: J1/J2, K1/K2, L1/L2, M1/M2, N1/N2, O1/O2, P1/P2.

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

`enrich build` keeps FreeDict glosses and replaces the bundled pilot EN–RU pairs seed with two pinned Tatoeba weekly dumps (`sentences_detailed` + `links` from `downloads.tatoeba.org`). It derives eng/rus pairs at enrich time, attaches at most one filtered example per gloss row, writes the same layered artifacts, and records `pairs_source=tatoeba_exports`. Offline CI uses tiny fixture archives, not live Tatoeba.

### How this system works

Pins → hybrid cache (allowlist + 512 MiB + 600s timeout for all pins) → open each `.tar.bz2` (`r:bz2`, exact member basename once) → index eng/rus sentences → walk links → derive sorted EN–RU pairs → existing `join_enrichment` / `select_example` → gloss/examples/manifest/NOTICE. Pilot TSV and bundle path are deleted.

## 3. Prioritized Findings Ledger (selected)

### Finding A: openspec MODIFIED renamed pin scenario — Severity: 🔴 Blocker → FIXED

- **Disposition:** PROPOSE FIX
- **Resolution:** Restored scenario title `Pin configuration names both sources`; updated THEN for three pins; `openspec validate` passes.

### Finding B: MAX_DOWNLOAD / timeout scope conflict — Severity: 🟡 Major → FIXED

- **Disposition:** PROPOSE FIX
- **Resolution:** Proposal, design, and hybrid-cache requirement all state 512 MiB + `timeout=600` for every enrichment pin (including FreeDict).

### Finding C: Zero-Decision derive / fixtures / tests — Severity: 🟡 Major → FIXED

- **Disposition:** PROPOSE FIX
- **Resolution:** Locked `_open_tar_member_text` + loaders + full `derive_en_ru_pairs` + full `build_enrichment` body; fixture CSVs; `make_tatoeba_archives` + `sys.path` import; cache/join/build/pipeline test contracts including checksum/offline/allowlist/missing-duplicate member.

### Finding D: Purpose / ADDED dump-derive requirement — Severity: 🟡 Major → FIXED

- **Disposition:** PROPOSE FIX
- **Resolution:** Delta Purpose updated; ADDED requirement covers dump open/derive, SchemaError templates, digit ids, last-wins.

### Finding E: Requirement-length warnings — Severity: 🟢 Nit → DECLINED

- **Disposition:** DECLINE
- **Resolution:** `openspec validate` length warnings only; behavior remains scenario-covered; no split needed for implementability.

## 4. Convergence

- **Clean Pass Q1:** 0 Blockers, 0 Majors
- **Clean Pass Q2:** 0 Blockers, 0 Majors

**Final Verdict:** ✅ APPROVED FOR TASK GENERATION AND IMPLEMENTATION
