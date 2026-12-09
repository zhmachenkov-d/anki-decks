# Technical Design: Align OpenSpec spine and packaging context

- **Status:** In Review
- **Target Release:** Phase 0 (docs / OpenSpec context)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Make OpenSpec project context, a durable living `product` spec, and the README state the same spine, packaging, and license decisions already recorded in research and ROADMAP Phase 0, so later work does not treat LexiCore as the sole spine or filter membership through LexiCore.
2. **How is it done today, and what are the limits of current practice?** `openspec/config.yaml` still says LexiCore-5000 is the intended primary source. Research brief and ROADMAP already chose CEFR-J + Octanove (A1–C2) with LexiCore as optional overlay, one hierarchical deck, and non-commercial + NOTICE as product constraints. Agents reading context alone get the wrong spine. Main `openspec/specs/` has only `cli`.
3. **What is new in our approach and why do we think it will succeed?** Docs-only alignment: rewrite the `context:` block, install living `openspec/specs/product/spec.md` from the change delta during apply (so the lock is durable before a later archive pass), and mirror the same product intent in README without soft “planned” wording. No pipeline code.
4. **Who cares? If we are successful, what difference will it make?** Phase 1+ proposes stop re-arguing C2 coverage, A1–C1 membership vs LexiCore, deck hierarchy, and whether LexiCore can be the sole list. OpenSpec apply agents inherit correct constraints from context + living product spec.
5. **What are the risks?** Over-locking enrichment ShareAlike policy before sources are chosen; under-specifying so LexiCore-primary wording or LexiCore membership filters sneak back. Mitigation: require NOTICE + separable layers without freezing gloss SA strategy; use explicit replacement text and membership MUST NOTs.
6. **How much will it cost?** Minutes of editing; zero runtime/infra; no new dependencies.
7. **How long will it take?** One short apply pass after review convergence.
8. **What are the mid-term and final "exams" to check for success?** Mid-term: `openspec/config.yaml` context names CEFR-J + Octanove as primary spine, LexiCore as overlay-only, hierarchical deck, non-commercial intent, and NOTICE. Final: living `openspec/specs/product/spec.md` exists with the Phase 0 requirements; README product blurb matches without “Planned”; `src/` and tests untouched; docs verification commands exit 0.

### 2. System Architecture & Component Interaction

```text
research brief + ROADMAP Phase 0
        │
        ▼
┌───────────────────────┐
│ openspec/config.yaml  │  ← rewrite `context:` constraints (agent-facing)
│ context block         │
└───────────┬───────────┘
            │
            ▼
┌───────────────────────┐
│ openspec/specs/       │  ← living product spec installed at apply
│ product/spec.md       │
└───────────┬───────────┘
            │
            ▼
┌───────────────────────┐
│ README.md             │  ← one short human-facing product paragraph
└───────────────────────┘

No runtime components. CLI / spine ingest / .apkg packing unchanged.
```

- **Component Responsibilities:**
  - `openspec/config.yaml` `context:` — soft constraints injected into every OpenSpec artifact instruction for this repo.
  - `openspec/specs/product/spec.md` — normative SHALL/MUST contracts later phases implement (spine, overlay membership rules, packaging, NC intent, NOTICE).
  - `README.md` — human summary aligned with the lock; not a softer policy.
- **Protocol & API Contracts:** None. No CLI flags, modules, or data schemas in this change.

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Docs-only; no code**
  - **Rationale:** ROADMAP Phase 0 exit explicitly forbids code; locking text unblocks Phase 1 without fake scaffolding.
  - **Trade-off:** Product requirements are not yet enforced by runtime tests; enforcement starts when spine/pack changes implement them.
  - **Alternatives Considered:** Stub CLI flags asserting spine choice — rejected as speculative code.

- **Decision 2: New `product` capability instead of modifying `cli`**
  - **Rationale:** Spine/packaging/license are product boundaries, not CLI help/exit behavior. EGM requires a specs artifact; product is the correct capability path.
  - **Trade-off:** Extra spec path to maintain.
  - **Alternatives Considered:** Context-only with no product spec — rejected; leaves main specs without a durable lock and fails Phase 0 “do not re-litigate” goal once context drifts. Fold into `cli` — rejected.

- **Decision 3: Install living product spec during apply**
  - **Rationale:** Waiting for a later archive leaves main specs empty while claiming a durable lock.
  - **Trade-off:** Archive later may re-merge the same content; acceptable duplication for Phase 0 exit.
  - **Alternatives Considered:** Delta-only until archive — rejected by review (false “locked” state).

- **Decision 4: Keep README blurb; harden wording**
  - **Rationale:** ROADMAP Phase 0 exit says “Context/docs match”; README is the human doc surface already describing the product.
  - **Trade-off:** Three surfaces (context, product spec, README) must stay aligned.
  - **Alternatives Considered:** Drop README from scope — rejected; leaves humans on stale scaffold blurb.

