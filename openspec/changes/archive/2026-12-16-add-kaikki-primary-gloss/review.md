# Goldfish Review Gauntlet Report

- **Reviewed Package:** `proposal.md`, `specs/**/*.md`, `design.md`
- **Audit Mode:** EGM Multi-Lens Review Gauntlet
- **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 consecutive clean rounds)

---

## 1. Reviewer Execution Status

| Stage        | Reviewer Lens            | Persona / Standard | Execution Status                                                | Findings Count                                                         |
| :----------- | :----------------------- | :----------------- | :-------------------------------------------------------------- | :--------------------------------------------------------------------- |
| **Stage 1**  | Initial Zoom-Out         | isolated Task      | completed                                                       | 0 Blocker, 3 Major, 2 Nit — [S1](14bd70e6-f745-403d-909a-c1edcf6dada4) |
| **Stage 2**  | Comprehension            | isolated Task      | completed                                                       | 1 Blocker, 6 Major, 3 Nit — [S2](ff23607b-42cc-4483-9cb4-56b554055f38) |
| **Stage 3**  | Design / TRIZ            | isolated Task      | completed                                                       | 2 Blocker, 5 Major, 3 Nit — [S3](e802d33d-06bc-48e1-9d51-09afabd11f31) |
| **Stage 5**  | Implementation Readiness | isolated Task      | completed                                                       | 2 Blocker, 8 Major, 3 Nit — [S5](576070b9-b5c0-4b03-9a49-b149d79ec175) |
| **Stage 4**  | Anti-bloat               | isolated Task      | completed                                                       | 1 Blocker, 4 Major, 5 Nit — [S4](88db6e2d-461c-48e6-a94c-a4605ffd2230) |
| **Clean Q1** | Final consecutive #1     | completed          | 0 Blocker, 0 Major — [Q1](05997371-0dcc-4512-b25b-dfe9072ba22d) |
| **Clean Q2** | Final consecutive #2     | completed          | 0 Blocker, 0 Major — [Q2](00ebb0b6-2163-41bb-be4b-dd2d0cf27a7a) |

Earlier dirty clean passes (pre Stage-4 `act` fix): [pre-Q1](9869f426-8568-4138-96b3-5d64882ef7f5), [pre-Q2](ccf04364-b949-4e5f-b692-cc0938ac13f1).

---

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

Enrichment makes learner RU glosses come primarily from a package-bundled kaikki/Wiktionary-derived CSV (`kaikki-en-ru-gloss.csv`), with FreeDict only when that extract misses, and a thin package override CSV winning over both (including forced goldens for `act`/`do`/`achieve`). Offline extract regenerates the pin; `enrich build` never reads raw kaikki dumps. Output gains `match_kind=kaikki` and an `enrichment.v4` manifest counter.

### How this system works

Offline `gloss_extract` streams English kaikki JSONL, maps POS via morph’s `KAIKKI_POS_TO_SPINE`, accumulates RU `senses[].translations[]` with `lang_code == "ru"` / non-empty `word`, ranks with shared demotion then cross-sense frequency, and writes one row per `(lemma, pos)`. Enrich join is override → exact kaikki → ranked FreeDict (no kaikki slash / lemma_fallback). Empty-URL pin resolves like morph (cache/bundle + hatch force-include); scorer lives in `gloss_rank.py`.

---

## 3. Prioritized Findings Ledger (selected)

### Finding A: Demotion alone cannot deliver pedagogical wins — Severity: 🔴 Blocker → FIXED

- **Lenses:** S2, S3
- **Disposition:** PROPOSE FIX — extract tie-break by cross-sense frequency; package golden overrides for `act`/`do`/`achieve`; Heilmeier exams updated accordingly.

### Finding B: Translation extract schema / field hedges — Severity: 🔴 Blocker → FIXED

- **Lenses:** S2, S3, S5
- **Disposition:** PROPOSE FIX — lock `lang_code == "ru"` + `word` only; accumulate across objects then rank once; miniature JSONL fixture contract.

### Finding C: Missing wheel force-include / join signatures — Severity: 🔴 Blocker → FIXED

- **Lens:** S5
- **Disposition:** PROPOSE FIX — allowlist `pyproject.toml` force-include; lock `load_kaikki_gloss_index`, `select_gloss`, `join_enrichment` (7-tuple), `write_artifacts`, `EnrichBuildResult`, five-pin `SchemaError` message.

### Finding D: Kaikki slash walker parallel to FreeDict — Severity: 🟡 Major → FIXED

- **Lens:** S1
- **Disposition:** PROPOSE FIX — YAGNI drop kaikki slash; FreeDict `slash_variant` retains slash lemmas; spec scenario asserts no kaikki slash.

### Finding E: Scorer placement hedges / first-wins vs accumulate — Severity: 🟡 Major → FIXED

- **Lenses:** S1, S2, S5
- **Disposition:** PROPOSE FIX — new `gloss_rank.py`; ingest + extract import it; extract accumulates; join/override first-wins only at CSV load.

### Finding F: Stage-4 `act` override vs kaikki-primary scenario collision — Severity: 🔴 Blocker → FIXED

- **Lens:** S4
- **Disposition:** PROPOSE FIX — kaikki-primary join scenario uses `house,noun,дом`; goldens remain override-only.

### Finding G: Full FreeDict end-state restated in delta — Severity: 🟡 Major → DECLINED

- **Lens:** S4
- **Disposition:** DECLINE — living enrichment specs lag unarchived FreeDict-selector change; delta must carry coherent end-state for sync; OpenSpec MODIFIED retains baseline slash/ranking scenarios.

Accepted nits: long requirement-text warnings from `openspec validate` (same style as living enrichment spec); dump sha recorded in PR text not a second pin; corrupt-cache/concurrency morph limitations out of scope.

---

## 4. Convergence & Verification Sign-Off

- **Round 1 Status:** Blockers/Majors on ranker entailment, extract schema, force-include/signatures, slash YAGNI, scorer home, then Stage-4 `act` scenario collision
- **Round 2 (Clean Pass):** 0 Blockers, 0 Majors — Q1 + Q2 after Stage-4 fix
- **Final Verdict:** ✅ **APPROVED FOR TASK GENERATION AND IMPLEMENTATION**
