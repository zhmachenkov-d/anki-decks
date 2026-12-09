# Implementation Tasks

<!-- ZERO-DECISION RULE: Follow the Target Scope file allowlist from design.md. -->
<!-- Allowlist: openspec/config.yaml, openspec/specs/product/spec.md, README.md -->

## 1. OpenSpec context lock

- [x] 1.1 Replace the `context: |` body in `openspec/config.yaml` with the exact 2-space-indented paragraph from `design.md` Step 1 (keep `schema:`, `rules:`, and `operations:` unchanged). Verify: `rg -q "Primary CEFR spine: CEFR-J" openspec/config.yaml` and `! rg -q "Intended primary source \\(to validate\\): LexiCore" openspec/config.yaml` both exit 0
- [x] 1.2 Confirm overlay / packaging / NOTICE phrases landed. Verify: `rg -q "optional A1–C1 left-join overlay" openspec/config.yaml`; `rg -q "hierarchical Anki deck" openspec/config.yaml`; `rg -q "non-commercial for v1" openspec/config.yaml`; `rg -q "co-shipped NOTICE" openspec/config.yaml` — all exit 0
- [x] 1.3 Docs-only chunk verify: skip `ruff` / `ty` / `pytest` (no `src/` or test changes in this group)

## 2. Living product specification

- [x] 2.1 Create `openspec/specs/product/spec.md` from `openspec/changes/align-openspec-spine-context/specs/product/spec.md` using only the transforms in `design.md` Step 2 (title `# product Specification`; `## ADDED Requirements` → `## Requirements`; no delta-only headers; requirement/scenario bodies identical). Verify: `test -f openspec/specs/product/spec.md` and `! rg -q "## ADDED Requirements" openspec/specs/product/spec.md`
- [x] 2.2 Lock all five product requirements and load-bearing scenarios. Verify: `rg -q "### Requirement: CEFR spine covers A1 through C2 via CEFR-J and Octanove" openspec/specs/product/spec.md`; `rg -q "### Requirement: LexiCore-5000 is an optional A1–C1 overlay" openspec/specs/product/spec.md`; `rg -q "### Requirement: One hierarchical deck by CEFR band" openspec/specs/product/spec.md`; `rg -q "### Requirement: Non-commercial redistribution intent" openspec/specs/product/spec.md`; `rg -q "### Requirement: License composition and NOTICE are first-class deliverables" openspec/specs/product/spec.md`; `rg -q "Overlay does not filter A1–C1 membership" openspec/specs/product/spec.md`; `rg -q "LexiCore POS never card metadata" openspec/specs/product/spec.md`; `rg -q "NC declared on redistributable output" openspec/specs/product/spec.md` — all exit 0
- [x] 2.3 Docs-only chunk verify: skip `ruff` / `ty` / `pytest` (spec markdown only; no runtime tests in Phase 0)

## 3. README product blurb

- [x] 3.1 Replace the first body paragraph under `# anki-decks` in `README.md` with the exact blurb from `design.md` Step 3; leave `## Setup`, `## CLI`, and `## Checks` unchanged. Verify: `rg -q "Spine: CEFR-J" README.md`; `rg -q "hierarchical deck" README.md`; `! rg -q "Planned spine" README.md`; `rg -q "^## Setup$" README.md`; `rg -q "^## CLI$" README.md`; `rg -q "^## Checks$" README.md` — all exit 0
- [x] 3.2 Docs-only chunk verify: skip `ruff` / `ty` / `pytest` (README only)

## 4. Scope guard and final docs verify

- [x] 4.1 Run the canonical §6 verification block from `design.md` (context locks + living product locks + README locks + awk scope guard) and confirm every command exits 0
- [x] 4.2 Optional unchanged toolchain sanity (not required to prove Phase 0 docs locks): `uv run ruff check && uv run ruff format --check && uv run ty check && uv run pytest` — expect green; if skipped, note docs-only reason in the apply summary

## Workflow follow-up

- After merge, archive this change when ready so the change delta and living `openspec/specs/product/spec.md` stay reconciled (`openspec archive align-openspec-spine-context` per project archive skill).
- Do not edit `ROADMAP.md`, `research/**`, `src/**`, or `tests/**` in this change.