- **Decision 5: NOTICE required as co-shipped `NOTICE` file; ShareAlike gloss strategy deferred**
  - **Rationale:** Research still open on accepting SA on enrichment vs non-SA gloss strategy; Phase 0 requires a concrete `NOTICE` file co-shipped with redistributable outputs and separable spine/enrichment artifacts. NC intent is declared inside that NOTICE.
  - **Trade-off:** Phase 2 must still decide SA policy for gloss layers; fused single-file enrichment+spine ships are out of product until a later change.
  - **Alternatives Considered:** Soft “NOTICE or equivalent metadata” — rejected; ambiguous. Freeze full NOTICE text now — rejected; depends on enrichment sources not chosen yet.

- **Decision 6: No new third-party dependencies**
  - **Rationale:** Docs-only; prefer stdlib / existing toolchain. Runtime and tool deps unchanged.
  - **Trade-off:** None.

- **Decision 7: Day-one card fields remain standing product context**
  - **Rationale:** Already project context before Phase 0; Phase 0 does not defer them. Enrichment _sources_ stay for later changes; the required card _fields_ stay in context.
  - **Trade-off:** Card-field SHALLs are not duplicated into `product` in this change (avoid scope creep into note-model Phase 3).
  - **Alternatives Considered:** Strip card fields from context — rejected; would regress day-one product constraints.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `openspec/specs/product/spec.md` — living product specification (Purpose + `## Requirements` with the same five requirements and scenarios as the change delta’s ADDED section, without ADDED/MODIFIED/REMOVED/RENAMED headers)
- **Existing Files to Modify:**
  - `openspec/config.yaml` — replace only the `context: |` string body (keep `schema:`, `rules:`, `operations:` untouched)
  - `README.md` — replace the first paragraph under `# anki-decks` with the exact product blurb below; leave Setup / CLI / Checks sections unchanged
- **Explicitly Prohibited Files:**
  - `src/**` — no Python changes
  - `tests/**` — no test changes
  - `pyproject.toml` — no dependency or packaging changes
  - `research/**` — research already done; do not rewrite the brief
  - `ROADMAP.md` — do not edit in this change
  - `openspec/specs/cli/spec.md` — unchanged
  - `.env.example`, `.gitignore`, `.devcontainer/**` — out of scope

### 5. Step-by-Step Execution Logic

#### Step 1: Rewrite OpenSpec context

In `openspec/config.yaml`, replace the `context: |` block body. Each content line MUST be indented with exactly two spaces (YAML block scalar content), matching the existing style at `openspec/config.yaml` (content begins at column 3). Use **exactly** these content lines (shown here with the required two leading spaces):

```text
  Product: export dictionaries into Anki decks (.apkg or equivalent importable decks).
  Default L2 is English; learner-facing glosses and explanations on cards are Russian.
  Card content from day one: L2 lemma with gender/POS where applicable, inflectional
  forms, example sentence(s), and RU translation — not bare lemma↔gloss only.
  Primary CEFR spine: CEFR-J (A1–B2) + Octanove (C1–C2), or a pin provenance-traceable
  only to those two named sources. LexiCore-5000 is an optional A1–C1 left-join overlay
  for rank / Oxford-likeness / frequency evidence / coverage stats — not the sole spine
  and not a membership filter for any band (do not drop C2-only or A1–C1 spine rows
  absent from LexiCore; never ship LexiCore POS as card metadata).
  Packaging: one hierarchical Anki deck (root → CEFR subdecks A1…C2) as the v1
  redistributable shape, not separate per-band products.
  Redistribution intent: non-commercial for v1; declare it in the co-shipped NOTICE file.
  License composition (CEFR-J citation, CC BY / BY-SA layers) and a co-shipped NOTICE
  are first-class deliverables; keep spine vs enrichment separable for redistributable
  builds. Do not redistribute Oxford lists or LexiDeck paid translations/audio as
  project data.
  Schema/enrichment source picks for forms, examples, and RU glosses remain for later
  changes; optional NC sources (e.g. EFLLex as A1–C1 difficulty signal) are allowed
  under non-commercial intent and must not redefine the spine.
  Implementation language: latest CPython 3 (project targets 3.14+).
  Package and manage with uv; project config lives in pyproject.toml.
  Tooling: Ruff (lint + format), ty (type check), pytest (tests).
  Annotate public APIs; prefer stdlib; justify every new dependency in design.md.
  AI-authored code bar: minimal diffs, no speculative abstractions or config,
  surgical edits only, simplicity over flexibility, verifiable success criteria.
  Every behavior change needs automated tests; verify with ruff, ty check, and
  pytest before considering work done.
  OpenSpec artifacts (proposal, specs, design, review, tasks) are written in English.
  Prefer small, reviewable changes; land via PR, never push directly to main.
  Do not treat leftover .env.example "lingua"/Deepseek stack as product requirements
  unless a change explicitly adopts that stack.
  Default workflow schema is egm (Elephant-Goldfish). Use --schema spec-driven only
  when the user explicitly asks for the lighter path.
```

