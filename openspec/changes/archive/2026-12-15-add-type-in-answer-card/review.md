# Goldfish Review Gauntlet Report

- **Reviewed Package:** `proposal.md`, `specs/**/*.md`, `design.md`
- **Audit Mode:** EGM Multi-Lens Review Gauntlet
- **Convergence Status:** PASSED (0 Blockers, 0 Majors across 2 consecutive clean rounds)

---

## 1. Reviewer Execution Status

| Stage              | Reviewer Lens            | Persona / Standard | Execution Status | Findings Count                                                         |
| :----------------- | :----------------------- | :----------------- | :--------------- | :--------------------------------------------------------------------- |
| **Stage 1**        | Initial Zoom-Out         | isolated Task      | completed        | 0 Blocker, 3 Major, 3 Nit — [S1](285269c0-ec26-4ef3-9a84-46ff61f4a894) |
| **Stage 2**        | Comprehension            | isolated Task      | completed        | 0 Blocker, 7 Major, 4 Nit — [S2](7f0c7fa4-a1cd-4746-9faa-9555751cfae0) |
| **Stage 3**        | Design / TRIZ            | isolated Task      | completed        | 3 Blocker, 4 Major, 3 Nit — [S3](4b66a92d-0e7e-4726-aa6b-dfbae5f2f5c0) |
| **Stage 5**        | Implementation Readiness | isolated Task      | completed        | 3 Blocker, 6 Major, 3 Nit — [S5](e91a3502-0848-4df2-9c1f-c2192539041d) |
| **Round-1 triage** | Synthesis + patches      | parent             | completed        | Blockers/Majors applied to proposal/specs/design                       |
| **Stage 4**        | Anti-Defensive Bloat     | isolated Task      | completed        | 0 Blocker, 2 Major, 4 Nit — [S4](d76e3485-0358-49e5-b45a-bbd572992432) |
| **Clean Q1**       | Final consecutive #1     | isolated Task      | completed        | 0 Blocker, 0 Major — [Q1](7b28cf1d-9979-49ad-9abf-b0ca754a9459)        |
| **Clean Q2**       | Final consecutive #2     | isolated Task      | completed        | 0 Blocker, 0 Major — [Q2](2d86d582-e75c-4059-a3fe-3017e587c670)        |

---

## 2. Naive Reader Comprehension Paraphrase (Stage 2)

### What this system does

Redistributable Anki deck for EN↔RU lemmas currently ships only recognition (English word → gloss/forms/examples). This change adds a Production sibling: from `pos` + Russian gloss, type the English `lemma` via Anki `{{type:…}}`. Both templates live as sibling cards in existing CEFR subdecks; no new hierarchy or note fields. Notetype becomes `anki_decks_en_ru_v3` with a new id so imported v2 collections keep the old type.

### How this system works

`notes build` still writes seven-field `notes.csv`, but `note_type.json` gains a `templates` array (Recognition, then Production) with locked HTML; manifest stays `notes.v2` with `note_type_name` → v3. `pack build` validates dual templates (legacy single-template fails), builds genanki2 notetype with fixed ids, and emits one Anki note per lemma → two cards in `English CEFR::<cefr>`. Guids use the new notetype id (v2→v3 reimport does not update-by-guid).

---

## 3. Prioritized Findings Ledger (selected)

### Finding A: Proposal claimed GUID reuse; design bumps `NOTE_TYPE_ID` — Severity: 🔴 Blocker → FIXED

- **Reviewer Lens:** `egm-design` / Stage 3
- **Disposition:** PROPOSE FIX (keep id bump; rewrite honesty) — CONTEST TRIZ “reuse v2 id” for v1 (unverified Anki additive-template path; same pattern as prior bumps).
- **Applied Resolution Patch:** Proposal/design/spec state v2→v3 creates parallel notes; README delete-before-import; reimport-by-guid scoped to same-id rebuilds; Alt 8 records rejected same-id approach.

### Finding B: Soft-alias vs hard-delete + `TEMPLATE_IDS` OR + open SchemaError strings — Severity: 🔴 Blocker → FIXED

- **Reviewer Lens:** Stage 1 / Stage 5
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Hard-remove `FRONT_TEMPLATE`/`BACK_TEMPLATE`; `TEMPLATE_IDS` keyed by notes name constants only; locked `templates` length/type error string; element failures prefix `invalid note_type.json: templates`; concrete pack test pins (2N cards, two template names, wrong-name fixture v3-shaped).

### Finding C: Card 1/2 vs Recognition/Production; soft `notes.v2`; undefined “answer rule” / field order / ids in specs — Severity: 🟡 Major → FIXED

- **Reviewer Lens:** Stage 2
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Goals use exact HTML + template names; `notes.v2` locked; field order listed; pack spec pins `NOTE_TYPE_ID` / template ids 1–2 / `FIELD_IDS` unchanged.

### Finding D: Sibling bury + type-in case + multi-POS framed as edge — Severity: 🟡 Major → FIXED

- **Reviewer Lens:** Stage 3
- **Disposition:** PROPOSE FIX (document); DECLINE changing Production front or shipping deck-options JSON.
- **Applied Resolution Patch:** Decision 1/2 + README Step 3 document bury on/off, lowercase stored lemma, multi-POS as common corpus noise.

### Finding E: Stage-4 overlock (`extra key(s):` MUST + operator MUST in pack) — Severity: 🟡 Major → FIXED

- **Reviewer Lens:** Stage 4
- **Disposition:** PROPOSE FIX
- **Applied Resolution Patch:** Pack scenario requires `SchemaError` without pinning extras-vs-missing message; operator delete-before-import stays proposal/design/README only; factual no-update-across-ids remains in pack.

### Finding F: `notes.v3` / `pack.v1` card_count / drop `CARD_TEMPLATES` — Severity: 🟡 Major → DECLINED (selected)

- **Disposition:** DECLINE notes/pack schema bumps (CSV/`pack.v1` key set unchanged; fail-closed validation + tests are the signal). CONTEST removing `CARD_TEMPLATES` (single oracle for writer + pack).

Accepted nits: long requirement-text warnings from `openspec validate`; optional template-id readback attribute name; pack parenthetical `note(...)` API wording.

---

## 4. Convergence & Verification Sign-Off

- **Round 1 Status:** Blockers/Majors on GUID honesty, Zero-Decision gaps, naming/schema soft locks, bury/type-in docs, then Stage-4 overlock
- **Round 2 (Clean Pass):** 0 Blockers, 0 Majors — Q1 + Q2
- **Final Verdict:** ✅ **APPROVED FOR TASK GENERATION AND IMPLEMENTATION**