After editing, run the canonical verification block in §6 (Context locks). Do not invent alternate patterns.

#### Step 2: Install living product spec

Create `openspec/specs/product/spec.md` by copying the change delta at `openspec/changes/align-openspec-spine-context/specs/product/spec.md` with these transforms only:

1. Title: use `# product Specification`.
2. Keep `## Purpose` unchanged.
3. Rename `## ADDED Requirements` to `## Requirements`.
4. Do not include `## MODIFIED` / `## REMOVED` / `## RENAMED` headers (living spec must not use delta-only headers).
5. Keep every `### Requirement:` and `#### Scenario:` block identical to the delta.

After creating, run the canonical verification block in §6 (Living product locks).

#### Step 3: Align README product blurb

Replace the current first body paragraph:

```markdown
Export English dictionaries into Anki decks with Russian learner-facing glosses. This repo is at the Python scaffold stage (CLI entrypoint only; export pipeline comes later).
```

with **exactly**:

```markdown
Export English→Anki decks with Russian learner-facing glosses. Spine: CEFR-J (A1–B2) + Octanove (C1–C2) with optional LexiCore-5000 overlay (not a membership filter); packaging is one hierarchical deck (root → CEFR subdecks). This repo is at the Python scaffold stage (CLI entrypoint only; export pipeline comes later).
```

Leave `## Setup`, `## CLI`, and `## Checks` untouched. Then run §6 (README locks).

#### Step 4: Scope guard and docs-only verification

Allowlist for implementation edits is exactly:

- `openspec/config.yaml`
- `openspec/specs/product/spec.md` (and the parent path `openspec/specs/product/` when git reports an untracked directory)
- `README.md`

Planning artifacts under `openspec/changes/align-openspec-spine-context/` may already exist and are not part of the apply allowlist check.

Run the §6 scope-guard script. Docs-only: do not add dependencies or Python tests. Optional toolchain sanity is listed in §6 but is not required to prove Phase 0 docs locks.

### 6. Verification Commands & Regression Tests

Canonical verify (run after all steps; every command must exit 0):

```bash
# Context locks
rg -q "Primary CEFR spine: CEFR-J" openspec/config.yaml
rg -q "optional A1–C1 left-join overlay" openspec/config.yaml
rg -q "hierarchical Anki deck" openspec/config.yaml
rg -q "non-commercial for v1" openspec/config.yaml
rg -q "co-shipped NOTICE" openspec/config.yaml
! rg -q "Intended primary source \\(to validate\\): LexiCore" openspec/config.yaml

# Living product locks
test -f openspec/specs/product/spec.md
rg -q "## Requirements" openspec/specs/product/spec.md
rg -q "### Requirement: CEFR spine covers A1 through C2 via CEFR-J and Octanove" openspec/specs/product/spec.md
rg -q "### Requirement: LexiCore-5000 is an optional A1–C1 overlay" openspec/specs/product/spec.md
rg -q "### Requirement: One hierarchical deck by CEFR band" openspec/specs/product/spec.md
rg -q "### Requirement: Non-commercial redistribution intent" openspec/specs/product/spec.md
rg -q "### Requirement: License composition and NOTICE are first-class deliverables" openspec/specs/product/spec.md
rg -q "Overlay does not filter A1–C1 membership" openspec/specs/product/spec.md
rg -q "LexiCore POS never card metadata" openspec/specs/product/spec.md
rg -q "NC declared on redistributable output" openspec/specs/product/spec.md
! rg -q "## ADDED Requirements" openspec/specs/product/spec.md

# README locks
rg -q "Spine: CEFR-J" README.md
rg -q "hierarchical deck" README.md
rg -q "^## Setup$" README.md
rg -q "^## CLI$" README.md
rg -q "^## Checks$" README.md
! rg -q "Planned spine" README.md

# Scope guard: allow allowlisted paths, product dir prefix, and this change directory
git status --porcelain | awk '
  {
    path=$2
    if ($1 ~ /^R/) path=$4
    gsub(/\/$/, "", path)
    if (path == "") next
    if (path ~ /^openspec\/changes\/align-openspec-spine-context(\/|$)/) next
    if (path == "openspec/config.yaml" || path == "README.md") next
    if (path == "openspec/specs/product/spec.md") next
    if (path == "openspec/specs/product" || path ~ /^openspec\/specs\/product\//) next
    bad=1
    print
  }
  END { exit bad ? 1 : 0 }
'

# Optional toolchain (docs-only; expect unchanged green)
# uv run ruff check && uv run ruff format --check && uv run ty check && uv run pytest
```
